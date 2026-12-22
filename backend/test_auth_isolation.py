import os
import sys
import tempfile
import unittest
from pathlib import Path

from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

sys.path.insert(0, str(Path(__file__).resolve().parent))

_isolated_data = tempfile.TemporaryDirectory()
os.environ["ALTUG_DATA_DIR"] = _isolated_data.name
os.environ["ALTUG_REGISTRATION_MODE"] = "open"

import db
import auth
import app as app_module


class TestAuthAndUserIsolation(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self._orig_data_dir = db.DATA_DIR
        self._orig_db_path = db.DB_PATH
        self._orig_auth_data_dir = auth.DATA_DIR
        self._orig_secret_file = auth._SECRET_FILE

        tmp_path = Path(self._tmpdir.name)
        db.DATA_DIR = tmp_path
        db.DB_PATH = tmp_path / "test_app.db"
        auth.DATA_DIR = tmp_path
        auth._SECRET_FILE = tmp_path / ".auth_secret"
        db.init_db()

        for var in ("GEMINI_API_KEY", "GROQ_API_KEY", "API_KEY"):
            os.environ.pop(var, None)

    def tearDown(self):
        db.DATA_DIR = self._orig_data_dir
        db.DB_PATH = self._orig_db_path
        auth.DATA_DIR = self._orig_auth_data_dir
        auth._SECRET_FILE = self._orig_secret_file
        self._tmpdir.cleanup()

    def test_password_hashing_and_tokens(self):
        hashed = auth.hash_password("super-secret-123")
        self.assertTrue(auth.verify_password("super-secret-123", hashed))
        self.assertFalse(auth.verify_password("wrong-password", hashed))

        token = auth.create_access_token("u1", "alice", ttl_seconds=60)
        payload = auth.decode_access_token(token)
        self.assertIsNotNone(payload)
        self.assertEqual(payload["sub"], "u1")

        # Tampered token must fail (flip first char of signature)
        head, sig = token.split(".", 1)
        tampered = f"{head}.{('A' if sig[0] != 'A' else 'B')}{sig[1:]}"
        self.assertIsNone(auth.decode_access_token(tampered))

        # Expired token must fail
        expired = auth.create_access_token("u1", "alice", ttl_seconds=-10)
        self.assertIsNone(auth.decode_access_token(expired))

    def test_unauthenticated_rejected(self):
        with self.assertRaises(HTTPException) as ctx:
            auth.get_current_user(None)
        self.assertEqual(ctx.exception.status_code, 401)

        bad_creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="invalid.token")
        with self.assertRaises(HTTPException) as ctx2:
            auth.get_current_user(bad_creds)
        self.assertEqual(ctx2.exception.status_code, 401)

    def test_register_login_and_cross_user_isolation(self):
        reg_a = app_module.register(app_module.AuthRequest(username="alice", password="password123"))
        reg_b = app_module.register(app_module.AuthRequest(username="bob", password="password456"))
        import admin_store
        user_a = db.get_user_by_id(db.get_user_with_password_by_username("alice")["id"])
        user_b = db.get_user_by_id(db.get_user_with_password_by_username("bob")["id"])

        # Duplicate username rejected
        with self.assertRaises(HTTPException) as dup_ctx:
            app_module.register(app_module.AuthRequest(username="alice", password="password123"))
        self.assertEqual(dup_ctx.exception.status_code, 409)

        # Invalid login rejected
        with self.assertRaises(HTTPException) as login_ctx:
            app_module.login(app_module.AuthRequest(username="alice", password="wrong"))
        self.assertEqual(login_ctx.exception.status_code, 401)

        # User A creates document, quiz, result, chat, case eval, kp attempt, and API key setting
        doc = db.save_document(
            doc_id="doc-a",
            filename="alice.pdf",
            filepath=str(Path(self._tmpdir.name) / "alice.pdf"),
            file_size=123,
            page_count=2,
            topics=[{"id": "t1", "title": "Topic 1", "start_page": 1, "end_page": 2}],
            user_id=user_a["id"],
        )
        quiz = db.save_quiz(
            quiz_id="quiz-a",
            title="Alice Quiz",
            doc_id=doc["id"],
            topics=["Topic 1"],
            difficulty="Orta",
            question_count=1,
            questions=[{"id": 1, "question": "Q?", "options": ["A", "B"], "correct_answer_index": 0}],
            user_id=user_a["id"],
        )
        db.save_quiz_result("quiz-a", "Alice Quiz", 1, 1, 100.0, 10, [], user_id=user_a["id"])
        db.save_chat_message("default", "user", "Secret Alice chat", user_id=user_a["id"])
        db.save_case_evaluation("eval-a", "c1", "Alice Case", "web", "tr", 100, 120, 83.3, "ok", [], user_id=user_a["id"])
        db.save_kp_attempt("oral", "ALL", "Alice KP", "de", 2.0, True, {}, user_id=user_a["id"])
        app_module.save_app_settings(
            app_module.SettingsRequest(gemini_api_key="AIzaSyAlicePrivateKey12345"),
            current_user=user_a,
        )

        # User B must see zero of User A's records and no API key
        self.assertEqual(app_module.list_documents(current_user=user_b)["documents"], [])
        self.assertEqual(app_module.list_quizzes(current_user=user_b)["quizzes"], [])
        self.assertEqual(app_module.list_results(current_user=user_b)["results"], [])
        self.assertEqual(app_module.get_chat_history_endpoint(session_id="default", limit=50, current_user=user_b)["messages"], [])
        self.assertEqual(app_module.get_case_history_endpoint(current_user=user_b)["history"], [])
        self.assertEqual(app_module.get_kp_curriculum_endpoint(current_user=user_b)["attempts"], [])
        bob_settings = app_module.get_app_settings(current_user=user_b)
        self.assertFalse(bob_settings["has_api_key"])
        self.assertEqual(bob_settings["masked_api_key"], "")

        # User B IDOR attempts on User A's IDs must return 404
        for fn, arg in (
            (app_module.get_document, "doc-a"),
            (app_module.remove_document, "doc-a"),
            (app_module.get_quiz, "quiz-a"),
            (app_module.remove_quiz, "quiz-a"),
            (app_module.delete_case_history_endpoint, "eval-a"),
            (app_module.delete_kp_attempt_endpoint, "non-existent"),
        ):
            with self.assertRaises(HTTPException) as idor_ctx:
                fn(arg, current_user=user_b)
            self.assertEqual(idor_ctx.exception.status_code, 404)

        # User A's records must still exist
        self.assertEqual(len(app_module.list_documents(current_user=user_a)["documents"]), 1)
        self.assertEqual(len(app_module.list_quizzes(current_user=user_a)["quizzes"]), 1)
        self.assertTrue(app_module.get_app_settings(current_user=user_a)["has_api_key"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
