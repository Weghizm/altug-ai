import os
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

_test_data = tempfile.TemporaryDirectory()
os.environ.setdefault("ALTUG_DATA_DIR", _test_data.name)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from fastapi.testclient import TestClient

import app
import db

QUESTIONS = [{"id": 1, "question": "Soru?", "options": ["a", "b"], "correct_answer_index": 1}]


class RecordTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app.app)
        self.addCleanup(app.app.dependency_overrides.clear)

    def as_user(self, user_id):
        app.app.dependency_overrides[app.get_current_user] = lambda: {"id": user_id, "role": "guest"}

    def test_records_survive_a_server_reset(self):
        quiz_id = str(uuid.uuid4())
        self.as_user("rec-old")
        db.save_quiz(quiz_id, "Hijyen", None, ["Hijyen"], "Orta", 1, QUESTIONS, "rec-old")
        submission = {"quiz_id": quiz_id, "time_spent_seconds": 5, "answers": [{"question_id": 1, "selected_option": 1}]}
        self.assertEqual(self.client.post("/api/submit-quiz", json=submission).json()["result"]["score"], 1)
        backup = self.client.get("/api/records").json()

        conn = db.get_db_connection()
        for table in ("quizzes", "quiz_results", "kp_attempts"):
            conn.execute(f"DELETE FROM {table} WHERE user_id = 'rec-old'")
        conn.commit()
        conn.close()

        self.as_user("rec-new")
        self.assertEqual(self.client.post("/api/records", json=backup).json(), {"added": 2})
        self.assertEqual(self.client.post("/api/records", json=backup).json(), {"added": 0})
        self.assertEqual(self.client.get("/api/results").json()["results"][0]["percentage"], 100.0)
        self.assertEqual(self.client.post("/api/submit-quiz", json=submission).status_code, 200)

    def test_backup_cannot_touch_other_users_records(self):
        quiz_id = str(uuid.uuid4())
        db.save_quiz(quiz_id, "Asıl", None, [], "Orta", 1, QUESTIONS, "rec-owner")
        row = db.export_records("rec-owner")["quizzes"][0]
        self.as_user("rec-other")
        self.assertEqual(self.client.post("/api/records", json={"quizzes": [{**row, "title": "Sahte"}]}).json(), {"added": 0})
        self.assertEqual(db.get_quiz_by_id(quiz_id, "rec-owner")["title"], "Asıl")

    def test_broken_backups_are_ignored(self):
        self.as_user("rec-bad")
        for bad in ({"quizzes": [None, {}, {"id": "x", "questions_json": "{"}]}, {"quizzes": "x"}, {}):
            self.assertEqual(self.client.post("/api/records", json=bad).json(), {"added": 0})
        self.assertEqual(self.client.post("/api/records", content=b"[]").status_code, 400)


if __name__ == "__main__":
    unittest.main()
