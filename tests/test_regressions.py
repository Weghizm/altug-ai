import asyncio
import os
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import AsyncMock, patch

# Isolate every test from the checked-in database before importing the app.
_test_data = tempfile.TemporaryDirectory()
os.environ["ALTUG_DATA_DIR"] = _test_data.name
os.environ["ALTUG_REGISTRATION_MODE"] = "open"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import pymupdf as fitz
from fastapi.testclient import TestClient
import app
import auth
import db
import claim_legacy
import admin_store
import kp_simulator as kp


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
        username = "test-" + uuid.uuid4().hex
        registration = self.client.post("/api/auth/register", json={
            "username": username, "password": "test-password-123"
        })
        self.assertEqual(registration.status_code, 200, registration.text)
        user = db.get_user_with_password_by_username(username)
        self.user_id = user["id"]
        admin_store.update_user("test", self.user_id, status="approved")
        login = self.client.post("/api/auth/login", json={"username": username, "password": "test-password-123"})
        self.client.headers["Authorization"] = "Bearer " + login.json()["token"]

    def test_classic_submission_and_pdf(self):
        quiz = app.save_quiz("classic-test", "Test & review", None, [], "Orta", 1,
                             [{"id": 1, "question": "A < B & C?", "model_answer": "Model & answer"}], self.user_id)
        res = self.client.post("/api/submit-quiz", json={"quiz_id": quiz["id"], "time_spent_seconds": 1,
            "answers": [{"question_id": "1", "text_answer": "My answer", "self_assessed_correct": True}]})
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["result"]["score"], 1)
        self.assertTrue(res.json()["result"]["answers"][0]["self_assessed"])
        pdf = self.client.get("/api/export-pdf/classic-test")
        self.assertEqual(pdf.status_code, 200, pdf.text[:150])
        self.assertTrue(pdf.content.startswith(b"%PDF"))

    def test_invalid_upload_is_rejected_and_cleaned(self):
        before = {path for path in app.UPLOAD_DIR.rglob("*") if path.is_file()}
        response = self.client.post("/api/upload-pdf", files={"file": ("bad.pdf", b"not a pdf", "application/pdf")})
        self.assertEqual(response.status_code, 400)
        self.assertEqual({path for path in app.UPLOAD_DIR.rglob("*") if path.is_file()}, before)

    def test_upload_uses_generated_filename(self):
        doc = fitz.open()
        doc.new_page().insert_text((50, 50), "Example topic")
        pdf = doc.tobytes()
        doc.close()
        response = self.client.post("/api/upload-pdf", files={"file": ("../../example.pdf", pdf, "application/pdf")})
        self.assertEqual(response.status_code, 200, response.text)
        saved = response.json()["document"]
        self.assertEqual(saved["filename"], "example.pdf")
        self.assertEqual(Path(app.get_document_by_id(saved["id"], self.user_id)["filepath"]).parent, app.UPLOAD_DIR / self.user_id)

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
        body = {"doc_id": doc_id, "topic_ids": [], "custom_topic_name": "Synthetic"}
        with patch.object(app, "get_effective_api_key", return_value=""):
            # Anahtarsız istekte uydurma soru dönmez.
            self.assertEqual(self.client.post("/api/generate-quiz", json=body).status_code, 503)
        good = {"question": "Q?", "options": ["A) a", "B) b"], "correct_answer_index": "1", "model_answer": "M"}
        ai = AsyncMock(return_value={"questions": [good, {"question": "bozuk"}, good, {**good, "correct_answer_index": 7, "model_answer": ""}]})
        with patch.object(app, "get_effective_api_key", return_value="test-key-1234"), patch.object(app, "call_ai_json", ai):
            for kind in ("mcq", "classic"):
                generated = self.client.post("/api/generate-quiz", json={
                    "doc_id": doc_id, "topic_ids": [], "custom_topic_name": "Synthetic",
                    "question_count": 3, "question_type": kind})
                self.assertEqual(generated.status_code, 200, generated.text)
                quiz = generated.json()["quiz"]
                self.assertEqual([q["id"] for q in quiz["questions"]], [1, 2])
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
        with patch.object(app, "get_effective_api_key", return_value=""), patch.object(app, "save_case_evaluation") as save:
            response = self.client.post("/api/evaluate-case-exam", json={"case_data": {"questions": []}, "user_answers": {}})
            self.assertEqual(response.status_code, 503)
            save.assert_not_called()

    def test_http_account_isolation(self):
        other = TestClient(app.app)
        username = "other-" + uuid.uuid4().hex
        registration = other.post("/api/auth/register", json={
            "username": username, "password": "other-password-123"})
        self.assertEqual(registration.status_code, 200)
        user = db.get_user_with_password_by_username(username)
        admin_store.update_user("test", user["id"], status="approved")
        login = other.post("/api/auth/login", json={"username": username, "password": "other-password-123"})
        other.headers["Authorization"] = "Bearer " + login.json()["token"]
        doc = fitz.open()
        doc.new_page().insert_text((50, 50), "Private source")
        pdf = doc.tobytes()
        doc.close()
        uploaded = self.client.post("/api/upload-pdf", files={"file": ("private.pdf", pdf, "application/pdf")})
        self.assertEqual(uploaded.status_code, 200, uploaded.text)
        doc_id = uploaded.json()["document"]["id"]
        self.assertEqual(other.get(f"/api/documents/{doc_id}").status_code, 404)
        self.assertEqual(other.delete(f"/api/documents/{doc_id}").status_code, 404)
        self.assertEqual(other.get("/api/documents").json()["documents"], [])
        self.client.post("/api/settings", json={"gemini_api_key": "test-private-key-123456"})
        self.assertFalse(other.get("/api/settings").json()["has_api_key"])
        self.assertEqual(TestClient(app.app).get("/api/documents").status_code, 401)

    def test_provider_key_is_stored_and_used_by_v2(self):
        key = "nvapi-test-key-123456"
        response = self.client.post("/api/settings", json={"provider": "nvidia", "provider_api_key": key})
        self.assertEqual(response.status_code, 200, response.text)
        settings = self.client.get("/api/settings")
        self.assertTrue(settings.json()["provider_keys"]["nvidia"])
        self.assertFalse(settings.json()["provider_keys"]["groq"])
        self.assertNotIn(key, settings.text)
        with patch.object(app, "generate_oral_case", return_value={"title": "x"}) as generate:
            for provider, expected in (("nvidia", key), ("groq", "")):
                self.client.post("/api/kp/oral/generate", json={"provider": provider})
                self.assertEqual(generate.call_args.kwargs["api_key"], expected)
        self.assertEqual(app.get_provider_api_key("explicit-key-123456", "nvidia", self.user_id), "explicit-key-123456")
        for bad in ({"provider_api_key": key}, {"provider": "nvidia", "provider_api_key": "short"}):
            self.assertEqual(self.client.post("/api/settings", json=bad).status_code, 400)
        self.assertEqual(self.client.post("/api/settings", json={"provider": "evil", "provider_api_key": key}).status_code, 422)

    def test_invite_and_server_key_defaults(self):
        with patch.dict(os.environ, {"ALTUG_REGISTRATION_MODE": "invite", "ALTUG_INVITE_CODE": "test-invite",
                                     "GEMINI_API_KEY": "server-private-key", "ALTUG_ALLOW_SERVER_API_KEY": "false"}):
            client = TestClient(app.app)
            data = {"username": "invite-" + uuid.uuid4().hex, "password": "test-password-123"}
            self.assertEqual(client.post("/api/auth/register", json=data).status_code, 403)
            data["invite_code"] = "test-invite"
            self.assertEqual(client.post("/api/auth/register", json=data).status_code, 200)
            self.assertEqual(app.get_effective_api_key(user_id=self.user_id), "")
            self.assertEqual(self.client.get("/api/settings").json()["masked_api_key"], "")

    def test_rate_limit_and_legacy_claim(self):
        identity = uuid.uuid4().hex
        auth.check_auth_rate_limit("test", identity, 1, 60)
        with self.assertRaises(Exception) as caught:
            auth.check_auth_rate_limit("test", identity, 1, 60)
        self.assertEqual(caught.exception.status_code, 429)
        auth.reset_auth_rate_limit("test", identity)
        conn = db.get_db_connection()
        conn.execute("INSERT INTO settings (key, value) VALUES (?, ?)", ("legacy-test", "value"))
        legacy_id = uuid.uuid4().hex
        conn.execute("INSERT INTO documents (id, user_id, filename, filepath, file_size, page_count, uploaded_at, topics_json) "
                     "VALUES (?, NULL, 'legacy.pdf', 'legacy.pdf', 1, 1, '2020', '[]')", (legacy_id,))
        conn.commit()
        conn.close()
        username = db.get_user_by_id(self.user_id)["username"]
        preview = claim_legacy.claim_legacy(username, include_settings=True)
        self.assertFalse(preview["applied"])
        self.assertIsNone(db.get_document_by_id(legacy_id, self.user_id))
        claim_legacy.claim_legacy(username, apply=True, include_settings=True)
        self.assertEqual(db.get_user_setting(self.user_id, "legacy-test"), "value")
        self.assertIsNotNone(db.get_document_by_id(legacy_id, self.user_id))

    def test_admin_membership_and_invitation_lifecycle(self):
        token = "test-bootstrap-" + uuid.uuid4().hex
        admin_name = "admin-" + uuid.uuid4().hex
        with patch.dict(os.environ, {"ALTUG_ADMIN_USERNAME": admin_name,
                                     "ALTUG_ADMIN_BOOTSTRAP_TOKEN": token,
                                     "ALTUG_REGISTRATION_MODE": "closed"}):
            admin = TestClient(app.app)
            setup = admin.post("/api/auth/register", json={
                "username": admin_name, "password": "admin-password-123", "bootstrap_token": token})
            self.assertEqual(setup.status_code, 200, setup.text)
            admin.headers["Authorization"] = "Bearer " + setup.json()["token"]
            self.assertEqual(self.client.get("/api/admin/overview").status_code, 403)
            self.assertEqual(TestClient(app.app).get("/api/admin/overview").status_code, 401)
            invitation = admin.post("/api/admin/invitations", json={"hours": 1, "max_uses": 1}).json()
            name = "invited-" + uuid.uuid4().hex
            payload = {"username": name, "password": "invited-password-123", "invite_code": invitation["code"]}
            client = TestClient(app.app)
            self.assertTrue(client.post("/api/auth/register", json=payload).json()["pending"])
            payload["username"] = "reused-" + uuid.uuid4().hex
            self.assertEqual(client.post("/api/auth/register", json=payload).status_code, 403)
            credentials = {"username": name, "password": "invited-password-123"}
            self.assertEqual(client.post("/api/auth/login", json=credentials).status_code, 403)
            uid = db.get_user_with_password_by_username(name)["id"]
            self.assertEqual(admin.patch("/api/admin/users/" + uid, json={"status": "approved", "plan": "premium"}).status_code, 200)
            login = client.post("/api/auth/login", json=credentials).json()
            client.headers["Authorization"] = "Bearer " + login["token"]
            self.assertEqual(client.get("/api/auth/me").json()["user"]["plan"], "premium")
            self.assertEqual(admin.patch("/api/admin/users/" + uid, json={"status": "blocked"}).status_code, 200)
            self.assertEqual(client.get("/api/documents").status_code, 401)
            self.assertEqual(admin.delete("/api/admin/invitations/" + invitation["id"]).status_code, 200)
            self.assertEqual(admin.patch("/api/admin/users/" + setup.json()["user"]["id"], json={"status": "blocked"}).status_code, 403)

    def test_password_change_invalidates_existing_sessions(self):
        username = db.get_user_by_id(self.user_id)["username"]
        response = self.client.post("/api/auth/change-password", json={
            "current_password": "test-password-123", "new_password": "new-strong-password-123"})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)
        client = TestClient(app.app)
        self.assertEqual(client.post("/api/auth/login", json={"username": username, "password": "test-password-123"}).status_code, 401)
        login = client.post("/api/auth/login", json={"username": username, "password": "new-strong-password-123"})
        self.assertEqual(login.status_code, 200, login.text)
        client.headers["Authorization"] = "Bearer " + login.json()["token"]
        self.assertEqual(client.get("/api/auth/me").status_code, 200)


if __name__ == "__main__":
    unittest.main()
