import gzip
import json
import os
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

os.environ.setdefault("ALTUG_DATA_DIR", tempfile.mkdtemp())
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import app
import book_store
import fitz
from fastapi.testclient import TestClient


def guest():
    client = TestClient(app.app)
    client.headers["Authorization"] = "Bearer " + client.post("/api/auth/guest").json()["token"]
    return client


def pdf(pages=4, text="Propofol Einleitung und Monitoring im Text der Seite "):
    doc = fitz.open()
    for n in range(pages):
        doc.new_page().insert_text((50, 50), f"{text}{n + 1}" if text else "")
    data = doc.tobytes()
    doc.close()
    return data


def pack(**changes):
    data = {"version": 1, "filename": "a.pdf", "file_size": 5, "pages": ["bir", "iki"],
            "topics": [{"id": "t", "title": "T", "level": 1, "start_page": 1, "end_page": 2}]}
    data.update(changes)
    return gzip.compress(json.dumps(data).encode())


class BookStoreTest(unittest.TestCase):
    def upload(self, client, data=None):
        res = client.post("/api/upload-pdf", files={"file": ("kitap.pdf", data or pdf(), "application/pdf")})
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()["document"]

    def restore(self, client, raw, doc_id=None):
        return client.post("/api/documents/restore", params={"doc_id": doc_id or str(uuid.uuid4())}, content=raw)

    def test_backup_restores_same_book_after_reset(self):
        first = guest()
        doc = self.upload(first)
        self.assertFalse(doc["text_missing"])
        path = app.db.get_documents(first.get("/api/auth/me").json()["user"]["id"])[0]["filepath"]
        self.assertEqual(list(Path(path).parent.glob("*.pdf")), [])
        before = app.get_topic_content(path, 2, 3)
        self.assertIn("--- Sayfa 2 ---\nPropofol", before)
        raw = first.get(f"/api/documents/{doc['id']}/backup").content
        self.assertEqual(first.delete(f"/api/documents/{doc['id']}").status_code, 200)
        self.assertFalse(os.path.exists(path))

        second = guest()
        for _ in range(2):
            restored = self.restore(second, raw, doc["id"]).json()["document"]
            self.assertEqual((restored["id"], restored["topics"], restored["page_count"]),
                             (doc["id"], doc["topics"], 4))
        docs = second.get("/api/documents").json()["documents"]
        self.assertEqual(len(docs), 1)
        self.assertEqual(app.get_topic_content(docs[0]["filepath"], 2, 3), before)
        self.assertEqual(second.get(f"/api/documents/{doc['id']}/backup").content, raw)

    def test_restore_cannot_take_over_another_users_book(self):
        owner, other = guest(), guest()
        doc = self.upload(owner)
        self.assertEqual(other.get(f"/api/documents/{doc['id']}/backup").status_code, 404)
        ids = {self.restore(other, pack(), doc["id"]).json()["document"]["id"] for _ in range(2)}
        self.assertEqual(len(ids), 1)
        self.assertNotIn(doc["id"], ids)
        self.assertEqual(owner.get(f"/api/documents/{doc['id']}").json()["filename"], "kitap.pdf")

    def test_invalid_backups_are_rejected(self):
        client = guest()
        bad = [b"", b"x", gzip.compress(b"[]"), pack()[:-12], pack(version=2), pack(pages=[]), pack(pages=[1]),
               pack(topics="x"), pack(filename=""), pack(topics=[{"start_page": "1"}])]
        for raw in bad:
            self.assertEqual(self.restore(client, raw).status_code, 400, raw[:40])
        self.assertEqual(self.restore(client, pack(), "../../x").status_code, 422)
        self.assertEqual(TestClient(app.app).post("/api/documents/restore", params={"doc_id": str(uuid.uuid4())},
                                                  content=pack()).status_code, 401)
        self.assertEqual(client.get("/api/documents").json()["documents"], [])

    def test_restore_size_limits(self):
        client = guest()
        limits = book_store.MAX_TEXT, book_store.MAX_COMPRESSED
        try:
            book_store.MAX_TEXT = 1000
            self.assertEqual(self.restore(client, pack(pages=["x" * 5000])).status_code, 400)
            book_store.MAX_COMPRESSED = 10
            self.assertEqual(self.restore(client, pack()).status_code, 413)
        finally:
            book_store.MAX_TEXT, book_store.MAX_COMPRESSED = limits

    def test_page_ranges_and_name_are_cleaned(self):
        doc = self.restore(guest(), pack(filename="..\\x/y.pdf", topics=[
            {"id": "t", "title": "T", "start_page": -4, "end_page": 900}])).json()["document"]
        self.assertEqual(doc["filename"], "y.pdf")
        self.assertEqual((doc["topics"][0]["start_page"], doc["topics"][0]["end_page"]), (1, 2))

    def test_scanned_book_is_reported(self):
        self.assertTrue(self.upload(guest(), pdf(text=""))["text_missing"])


if __name__ == "__main__":
    unittest.main()
