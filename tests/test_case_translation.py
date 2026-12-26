import asyncio
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

_test_data = tempfile.TemporaryDirectory()
os.environ.setdefault("ALTUG_DATA_DIR", _test_data.name)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import ai_client
import case_translation as ct
import kp_simulator as kp

KEY = "AIza" + "x" * 30
CASE = {
    "case_id": "oral-1", "title": "Knie-TEP", "patient_vignette": "Absatz 1\n\nAbsatz 2", "language": "de",
    "prep_checklist": ["Punkt"], "source_refs": [{"title": "Buch", "doc_id": "d1"}],
    "questions": [{"id": "q1", "kb_id": "KB1", "kb_label": "KB 1", "question": "Was tun?", "hints": ["RSI"], "model_answer": "Melden"}],
}


def answer(prompt, change=lambda t: "TR " + t):
    texts = json.loads(prompt[prompt.index('{"'):prompt.index("\n\nAntworte")])
    return {k: change(v) for k, v in texts.items()}


def gemini(text, finish="STOP"):
    return {"candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": finish}]}


class FakeClient:
    replies = []
    prompts = []

    def __init__(self, **_):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        return False

    async def post(self, url, headers=None, json=None, timeout=None):
        import httpx
        prompt = json["contents"][0]["parts"][0]["text"]
        FakeClient.prompts.append(prompt)
        return httpx.Response(200, json=FakeClient.replies.pop(0)(prompt))


class TranslationTests(unittest.TestCase):
    def run_with(self, *replies, language="tr"):
        FakeClient.replies, FakeClient.prompts = list(replies), []
        with patch.object(ai_client.httpx, "AsyncClient", FakeClient):
            return asyncio.run(kp.translate_oral_case(CASE, language, KEY, "gemini-3.5-flash-lite", "gemini"))

    def test_structure_and_ids_survive(self):
        result = self.run_with(lambda p: gemini(json.dumps(answer(p))))
        self.assertEqual(result["patient_vignette"], "TR Absatz 1\n\nAbsatz 2")
        self.assertEqual((result["questions"][0]["id"], result["questions"][0]["kb_id"], result["questions"][0]["hints"]), ("q1", "KB1", ["TR RSI"]))
        self.assertEqual((result["source_refs"], result["language"], CASE["title"]), (CASE["source_refs"], "tr", "Knie-TEP"))
        self.assertNotIn("ai_error", result)

    def test_cut_off_answer_only_requests_the_rest(self):
        def cut(prompt):
            text = json.dumps(answer(prompt))
            return gemini(text[:text.index('"3"') + 9], "MAX_TOKENS")
        result = self.run_with(cut, lambda p: gemini(json.dumps(answer(p))))
        self.assertEqual(result["questions"][0]["model_answer"], "TR Melden")
        self.assertNotIn("Absatz 1", FakeClient.prompts[1])

    def test_unescaped_quotes_and_trailing_comma(self):
        self.assertEqual(ct.read_numbered('{"0": "Er sagt "Stopp", laut.",\n "1": "a\\nb",\n}'), {"0": 'Er sagt "Stopp", laut.', "1": "a\nb"})
        self.assertEqual(kp._extract_json('{"a": [1, 2,], }'), {"a": [1, 2]})

    def test_failure_keeps_the_original_and_hides_details(self):
        result = self.run_with(*[lambda p: gemini("{kaputt")] * 3)
        self.assertEqual((result["language"], result["title"]), ("de", "Knie-TEP"))
        self.assertEqual(result["ai_error"], ai_client.MESSAGES["bad_output"])

    def test_practical_keeps_phase_ids(self):
        scenario = {"scenario_id": "p1", "domain_id": "gyn_uro", "urgency": "elective", "language": "de", "op_title": "Sectio",
                    "phases": [{"phase_id": "einleitung", "title": "Einleitung", "critical_checkpoints": ["RSI"], "model_action": "Tun"}]}
        ai = AsyncMock(side_effect=lambda p, *a, **k: answer(p))
        with patch.object(ct, "call_ai_json", ai):
            result = asyncio.run(kp.translate_practical_scenario(scenario, "ar", KEY, "", "groq"))
        self.assertEqual(result["phases"][0], {"phase_id": "einleitung", "title": "TR Einleitung", "critical_checkpoints": ["TR RSI"], "model_action": "TR Tun"})
        self.assertEqual((result["domain_id"], result["urgency"]), ("gyn_uro", "elective"))
