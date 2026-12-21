"""
ATA Kenntnisprüfung Simülatör Motoru (RP Stuttgart & ATA-OTA-APrV §§ 66, 68, 69).
1) Sözlü Sınav (Mündlicher Teil): Fallbeispiel Hazırlığı + 5 Kompetenzbereich (KB1, KB2, KB5, KB6, KB8) Komisyon Görüşmesi.
2) Pratik Sınav (Praktischer Teil): 4 Cerrahi Alandan Seçilen 4 Aşamalı Anestezi Uygulaması + Güvenlik & Not Değerlendirmesi.
"""

import json
import re
import uuid
import asyncio
import httpx
from typing import Dict, Any, List, Optional

from db import get_document_by_id, get_documents
from pdf_processor import get_relevant_kp_context
from kp_curriculum import ORAL_KOMPETENZBEREICHE, PRACTICAL_DOMAINS, PRACTICAL_PHASES


def _extract_json(raw_text: str) -> Dict[str, Any]:
    text = (raw_text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]
    return json.loads(text)


async def _call_gemini_json(
    prompt: str,
    api_key: str,
    model_name: str = "gemini-2.5-flash",
    temperature: float = 0.4,
) -> Dict[str, Any]:
    clean_model = (model_name or "gemini-2.5-flash").replace("models/", "").strip()
    candidate_models: List[str] = []
    for m in [clean_model, "gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.5-pro"]:
        if m and m not in candidate_models:
            candidate_models.append(m)

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "responseMimeType": "application/json",
        },
    }

    last_error = ""
    async with httpx.AsyncClient(timeout=90.0) as client:
        for model in candidate_models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            for attempt in range(2):
                try:
                    resp = await client.post(url, json=payload)
                    if resp.status_code == 200:
                        data = resp.json()
                        candidates = data.get("candidates", [])
                        if candidates:
                            parts = candidates[0].get("content", {}).get("parts", [])
                            raw = "".join(p.get("text", "") for p in parts)
                            if raw.strip():
                                return _extract_json(raw)
                    elif resp.status_code in (429, 503):
                        last_error = f"HTTP {resp.status_code} ({model})"
                        await asyncio.sleep(1.5 * (attempt + 1))
                        continue
                    else:
                        last_error = f"HTTP {resp.status_code}: {resp.text[:250]}"
                        break
                except Exception as exc:
                    last_error = str(exc)
                    await asyncio.sleep(1.0)
    raise RuntimeError(f"Gemini API hatası: {last_error}")


def _load_pdf_context(
    doc_id: Optional[str],
    target_kb: Optional[str] = None,
    target_domain: Optional[str] = None,
) -> str:
    if not doc_id:
        return ""
    try:
        doc = get_document_by_id(doc_id)
        if not doc or not doc.get("topics"):
            return ""
        return get_relevant_kp_context(
            doc["filepath"],
            doc["topics"],
            target_kb=target_kb,
            target_domain=target_domain,
            max_chars=6000,
        )
    except Exception:
        return ""


# ==============================================================================
# 1. MÜNDLICHE PRÜFUNG (SÖZLÜ SINAV) - FALLBEISPIEL & 5 KOMPETENZBEREICHE
# ==============================================================================

