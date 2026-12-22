import asyncio
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

# Isolate every test from the checked-in database before importing the app.
_test_data = tempfile.TemporaryDirectory()
os.environ["ALTUG_DATA_DIR"] = _test_data.name
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import pymupdf as fitz
from fastapi.testclient import TestClient
import app
import kp_simulator as kp
from quiz_generator import generate_mock_quiz


class EvaluationTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_key_never_invents_grade(self):
        for fn, kwargs in [
            (kp.evaluate_oral_exam, {"case_data": {"questions": [{"id": "q1"}]}, "user_answers": {}}),
            (kp.evaluate_practical_exam, {"scenario_data": {"phases": [{"phase_id": "p1"}]}, "user_actions": {}}),
        ]:
            with self.assertRaises(kp.EvaluationUnavailable):
                await fn(**kwargs)

    async def test_provider_failure_never_falls_back_to_grade(self):
        with patch.object(kp, "_call_gemini_json", new=AsyncMock(side_effect=RuntimeError("secret"))):
            with self.assertRaises(kp.EvaluationUnavailable) as err:
                await kp.evaluate_oral_exam({"questions": [{"id": "q1"}]}, {}, api_key="test-key-123")
            self.assertNotIn("secret", str(err.exception))
            with self.assertRaises(kp.EvaluationUnavailable):
                await kp.evaluate_practical_exam({"phases": [{"phase_id": "p1"}]}, {}, api_key="test-key-123")

    def test_invalid_grade_is_rejected(self):
        for value in [None, "NaN", 0, 7, "bad"]:
            with self.assertRaises(kp.EvaluationUnavailable):
                kp._validated_grade({"overall_grade": value})
        self.assertFalse(kp._validated_grade({"overall_grade": 5, "passed": True})["passed"])


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app.app)

    def test_mock_questions_have_unique_ids(self):
        for kind in ["classic", "mcq"]:
            quiz = generate_mock_quiz("Test", 4, "Orta", kind, "tr")
            self.assertEqual([q["id"] for q in quiz["questions"]], [1, 2, 3, 4])

    def test_classic_submission_and_pdf(self):
        quiz = app.save_quiz("classic-test", "Test & review", None, [], "Orta", 1,
                             [{"id": 1, "question": "A < B & C?", "model_answer": "Model & answer"}])
        res = self.client.post("/api/submit-quiz", json={"quiz_id": quiz["id"], "time_spent_seconds": 1,
            "answers": [{"question_id": "1", "text_answer": "My answer", "self_assessed_correct": True}]})
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["result"]["score"], 1)
        self.assertTrue(res.json()["result"]["answers"][0]["self_assessed"])
        pdf = self.client.get("/api/export-pdf/classic-test")
        self.assertEqual(pdf.status_code, 200, pdf.text[:150])
        self.assertTrue(pdf.content.startswith(b"%PDF"))

    def test_invalid_upload_is_rejected_and_cleaned(self):
        before = set(app.UPLOAD_DIR.iterdir())
        response = self.client.post("/api/upload-pdf", files={"file": ("bad.pdf", b"not a pdf", "application/pdf")})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(app.UPLOAD_DIR.iterdir()), before)

    def test_upload_uses_generated_filename(self):
        doc = fitz.open()
        doc.new_page().insert_text((50, 50), "Example topic")
        pdf = doc.tobytes()
        doc.close()
        response = self.client.post("/api/upload-pdf", files={"file": ("../../example.pdf", pdf, "application/pdf")})
        self.assertEqual(response.status_code, 200, response.text)
        saved = response.json()["document"]
        self.assertEqual(saved["filename"], "example.pdf")
        self.assertEqual(Path(app.get_document_by_id(saved["id"])["filepath"]).parent, app.UPLOAD_DIR)

    def test_quiz_request_bounds(self):
        response = self.client.post("/api/generate-quiz", json={"doc_id": "none", "topic_ids": [], "question_count": -1})
        self.assertEqual(response.status_code, 422)
        response = self.client.post("/api/submit-quiz", json={"quiz_id": "none", "time_spent_seconds": -1, "answers": []})
        self.assertEqual(response.status_code, 422)

    def test_pdf_to_quiz_to_result_flow(self):
        doc = fitz.open()
        doc.new_page().insert_text((50, 50), "Synthetic exam source")
        pdf = doc.tobytes()
        doc.close()
        uploaded = self.client.post("/api/upload-pdf", files={"file": ("source.pdf", pdf, "application/pdf")})
        self.assertEqual(uploaded.status_code, 200, uploaded.text)
        doc_id = uploaded.json()["document"]["id"]
        with patch.object(app, "get_effective_api_key", return_value=""):
            for kind in ("mcq", "classic"):
                generated = self.client.post("/api/generate-quiz", json={
                    "doc_id": doc_id, "topic_ids": [], "custom_topic_name": "Synthetic",
                    "question_count": 3, "question_type": kind})
                self.assertEqual(generated.status_code, 200, generated.text)
                quiz = generated.json()["quiz"]
                answers = [{"question_id": q["id"], "selected_option": q.get("correct_answer_index"),
                            "text_answer": "Synthetic answer", "self_assessed_correct": True}
                           for q in quiz["questions"]]
                result = self.client.post("/api/submit-quiz", json={
                    "quiz_id": quiz["id"], "time_spent_seconds": 10, "answers": answers})
                self.assertEqual(result.status_code, 200, result.text)
                self.assertEqual(result.json()["result"]["percentage"], 100)
                self.assertEqual(self.client.get(f"/api/export-pdf/{quiz['id']}").status_code, 200)

    def test_missing_key_does_not_save_attempt(self):
        with patch.object(app, "get_effective_api_key", return_value=""), patch.object(app, "save_kp_attempt") as save:
            response = self.client.post("/api/kp/oral/evaluate", json={"case_data": {"questions": [{"id": "q1"}]}, "user_answers": {}})
            self.assertEqual(response.status_code, 503)
            save.assert_not_called()


if __name__ == "__main__":
    unittest.main()
