import sys
import os
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch, AsyncMock

_test_data = tempfile.TemporaryDirectory()
os.environ["ALTUG_DATA_DIR"] = _test_data.name
os.environ["ALTUG_REGISTRATION_MODE"] = "open"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import exam_sources as sources
import kp_simulator as kp
from fastapi import HTTPException


class SourceTests(unittest.TestCase):
    def test_multiple_owned_documents_are_represented(self):
        def doc(ident, user):
            return {"id": ident, "filename": ident, "filepath": ident,
                    "topics": [{"title": "Chapter", "start_page": 1, "end_page": 10}]}
        with patch.object(sources, "get_document_by_id", side_effect=doc), \
             patch.object(sources, "get_topic_content", return_value="sample text"):
            text, refs = sources.build_exam_sources(["a", "b"], "user")
        self.assertEqual({r["document_id"] for r in refs}, {"a", "b"})
        self.assertIn("sample text", text)

    def test_foreign_document_rejected(self):
        with patch.object(sources, "get_document_by_id", return_value=None):
            with self.assertRaises(ValueError):
                sources.build_exam_sources(["foreign"], "user")

    def test_broadly_tagged_chapters_do_not_monopolise(self):
        tags = ["KB1", "KB2", "KB5", "KB6", "KB8"]
        topics = [{"id": str(i), "title": f"Kapitel {i}", "start_page": i * 20 + 1, "end_page": i * 20 + 20,
                   "kp_tags": tags if i < 3 else tags[:i % 3]} for i in range(40)]
        doc = {"id": "book", "filename": "book", "filepath": "book", "topics": topics}
        seen = set()
        with patch.object(sources, "get_document_by_id", return_value=doc), \
             patch.object(sources, "get_topic_content", return_value="text"):
            for _ in range(100):
                seen.update(r["title"] for r in sources.build_exam_sources(["book"], uuid.uuid4().hex, tags)[1])
        self.assertGreater(len(seen), 20)


class GenerationTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_key_does_not_return_demo(self):
        with self.assertRaises(HTTPException) as err:
            await kp.generate_oral_case(api_key="")
        self.assertEqual(err.exception.status_code, 503)

    async def test_provider_failure_does_not_return_demo(self):
        with patch.object(kp, "_call_gemini_json", new=AsyncMock(side_effect=RuntimeError("secret"))):
            with self.assertRaises(HTTPException) as err:
                await kp.generate_oral_case(api_key="test-key-123")
        self.assertEqual(err.exception.status_code, 502)
        self.assertNotIn("secret", err.exception.detail)