async def generate_oral_case(
    focus_kb: Optional[str] = None,
    doc_id: Optional[str] = None,
    language: str = "de",
    api_key: str = "",
    model_name: str = "gemini-2.5-flash",
) -> Dict[str, Any]:
    if not api_key or len(api_key.strip()) < 10:
        return _mock_oral_case(focus_kb=focus_kb, language=language)

    pdf_ctx = _load_pdf_context(doc_id, target_kb=focus_kb)
    kb_list_text = "\n".join(
        f"- {kb['id']} ({kb['code']}, {kb['hours']} Std.): {kb['title_de']}"
        for kb in ORAL_KOMPETENZBEREICHE
    )
    focus_note = (
        f"Besonderer Schwerpunkt auf {focus_kb}."
        if focus_kb and focus_kb != "ALL"
        else "Gleichmäßige Abdeckung aller 5 Kompetenzbereiche."
    )
    lang_instruction = (
        "Schreibe alle Felder in professionellem, prüfungstauglichem Deutsch (Fachterminologie nach DGAI/RKI/ATA-OTA-APrV)."
        if language == "de"
        else "Tüm alanları (title, patient_vignette, vitals, prep_checklist, questions, hints, model_answer) akıcı Tıp Türkçesi ile yaz; önemli Almanca sınav terimlerini parantez içinde belirt (örn. Gerätecheck, Schweigepflicht)."
    )

    prompt = f"""Du bist Vorsitzender der staatlichen Prüfungskommission für die ATA-Kenntnisprüfung (Regierungspräsidium Stuttgart, § 66 Nr. 1 / §§ 68-69 ATA-OTA-APrV).

Erstelle ein authentisches, AUSFÜHRLICHES FALLBEISPIEL für den MÜNDLICHEN TEIL (45-60 Minuten: zuerst Vorbereitungszeit auf das Fallbeispiel, dann strukturiertes Fachgespräch mit Leitfragen/Impulsfragen).

WICHTIG ZUM STIL UND UMFANG DER SITUATIONSBESCHREIBUNG ("patient_vignette"):
Schreibe KEINE kurze Zusammenfassung, sondern eine ausführliche, realitätsnahe, mehrteilige Situationsbeschreibung (mindestens 4-5 detaillierte Absätze, ca. 220-320 Wörter) im Stil staatlicher ATA-Prüfungsfälle:
- Absatz 1 (Patient & Indikation): Alter, geplante/akute OP, Vorerkrankungen, Nüchternheit/Reflux/Medikamente, psychischer Zustand (z.B. Nervosität/Angst) und Begründung des Narkoseverfahrens (z.B. RSI vs. elektive ITN/LMA/Regional).
- Absatz 2 (Räumliche & organisatorische Situation): Konkrete Abläufe vor Ort (z.B. Einleitungsraum belegt, Einleitung direkt im OP-Saal, Vorbereitung von Intubations-/Monitoring-Materialien durch die ATA).
- Absatz 3 (Sicherheits- oder Rechtsvorfall): Ein konkretes kritisches Ereignis in der Vorbereitung (z.B. Diskrepanz OP-Plan vs. Aufklärungsbogen bei der OP-Seite, fehlende Einwilligung oder BtM-Unstimmigkeit), das die ATA bemerkt.
- Absatz 4 (Interdisziplinärer Teamkonflikt): Eine realistische Stress- und Konfliktsituation zwischen ATA und OTA (z.B. Personalmangel, konkurrierende Erwartungen beim sterilen Tisch vs. Narkoseeinleitung).
- Absatz 5 (Hygiene- & Arbeitsrechtsvorfall): Eine konkrete Beobachtung im OP (z.B. fehlende Händedesinfektion vor Materialkontakt, unsteriles Arbeiten oder Nadelstichverletzung) inklusive arbeitsrechtlichem Kontext (z.B. wiederholte Verstöße, Abmahnung, ordentliche/außerordentliche Kündigung).

Erstelle dazu 8 bis 10 konkrete LEITFRAGEN / IMPULSFRAGEN über die 5 Kompetenzbereiche (KB1, KB2, KB5, KB6, KB8 — mehrere Fragen pro KB sind ausdrücklich erwünscht, jede Frage mit eigener eindeutiger "id" wie "q1", "q2", ...).

{lang_instruction}

{f"Zusätzlicher Lehrbuch-Kontext:{chr(10)}{pdf_ctx}" if pdf_ctx else ""}

Antworte AUSSCHLIESSLICH als reines JSON:
{{
  "case_id": "oral-...",
  "title": "Kurzer prägnanter Falltitel",
  "setting": "z.B. Zentral-OP / Orthopädie oder Viszeralchirurgie",
  "patient_vignette": "Ausführliche 4-5-absätzige Situationsbeschreibung (220-320 Wörter)...",
  "vitals_and_labs": "RR, HF, SpO2, Temp, ASA-Klasse, Mallampati, relevante Laborwerte.",
  "prep_checklist": [
    "4 strukturierte Stichpunkte für die Vorbereitungszeit"
  ],
  "questions": [
    {{
      "id": "q1",
      "kb_id": "KB1",
      "kb_label": "KB 1 – Strukturieren, Planen & Ausführen (200 Std.)",
      "question": "Konkrete Leitfrage 1 (z.B. benötigte Materialien ohne Medikamente & deren Aufgabe)",
      "hints": ["Stichwort 1", "Stichwort 2"],
      "model_answer": "Detaillierte Musterlösung"
    }},
    {{
      "id": "q2",
      "kb_id": "KB1",
      "kb_label": "KB 1 – Patientensicherheit & Ablauf",
      "question": "Konkrete Leitfrage 2 (z.B. Maßnahmen gegen Seitenverwechslung / WHO Team Time-Out)",
      "hints": ["Stichwort 1", "Stichwort 2"],
      "model_answer": "Detaillierte Musterlösung"
    }},
    {{
      "id": "q3",
      "kb_id": "KB2",
      "kb_label": "KB 2 – Diagnostik, Therapie & Pharmakologie (100 Std.)",
      "question": "Konkrete Leitfrage 3 (z.B. Narkoseverfahren, Intubationshilfen bei schwierigem Atemweg, Medikamente)",
      "hints": ["Stichwort 1", "Stichwort 2"],
      "model_answer": "Detaillierte Musterlösung"
    }},
    {{
      "id": "q4",
      "kb_id": "KB2",
      "kb_label": "KB 2 – Komplikations- & Atemwegsmanagement",
      "question": "Konkrete Leitfrage 4 (z.B. RSI-Ablauf oder BGA/Kreislaufreaktion)",
      "hints": ["Stichwort 1", "Stichwort 2"],
      "model_answer": "Detaillierte Musterlösung"
    }},
    {{
      "id": "q5",
      "kb_id": "KB5",
      "kb_label": "KB 5 – Rechtliche Vorgaben & Arbeitsrecht (50 Std.)",
      "question": "Konkrete Leitfrage 5 (z.B. Pflichten Arbeitgeber/Arbeitnehmer, ordentliche vs. außerordentliche Kündigung oder Einwilligungsarten/BtMG)",
      "hints": ["Stichwort 1", "Stichwort 2"],
      "model_answer": "Detaillierte Musterlösung"
    }},
    {{
      "id": "q6",
      "kb_id": "KB6",
      "kb_label": "KB 6 – Kommunikation & Teamkonflikt (50 Std.)",
      "question": "Konkrete Leitfrage 6 (z.B. Aufgaben/Erwartungen ATA vs. OTA, Konfliktursachen im OP, Angstabbau beim Patienten)",
      "hints": ["Stichwort 1", "Stichwort 2"],
      "model_answer": "Detaillierte Musterlösung"
    }},
    {{
      "id": "q7",
      "kb_id": "KB8",
      "kb_label": "KB 8 – Hygiene & Infektionsschutz (50 Std.)",
      "question": "Konkrete Leitfrage 7 (z.B. Bedeutung der Hygiene, Übertragungswege von Keimen)",
      "hints": ["Stichwort 1", "Stichwort 2"],
      "model_answer": "Detaillierte Musterlösung"
    }},
    {{
      "id": "q8",
      "kb_id": "KB8",
      "kb_label": "KB 8 – Händehygiene & AEMP/ZSVA (50 Std.)",
      "question": "Konkrete Leitfrage 8 (z.B. 5 Momente der hygienischen Händedesinfektion nach WHO & Geräteaufbereitung)",
      "hints": ["Stichwort 1", "Stichwort 2"],
      "model_answer": "Detaillierte Musterlösung"
    }}
  ]
}}"""

    try:
        res = await _call_gemini_json(prompt, api_key=api_key, model_name=model_name, temperature=0.45)
        res["case_id"] = res.get("case_id") or f"oral-{uuid.uuid4().hex[:8]}"
        res["language"] = language
        return res
    except Exception:
        return _mock_oral_case(focus_kb=focus_kb, language=language)


