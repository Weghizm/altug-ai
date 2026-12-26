import re
import random
from typing import List, Dict, Any

import ai_shapes as shapes


def generate_quiz_prompt(
    topic_title: str,
    context_text: str,
    question_count: int = 5,
    difficulty: str = "Orta",
    question_style: str = "klinik",
    question_type: str = "mcq",
    language: str = "tr"
) -> str:
    """
    LLM için çoktan seçmeli veya klasik açık uçlu soru üretim istemi (TR / DE) hazırlar.
    """
    is_de = language.lower() == "de"
    
    if question_type == "classic":
        if is_de:
            return f"""Du bist ein medizinischer Prüfer für deutsche Staatsexamina, FSP und Kenntnisprüfungen.
Erstelle anhand des folgenden Quelltexts {question_count} offene klassische Fallfragen (Klinische Fallanalysen).

### THEMA:
{topic_title}

### SCHWIERIGKEITSGRAD:
{difficulty}

### QUELLTEXT:
\"\"\"
{context_text}
\"\"\"

### AUSGABEFORMAT:
Antworte AUSSCHLIESSLICH im folgenden reinen JSON-Format:
{{
  "topic": "{topic_title}",
  "difficulty": "{difficulty}",
  "question_type": "classic",
  "questions": [
    {{
      "id": 1,
      "question": "Ausführliche klinische Fallvignette und Fragestellung (z.B. Verdachtsdiagnose, Differentialdiagnosen, Diagnostik- und Therapieplan)...",
      "model_answer": "Musterlösung für die Prüfung (Strukturierte und vollständige Antwort)...",
      "grading_rubric": [
        "1. Nennung der Verdachtsdiagnose (30%)",
        "2. Wichtigste Differentialdiagnosen (30%)",
        "3. Notfalltherapie und Medikamente (40%)"
      ],
      "explanation": "Ausführliche pathophysiologische und klinische Begründung nach deutschen Leitlinien...",
      "key_point": "Klinischer Merksatz für die Praxis."
    }}
  ]
}}
"""
        else:
            return f"""Sen uzman bir tıp akademisyeni ve klinik sınav hazırlayıcısısın.
Aşağıdaki kaynak metni kullanarak {question_count} adet KLASİK AÇIK UÇLU VAKA SORUSU (Klasik Soru & Vaka Çözümü) hazırla.

### KONU BAŞLIĞI:
{topic_title}

### ZORLUK DERECESİ:
{difficulty}

### KAYNAK METİN:
\"\"\"
{context_text}
\"\"\"

### ÇIKTI FORMATI:
Yanıtını SADECE aşağıdaki saf JSON şemasına göre ver:
{{
  "topic": "{topic_title}",
  "difficulty": "{difficulty}",
  "question_type": "classic",
  "questions": [
    {{
      "id": 1,
      "question": "Ayrıntılı klinik hasta vaka senaryosu ve açık uçlu soru kökü (Örn: Hastanın ön tanısı, ayırıcı tanıları, ilk istenecek tetkikler ve tedavi protokolü nedir?)...",
      "model_answer": "İdeal Hekim / Model Cevap Metni (Yapılandırılmış eksiksiz klinik yanıt)...",
      "grading_rubric": [
        "1. Doğru Ön Tanının tespiti (%30)",
        "2. Kritik Ayırıcı Tanıların belirtilmesi (%30)",
        "3. İlk basamak acil tedavi ve ilaç yaklaşımı (%40)"
      ],
      "explanation": "Detaylı patofizyolojik açıklama, tanısal gerekçelendirme ve klinik kılavuz dayanakları...",
      "key_point": "Bu sorudan çıkarılması gereken kilit klinik not / Merksatz."
    }}
  ]
}}
"""

    # Çoktan Seçmeli (MCQ)
    if is_de:
        return f"""Du bist ein medizinischer Prüfer. Erstelle {question_count} Multiple-Choice-Fragen mit jeweils 5 Antwortmöglichkeiten (A, B, C, D, E).

### THEMA: {topic_title}
### SCHWIERIGKEITSGRAD: {difficulty}
### QUELLTEXT:
\"\"\"
{context_text}
\"\"\"

### AUSGABEFORMAT:
{{
  "topic": "{topic_title}",
  "difficulty": "{difficulty}",
  "question_type": "mcq",
  "questions": [
    {{
      "id": 1,
      "question": "Klinische Fallfrage / Frage...",
      "options": [
        "A) Option 1",
        "B) Option 2",
        "C) Option 3",
        "D) Option 4",
        "E) Option 5"
      ],
      "correct_answer_index": 0,
      "explanation": "Ausführliche Erklärung, warum A richtig und die anderen Optionen falsch sind...",
      "key_point": "Klinischer Merksatz."
    }}
  ]
}}
"""

    return f"""Sen uzman bir tıp akademisyenisin. {question_count} adet 5 SEÇENEKLİ (A, B, C, D, E) çoktan seçmeli test sorusu hazırla.

### KONU BAŞLIĞI: {topic_title}
### ZORLUK DERECESİ: {difficulty}
### KAYNAK METİN:
\"\"\"
{context_text}
\"\"\"

### ÇIKTI FORMATI:
{{
  "topic": "{topic_title}",
  "difficulty": "{difficulty}",
  "question_type": "mcq",
  "questions": [
    {{
      "id": 1,
      "question": "Klinik vaka senaryosu ve soru kökü...",
      "options": [
        "A) Birinci seçenek",
        "B) İkinci seçenek",
        "C) Üçüncü seçenek",
        "D) Dördüncü seçenek",
        "E) Beşinci seçenek"
      ],
      "correct_answer_index": 0,
      "explanation": "Detaylı açıklama ve çeldirici analizleri...",
      "key_point": "Kilit klinik not."
    }}
  ]
}}
"""

