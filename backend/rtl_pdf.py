"""İngilizce, Farsça ve Arapça PDF çıktısı. ReportLab Arap harflerini birleştirmediği için PyMuPDF kullanılır."""
import io
import re
from html import escape
from typing import Any, Dict, List

import pymupdf

from languages import has_arabic_script, looks_english

LABELS = {
    "en": {"question": "Question", "answer": "Correct answer", "model": "Model answer", "key": "Key point",
           "answers": "Answer key and explanations", "vitals": "Vital signs and examination", "summary": "Case summary", "points": "points"},
    "fa": {"question": "سؤال", "answer": "پاسخ درست", "model": "پاسخ نمونه", "key": "نکتهٔ کلیدی",
           "answers": "کلید پاسخ‌ها و توضیحات", "vitals": "علائم حیاتی و معاینه", "summary": "خلاصهٔ پرونده", "points": "امتیاز"},
    "ar": {"question": "السؤال", "answer": "الإجابة الصحيحة", "model": "الإجابة النموذجية", "key": "النقطة الأساسية",
           "answers": "مفتاح الإجابات والشرح", "vitals": "العلامات الحيوية والفحص", "summary": "ملخص الحالة", "points": "نقاط"},
    "de": {"question": "Frage", "model": "Musterlösung", "vitals": "Vitalparameter & Befunde",
           "summary": "Zusammenfassung", "points": "Punkte"},
}
_LATIN_GROUP = re.compile(r"([A-Za-z0-9]\s?\([A-Za-zÄÖÜäöüß0-9 ,./+%-]*\))")
CSS = "* {font-family: sans-serif; font-size: 9.5px; line-height: 1.35} h1 {font-size: 15px} h2 {font-size: 12px} p {margin: 0 0 5px 0}"


def text_language(value: Any) -> str:
    """en/fa/ar dilini metinden bulur, diğerlerinde boş döner: پ چ ژ گ ک ی yalnızca Farsçada bu biçimde yazılır."""
    text = str(value or "")
    if not has_arabic_script(text):
        return "en" if looks_english(text) else ""
    return "fa" if any(c in text for c in "پچژگکی") else "ar"


def _block(text: Any, tag: str = "p", prefix: str = "") -> str:
    # MuPDF, "Knie-TEP (RSI)" gibi Latin öbeklerin son parantezini ters çevirmesin diye LRM eklenir.
    body = _LATIN_GROUP.sub("\\1\u200e", str(text or ""))
    body = escape(body).replace("\n", "<br/>")
    lead = f"<b>{escape(prefix)}</b> " if prefix else ""
    direction = "rtl" if has_arabic_script(prefix + str(text or "")) else "ltr"
    return f'<{tag} dir="{direction}">{lead}{body}</{tag}>'


def _render(sections: List[str]) -> bytes:
    """Her bölüm yeni sayfada başlar."""
    buffer = io.BytesIO()
    writer = pymupdf.DocumentWriter(buffer)
    page = pymupdf.paper_rect("a4")
    area = page + (36, 36, -36, -36)
    for html in sections:
        story = pymupdf.Story(html=f"<body>{html}</body>", user_css=CSS)
        more = True
        while more:
            device = writer.begin_page(page)
            more, _ = story.place(area)
            story.draw(device)
            writer.end_page()
    writer.close()
    return buffer.getvalue()


def quiz_pdf(quiz: Dict[str, Any], include_answers: bool) -> bytes:
    questions = quiz["questions"]
    t = LABELS[text_language(" ".join(str(q.get("question", "")) for q in questions)) or "fa"]
    html = _block(quiz["title"], "h1")
    for i, q in enumerate(questions, 1):
        html += _block(q["question"], prefix=f"{t['question']} {i}:")
        html += "".join(_block(option) for option in q.get("options", []))
    sections = [html]
    if include_answers:
        html = _block(t["answers"], "h1")
        for i, q in enumerate(questions, 1):
            if "model_answer" in q and "options" not in q:
                html += _block(q["model_answer"], prefix=f"{t['question']} {i} – {t['model']}:")
                continue
            index = q.get("correct_answer_index")
            letter = "ABCDE"[index] if type(index) is int and 0 <= index < 5 else "?"
            html += _block(letter, prefix=f"{t['question']} {i} – {t['answer']}:")
            html += _block(q.get("explanation"))
            if q.get("key_point"):
                html += _block(q["key_point"], prefix=f"{t['key']}:")
        sections.append(html)
    return _render(sections)


def _case_sections(case: Dict[str, Any], t: Dict[str, str]) -> List[str]:
    questions = case.get("questions") or []
    story = _block(case.get("title"), "h1") + _block(case.get("patient_story"))
    story += _block(case.get("vital_and_findings"), prefix=f"{t['vitals']}:")
    for q in questions:
        story += _block(q.get("question"), prefix=f"{t['question']} {q.get('id', '')} ({q.get('max_points', 10)} {t['points']}):")
    answers = _block(t["model"], "h1") + _block(case.get("anamnesis_summary"), prefix=f"{t['summary']}:")
    for q in questions:
        answers += _block(q.get("ideal_answer"), prefix=f"{t['question']} {q.get('id', '')}:")
    return [story, answers]


def case_pdf(case_data: Dict[str, Any]) -> bytes:
    second = case_data.get("turkish") or {}
    t = LABELS[text_language(second.get("patient_story")) or "fa"]
    german = case_data.get("german") or {}
    return _render((_case_sections(german, LABELS["de"]) if german else []) + _case_sections(second, t))