async def evaluate_oral_exam(
    case_data: Dict[str, Any],
    user_answers: Dict[str, str],
    language: str = "de",
    api_key: str = "",
    model_name: str = "gemini-2.5-flash",
) -> Dict[str, Any]:
    if not api_key or len(api_key.strip()) < 10:
        return _mock_evaluate_oral(case_data, user_answers, language)

    questions = case_data.get("questions", [])
    qa_pairs = []
    for i, q in enumerate(questions):
        qid = q.get("id") or f"q{i+1}"
        kb_id = q.get("kb_id", "")
        ans = (user_answers or {}).get(qid) or (user_answers or {}).get(kb_id) or ""
        qa_pairs.append({
            "id": qid,
            "kb_id": kb_id,
            "question": q.get("question", ""),
            "model_answer": q.get("model_answer", ""),
            "candidate_answer": ans.strip(),
        })

    lang_instruction = (
        "Antworte auf Deutsch."
        if language == "de"
        else "Geri bildirimleri Türkçe yaz (Almanca tıbbi terimleri parantez içinde verebilirsin)."
    )

    prompt = f"""Du bist Fachprüfer der ATA-Kenntnisprüfung (Regierungspräsidium Stuttgart, § 68 ATA-OTA-APrV).
Bewerte die Antworten des Prüflings zum mündlichen Fallbeispiel "{case_data.get('title', '')}".

Notenskala (Deutschland):
- 1,0 - 1,5: sehr gut
- 1,6 - 2,5: gut
- 2,6 - 3,5: befriedigend
- 3,6 - 4,0: ausreichend (BESTANDEN-Grenze = 4,0!)
- 4,1 - 5,0: mangelhaft (NICHT BESTANDEN)
- 5,1 - 6,0: ungenügend (NICHT BESTANDEN)

Prüflingsantworten:
{json.dumps(qa_pairs, ensure_ascii=False)}

{lang_instruction}

Antworte AUSSCHLIESSLICH als reines JSON:
{{
  "overall_grade": 2.3,
  "grade_label": "gut",
  "passed": true,
  "overall_feedback": "Zusammenfassende Kommissions-Rückmeldung",
  "kb_evaluations": [
    {{
      "kb_id": "KB1",
      "grade": 2.0,
      "score_percent": 82,
      "feedback": "Konkretes Feedback zu dieser Antwort",
      "missing_points": ["Was gefehlt hat"]
    }}
  ],
  "strengths": ["Stärke 1", "Stärke 2"],
  "action_items": ["Konkrete Lernempfehlung 1", "Konkrete Lernempfehlung 2"]
}}"""

    try:
        res = await _call_gemini_json(prompt, api_key=api_key, model_name=model_name, temperature=0.25)
        grade = float(res.get("overall_grade", 4.0))
        res["overall_grade"] = round(min(6.0, max(1.0, grade)), 1)
        res["passed"] = res["overall_grade"] <= 4.0
        return res
    except Exception:
        return _mock_evaluate_oral(case_data, user_answers, language)


# ==============================================================================
# 2. PRAKTISCHE PRÜFUNG (PRATİK SINAV) - 4 CERRAHİ ALAN & 4 AŞAMA
# ==============================================================================

async def generate_practical_scenario(
    domain_id: str,
    urgency: str = "elective",
    doc_id: Optional[str] = None,
    language: str = "de",
    api_key: str = "",
    model_name: str = "gemini-2.5-flash",
) -> Dict[str, Any]:
    domain = next((d for d in PRACTICAL_DOMAINS if d["id"] == domain_id), PRACTICAL_DOMAINS[0])
    if not api_key or len(api_key.strip()) < 10:
        return _mock_practical_scenario(domain, urgency, language)

    pdf_ctx = _load_pdf_context(doc_id, target_domain=domain_id)
    lang_instruction = (
        "Schreibe alle Felder auf Deutsch nach DGAI/RKI/ATA-OTA-APrV-Standard."
        if language == "de"
        else "Tüm alanları akıcı Tıp Türkçesi ile yaz; Almanca klinik/cihaz/ilaç terimlerini parantez içinde belirt."
    )
    urgency_text = (
        "NOTFALL / EILIGE INDIKATION (ggf. nicht nüchtern, RSI / besondere Kreislaufstabilisierung)"
        if urgency == "emergency"
        else "ELEKTIVER / PLANMÄSSIGER EINGRIFF (nüchtern 6h/2h, reguläre Prämedikation)"
    )

    prompt = f"""Du bist Praxisanleiter und Fachprüfer für den PRAKTISCHEN TEIL der ATA-Kenntnisprüfung (Regierungspräsidium Stuttgart, § 68 ATA-OTA-APrV, max. 120 Minuten pro Situation).

Fachbereich aus dem Defizitbescheid: {domain['title_de']} (typische Eingriffe: {', '.join(domain['typical_ops'])}).
Dringlichkeit: {urgency_text}.
{lang_instruction}

{f"Lehrbuch-Kontext:{chr(10)}{pdf_ctx}" if pdf_ctx else ""}

Erstelle eine realistische Behandlungssituation am Patienten in 4 chronologischen Prüfungsphasen:
1. vorbereitung: Vorbereitung, DGAI-Gerätecheck, Medikamentenaufzug & Patientensicherheit (WHO Time-Out)
2. einleitung: Narkoseeinleitung & Atemwegsmanagement / Regionalanästhesie
3. aufrechterhaltung: Aufrechterhaltung & plötzlich auftretende intraoperative Komplikation (z.B. Bronchospasmus, Hypotonie/Blutung, Laryngospasmus, Arrhythmie, TUR-Syndrom o.ä.)
4. ausleitung: Ausleitung, Aufwachraum, SBAR-Übergabe & BtMG-/Narkosedokumentation

Antworte AUSSCHLIESSLICH als reines JSON:
{{
  "scenario_id": "prac-...",
  "domain_id": "{domain['id']}",
  "domain_title": "{domain['title_de'] if language == 'de' else domain['title_tr']}",
  "urgency": "{urgency}",
  "op_title": "Konkreter Eingriff (z.B. Laparoskopische Cholezystektomie)",
  "patient_summary": "Alter, Geschlecht, Gewicht, ASA, Vorerkrankungen, Allergien, Nüchternheit, geplantes Anästhesieverfahren",
  "vitals_baseline": "RR, HF, SpO2, Temp, Labor/EKG-Besonderheiten",
  "phases": [
    {{
      "phase_id": "vorbereitung",
      "title": "...",
      "situation_prompt": "Was liegt vor? Welche konkreten Handlungen/Checks verlangt der Prüfer jetzt von Ihnen?",
      "critical_checkpoints": ["Checkpoint 1", "Checkpoint 2", "Checkpoint 3"],
      "model_action": "Ideale praktische Durchführung durch die ATA"
    }},
    {{
      "phase_id": "einleitung",
      "title": "...",
      "situation_prompt": "...",
      "critical_checkpoints": ["..."],
      "model_action": "..."
    }},
    {{
      "phase_id": "aufrechterhaltung",
      "title": "...",
      "situation_prompt": "Inklusive konkreter intraoperativer Komplikation mit Vitalwert-Veränderung!",
      "critical_checkpoints": ["..."],
      "model_action": "..."
    }},
    {{
      "phase_id": "ausleitung",
      "title": "...",
      "situation_prompt": "...",
      "critical_checkpoints": ["..."],
      "model_action": "..."
    }}
  ]
}}"""

    try:
        res = await _call_gemini_json(prompt, api_key=api_key, model_name=model_name, temperature=0.45)
        res["scenario_id"] = res.get("scenario_id") or f"prac-{uuid.uuid4().hex[:8]}"
        res["domain_id"] = domain["id"]
        res["language"] = language
        return res
    except Exception:
        return _mock_practical_scenario(domain, urgency, language)


