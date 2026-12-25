import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pymupdf

_test_data = tempfile.TemporaryDirectory()
os.environ.setdefault("ALTUG_DATA_DIR", _test_data.name)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import case_simulator
import rtl_pdf
from languages import language_note

PERSIAN = "بیمار برای عمل پذیرش شد"
ENGLISH = "The patient is prepared for surgery"
ARABIC = "المريض يحتاج إلى التخدير"


def case(language_text):
    questions = [{"id": i, "question": language_text, "ideal_answer": language_text, "max_points": 10} for i in range(1, 13)]
    return {"title": "TEP", "patient_story": language_text, "vital_and_findings": "RR 120/80",
            "anamnesis_summary": language_text, "questions": questions}


class LanguageTests(unittest.IsolatedAsyncioTestCase):
    def test_note_only_for_persian_and_arabic(self):
        for lang in ("tr", "de", "", None, "xx"):
            self.assertEqual(language_note(lang), "")
        self.assertIn("Englisch", language_note("en"))
        self.assertIn("Persisch", language_note("fa"))
        self.assertIn("Arabisch", language_note("ar"))

    def test_text_language(self):
        self.assertEqual([rtl_pdf.text_language(t) for t in (PERSIAN, ARABIC, ENGLISH, "Hasta ve ameliyat of", "Der Patient ist in der Klinik", None)],
                         ["fa", "ar", "en", "", "", ""])

    async def test_case_in_persian_is_not_overwritten_by_turkish(self):
        ai = AsyncMock(return_value={"german": case("Der Patient"), "turkish": case(PERSIAN)})
        with patch.object(case_simulator, "call_ai_json", ai):
            result = await case_simulator.generate_12_question_case("TEP", language="fa", api_key="x" * 20, provider="gemini")
        self.assertEqual(ai.await_count, 1)
        self.assertIn("Persisch", ai.await_args.args[0])
        self.assertEqual(result["patient_story"], PERSIAN)

    async def test_missing_translation_is_requested_in_the_chosen_language(self):
        ai = AsyncMock(side_effect=[{"german": case("Der Patient")}, case(ARABIC)])
        with patch.object(case_simulator, "call_ai_json", ai):
            result = await case_simulator.generate_12_question_case("TEP", language="ar", api_key="x" * 20, provider="groq")
        self.assertIn("Arabisch", ai.await_args.args[0])
        self.assertEqual(result["turkish"]["patient_story"], ARABIC)
        self.assertEqual(result["german"]["patient_story"], "Der Patient")

    async def test_english_case_keeps_or_repairs_the_second_language(self):
        for text, calls in ((ENGLISH, 1), ("Hasta ameliyat için hazırlandı", 2)):
            ai = AsyncMock(side_effect=[{"german": case("Der Patient"), "turkish": case(text)}, case(ENGLISH)])
            with patch.object(case_simulator, "call_ai_json", ai):
                result = await case_simulator.generate_12_question_case("TEP", language="en", api_key="x" * 20, provider="groq")
            self.assertEqual((ai.await_count, result["turkish"]["patient_story"]), (calls, ENGLISH))

    def test_english_case_pdf(self):
        with pymupdf.open(stream=rtl_pdf.case_pdf({"german": case("Der Patient"), "turkish": case(ENGLISH)}), filetype="pdf") as doc:
            self.assertIn("Vital signs", doc[2].get_text())

    def test_pdfs_contain_joined_right_to_left_text(self):
        quiz = {"title": "Test", "questions": [{"question": PERSIAN, "options": ["A) x", "B) y"], "correct_answer_index": 1,
                                                "explanation": PERSIAN, "key_point": "RSI <b>"}]}
        for data in (rtl_pdf.quiz_pdf(quiz, True), rtl_pdf.case_pdf({"german": case("Der Patient"), "turkish": case(ARABIC)})):
            with pymupdf.open(stream=data, filetype="pdf") as doc:
                self.assertGreaterEqual(doc.page_count, 2)
                self.assertTrue(any("Arabic" in font[3] for page in doc for font in page.get_fonts()))


if __name__ == "__main__":
    unittest.main()
