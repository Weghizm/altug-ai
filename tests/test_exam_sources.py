import sys
import os
import tempfile
import unittest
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

    def test_repeated_story_detected(self):
        story = {"german": {"patient_story": " ".join("word" + str(i) for i in range(40))}}
        self.assertFalse(sources.repeated_case(story, "test"))
        self.assertTrue(sources.repeated_case(story, "test"))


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
