from __future__ import annotations
import ai_shapes as shapes
from ai_client import AiError, call_ai_json
from languages import language_note
from typing import Dict, Any, Optional, List

ANAMNESIS_PROMPT_TR = """Sen uzman bir tıp akademisyeni ve klinik vaka değerlendiricisisin.
Sana verilen hasta anamnezini, hekim notunu, epikriz belgesini, soru görselini veya klinik vaka metnini titizlikle ve sistematik olarak çöz ve gerekçelendir.

### YÖNERGE:
1. Görseldeki/metindeki tüm klinik verileri (yaş, cinsiyet, ana şikayet, anamnez, özgeçmiş, risk faktörleri, vital bulgular, fizik muayene ve varsa laboratuvar/görüntüleme) yapılandır.
2. En olası Ön Tanıyı (Verdachtsdiagnose) belirle ve patofizyolojik gerekçesini açıkla.
3. En az 3 adet önemli Ayırıcı Tanıyı (Differentialdiagnosen) ve neden düşünüldüğünü/nasıl ayırt edileceğini belirt.
4. İstenmesi gereken ilk basamak ve ileri tetkikleri (Laboratuvar, EKG, Radyoloji, Biyobelirteçler) sırala.
5. Acil müdahale ve idame tedavi planını (Farmakoterapi, girişimsel yaklaşım, monitörizasyon) yaz.
6. Konunun kilit öğrenme noktasını (Klinik İpucu / Merksatz) özetle.

### ÇIKTI FORMATI:
Yanıtını SADECE aşağıdaki JSON formatında saf JSON olarak ver (Markdown kod bloğu ekleme):

{
  "title": "Vakanın / Sorunun Başlığı",
  "anamnesis_summary": "Hasta şikayeti, özgeçmiş, semptomların yapılandırılmış klinik özeti...",
  "suspected_diagnosis": {
    "diagnosis": "Ön Tanı Adı",
    "rationale": "Bu tanının konulmasındaki en güçlü klinik ve patolojik gerekçeler..."
  },
  "differential_diagnoses": [
    {
      "diagnosis": "Ayırıcı Tanı 1",
      "distinction": "Neden düşünüldü ve nasıl ayırt edilir?"
    },
    {
      "diagnosis": "Ayırıcı Tanı 2",
      "distinction": "Neden düşünüldü ve nasıl ayırt edilir?"
    }
  ],
  "recommended_diagnostics": [
    "1. Acil 12 Derivasyonlu EKG...",
    "2. Kardiyak enzimler (Troponin I/T)...",
    "3. ..."
  ],
  "therapy_plan": {
    "emergency_management": "İlk acil yaklaşım ve stabilizasyon adımları...",
    "definitive_treatment": "Kesin ve idame tedavi planı..."
  },
  "detailed_explanation": "Vakanın veya klasik sorunun adım adım ayrıntılı çözümü ve açıklaması...",
  "clinical_pearls": "Bu vakadan çıkarılması gereken en kritik klinik mesaj."
}
"""

