"""Modelin beklenmedik biçimdeki yanıtları ve sohbet geçmişi."""
import sys
import tempfile
import os
import unittest
import uuid
from pathlib import Path
from unittest.mock import AsyncMock, patch

os.environ.setdefault("ALTUG_DATA_DIR", tempfile.mkdtemp())
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import ai_shapes as shapes
import anamnesis_solver
import chat_assistant
import db
import fsp_trainer
import kp_simulator as kp
import quiz_generator
from ai_client import AiError
from languages import detect_language

KEY = "test-key-123"


class ShapeTests(unittest.IsolatedAsyncioTestCase):
    def test_values(self):
        self.assertEqual(shapes.text({"RR": "120/80", "HF": 72}), "RR: 120/80, HF: 72")
        self.assertEqual(shapes.texts("a\n\nb"), ["a", "b"])
        self.assertEqual(shapes.number("2,3", 1, 6), 2.3)
        self.assertIsNone(shapes.number("NaN", 1, 6))
        self.assertIsNone(shapes.number(7, 1, 6))

    async def test_questions_get_unique_ids(self):
        question = {"id": "q1", "kb_id": "KB1", "question": "F?", "hints": "x"}
        ai = AsyncMock(return_value={"title": "T", "patient_vignette": ["a", "b"], "vitals_and_labs": {"HF": 70},
                                     "questions": [question, dict(question)]})
        with patch.object(kp, "_call_gemini_json", ai):
            case = await kp.generate_oral_case(api_key=KEY, user_id=uuid.uuid4().hex)
        self.assertEqual([q["id"] for q in case["questions"]], ["q1", "q2"])
        self.assertEqual((case["vitals_and_labs"], case["questions"][0]["hints"]), ("HF: 70", ["x"]))

    async def test_each_question_keeps_its_own_grade(self):
        questions = [{"id": f"q{i}", "kb_id": "KB1", "question": "F?"} for i in (1, 2, 3)]
        ai = AsyncMock(return_value={"overall_grade": "2,0", "kb_evaluations": [
            {"id": "q2", "kb_id": "KB1", "grade": 5}, {"kb_id": "KB1", "grade": "1,5"}]})
        with patch.object(kp, "_call_gemini_json", ai):
            result = await kp.evaluate_oral_exam({"questions": questions}, {"q1": "a"}, api_key=KEY)
        self.assertEqual({e["id"]: e["grade"] for e in result["kb_evaluations"]}, {"q1": 1.5, "q2": 5.0})

    async def test_german_answer_is_translated_when_turkish_was_chosen(self):
        german = "Der Patient ist nüchtern und kommt mit der Tochter. Die ATA prüft das Gerät für die Narkose."
        ai = AsyncMock(return_value={"title": "T", "patient_vignette": german, "questions": [{"kb_id": "KB1", "question": "F?"}]})
        done = AsyncMock(return_value={"language": "tr"})
        with patch.object(kp, "_call_gemini_json", ai), patch("case_translation.translate_case", done):
            case = await kp.generate_oral_case(api_key=KEY, language="tr", user_id=uuid.uuid4().hex)
        self.assertEqual(case["language"], "tr")
        self.assertIn("vollständig auf Türkisch", ai.await_args.args[0][-600:])
        # Çevrilemezse vaka "Türkçe" sayılmaz; menüden yeniden çevrilebilir.
        with patch.object(kp, "_call_gemini_json", ai), patch("case_translation.translate_case", AsyncMock(side_effect=AiError("quota"))):
            case = await kp.generate_oral_case(api_key=KEY, language="tr", user_id=uuid.uuid4().hex)
        self.assertEqual(case["language"], "de")

    def test_detect_language(self):
        for code, text in {
            "de": "Der Patient ist nüchtern und kommt mit der Tochter.",
            "tr": "Hasta aç ve bir yakını ile geldi, anestezi için (Der Gerätecheck ist mit der ATA und die Prüfung) hazır.",
            "en": "The patient is fasting and comes with the daughter for surgery.",
            "fa": "بیمار ناشتا است و برای عمل جراحی به بیمارستان آمده است.",
            "ar": "المريض صائم وقد حضر إلى المستشفى لإجراء العملية الجراحية.",
        }.items():
            self.assertEqual(detect_language(text), code)
        self.assertIsNone(detect_language("RR 120/80"))

    async def test_provider_reason_is_kept(self):
        with patch.object(kp, "_call_gemini_json", AsyncMock(side_effect=AiError("invalid_key"))):
            with self.assertRaises(AiError):
                await kp.generate_oral_case(api_key=KEY)
            with self.assertRaises(AiError):
                await kp.evaluate_practical_exam({"phases": [{"phase_id": "p"}]}, {}, api_key=KEY)

    async def test_empty_and_dangerous_answers_do_not_pass(self):
        questions = [{"id": f"q{i}", "kb_id": "KB1", "question": "F?"} for i in range(1, 9)]
        ai = AsyncMock(return_value={"overall_grade": 4.0, "passed": True, "kb_evaluations": [
            {"id": f"q{i}", "grade": 2 if i in (1, 3) else 6} for i in range(1, 9)]})
        with patch.object(kp, "_call_gemini_json", ai):
            result = await kp.evaluate_oral_exam({"questions": questions}, {"q1": "a"}, api_key=KEY)
        self.assertEqual((result["overall_grade"], result["passed"]), (5.0, False))

    async def test_fsp_keeps_the_ata_title_and_checks_corrections(self):
        self.assertEqual(fsp_trainer._as_ata("Stellen Sie sich als Operationstechnische Assistentin vor."),
                         "Stellen Sie sich als Anästhesietechnische Assistentin vor.")
        ids = [c[0] for c in fsp_trainer.PARTS["t1"]["criteria"]]
        graded = {"criteria": [{"id": i, "grade": "B"} for i in ids], "corrections": [
            {"original": "ich bin Ihre Anästhesietechnische Assistentin", "better": "ich bin Ihre Operationstechnische Assistentin"},
            {"original": "Haben Sie noch Frage an mich?", "better": "Haben Sie noch Fragen an ich?"}]}
        ai = AsyncMock(side_effect=[graded, {"0": "Haben Sie noch Fragen an mich?"}])
        talk = [{"role": "user", "text": "Hallo, ich bin Ihre Anästhesietechnische Assistentin. Haben Sie noch Frage an mich?"}]
        with patch.object(fsp_trainer, "call_ai_json", ai):
            result = await fsp_trainer.evaluate("t1", {}, talk, "tr", api_key=KEY)
        self.assertEqual([c["better"] for c in result["corrections"]], ["Haben Sie noch Fragen an mich?"])
        with patch.object(fsp_trainer, "call_ai_json", AsyncMock(side_effect=[graded, AiError("quota")])):
            result = await fsp_trainer.evaluate("t1", {}, talk, "tr", api_key=KEY)
        self.assertEqual(len(result["corrections"]), 1)

    def test_fsp_quotes_and_opening(self):
        own = "Guten Tag. Haben Sie Allergie oder nehmen Sie Medikamente?"
        self.assertEqual(fsp_trainer._quote("Habens Sie Allergie", own), "Haben Sie Allergie")
        self.assertEqual(fsp_trainer._quote("Der Blutdruck ist hoch", own), "")
        check = fsp_trainer._partner_opening
        self.assertEqual(check("Guten Tag, Herr Huber. Mein Name ist...", "Herr Karl Huber, Patient"), "Guten Tag.")
        for fine in ("Guten Tag, ich bin Herr Huber.", "Grüß Gott, ich habe Angst."):
            self.assertEqual(check(fine, "Herr Karl Huber, Patient"), fine)

    def test_fsp_grades(self):
        ids = [c[0] for c in fsp_trainer.PARTS["t1"]["criteria"]]
        result = fsp_trainer.build_result("t1", {"criteria": [{"id": i, "grade": "B+"} for i in ids]})
        self.assertEqual({c["grade"] for c in result["criteria"]}, {"B"})
        with self.assertRaises(AiError):
            fsp_trainer.build_result("t1", {"criteria": [{"id": i, "grade": "Befriedigend"} for i in ids]})

    def test_anamnesis(self):
        result = anamnesis_solver.clean_analysis({"suspected_diagnosis": "STEMI", "differential_diagnoses": ["LAE"]})
        self.assertEqual(result["suspected_diagnosis"]["diagnosis"], "STEMI")
        self.assertEqual(result["differential_diagnoses"][0]["diagnosis"], "LAE")
        with self.assertRaises(AiError):
            anamnesis_solver.clean_analysis({})

    def test_chat_shows_formulas_as_text(self):
        self.assertEqual(chat_assistant._plain_formulas(r"$\text{CO}_2$ ve ($EtCO_2$) $\geq$ 45, 5 $ ve 6 $"), "CO₂ ve (EtCO₂) ≥ 45, 5 $ ve 6 $")

    def test_shuffled_options_keep_the_right_answer(self):
        for _ in range(20):
            q = {"options": ["A) eins", "B) zwei", "C) drei"], "correct_answer_index": 1, "explanation": "weil"}
            q = quiz_generator.shuffle_options([q])[0]
            self.assertEqual(q["options"][q["correct_answer_index"]][3:], "zwei")
            self.assertEqual([o[:3] for o in q["options"]], ["A) ", "B) ", "C) "])
        fixed = {"options": ["A) eins", "B) zwei"], "correct_answer_index": 1, "explanation": "A) ist falsch."}
        self.assertEqual(quiz_generator.shuffle_options([dict(fixed)]), [fixed])

    def test_chat_history_returns_the_latest_messages(self):
        user = uuid.uuid4().hex
        for i in range(12):
            db.save_chat_message(session_id="default", role="user", content=str(i), user_id=user)
        self.assertEqual([m["content"] for m in db.get_chat_history(user, limit=8)], [str(i) for i in range(4, 12)])


if __name__ == "__main__":
    unittest.main()
