import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pymupdf

_test_data = tempfile.TemporaryDirectory()
os.environ.setdefault("ALTUG_DATA_DIR", _test_data.name)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import bescheid
import kp_simulator as kp

TEXT = """Regierungspräsidium Stuttgart
Frau Erika Mustermann
Musterstraße 5, 70565 Stuttgart
geboren am 01.02.1990, Aktenzeichen 98-12345
Sehr geehrte Frau Mustermann,
die Defizite von Mustermann betragen insgesamt 300 Stunden:
Kompetenzbereich 1: 200 Stunden
Kompetenzbereich 7
100"""
PERSONAL = ("Erika", "Mustermann", "Musterstra", "70565", "01.02.1990", "98-12345")


def pdf(text=""):
    doc = pymupdf.open()
    page = doc.new_page()
    if text:
        page.insert_text((50, 60), text)
    return doc.tobytes()


class BescheidTests(unittest.IsolatedAsyncioTestCase):
    async def test_only_area_lines_reach_the_model(self):
        ai = AsyncMock(return_value={"areas": [{"id": "KB7", "hours": "100 Std."}, {"id": "KB1", "hours": 200}, {"id": "KB9", "hours": 5}, {"id": "KB2", "hours": -3}],
                                     "name": "Erika"})
        with patch.object(bescheid, "call_ai_json", ai):
            plan = await bescheid.extract_plan(pdf(TEXT), "k" * 20, "m", "gemini")
        self.assertEqual(plan, {"areas": [{"id": "KB1", "hours": 200}, {"id": "KB7", "hours": 100}], "practical": []})
        prompt = ai.await_args.args[0]
        for private in PERSONAL:
            self.assertNotIn(private, prompt)
        self.assertIn("Kompetenzbereich 1: 200 Stunden", prompt)
        self.assertIn("\n100", prompt)
        self.assertEqual(ai.await_args.kwargs["images"], [])

    async def test_scans_and_photos_are_sent_as_small_images(self):
        photo = pymupdf.Pixmap(pymupdf.csRGB, (0, 0, 3000, 2000), False)
        photo.clear_with(255)
        ai = AsyncMock(return_value={"areas": [{"id": "KB2", "hours": 50}]})
        with patch.object(bescheid, "call_ai_json", ai):
            for data in (pdf(), photo.tobytes("png")):
                await bescheid.extract_plan(data, "k" * 20, "m", "gemini")
                images = ai.await_args.kwargs["images"]
                self.assertEqual(len(images), 1)
                self.assertLess(len(images[0]["base64"]), 600_000)

    async def test_unreadable_or_empty_results_are_explained(self):
        with self.assertRaises(bescheid.BescheidError):
            bescheid.read_file(b"not a file")
        with patch.object(bescheid, "call_ai_json", AsyncMock(return_value={"areas": []})):
            with self.assertRaises(bescheid.BescheidError):
                await bescheid.extract_plan(pdf(TEXT), "k" * 20, "m", "gemini")

    def test_question_plan(self):
        self.assertEqual([kb["id"] for kb in kp.oral_areas()], ["KB1", "KB2", "KB5", "KB6", "KB8"])
        self.assertEqual(kp.oral_areas([{"id": "KB99", "hours": 3}, {"id": "KB1", "hours": 0}]), kp.oral_areas())
        plan = [kb["id"] for kb in kp.question_plan(kp.oral_areas())]
        self.assertEqual((len(plan), len(set(plan)), plan.count("KB1")), (8, 5, 3))
        self.assertEqual([kb["id"] for kb in kp.question_plan(kp.oral_areas(), "KB8")].count("KB8"), 4)
        one = kp.question_plan(kp.oral_areas([{"id": "KB4", "hours": 20}]))
        self.assertEqual([kb["id"] for kb in one], ["KB4"] * 5)

    async def test_oral_case_uses_only_the_chosen_areas(self):
        answer = {"title": "T", "patient_vignette": "V", "questions": [{"id": "q1", "kb_id": "KB7", "question": "A?"}, {"id": "q2", "kb_id": "KB1", "question": "B?"}]}
        ai = AsyncMock(return_value=json.loads(json.dumps(answer)))
        with patch.object(kp, "_call_gemini_json", ai):
            case = await kp.generate_oral_case(focus_kb="KB1", areas=[{"id": "KB7", "hours": 40}, {"id": "KB3", "hours": 30}],
                                               api_key="k" * 20, user_id="bescheid-user")
        prompt = ai.await_args.args[0]
        self.assertIn('"kb_id": "KB7"', prompt)
        self.assertNotIn('"kb_id": "KB1"', prompt)
        self.assertNotIn("Schwerpunkt auf", prompt)
        self.assertEqual([q["kb_id"] for q in case["questions"]], ["KB7"])


if __name__ == "__main__":
    unittest.main()