async def evaluate_practical_exam(
    scenario_data: Dict[str, Any],
    user_actions: Dict[str, str],
    language: str = "de",
    api_key: str = "",
    model_name: str = "gemini-2.5-flash",
) -> Dict[str, Any]:
    if not api_key or len(api_key.strip()) < 10:
        return _mock_evaluate_practical(scenario_data, user_actions, language)

    phases = scenario_data.get("phases", [])
    submissions = []
    for p in phases:
        pid = p.get("phase_id", "")
        submissions.append({
            "phase_id": pid,
            "title": p.get("title", ""),
            "critical_checkpoints": p.get("critical_checkpoints", []),
            "model_action": p.get("model_action", ""),
            "candidate_action": (user_actions or {}).get(pid, "").strip(),
        })

    lang_instruction = (
        "Antworte auf Deutsch."
        if language == "de"
        else "Değerlendirmeyi Türkçe yaz (Almanca terimleri parantez içinde verebilirsin)."
    )

    prompt = f"""Du bist Fachprüfer der praktischen ATA-Kenntnisprüfung (Regierungspräsidium Stuttgart, § 68 ATA-OTA-APrV).
Bewerte das praktische Vorgehen für die Situation "{scenario_data.get('op_title', '')}" ({scenario_data.get('domain_title', '')}).

WICHTIG: Patientensicherheit geht vor! Wenn sicherheitskritische Fehler vorliegen (z.B. fehlender Gerätecheck, Allergie übersehen, falsches Medikament/Dosis, fehlende Hygiene oder falsche Notfallreaktion), muss dies als Sicherheitswarnung vermerkt werden und die Note beeinflusst werden (Bestehensgrenze = 4,0 "ausreichend").

Eingaben des Prüflings:
{json.dumps(submissions, ensure_ascii=False)}

{lang_instruction}

Antworte AUSSCHLIESSLICH als reines JSON:
{{
  "overall_grade": 2.1,
  "grade_label": "gut",
  "passed": true,
  "safety_alerts": ["Nur falls sicherheitskritische Lücken vorliegen, sonst leere Liste"],
  "overall_feedback": "Gesamturteil der Prüfungskommission",
  "phase_evaluations": [
    {{
      "phase_id": "vorbereitung",
      "grade": 2.0,
      "score_percent": 85,
      "feedback": "Konkretes Praxis-Feedback",
      "missed_checkpoints": []
    }}
  ],
  "strengths": ["Praxisstärke 1"],
  "action_items": ["Verbesserungspunkt 1"]
}}"""

    try:
        res = await _call_gemini_json(prompt, api_key=api_key, model_name=model_name, temperature=0.25)
        grade = float(res.get("overall_grade", 4.0))
        res["overall_grade"] = round(min(6.0, max(1.0, grade)), 1)
        res["passed"] = res["overall_grade"] <= 4.0
        return res
    except Exception:
        return _mock_evaluate_practical(scenario_data, user_actions, language)


# ==============================================================================
# MOCK FALLBACKS (API KEY OLMADAN DA ÇALIŞIR)
# ==============================================================================