def clean_questions(raw: Any, question_type: str) -> List[Dict[str, Any]]:
    """Geçerli soruları döner. Tek bir bozuk soru bütün testi düşürmez."""
    result = []
    for q in shapes.items(raw):
        item = {"id": len(result) + 1, "question": shapes.text(q.get("question")),
                "explanation": shapes.text(q.get("explanation")), "key_point": shapes.text(q.get("key_point"))}
        if not item["question"]:
            continue
        if question_type == "classic":
            item["model_answer"] = shapes.text(q.get("model_answer"))
            item["grading_rubric"] = shapes.texts(q.get("grading_rubric"))
            if not item["model_answer"]:
                continue
        else:
            options = shapes.texts(q.get("options"))
            correct = shapes.number(q.get("correct_answer_index"), 0, len(options) - 1)
            if len(options) < 2 or correct is None or correct != int(correct):
                continue
            item.update(options=options, correct_answer_index=int(correct))
        result.append(item)
    return result


_LETTER = re.compile(r"^\s*[A-Ea-e]\s*[).:-]\s*")
_NAMES_A_LETTER = re.compile(r"(?<!\w)[A-E](?:\)|['’ -]*(?:şık|seçene|option|antwort))|(?:option|antwort|şık)\w*\s+[A-E](?!\w)", re.I)


def shuffle_options(questions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Modeller doğru cevabı çoğunlukla B'ye koyar. Açıklaması harf anan soru olduğu gibi kalır."""
    for q in questions:
        options = q.get("options") or []
        if len(options) < 2 or _NAMES_A_LETTER.search(f"{q.get('explanation', '')} {q.get('key_point', '')}"):
            continue
        order = random.sample(range(len(options)), len(options))
        q["options"] = [f"{chr(65 + i)}) {_LETTER.sub('', options[old])}" for i, old in enumerate(order)]
        q["correct_answer_index"] = order.index(q["correct_answer_index"])
    return questions
