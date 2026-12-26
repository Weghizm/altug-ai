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

import httpx
from fastapi.testclient import TestClient

import ai_client
import app
import case_simulator

KEY = "nvapi-test-key-123456"
QUESTIONS = [{"id": i, "question": "Frage", "ideal_answer": "Antwort"} for i in range(1, 13)]
RealClient = httpx.AsyncClient


def chat(content, finish="stop"):
    return httpx.Response(200, json={"choices": [{"message": {"content": content}, "finish_reason": finish}]})


class ClientTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.requests = []
        self.replies = []

        def handler(request):
            self.requests.append(request)
            return self.replies.pop(0)

        for target, value in (
            ("ai_client.httpx.AsyncClient", lambda **kw: RealClient(transport=httpx.MockTransport(handler), **kw)),
            ("ai_client._discover_openai_models", AsyncMock(return_value=[])),
            ("ai_client.RETRY_WAIT", 0),
        ):
            p = patch(target, value)
            p.start()
            self.addCleanup(p.stop)

    def body(self, i=0):
        return json.loads(self.requests[i].content)

    async def failure(self, *replies, **kwargs):
        self.replies = list(replies)
        with self.assertRaises(ai_client.AiError) as err:
            await ai_client.call_ai_json("p", KEY, **{"provider": "openai", **kwargs})
        return err.exception

    async def test_stuck_request_is_sent_again(self):
        calls = []

        class Client:
            async def post(self, url, **_):
                calls.append(url)
                if len(calls) == 1:
                    await asyncio.sleep(30)
                return httpx.Response(200)

        with patch("ai_client.SECOND_REQUEST_AFTER", 0.01):
            response = await asyncio.wait_for(ai_client._post(Client(), "u"), 2)
        self.assertEqual((response.status_code, len(calls)), (200, 2))

    async def test_timeout_moves_on_to_the_backup_model(self):
        class Client:
            async def post(self, url, **_):
                if "flash-lite" in url:
                    raise httpx.ReadTimeout("slow")
                return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": '{"a": 1}'}]}}]})

            async def __aenter__(self):
                return self

            async def __aexit__(self, *_):
                return False

        with patch("ai_client.httpx.AsyncClient", lambda **_: Client()):
            result = await ai_client.call_ai_json("p", KEY, "gemini-3.5-flash-lite", "gemini")
        self.assertEqual(result, {"a": 1})

    async def test_each_provider_uses_its_own_host(self):
        for provider, host in (("nvidia", "integrate.api.nvidia.com"), ("groq", "api.groq.com"),
                               ("openrouter", "openrouter.ai"), ("openai", "api.openai.com")):
            self.requests.clear()
            self.replies = [chat('```json\n{"a": 1}\n```')]
            self.assertEqual(await ai_client.call_ai_json("p", KEY, "gemini-3.8-flash", provider), {"a": 1})
            self.assertEqual(self.requests[0].url.host, host)
            self.assertFalse(self.body()["model"].startswith("gemini-"))

    async def test_images_go_to_a_vision_model(self):
        self.replies = [chat('{"a": 1}')]
        await ai_client.call_ai_json("p", KEY, "llama-3.3-70b-versatile", "groq",
                                     images=[{"base64": "data:image/png;base64,QUJD", "mime_type": "image/png"}])
        self.assertIn(self.body()["model"], ai_client.VISION_MODELS["groq"])
        self.assertEqual(self.body()["messages"][1]["content"][1]["image_url"]["url"], "data:image/png;base64,QUJD")

    async def test_gemini_images_and_fallback_model(self):
        self.replies = [httpx.Response(404, text="no model"),
                        httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": '{"a": 1}'}]}}]})]
        result = await ai_client.call_ai_json("p", "AIza-test-key-1", "gemini-x", "gemini", images=[{"base64": "QUJD"}])
        self.assertEqual(result, {"a": 1})
        self.assertIn("gemini-3.5-flash-lite", str(self.requests[1].url))
        self.assertEqual(self.body()["contents"][0]["parts"][1]["inline_data"]["data"], "QUJD")

    async def test_errors_are_classified_without_leaking_provider_text(self):
        exc = await self.failure(httpx.Response(401, text="bad key " + KEY))
        self.assertEqual(exc.code, "invalid_key")
        self.assertNotIn(KEY, str(exc))
        self.assertNotEqual(exc.status_code, 401)
        self.assertEqual((await self.failure(chat('{"a": ', "length"))).code, "too_large")
        self.assertEqual((await self.failure(chat("hello"))).code, "bad_output")
        exc = await self.failure(httpx.Response(429), httpx.Response(429))
        self.assertEqual((exc.code, exc.status_code), ("quota", 429))

    async def test_fallback_error_does_not_hide_quota(self):
        exc = await self.failure(httpx.Response(429), httpx.Response(404), httpx.Response(429), httpx.Response(404),
                                 model_name="other-model")
        self.assertEqual(exc.code, "quota")

    async def test_transient_error_is_retried(self):
        self.replies = [httpx.Response(503), chat('{"a": 1}')]
        self.assertEqual(await ai_client.call_ai_json("p", KEY, provider="openai"), {"a": 1})


class CaseTests(unittest.IsolatedAsyncioTestCase):
    async def test_non_gemini_case_is_written_in_two_steps(self):
        model = AsyncMock(side_effect=[{"german": {"title": "DE", "questions": QUESTIONS}},
                                       {"title": "TR", "questions": QUESTIONS}])
        with patch.object(case_simulator, "call_ai_json", new=model):
            case = await case_simulator.generate_12_question_case(api_key=KEY, provider="nvidia")
        self.assertEqual(case["german"]["title"], "DE")
        self.assertEqual(case["title"], "TR")
        self.assertIn("NUR das Objekt 'german'", model.await_args_list[0].args[0])

    async def test_incomplete_evaluation_is_not_a_zero_score(self):
        with patch.object(case_simulator, "call_ai_json", new=AsyncMock(return_value={"overall_feedback": "ok"})):
            with self.assertRaises(ai_client.AiError):
                await case_simulator.evaluate_user_case_answers({"questions": QUESTIONS}, {}, api_key=KEY)


class EndpointTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app.app)
        self.client.headers["Authorization"] = "Bearer " + self.client.post("/api/auth/guest").json()["token"]

    def save(self, provider="nvidia"):
        self.client.post("/api/settings", json={"provider": provider, "provider_api_key": KEY})

    def test_anamnesis_uses_selected_provider(self):
        self.save()
        with patch.object(app, "solve_anamnesis_case", new=AsyncMock(return_value={"title": "x"})) as solve:
            response = self.client.post("/api/solve-anamnesis", json={
                "anamnesis_text": "x", "provider": "nvidia", "model_name": "meta/llama-3.3-70b-instruct"})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(solve.await_args.kwargs["provider"], "nvidia")
        self.assertEqual(solve.await_args.kwargs["api_key"], KEY)
        self.assertEqual(solve.await_args.kwargs["model_name"], "meta/llama-3.3-70b-instruct")

    def test_provider_error_reaches_the_user(self):
        self.save()
        for path, name, body in (
            ("/api/solve-anamnesis", "solve_anamnesis_case", {"anamnesis_text": "x"}),
            ("/api/translate-analysis", "translate_analysis", {"analysis": {}, "target_language": "de"}),
            ("/api/generate-case-exam", "generate_12_question_case", {"source_type": "web"}),
            ("/api/translate-case", "translate_case_exam", {"case_data": {}}),
            ("/api/evaluate-case-exam", "evaluate_user_case_answers", {"case_data": {}, "user_answers": {}}),
        ):
            with patch.object(app, name, new=AsyncMock(side_effect=ai_client.AiError("quota"))):
                response = self.client.post(path, json={**body, "provider": "nvidia"})
            self.assertEqual(response.status_code, 429, path)
            self.assertEqual(response.json()["detail"], ai_client.MESSAGES["quota"])

    def test_key_check_and_delete(self):
        test = lambda **body: self.client.post("/api/settings/test-key", json={"provider": "nvidia", **body}).json()
        self.assertEqual(test()["code"], "missing")
        with patch.object(app, "check_key", new=AsyncMock(return_value="ok")) as check:
            self.assertTrue(test(api_key=KEY)["ok"])
            self.assertFalse(self.client.get("/api/settings").json()["provider_keys"]["nvidia"])
            self.save()
            test()
            self.assertEqual(check.await_args.args[0], KEY)
        self.assertEqual(self.client.delete("/api/settings/provider-key/nvidia").status_code, 200)
        self.assertFalse(self.client.get("/api/settings").json()["provider_keys"]["nvidia"])
        self.assertEqual(self.client.delete("/api/settings/provider-key/evil").status_code, 422)


if __name__ == "__main__":
    unittest.main()