def _mock_oral_case(focus_kb: Optional[str] = None, language: str = "de") -> Dict[str, Any]:
    is_de = language == "de"
    return {
        "case_id": f"oral-mock-{uuid.uuid4().hex[:6]}",
        "language": language,
        "title": (
            "Elektive laparoskopische Cholezystektomie bei KHK & Penicillin-Allergie"
            if is_de
            else "KAH ve Penisilin Alerjisi Olan Hastada Elektif Laparoskopik Kolesistektomi"
        ),
        "setting": "Zentral-OP / Viszeralchirurgie" if is_de else "Merkez Ameliyathane / Viseral Cerrahi",
        "patient_vignette": (
            "Frau M., 64 Jahre, 78 kg, 165 cm, geplante elektive laparoskopische Cholezystektomie. Vorerkrankungen: KHK (Stent vor 2 Jahren, ASS 100 mg weitergeführt), arterielle Hypertonie (Ramipril am OP-Tag pausiert), Typ-2-Diabetes (Metformin vor 48h abgesetzt). Bekannte Penicillin-Allergie (Exanthem). Nüchtern seit 22:00 Uhr. Patientin wirkt stark verunsichert und spricht nur gebrochen Deutsch."
            if is_de
            else "64 yaşında kadın hasta (78 kg, 165 cm), planlı elektif laparoskopik kolesistektomi. Özgeçmiş: KAH (2 yıl önce stent, ASA 100 mg devam), hipertansiyon (Ramipril sabah kesildi), Tip-2 DM (Metformin 48 saat önce kesildi). Bilinen penisilin alerjisi mevcut. Açlık süresi tam (6s/2s). Hasta ameliyat öncesi oldukça endişeli ve Almanca iletişimde zorlanıyor."
        ),
        "vitals_and_labs": "RR 142/84 mmHg, HF 76/min, SpO2 97% (Raumluft), ASA III, Mallampati II, Hb 12,4 g/dl, K+ 4,3 mmol/l, Kreatinin 0,9 mg/dl.",
        "prep_checklist": [
            "DGAI-Gerätecheck & Arbeitsplatzvorbereitung (KB 1)" if is_de else "DGAI cihaz kontrolü ve çalışma alanı hazırlığı (KB 1)",
            "Narkoseführung & Medikamentenwahl bei KHK / Allergie (KB 2)" if is_de else "KAH ve alerjiye göre anestezi ve ilaç seçimi (KB 2)",
            "Aufklärung, Team Time-Out & BtMG-Dokumentation (KB 5)" if is_de else "Aydınlatma, Team Time-Out ve BtMG belgeleme (KB 5)",
            "Empathische Kommunikation trotz Sprachbarriere & RKI-Hygiene (KB 6 & KB 8)" if is_de else "Dil bariyerine rağmen empatik iletişim ve RKI hijyeni (KB 6 & KB 8)",
        ],
        "questions": [
            {
                "kb_id": "KB1",
                "kb_label": "KB 1 – Strukturieren, Planen & Ausführen (200 Std.)",
                "question": (
                    "Welche Schritte führen Sie vor Eintreffen der Patientin am Narkosearbeitsplatz gemäß DGAI-Standard durch?"
                    if is_de
                    else "Hasta gelmeden önce anestezi çalışma alanında DGAI standardına göre hangi hazırlık ve kontrolleri yaparsınız?"
                ),
                "hints": ["Gerätecheck", "Absaugung & Beutel", "Monitoring & Lagerung"],
                "model_answer": (
                    "Vollständiger Narkosegeräte-Kurzcheck nach DGAI (Dichtigkeit, O2-Sensor, CO2-Absorber, Beatmungsbeutel/Handbeatmung), Prüfung der Absaugung, Bereitstellung Intubationsbesteck inkl. Videolaryngoskop, Vorbereitung Standardmonitoring (EKG, NIBP, SpO2, Kapnographie, Temperatur), Medikamente nach 4-Augen-Prinzip etikettiert aufziehen."
                    if is_de
                    else "DGAI kısa cihaz kontrolü (kaçak testi, O2 sensörü, CO2 absorbanı, ambu balonu), aspiratör kontrolü, entübasyon ve video laringoskop hazırlığı, standart monitörizasyon (EKG, NIBP, SpO2, kapnografi, ısı) ve ilaçların 4 göz prensibiyle etiketlenerek hazırlanması."
                ),
            },
            {
                "kb_id": "KB2",
                "kb_label": "KB 2 – Diagnostik, Therapie & Pharmakologie (100 Std.)",
                "question": (
                    "Welches Narkose- und Atemwegsmanagement wählen Sie und worauf achten Sie bei der Antibiotikaprophylaxe und KHK?"
                    if is_de
                    else "Bu hastada hangi anestezi ve havayolu yöntemini seçersiniz; KAH ve antibiyotik profilaksisinde nelere dikkat edersiniz?"
                ),
                "hints": ["ITN wegen Pneumoperitoneum", "Penicillin-Allergie", "Blutdruckstabilität"],
                "model_answer": (
                    "Allgemeinanästhesie mit endotrachealer Intubation (ITN) aufgrund des Pneumoperitoneums (Aspirationsschutz, kontrollierte Beatmung). Behutsame Einleitung (z.B. Propofol titriert + Sufentanil + Rocuronium) zur Vermeidung von Hypotonien bei KHK. Bei Penicillin-Allergie Rücksprache wegen alternativer Prophylaxe (z.B. Clindamycin/Metronidazol nach Hausstandard)."
                    if is_de
                    else "Pnömoperitonyum nedeniyle endotrakeal entübasyonlu (ITN) genel anestezi. KAH nedeniyle hipotansiyondan kaçınarak titre edilmiş indüksiyon (Propofol + Sufentanil + Rocuronium). Penisilin alerjisi nedeniyle alternatif antibiyotik (örn. Klindamisin/Metronidazol) teyidi."
                ),
            },
            {
                "kb_id": "KB5",
                "kb_label": "KB 5 – Rechtliche Vorgaben & Qualität (50 Std.)",
                "question": (
                    "Welche rechtlichen Prüfpunkte kontrollieren Sie vor Einleitung (WHO-Checkliste, Aufklärung, BtMG)?"
                    if is_de
                    else "İndüksiyon öncesi hangi hukuki ve kalite kontrol noktalarını doğrularsınız (WHO kontrol listesi, onam, BtMG)?"
                ),
                "hints": ["Einwilligung § 630d BGB", "Team Time-Out", "BtMG-Nachweis"],
                "model_answer": (
                    "Prüfung der rechtswirksamen schriftlichen Aufklärung und Einwilligung (Anästhesie + Chirurgie, § 630d/e BGB), Patientenidentifikation am Armband, WHO Sign-In / Team Time-Out, lückenlose Dokumentation von Betäubungsmitteln (Sufentanil/Piritramid) im BtM-Buch nach BtMG."
                    if is_de
                    else "Yazılı anestezi ve cerrahi aydınlatma/onam belgelerinin (§ 630d/e BGB) kontrolü, hasta bilekliği doğrulaması, WHO Sign-In / Team Time-Out ve narkotik ilaçların (Sufentanil/Piritramid) BtMG defterine eksiksiz kaydı."
                ),
            },
            {
                "kb_id": "KB6",
                "kb_label": "KB 6 – Patientenkommunikation & Ethik (50 Std.)",
                "question": (
                    "Wie gehen Sie in der Einleitung mit der starken Angst und der Sprachbarriere der Patientin um?"
                    if is_de
                    else "İndüksiyon odasında hastanın yoğun endişesi ve dil bariyeriyle nasıl başa çıkarsınız?"
                ),
                "hints": ["Ruhige Atmosphäre", "Einfache Sprache / Dolmetscher", "Ankündigen von Maßnahmen"],
                "model_answer": (
                    "Ruhige, wertschätzende Atmosphäre schaffen, Augenkontakt halten, jeden Schritt (EKG, Zugang, Sauerstoffmaske) vorab in einfacher, klarer Sprache ankündigen. Bei Bedarf Sprachmittler/Dolmetscher-Tool oder zweisprachiges Personal hinzuziehen, Sicherheitsgefühl vermitteln."
                    if is_de
                    else "Sakin ve güven verici bir ortam sağlamak, göz teması kurmak, her işlemi (EKG, damar yolu, oksijen maskesi) önceden sade bir dille açıklamak; gerekirse tercüman veya iki dilli ekip desteği kullanmak."
                ),
            },
            {
                "kb_id": "KB8",
                "kb_label": "KB 8 – Hygiene & AEMP/ZSVA (50 Std.)",
                "question": (
                    "Welche Hygienemaßnahmen nach RKI beachten Sie bei Venenverweilkanüle, Intubation und Geräteaufbereitung?"
                    if is_de
                    else "Damar yolu açma, entübasyon ve cihazların temizliğinde RKI'ya göre hangi hijyen kurallarını uygularsınız?"
                ),
                "hints": ["5 Momente", "Hautdesinfektion Einwirkzeit", "Laryngoskop-Aufbereitung"],
                "model_answer": (
                    "Händedesinfektion nach den 5 Momenten der WHO vor aseptischen Tätigkeiten. Bei PVK-Anlage Einwirkzeit des Hautdesinfektionsmittels (mind. 15-30 Sek.) einhalten, nicht nachpalpieren. Kontaminierte Atemwegsmaterialien (Spatel/Videolaryngoskop) direkt sachgerecht zur Aufbereitung (AEMP/ZSVA) gemäß KRINKO zuführen."
                    if is_de
                    else "Aseptik işlemler öncesi WHO 5 an el hijyeni. Periferik kateterde cilt dezenfektanı etki süresine (en az 15-30 sn) uymak ve tekrar elle dokunmamak. Kullanılan laringoskop bıçağı gibi malzemeleri KRINKO kurallarına uygun şekilde AEMP/ZSVA'ya göndermek."
                ),
            },
        ],
    }