ANAMNESIS_PROMPT_DE = """Du bist ein erfahrener medizinischer Facharzt und Prüfer für deutsche Approbationsprüfungen (Fachsprachprüfung - FSP & Kenntnisprüfung - KP).
Analysiere und löse den bereitgestellten Anamnesebogen, Arztbrief, klinischen Fall oder das Fragenfoto systematisch auf Deutsch nach aktuellen deutschen Leitlinien (AWMF, DGK, DGIM).

### ANWEISUNGEN:
1. Erfasse alle klinischen Informationen strukturiert (Leitsymptom, aktuelle Anamnese, Vorerkrankungen, Medikamente, Risikofaktoren, Vitalparameter, körperliche Untersuchung, Befunde).
2. Formuliere eine fundierte Verdachtsdiagnose mit präziser pathophysiologischer Begründung.
3. Nenne mindestens 3 wichtige Differentialdiagnosen (DD) und erkläre die klinische Abgrenzung.
4. Erstelle einen strukturierten Diagnostikplan (Notfall-Labor, Bildgebung, weiterführende apparative Diagnostik).
5. Definiere den Akut- und Dauertherapieplan (Erstmaßnahmen, Pharmakotherapie mit Wirkstoffen, Interventionen).
6. Formuliere einen praxisrelevanten klinischen Merksatz.

### AUSGABEFORMAT:
Antworte AUSSCHLIESSLICH im folgenden reinen JSON-Format (kein Markdown-Codeblock):

{
  "title": "Titel des Falls / der Frage",
  "anamnesis_summary": "Strukturierte Anamnese (Aktuelle Beschwerden, Vorgeschichte, Befunde)...",
  "suspected_diagnosis": {
    "diagnosis": "Verdachtsdiagnose",
    "rationale": "Ausführliche pathophysiologische und klinische Begründung..."
  },
  "differential_diagnoses": [
    {
      "diagnosis": "Differentialdiagnose 1",
      "distinction": "Klinische Begründung und diagnostische Abgrenzung..."
    },
    {
      "diagnosis": "Differentialdiagnose 2",
      "distinction": "Klinische Begründung und diagnostische Abgrenzung..."
    }
  ],
  "recommended_diagnostics": [
    "1. Notfall-EKG (12-Kanal)...",
    "2. Notfalllabor (Troponin, D-Dimer, BGA)...",
    "3. ..."
  ],
  "therapy_plan": {
    "emergency_management": "Akutmaßnahmen und Notfalltherapie...",
    "definitive_treatment": "Kausale Therapie und Weiterbehandlung..."
  },
  "detailed_explanation": "Schritt-für-Schritt klinische Falllösung und Begründung...",
  "clinical_pearls": "Wichtiger klinischer Merksatz für die Praxis und Prüfung."
}
"""

async def solve_anamnesis_case(
    anamnesis_text: str = "",
    image_base64: Optional[str] = None,
    image_mime_type: Optional[str] = "image/jpeg",
    images: Optional[List[Dict[str, str]]] = None,
    language: str = "tr",
    api_key: str = "",
    model_name: str = "",
    provider: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Anamnez görsellerini (tek veya çoklu) veya metnini Gemini 3.6 Flash ile derinlemesine analiz eder (TR / DE).
    """
    system_prompt = ANAMNESIS_PROMPT_DE if language.lower() == "de" else ANAMNESIS_PROMPT_TR
    user_text = f"{system_prompt}\n\n"
    if anamnesis_text.strip():
        user_text += f"### GİRİLEN ANAMNEZ / VAKA METNİ:\n\"\"\"\n{anamnesis_text.strip()}\n\"\"\"\n\n"
    user_text += "Lütfen yukarıdaki görsel(leri) ve/veya vaka metnini birlikte ve kapsamlı şekilde analiz ederek JSON formatında çözümü hazırla."
    user_text += language_note(language)

    if not images and image_base64:
        images = [{"base64": image_base64, "mime_type": image_mime_type or "image/jpeg"}]
    return clean_analysis(await call_ai_json(user_text, api_key, model_name, provider, images=images))

def clean_analysis(data: Dict[str, Any]) -> Dict[str, Any]:
    """Arayüzün beklediği alanlar; model farklı biçim gönderse de sayfa çökmez."""
    diagnosis = data.get("suspected_diagnosis")
    if not isinstance(diagnosis, dict):
        diagnosis = {"diagnosis": diagnosis}
    therapy = data.get("therapy_plan")
    if not isinstance(therapy, dict):
        therapy = {"emergency_management": therapy}
    others = data.get("differential_diagnoses")
    result = {
        "title": shapes.text(data.get("title")),
        "anamnesis_summary": shapes.text(data.get("anamnesis_summary")),
        "suspected_diagnosis": {k: shapes.text(diagnosis.get(k)) for k in ("diagnosis", "rationale")},
        "differential_diagnoses": [
            {k: shapes.text(d.get(k)) for k in ("diagnosis", "distinction")} if isinstance(d, dict)
            else {"diagnosis": shapes.text(d), "distinction": ""}
            for d in (others if isinstance(others, list) else [])],
        "recommended_diagnostics": shapes.texts(data.get("recommended_diagnostics")),
        "therapy_plan": {k: shapes.text(therapy.get(k)) for k in ("emergency_management", "definitive_treatment")},
        "detailed_explanation": shapes.text(data.get("detailed_explanation")),
        "clinical_pearls": shapes.text(data.get("clinical_pearls")),
    }
    if not result["suspected_diagnosis"]["diagnosis"] and not result["detailed_explanation"]:
        raise AiError("bad_output")
    return result
