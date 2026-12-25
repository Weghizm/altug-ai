import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

_test_data = tempfile.TemporaryDirectory()
os.environ.setdefault("ALTUG_DATA_DIR", _test_data.name)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from fastapi.testclient import TestClient

import app
import fsp_trainer
from ai_client import AiError

SCENARIO = {"title": "Knie-TEP", "situation": "Visite", "tasks": ["Begrüßen Sie."], "partner": "Frau K."}
TALK = {"part": "t1", "scenario": SCENARIO, "messages": [{"role": "user", "text": "Guten Tag"}],
        "provider": "groq", "api_key": "gsk_test_key_123"}


def graded(part, grade):
    return {"criteria": [{"id": c[0], "grade": grade, "comment": "ok"} for c in fsp_trainer.PARTS[part]["criteria"]]}


class ScoreTests(unittest.TestCase):
    def test_maximum_points_match_official_sheet(self):
        # Mündlich 60 = Teil 1 (20) + Teil 2 (5+5+5+5) + Phonologie 10 + Form 10; schriftlich 50.
        self.assertEqual(fsp_trainer.build_result("t3", graded("t3", "A"))["points"], 50)
        t1 = {c[0]: c[2] for c in fsp_trainer.PARTS["t1"]["criteria"]}
        self.assertEqual(t1, {"aufgabe": 10, "gespraech": 5, "fachsprache": 5, "form": 10})

    def test_b_is_exactly_the_pass_mark_and_c_is_not(self):
        for part in fsp_trainer.PARTS:
            b = fsp_trainer.build_result(part, graded(part, "B"))
            self.assertEqual((b["percent"], b["reached"]), (60, True))
            self.assertFalse(fsp_trainer.build_result(part, graded(part, "C"))["reached"])

    def test_missing_or_invalid_grade_is_an_error_not_a_score(self):
        broken = graded("t1", "A")
        broken["criteria"][0]["grade"] = "AB"
        for data in ({}, {"criteria": "x"}, broken, {"criteria": graded("t1", "A")["criteria"][1:]}):
            with self.assertRaises(AiError):
                fsp_trainer.build_result("t1", data)

    def test_malformed_optional_fields_are_dropped(self):
        data = {**graded("t1", "A"), "corrections": [None, {"original": "a"}, {"original": "a", "better": "b"}], "tasks": "x"}
        result = fsp_trainer.build_result("t1", data)
        self.assertEqual(result["corrections"], [{"original": "a", "better": "b", "why": ""}])
        self.assertEqual(result["tasks"], [])


class EndpointTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app.app)
        token = self.client.post("/api/auth/guest").json()["token"]
        self.client.headers["Authorization"] = f"Bearer {token}"

    def ai(self, answer):
        return patch("fsp_trainer.call_ai_json", AsyncMock(return_value=answer))

    def test_reply_uses_selected_provider(self):
        with self.ai({"reply": "Grüß Gott"}) as call:
            res = self.client.post("/api/fsp/reply", json=TALK)
        self.assertEqual(res.json(), {"reply": "Grüß Gott"})
        self.assertEqual(call.call_args.kwargs["provider"], "groq")
        self.assertIn("PRÜFLING: Guten Tag", call.call_args.args[0])

    def test_evaluate_and_generate(self):
        with self.ai(graded("t1", "B")):
            self.assertEqual(self.client.post("/api/fsp/evaluate", json=TALK).json()["result"]["points"], 18)
        with self.ai({**SCENARIO, "facts": ["Name: K."]}):
            res = self.client.post("/api/fsp/scenario", json={"part": "t2b", "provider": "groq", "api_key": "gsk_test_key_123"})
        self.assertEqual(res.json()["scenario"]["facts"], ["Name: K."])

    def test_bad_requests(self):
        only_partner = {**TALK, "messages": [{"role": "partner", "text": "Hallo"}]}
        self.assertEqual(self.client.post("/api/fsp/evaluate", json=only_partner).status_code, 400)
        self.assertEqual(self.client.post("/api/fsp/reply", json={**TALK, "part": "t9"}).status_code, 422)
        no_key = {k: v for k, v in TALK.items() if k != "api_key"}
        self.assertEqual(self.client.post("/api/fsp/reply", json=no_key).status_code, 503)
        with self.ai({"reply": ""}):
            self.assertEqual(self.client.post("/api/fsp/reply", json=TALK).status_code, 502)


if __name__ == "__main__":
    unittest.main()