def _mock_evaluate_oral(case_data: Dict[str, Any], user_answers: Dict[str, str], language: str) -> Dict[str, Any]:
    questions = case_data.get("questions", [])
    kb_evals = []
    total_score = 0
    for q in questions:
        kb_id = q.get("kb_id", "")
        ans = (user_answers or {}).get(kb_id, "").strip()
        length_score = min(92, max(35, len(ans) // 2 + 40)) if ans else 20
        grade = round(max(1.0, min(5.5, 5.5 - (length_score / 22.0))), 1)
        total_score += grade
        kb_evals.append({
            "kb_id": kb_id,
            "grade": grade,
            "score_percent": length_score,
            "feedback": (
                "Gute Grundstruktur; für die volle Punktzahl Fachbegriffe und rechtliche/hygienische Details noch präziser nennen."
                if ans
                else "Keine Antwort eingegeben."
            )
            if language == "de"
            else (
                "Temel yapı iyi; tam puan için teknik terimleri ve hukuki/hijyen detaylarını daha net vurgulayın."
                if ans
                else "Yanıt girilmedi."
            ),
            "missing_points": [] if ans else ["Antwort fehlt" if language == "de" else "Yanıt eksik"],
        })
    avg_grade = round(total_score / max(1, len(questions)), 1)
    passed = avg_grade <= 4.0
    return {
        "overall_grade": avg_grade,
        "grade_label": "gut" if avg_grade <= 2.5 else ("befriedigend" if avg_grade <= 3.5 else ("ausreichend" if passed else "mangelhaft")),
        "passed": passed,
        "overall_feedback": (
            f"Demo-Bewertung (ohne API-Key): Gesamtnote {avg_grade}. Für echte KI-Prüferbewertung bitte Gemini API-Key in den Einstellungen hinterlegen."
            if language == "de"
            else f"Demo Değerlendirme (API anahtarsız): Ortalama Not {avg_grade}. Gerçek yapay zeka komisyon değerlendirmesi için Ayarlar'dan Gemini API anahtarı girin."
        ),
        "kb_evaluations": kb_evals,
        "strengths": ["Strukturierte Bearbeitung aller 5 Kompetenzbereiche" if language == "de" else "5 yetkinlik alanının tamamına yapılandırılmış yaklaşım"],
        "action_items": ["Musterlösungen mit eigenen Antworten abgleichen" if language == "de" else "Örnek çözümlerle kendi yanıtlarını karşılaştır"],
    }


def _mock_practical_scenario(domain: Dict[str, Any], urgency: str, language: str) -> Dict[str, Any]:
    is_de = language == "de"
    return {
        "scenario_id": f"prac-mock-{uuid.uuid4().hex[:6]}",
        "domain_id": domain["id"],
        "domain_title": domain["title_de"] if is_de else domain["title_tr"],
        "urgency": urgency,
        "language": language,
        "op_title": domain["typical_ops"][0],
        "patient_summary": (
            "Herr K., 58 Jahre, 84 kg, ASA II, keine bekannten Allergien, nüchtern (6h/2h), geplante Allgemeinanästhesie mit ITN."
            if is_de
            else "58 yaşında erkek hasta (84 kg, ASA II), bilinen alerjisi yok, açlık süresi tam (6s/2s), planlı ITN genel anestezi."
        ),
        "vitals_baseline": "RR 130/78 mmHg, HF 72/min, SpO2 98%, Temp 36,6 °C.",
        "phases": [
            {
                "phase_id": "vorbereitung",
                "title": PRACTICAL_PHASES[0]["title_de" if is_de else "title_tr"],
                "situation_prompt": (
                    "Sie übernehmen den OP-Saal vor der ersten Operation. Beschreiben Sie Ihren Gerätecheck, die Medikamentenvorbereitung und die Sicherheitskontrolle bei Patientenankunft."
                    if is_de
                    else "İlk ameliyat öncesi salonu devralıyorsunuz. Cihaz kontrolünüzü, ilaç hazırlığınızı ve hasta kabulündeki güvenlik kontrollerinizi açıklayın."
                ),
                "critical_checkpoints": ["DGAI-Gerätecheck", "4-Augen-Prinzip Medikamente", "WHO Sign-In & Nüchternheit"],
                "model_action": (
                    "Narkosegerät nach DGAI prüfen, Absaugung & Notfallbeutel testen, Standardmedikamente beschriften, Patientenidentität/Allergien/Nüchternheit im Sign-In abgleichen."
                    if is_de
                    else "DGAI'ya göre anestezi cihazı, aspiratör ve ambu kontrolü; ilaçların etiketlenmesi; hasta kimliği, alerji ve açlık doğrulaması."
                ),
            },
            {
                "phase_id": "einleitung",
                "title": PRACTICAL_PHASES[1]["title_de" if is_de else "title_tr"],
                "situation_prompt": (
                    "Der Patient liegt auf dem OP-Tisch. Wie assistieren Sie bei Monitoring, Präoxygenierung, Narkoseeinleitung und Sicherung des Atemwegs?"
                    if is_de
                    else "Hasta ameliyat masasında. Monitörizasyon, preoksijenasyon, indüksiyon ve havayolu güvenliğinde nasıl asistanlık yaparsınız?"
                ),
                "critical_checkpoints": ["Präoxygenierung FiO2 1.0", "Atemwegssicherung & Kapnographie", "Tubusfixierung & Augenschutz"],
                "model_action": (
                    "Standardmonitoring anlegen, 3-5 Min. Präoxygenierung (EtO2 > 80%), Medikamentengabe nach ärztlicher Anordnung, Assistenz bei Intubation, Lagekontrolle mittels Kapnographie + Auskultation, Fixierung & Augenschutz."
                    if is_de
                    else "Standart monitörizasyon, 3-5 dk preoksijenasyon, hekim istemiyle ilaç uygulaması, entübasyon asistanlığı, kapnografi + oskültasyonla tüp doğrulama, tespit ve göz koruması."
                ),
            },
            {
                "phase_id": "aufrechterhaltung",
                "title": PRACTICAL_PHASES[2]["title_de" if is_de else "title_tr"],
                "situation_prompt": (
                    "KOMPLIKATION: 25 Minuten nach Schnitt fällt der Blutdruck plötzlich auf 72/44 mmHg, HF steigt auf 118/min, Beatmungsdruck steigt an. Was tun Sie sofort?"
                    if is_de
                    else "KOMPLİKASYON: İnsizyondan 25 dk sonra TA aniden 72/44 mmHg'ya düşüyor, nabız 118/dk'ya çıkıyor ve tepe basıncı yükseliyor. Hemen ne yaparsınız?"
                ),
                "critical_checkpoints": ["Sofortinformation Anästhesist", "FiO2 1.0 & Ursache prüfen", "Volumen / Vasopressor vorbereiten"],
                "model_action": (
                    "Sofort Anästhesisten alarmieren, FiO2 auf 1,0 erhöhen, manuelle Beatmung/Tubuslage prüfen (Ausschluss Bronchospasmus/Pneumothorax/Anaphylaxie), kristalloide Infusion beschleunigen und Akrinor/Noradrenalin/Adrenalin nach Anordnung bereithalten."
                    if is_de
                    else "Derhal anestezi uzmanını uyar, FiO2 1.0 yap, manuel ventilasyon/tüp kontrolü (bronkospazm/pnömotoraks/anafilaksi dışlama), hızlı kristalloid ve isteme göre vazopressör/adrenalin hazırla."
                ),
            },
            {
                "phase_id": "ausleitung",
                "title": PRACTICAL_PHASES[3]["title_de" if is_de else "title_tr"],
                "situation_prompt": (
                    "Der Eingriff ist beendet, der Patient ist stabil. Beschreiben Sie Extubation, Verlegung in den Aufwachraum, SBAR-Übergabe und BtMG-Dokumentation."
                    if is_de
                    else "Operasyon bitti, hasta stabil. Ekstübasyon, derlenme odasına (Aufwachraum) transfer, SBAR teslimi ve BtMG kayıt sürecini açıklayın."
                ),
                "critical_checkpoints": ["Extubationskriterien & Absaugung", "SBAR-Übergabe AWR", "BtMG & Narkoseprotokoll"],
                "model_action": (
                    "TOF-Kontrolle (keine Restrelaxierung), Absaugbereitschaft, Extubation bei Schutzreflexen, O2-Gabe beim Transport, strukturierte SBAR-Übergabe im AWR und lückenlose BtM-Dokumentation."
                    if is_de
                    else "TOF ile rezidüel blok dışlanması, aspiratör hazır, koruyucu reflekslerle ekstübasyon, O2 ile transfer, AWR'de SBAR teslimi ve eksiksiz BtMG/anestezi kaydı."
                ),
            },
        ],
    }


def _mock_evaluate_practical(scenario_data: Dict[str, Any], user_actions: Dict[str, str], language: str) -> Dict[str, Any]:
    phases = scenario_data.get("phases", [])
    phase_evals = []
    total = 0.0
    for p in phases:
        pid = p.get("phase_id", "")
        act = (user_actions or {}).get(pid, "").strip()
        pct = min(90, max(35, len(act) // 2 + 40)) if act else 20
        g = round(max(1.0, min(5.5, 5.5 - (pct / 22.0))), 1)
        total += g
        phase_evals.append({
            "phase_id": pid,
            "grade": g,
            "score_percent": pct,
            "feedback": (
                "Praxisablauf nachvollziehbar dargestellt."
                if act
                else "Keine Eingabe für diese Phase."
            )
            if language == "de"
            else ("Uygulama adımları anlaşılır." if act else "Bu aşama için giriş yapılmadı."),
            "missed_checkpoints": [] if act else p.get("critical_checkpoints", [])[:2],
        })
    avg = round(total / max(1, len(phases)), 1)
    return {
        "overall_grade": avg,
        "grade_label": "gut" if avg <= 2.5 else ("befriedigend" if avg <= 3.5 else ("ausreichend" if avg <= 4.0 else "mangelhaft")),
        "passed": avg <= 4.0,
        "safety_alerts": [],
        "overall_feedback": (
            f"Demo-Praxisbewertung: Note {avg}."
            if language == "de"
            else f"Demo Pratik Değerlendirme: Not {avg}."
        ),
        "phase_evaluations": phase_evals,
        "strengths": ["Chronologisches Vorgehen" if language == "de" else "Kronolojik klinik yaklaşım"],
        "action_items": ["Checkpoints mit Musterlösung abgleichen" if language == "de" else "Kritik kontrol noktalarını örnek çözümle karşılaştır"],
    }


# ==============================================================================
# 3. ANLIK ÇEVİRİ (TR <-> DE)
# ==============================================================================

async def translate_oral_case(
    case_data: Dict[str, Any],
    target_language: str = "tr",
    api_key: str = "",
    model_name: str = "gemini-2.5-flash",
) -> Dict[str, Any]:
    if not case_data:
        return case_data
    if not api_key or len(api_key.strip()) < 10:
        # API key yoksa mock vaka ise hedef dilde mock dön, değilse mevcut veriyi koru
        if str(case_data.get("case_id", "")).startswith("oral-mock-"):
            mock = _mock_oral_case(language=target_language)
            mock["case_id"] = case_data.get("case_id")
            return mock
        res = dict(case_data)
        res["language"] = target_language
        return res

    target_desc = (
        "ins professionelle medizinische Deutsch (DGAI/RKI/ATA-OTA-APrV-Standard)"
        if target_language == "de"
        else "akıcı ve doğru Tıp Türkçesine (önemli Almanca sınav terimleri parantez içinde korunabilir)"
    )

    prompt = f"""Übersetze das folgende ATA-Kenntnisprüfung-Fallbeispiel vollständig {target_desc}.
WICHTIG:
- Behalte die exakte JSON-Struktur und ALLE technischen IDs ("case_id", "questions[].id", "questions[].kb_id") unverändert bei!
- Übersetze "title", "setting", "patient_vignette", "vitals_and_labs", "prep_checklist", sowie bei jeder Frage "kb_label", "question", "hints" und "model_answer".
- Setze "language" auf "{target_language}".

Eingabe-JSON:
{json.dumps(case_data, ensure_ascii=False)}

Antworte AUSSCHLIESSLICH mit dem übersetzten reinen JSON-Objekt."""

    try:
        translated = await _call_gemini_json(prompt, api_key=api_key, model_name=model_name, temperature=0.2)
        translated["case_id"] = case_data.get("case_id", translated.get("case_id"))
        translated["language"] = target_language
        return translated
    except Exception:
        return case_data


async def translate_practical_scenario(
    scenario_data: Dict[str, Any],
    target_language: str = "tr",
    api_key: str = "",
    model_name: str = "gemini-2.5-flash",
) -> Dict[str, Any]:
    if not scenario_data:
        return scenario_data
    if not api_key or len(api_key.strip()) < 10:
        if str(scenario_data.get("scenario_id", "")).startswith("prac-mock-"):
            domain = next((d for d in PRACTICAL_DOMAINS if d["id"] == scenario_data.get("domain_id")), PRACTICAL_DOMAINS[0])
            mock = _mock_practical_scenario(domain, scenario_data.get("urgency", "elective"), target_language)
            mock["scenario_id"] = scenario_data.get("scenario_id")
            return mock
        res = dict(scenario_data)
        res["language"] = target_language
        return res

    target_desc = (
        "ins professionelle medizinische Deutsch (DGAI/RKI/ATA-OTA-APrV-Standard)"
        if target_language == "de"
        else "akıcı ve doğru Tıp Türkçesine (önemli Almanca terimler parantez içinde korunabilir)"
    )

    prompt = f"""Übersetze das folgende praktische ATA-Prüfungsszenario vollständig {target_desc}.
WICHTIG:
- Behalte die exakte JSON-Struktur und ALLE technischen IDs ("scenario_id", "domain_id", "urgency", "phases[].phase_id") unverändert bei!
- Übersetze "domain_title", "op_title", "patient_summary", "vitals_baseline" sowie bei jeder Phase "title", "situation_prompt", "critical_checkpoints" und "model_action".
- Setze "language" auf "{target_language}".

Eingabe-JSON:
{json.dumps(scenario_data, ensure_ascii=False)}

Antworte AUSSCHLIESSLICH mit dem übersetzten reinen JSON-Objekt."""

    try:
        translated = await _call_gemini_json(prompt, api_key=api_key, model_name=model_name, temperature=0.2)
        translated["scenario_id"] = scenario_data.get("scenario_id", translated.get("scenario_id"))
        translated["domain_id"] = scenario_data.get("domain_id", translated.get("domain_id"))
        translated["urgency"] = scenario_data.get("urgency", translated.get("urgency"))
        translated["language"] = target_language
        return translated
    except Exception:
        return scenario_data
