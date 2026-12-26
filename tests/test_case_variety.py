import os
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import AsyncMock, patch

if "ALTUG_DATA_DIR" not in os.environ:
    _test_data = tempfile.TemporaryDirectory()
    os.environ["ALTUG_DATA_DIR"] = _test_data.name
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from fastapi.testclient import TestClient
import app
import case_variety as variety
import db
import kp_simulator as kp


def story(seed):
    return " ".join(f"wort{seed}x{i}" for i in range(40))


class BlueprintTests(unittest.TestCase):
    def test_operations_do_not_repeat_until_pool_is_used(self):
        for urgency, domain in [("elective", None), ("emergency", None), ("elective", "gyn_uro"), ("auto", "ambulant")]:
            pool = [o for o in variety._OPERATIONS if (not domain or o[1] == domain)
                    and (urgency == "auto" or o[2] == urgency)]
            history, keys = [], []
            for _ in range(min(len(pool), variety.HISTORY_LIMIT)):
                plan = variety.make_blueprint(history, "", urgency, domain)
                keys.append(plan["operation_key"])
                history.insert(0, {"kind": "x", "title": "", "story": "", "blueprint": plan})
            self.assertEqual(len(keys), len(set(keys)), (urgency, domain))

    def test_patient_fits_operation(self):
        limits = {o[0]: o for o in variety._OPERATIONS}
        for _ in range(500):
            plan = variety.make_blueprint([])
            _, _, urgency, _, low, high, sex = limits[plan["operation_key"]]
            self.assertTrue(low <= plan["age"] <= high)
            self.assertEqual(plan["urgency"], urgency)
            if sex:
                self.assertEqual(plan["sex"], sex)

    def test_chosen_topic_is_kept_but_rest_varies(self):
        history, plans = [], []
        for _ in range(8):
            plan = variety.make_blueprint(history, "Knie-TEP", "elective")
            plans.append(plan)
            history.insert(0, {"kind": "x", "title": "", "story": "", "blueprint": plan})
        self.assertEqual({p["operation"] for p in plans}, {"Knie-TEP"})
        for field in ("complication", "safety_event", "team_event", "hygiene_event"):
            self.assertEqual(len({p[field] for p in plans}), 8, field)

    def test_history_is_persistent_bounded_and_private(self):
        user = uuid.uuid4().hex
        for i in range(variety.HISTORY_LIMIT + 5):
            variety.remember_case(user, "oral", f"t{i}", {}, "s")
        recent = variety.recent_cases(user)
        self.assertEqual(len(recent), variety.HISTORY_LIMIT)
        self.assertEqual(recent[0]["title"], f"t{variety.HISTORY_LIMIT + 4}")
        self.assertEqual(variety.recent_cases("someone-else"), [])


class GenerationTests(unittest.IsolatedAsyncioTestCase):
    async def test_oral_prompt_gets_plan_and_previous_titles(self):
        user = uuid.uuid4().hex
        model = AsyncMock(side_effect=lambda prompt, **kw: {"case_id": "oral-...", "title": "Titel " + uuid.uuid4().hex,
                                                            "patient_vignette": story(uuid.uuid4().hex),
                                                            "questions": [{"kb_id": "KB1", "question": "Frage?"}]})
        with patch.object(kp, "_call_gemini_json", new=model):
            first = await kp.generate_oral_case(api_key="test-key-123", user_id=user)
            second = await kp.generate_oral_case(api_key="test-key-123", user_id=user)
        prompt = model.await_args.args[0]
        self.assertIn("VERBINDLICHER FALLPLAN", prompt)
        self.assertIn(first["title"], prompt)
        self.assertNotIn("Abmahnung", prompt)
        self.assertNotEqual(first["case_id"], second["case_id"])

    async def test_repeated_story_is_regenerated_once(self):
        user = uuid.uuid4().hex
        variety.remember_case(user, "oral", "old", {}, story("a"))
        call = AsyncMock(side_effect=[{"s": story("a")}, {"s": story("b")}])
        result, similar = await variety.generate_varied(user, "oral", call, lambda r: ("t", r["s"]))
        self.assertEqual((call.await_count, result["s"], similar), (2, story("b"), False))

    async def test_failed_retry_keeps_first_case(self):
        user = uuid.uuid4().hex
        variety.remember_case(user, "oral", "old", {}, story("a"))
        call = AsyncMock(side_effect=[{"s": story("a")}, RuntimeError("quota")])
        result, similar = await variety.generate_varied(user, "oral", call, lambda r: ("t", r["s"]))
        self.assertEqual((result["s"], similar), (story("a"), True))


class GuestTests(unittest.TestCase):
    def guest(self):
        client = TestClient(app.app)
        res = client.post("/api/auth/guest")
        self.assertEqual(res.status_code, 200, res.text)
        client.headers["Authorization"] = "Bearer " + res.json()["token"]
        return client, res.json()["user"]

    def test_guest_enters_without_login_even_when_registration_closed(self):
        with patch.dict(os.environ, {"ALTUG_REGISTRATION_MODE": "closed", "RENDER": "true"}):
            client, user = self.guest()
        self.assertEqual(client.get("/api/documents").status_code, 200)
        self.assertEqual(client.get("/api/admin/overview").status_code, 403)
        login = client.post("/api/auth/login", json={"username": user["username"], "password": "!"})
        self.assertEqual(login.status_code, 401)

    def test_guests_are_isolated(self):
        first, _ = self.guest()
        second, _ = self.guest()
        first.post("/api/settings", json={"gemini_api_key": "test-private-key-123456"})
        self.assertTrue(first.get("/api/settings").json()["has_api_key"])
        self.assertFalse(second.get("/api/settings").json()["has_api_key"])

    def test_membership_can_be_switched_back_on(self):
        with patch.dict(os.environ, {"ALTUG_MEMBERSHIP": "on"}):
            self.assertEqual(TestClient(app.app).post("/api/auth/guest").status_code, 403)

    def test_missing_key_never_returns_demo_case(self):
        client, _ = self.guest()
        for path, body in [
            ("/api/generate-case-exam", {"source_type": "web", "topic": ""}),
            ("/api/translate-case", {"case_data": {"title": "Eigener Fall"}}),
            ("/api/solve-anamnesis", {"anamnesis_text": "x"}),
            ("/api/translate-analysis", {"analysis": {}, "target_language": "de"}),
        ]:
            with patch.object(app, "get_effective_api_key", return_value=""):
                self.assertEqual(client.post(path, json=body).status_code, 503, path)

    def test_case_exam_endpoint_varies_operation(self):
        client, user = self.guest()
        seen = []

        async def fake(**kwargs):
            seen.append(kwargs["topic"])
            return {"german": {"title": kwargs["topic"], "patient_story": story(len(seen))}}

        with patch.object(app, "get_effective_api_key", return_value="test-key-123"), \
             patch.object(app, "generate_12_question_case", new=fake):
            for _ in range(10):
                res = client.post("/api/generate-case-exam", json={"source_type": "web", "topic": "", "urgency_type": "elective"})
                self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(len(set(seen)), 10)
        self.assertEqual(len(variety.recent_cases(user["id"])), 10)


if __name__ == "__main__":
    unittest.main()
