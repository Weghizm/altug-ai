"""
ATA Kenntnisprüfung Simülatör Motoru (RP Stuttgart & ATA-OTA-APrV §§ 66, 68, 69).
1) Sözlü Sınav (Mündlicher Teil): Fallbeispiel Hazırlığı + 5 Kompetenzbereich (KB1, KB2, KB5, KB6, KB8) Komisyon Görüşmesi.
2) Pratik Sınav (Praktischer Teil): 4 Cerrahi Alandan Seçilen 4 Aşamalı Anestezi Uygulaması + Güvenlik & Not Değerlendirmesi.
"""

import json
import re
import uuid
import random
import asyncio
import math
import httpx
from typing import Dict, Any, List, Optional

from db import get_document_by_id, get_documents
from fastapi import HTTPException
from exam_sources import build_exam_sources as _build_exam_sources, variation_instruction


def build_exam_sources(*args, **kwargs):
    try:
        return _build_exam_sources(*args, **kwargs)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
from pdf_processor import get_relevant_kp_context
from kp_curriculum import ORAL_KOMPETENZBEREICHE, PRACTICAL_DOMAINS, PRACTICAL_PHASES


class EvaluationUnavailable(Exception):
    """A reliable exam evaluation could not be produced."""


def _validated_grade(result: Dict[str, Any]) -> Dict[str, Any]:
    try:
        grade = float(result["overall_grade"])
    except (KeyError, TypeError, ValueError):
        raise EvaluationUnavailable("Değerlendirme geçerli bir not döndürmedi.") from None
    if not math.isfinite(grade) or not 1 <= grade <= 6:
        raise EvaluationUnavailable("Değerlendirme geçerli bir not döndürmedi.")
    result["overall_grade"] = round(grade, 1)
    result["passed"] = result["overall_grade"] <= 4.0
    result["grade_label"] = ("sehr gut" if grade <= 1.5 else "gut" if grade <= 2.5
                             else "befriedigend" if grade <= 3.5 else "ausreichend" if grade <= 4 else "mangelhaft" if grade <= 5 else "ungenügend")
    return result


def _extract_json(raw_text: str) -> Dict[str, Any]:
    text = (raw_text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]
    return json.loads(text, strict=False)


def _detect_provider(api_key: str, explicit_provider: Optional[str] = None) -> str:
    if explicit_provider and explicit_provider in ("nvidia", "gemini", "groq", "openai", "openrouter"):
        return explicit_provider
    k = (api_key or "").strip()
    if k.startswith("nvapi-"):
        return "nvidia"
    if k.startswith("gsk_"):
        return "groq"
    if k.startswith("sk-or-"):
        return "openrouter"
    if k.startswith("sk-"):
        return "openai"
    return "gemini"


async def _call_openai_compat_json(
    prompt: str,
    api_key: str,
    base_url: str,
    candidate_models: List[str],
    temperature: float = 0.4,
) -> Dict[str, Any]:
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key.strip()}",
    }
    errors: List[str] = []
    async with httpx.AsyncClient(timeout=45.0) as client:
        for model in candidate_models:
            payload = {
                "model": model,
                "messages": [
                    {
                        "role": "system",
                        "content": "Du antwortest AUSSCHLIESSLICH mit gültigem JSON ohne Markdown-Erklärungen.",
                    },
                    {"role": "user", "content": prompt},
                ],
                "temperature": temperature,
                "max_tokens": 3500,
            }
            for attempt in range(2):
                try:
                    resp = await client.post(base_url, headers=headers, json=payload)
                    if resp.status_code == 200:
                        data = resp.json()
                        choices = data.get("choices", [])
                        if choices:
                            raw = choices[0].get("message", {}).get("content", "")
                            if raw and raw.strip():
                                return _extract_json(raw)
                    elif resp.status_code in (429, 503):
                        errors.append(f"{model}: HTTP {resp.status_code}")
                        await asyncio.sleep(1.2)
                        continue
                    else:
                        errors.append(f"{model}: HTTP {resp.status_code} {resp.text[:140]}")
                        break
                except Exception as exc:
                    errors.append(f"{model}: {str(exc)[:100]}")
                    await asyncio.sleep(0.8)
    raise RuntimeError("LLM API hatası: " + " | ".join(errors[-3:]))


async def _discover_openai_models(base_url: str, api_key: str) -> List[str]:
    """Sağlayıcının /models endpoint'inden aktif ve yetkili sohbet modellerini otomatik keşfeder."""
    models_url = base_url.replace("/chat/completions", "/models")
    headers = {"Authorization": f"Bearer {api_key.strip()}"}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(models_url, headers=headers)
            if resp.status_code == 200:
                items = resp.json().get("data", [])
                ids = [m.get("id", "") for m in items if m.get("id")]
                # Ses/güvenlik modellerini ele, büyük sohbet modellerini öne al
                chat_ids = [
                    mid for mid in ids
                    if not any(x in mid.lower() for x in ("whisper", "tts", "orpheus", "canopylabs", "guard", "embed", "moderation", "safeguard"))
                ]
                chat_ids.sort(key=lambda x: (0 if "70b" in x.lower() or "120b" in x.lower() or "large" in x.lower() else (1 if "32b" in x.lower() or "72b" in x.lower() else 2), x))
                return chat_ids[:5]
    except Exception:
        pass
    return []


async def _call_gemini_json(
    prompt: str,
    api_key: str,
    model_name: str = "gemini-3.5-flash-lite",
    temperature: float = 0.4,
    provider: Optional[str] = None,
) -> Dict[str, Any]:
    active_provider = _detect_provider(api_key, provider)
    clean_model = (model_name or "").replace("models/", "").strip()

    if active_provider == "nvidia":
        discovered = await _discover_openai_models("https://integrate.api.nvidia.com/v1/chat/completions", api_key)
        models = [m for m in [clean_model, *discovered, "meta/llama-3.3-70b-instruct", "meta/llama-3.1-70b-instruct"] if m and not m.startswith("gemini-")]
        return await _call_openai_compat_json(
            prompt, api_key, "https://integrate.api.nvidia.com/v1/chat/completions", list(dict.fromkeys(models))[:5], temperature
        )
    if active_provider == "groq":
        discovered = await _discover_openai_models("https://api.groq.com/openai/v1/chat/completions", api_key)
        if clean_model.startswith("gemini-") or clean_model == "qwen-qwq-32b":
            clean_model = ""
        models = [m for m in [clean_model, *discovered, "llama-3.3-70b-versatile", "llama-3.1-8b-instant"] if m]
        return await _call_openai_compat_json(
            prompt, api_key, "https://api.groq.com/openai/v1/chat/completions", list(dict.fromkeys(models))[:5], temperature
        )
    if active_provider == "openrouter":
        models = [m for m in [clean_model, "meta-llama/llama-3.3-70b-instruct:free", "google/gemini-2.5-flash"] if m]
        return await _call_openai_compat_json(
            prompt, api_key, "https://openrouter.ai/api/v1/chat/completions", models, temperature
        )
    if active_provider == "openai":
        models = [m for m in [clean_model, "gpt-4o-mini", "gpt-4.1-mini"] if m]
        return await _call_openai_compat_json(
            prompt, api_key, "https://api.openai.com/v1/chat/completions", models, temperature
        )

    clean_model = clean_model or "gemini-3.5-flash-lite"
    if clean_model in ("gemini-3.8-pro", "gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"):
        clean_model = "gemini-3.5-flash-lite"
    candidate_models: List[str] = []
    for m in [clean_model, "gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.8-flash", "gemini-3-flash-preview"]:
        if m and m not in candidate_models:
            candidate_models.append(m)
    candidate_models = candidate_models[:5]

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": 4096,
            "responseMimeType": "application/json",
        },
    }

    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key.strip(),
    }

    errors: List[str] = []
    async with httpx.AsyncClient(timeout=28.0) as client:
        for model in candidate_models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            for attempt in range(2):
                try:
                    resp = await client.post(url, headers=headers, json=payload)
                    if resp.status_code == 200:
                        data = resp.json()
                        candidates = data.get("candidates", [])
                        if candidates:
                            parts = candidates[0].get("content", {}).get("parts", [])
                            raw = "".join(p.get("text", "") for p in parts)
                            if raw.strip():
                                return _extract_json(raw)
                    elif resp.status_code == 503 and attempt == 0:
                        errors.append(f"{model}: HTTP 503")
                        await asyncio.sleep(1.2)
                        continue
                    elif resp.status_code in (429, 503):
                        errors.append(f"{model}: HTTP {resp.status_code}")
                        break
                    else:
                        errors.append(f"{model}: HTTP {resp.status_code} {resp.text[:140]}")
                        break
                except Exception as exc:
                    errors.append(f"{model}: {str(exc)[:100]}")
                    break
    raise RuntimeError("Gemini API hatası: " + " | ".join(errors[-3:]))


def _load_pdf_context(
    doc_id: Optional[str],
    target_kb: Optional[str] = None,
    target_domain: Optional[str] = None,
    user_id: str = "",
) -> str:
    if not doc_id:
        return ""
    try:
        doc = get_document_by_id(doc_id, user_id)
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
    custom_topic: str = "",
    doc_id: Optional[str] = None,
    language: str = "de",
    api_key: str = "",
    model_name: str = "gemini-3.8-flash",
    provider: Optional[str] = None,
    user_id: str = "",
    doc_ids: Optional[list] = None,
) -> Dict[str, Any]:
    if not api_key or len(api_key.strip()) < 10:
        raise HTTPException(status_code=503, detail="AI API anahtarı tanımlı değil.")

    pdf_ctx, refs = build_exam_sources(doc_ids or ([doc_id] if doc_id else []), user_id, [focus_kb] if focus_kb and focus_kb != "ALL" else ["KB1","KB2","KB5","KB6","KB8"], custom_topic)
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

Erstelle dazu genau 5 bis 6 prägnante LEITFRAGEN / IMPULSFRAGEN über die 5 Kompetenzbereiche (KB1, KB2, KB5, KB6, KB8 — jede Frage mit eigener eindeutiger "id" wie "q1", "q2", ... und kompakter Musterlösung in maximal 2 Sätzen).

{focus_note}
{f"GEWÜNSCHTES FALLTHEMA / EINGRIFF (STRENG BEACHTEN): {custom_topic}" if custom_topic.strip() else "Wähle einen abwechslungsreichen, zufälligen ATA-Prüfungsfall (z.B. Viszeral, Gefäß, Ortho, Gyn/Sectio, HNO oder Ambulant)."}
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

    prompt += "\n" + variation_instruction()
    try:
        res = await _call_gemini_json(prompt, api_key=api_key, model_name=model_name, temperature=0.85, provider=provider)
        res["case_id"] = res.get("case_id") or f"oral-{uuid.uuid4().hex[:8]}"
        res["language"] = language
        res["source_refs"] = refs
        res["is_mock"] = False
        res["provider"] = _detect_provider(api_key, provider)
        return res
    except Exception as exc:
        raise HTTPException(status_code=502, detail="AI sağlayıcısı yanıt veremedi. Kota ve model ayarlarını kontrol edin.") from exc


async def evaluate_oral_exam(
    case_data: Dict[str, Any],
    user_answers: Dict[str, str],
    user_summary: str = "",
    language: str = "de",
    api_key: str = "",
    model_name: str = "gemini-3.8-flash",
    provider: Optional[str] = None,
) -> Dict[str, Any]:
    if not api_key or len(api_key.strip()) < 10:
        raise EvaluationUnavailable("Değerlendirme için geçerli bir API anahtarı gerekiyor.")
    if not case_data.get("questions"):
        raise EvaluationUnavailable("Değerlendirilecek soru bulunamadı.")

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
Bewerte sowohl die einleitende FALLVORSTELLUNG (Fallzusammenfassung zu Prüfungsbeginn) als auch die Antworten auf die Leitfragen zum Fallbeispiel "{case_data.get('title', '')}".

Fallvignette (Referenz):
{case_data.get('patient_vignette', '')}

Einleitende Fallvorstellung des Prüflings:
{user_summary.strip() if user_summary and user_summary.strip() else "(Keine Fallvorstellung eingegeben)"}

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
  "summary_evaluation": {{
    "score_percent": 80,
    "feedback": "Bewertung der einleitenden Fallvorstellung (Vollständigkeit: Patient, Risiken, Sicherheit, Team, Hygiene)",
    "model_summary": "Kurze, musterhafte Fallvorstellung auf Deutsch/Türkisch als Vorbild"
  }},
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
        res = await _call_gemini_json(prompt, api_key=api_key, model_name=model_name, temperature=0.25, provider=provider)
        return _validated_grade(res)
    except EvaluationUnavailable:
        raise
    except Exception:
        raise EvaluationUnavailable("Sözlü değerlendirme başarısız oldu. Lütfen sağlayıcı ayarlarını kontrol edip tekrar deneyin.") from None


# ==============================================================================
# 2. PRAKTISCHE PRÜFUNG (PRATİK SINAV) - 4 CERRAHİ ALAN & 4 AŞAMA
# ==============================================================================

async def generate_practical_scenario(
    domain_id: str,
    urgency: str = "elective",
    custom_topic: str = "",
    doc_id: Optional[str] = None,
    language: str = "de",
    api_key: str = "",
    model_name: str = "gemini-3.8-flash",
    provider: Optional[str] = None,
    user_id: str = "",
    doc_ids: Optional[list] = None,
) -> Dict[str, Any]:
    domain = next((d for d in PRACTICAL_DOMAINS if d["id"] == domain_id), PRACTICAL_DOMAINS[0])
    if not api_key or len(api_key.strip()) < 10:
        raise HTTPException(status_code=503, detail="AI API anahtarı tanımlı değil.")

    pdf_ctx, refs = build_exam_sources(doc_ids or ([doc_id] if doc_id else []), user_id, [domain_id], custom_topic)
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

Fachbereich: {domain['title_de']} (typische Eingriffe: {', '.join(domain['typical_ops'])}).
{f"Konkret gewünschter Eingriff / Fokus: {custom_topic}" if custom_topic.strip() else ""}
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

    prompt += "\n" + variation_instruction()
    try:
        res = await _call_gemini_json(prompt, api_key=api_key, model_name=model_name, temperature=0.85, provider=provider)
        res["scenario_id"] = res.get("scenario_id") or f"prac-{uuid.uuid4().hex[:8]}"
        res["domain_id"] = domain["id"]
        res["language"] = language
        res["source_refs"] = refs
        res["is_mock"] = False
        res["provider"] = _detect_provider(api_key, provider)
        return res
    except Exception as exc:
        raise HTTPException(status_code=502, detail="AI sağlayıcısı yanıt veremedi. Kota ve model ayarlarını kontrol edin.") from exc


async def evaluate_practical_exam(
    scenario_data: Dict[str, Any],
    user_actions: Dict[str, str],
    language: str = "de",
    api_key: str = "",
    model_name: str = "gemini-3.8-flash",
    provider: Optional[str] = None,
) -> Dict[str, Any]:
    if not api_key or len(api_key.strip()) < 10:
        raise EvaluationUnavailable("Değerlendirme için geçerli bir API anahtarı gerekiyor.")
    if not scenario_data.get("phases"):
        raise EvaluationUnavailable("Değerlendirilecek aşama bulunamadı.")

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
        res = await _call_gemini_json(prompt, api_key=api_key, model_name=model_name, temperature=0.25, provider=provider)
        return _validated_grade(res)
    except EvaluationUnavailable:
        raise
    except Exception:
        raise EvaluationUnavailable("Pratik değerlendirme başarısız oldu. Lütfen sağlayıcı ayarlarını kontrol edip tekrar deneyin.") from None


# ==============================================================================
# MOCK FALLBACKS (API KEY OLMADAN DA ÇALIŞIR)
# ==============================================================================

def _mock_oral_case(focus_kb: Optional[str] = None, custom_topic: str = "", language: str = "de") -> Dict[str, Any]:
    is_de = language == "de"
    topic_l = (custom_topic or "").lower()

    pool = [
        {
            "key": "knie",
            "title_de": "Knie-TEP mit RSI, Seiten-Diskrepanz, Teamkonflikt & Hygieneverstoß",
            "title_tr": "Knie-TEP Vakası: RSI, Taraf Tutarsızlığı, Ekip Çatışması & Hijyen İhlali",
            "setting_de": "Zentral-OP / Orthopädie",
            "setting_tr": "Merkez Ameliyathane / Ortopedi",
            "vitals": "RR 148/86 mmHg, HF 84/min, SpO2 97% (Raumluft), ASA III, Mallampati II, Hb 12,1 g/dl, K+ 4,2 mmol/l, Kreatinin 0,9 mg/dl.",
            "vignette_de": (
                "Frau Ingrid B., 72 Jahre alt, 76 kg, wird zur Implantation einer Knie-Endoprothese (Knie-TEP) aufgenommen. Sie ist grundsätzlich nüchtern, wirkt jedoch sehr nervös und angespannt. In ihrer Akte ist dokumentiert, dass sie unter chronischem Sodbrennen (Reflux) leidet und am Morgen der Operation noch einen Schluck Wasser zur Tabletteneinnahme getrunken hat. Aufgrund des erhöhten Aspirationsrisikos entscheidet sich der Anästhesist für eine Allgemeinanästhesie mit Rapid Sequence Induction (RSI).\n\n"
                "Da momentan kein Einleitungsraum zur Verfügung steht, muss die Narkose direkt im OP-Saal eingeleitet werden. Die ATA begleitet Frau B. daher direkt in den Saal, überprüft das Narkosegerät nach DGAI-Standard, bereitet die Materialien für die Narkoseeinleitung sowie die Intubation vor und schließt die Patientin an das Standardmonitoring (EKG, NIBP, SpO2) an.\n\n"
                "Während der Vorbereitung bemerkt die ATA, dass auf dem OP-Plan ‚linkes Knie‘ vermerkt ist, auf dem schriftlichen Aufklärungsbogen jedoch ‚rechtes Knie‘ steht. Auf ruhige Nachfrage bestätigt Frau B. eindeutig, dass das linke Knie operiert werden soll.\n\n"
                "In der Vorbereitungsphase entsteht zudem ein Konflikt zwischen der ATA und der OTA: Aufgrund von Personalmangel sind beide unter hohem Zeitdruck. Die OTA erwartet sofortige Hilfe beim Aufbau des sterilen Instrumententisches, während die ATA zeitgleich die RSI-Einleitung vorbereiten und die Atemwegssicherung kontrollieren muss.\n\n"
                "Zusätzlich beobachtet die ATA, dass ein Mitarbeiter nach dem Betreten des OP-Saals Materialien anfasst, ohne zuvor eine hygienische Händedesinfektion durchgeführt zu haben. Im anschließenden Gespräch erfährt sie, dass vor wenigen Wochen ein Mitarbeiter fristlos gekündigt wurde, weil er wiederholt Hygieneregeln missachtet und trotz mehrfacher Abmahnungen keine Einsicht gezeigt hatte."
            ),
            "vignette_tr": (
                "72 yaşındaki kadın hasta (76 kg), diz protezi implantasyonu (Knie-TEP) ameliyatı için ameliyathaneye alınmıştır. Temel açlık süresi tam olmakla birlikte hasta oldukça gergin ve endişelidir. Dosyasında kronik reflü (mide yanması) öyküsü bulunduğu ve operasyon sabahı ilacıyla birlikte bir yudum su içtiği kayıtlıdır. Artmış aspirasyon riski nedeniyle anestezi uzmanı Rapid Sequence Induction (RSI) ile genel anestezi uygulanmasına karar verir.\n\n"
                "O sırada indüksiyon odası dolu olduğundan anestezi indüksiyonunun doğrudan ameliyat salonunda (OP-Saal) yapılması gerekmektedir. ATA hastayı salona alır, anestezi cihazını DGAI standardına göre kontrol eder, indüksiyon ve entübasyon malzemelerini hazırlar ve hastayı standart monitörizasyona (EKG, NIBP, SpO2) bağlar.\n\n"
                "Hazırlık sırasında ATA, ameliyat listesinde 'sol diz' yazdığını, ancak yazılı aydınlatılmış onam formunda 'sağ diz' işaretlendiğini fark eder. Hastaya sakin bir şekilde sorulduğunda hasta sol dizinden ameliyat olacağını net biçimde doğrular.\n\n"
                "Aynı hazırlık sürecinde personel yetersizliği nedeniyle ATA ile OTA arasında gerilim yaşanır: OTA steril masanın kurulumu için acil destek beklerken, ATA eş zamanlı olarak RSI indüksiyonunu ve havayolu güvenliği malzemelerini hazırlamak zorundadır.\n\n"
                "Buna ek olarak ATA, salona giren bir personelin hijyenik el dezenfeksiyonu yapmadan malzemelere dokunduğunu gözlemler. Sonrasındaki konuşmada, birkaç hafta önce hijyen kurallarını tekrar tekrar ihlal eden ve uyarılara (Abmahnung) rağmen tutumunu değiştirmeyen bir çalışanın iş akdinin derhal (fristlos) feshedildiğini öğrenir."
            ),
        },
        {
            "key": "chole",
            "title_de": "Laparoskopische Cholezystektomie: KHK, Penicillin-Allergie & AEMP-Konflikt",
            "title_tr": "Laparoskopik Kolesistektomi: KAH, Penisilin Alerjisi & AEMP/Hijyen Sorunu",
            "setting_de": "Zentral-OP / Viszeralchirurgie",
            "setting_tr": "Merkez Ameliyathane / Viseral Cerrahi",
            "vitals": "RR 142/84 mmHg, HF 76/min, SpO2 97% (Raumluft), ASA III, Mallampati II, Hb 12,4 g/dl, K+ 4,3 mmol/l.",
            "vignette_de": (
                "Herr M., 64 Jahre, 86 kg, ist zur elektiven laparoskopischen Cholezystektomie eingeplant. Vorerkrankungen: KHK (Stent vor 2 Jahren, ASS 100 mg weitergeführt), arterielle Hypertonie und Typ-2-Diabetes. Eine bekannte Penicillin-Allergie (Exanthem) ist in der Akte dokumentiert. Der Patient ist seit 6 Stunden nüchtern und wirkt wegen früherer Narkoseübelkeit (PONV) besorgt.\n\n"
                "Im Einleitungsraum bereitet die ATA eine balancierte Allgemeinanästhesie mit endotrachealer Intubation vor (notwendig wegen des CO2-Pneumoperitoneums) sowie eine PONV-Prophylaxe nach Rücksprache mit dem Anästhesisten.\n\n"
                "Beim Abgleich der Unterlagen fällt auf, dass das chirurgische Antibiotikum (Cefazolin) bereits angefordert wurde, obwohl die Penicillin-Allergie eine Rücksprache wegen möglicher Kreuzreaktion bzw. Alternativgabe erfordert. Zudem fehlt im Narkoseprotokoll noch die BtM-Gegenzeichnung.\n\n"
                "Währenddessen bittet eine neue Auszubildende um Unterstützung, da sie unsicher ist, ob ein benutztes Videolaryngoskop-Spatelblatt nach dem Eingriff einfach im Einleitungsraum desinfiziert oder an die AEMP/ZSVA weitergeleitet werden muss.\n\n"
                "Im OP-Verlauf entsteht nach Anlage des Pneumoperitoneums ein Anstieg des Beatmungsdrucks und der etCO2-Werte, was eine rasche Kommunikation zwischen ATA, Anästhesist und Operateur erfordert."
            ),
            "vignette_tr": (
                "64 yaşında erkek hasta (86 kg) elektif laparoskopik kolesistektomi için planlanmıştır. Özgeçmişinde KAH (2 yıl önce stent, ASA 100 mg devam), hipertansiyon ve Tip-2 diyabet vardır. Dosyasında bilinen penisilin alerjisi kayıtlıdır. Hasta 6 saattir açtır ve önceki ameliyatından kalan bulantı-kusma (PONV) deneyimi nedeniyle endişelidir.\n\n"
                "İndüksiyon odasında ATA, CO2 pnömoperitonyumu nedeniyle endotrakeal entübasyonlu (ITN) dengeli genel anestezi ve anestezi uzmanı onayıyla PONV profilaksisi hazırlar.\n\n"
                "Belgeler kontrol edilirken penisilin alerjisine rağmen cerrahi profilakside sefazolin istendiği fark edilir ve alternatif antibiyotik için hekimle teyit gerekir. Ayrıca BtM (narkotik) defterinde ikinci imza eksiktir.\n\n"
                "Bu sırada yeni başlayan bir öğrenci, kullanılan video laringoskop bıçağının odada silinip silinmeyeceğini yoksa AEMP/ZSVA'ya mı gönderileceğini sorar.\n\n"
                "Operasyon sırasında pnömoperitonyum oluşturulunca tepe hava yolu basıncı ve etCO2 yükselir; ATA, anestezi uzmanı ve cerrah arasında hızlı koordinasyon gerekir."
            ),
        },
        {
            "key": "sectio",
            "title_de": "Notsectio bei Präeklampsie: Vena-Cava-Syndrom, Datenschutz & Notfall-RSI",
            "title_tr": "Preeklampside Acil Sezaryen: Vena-Cava Sendromu, Gizlilik & Acil RSI",
            "setting_de": "Kreißsaal-OP / Gynäkologie & Geburtshilfe",
            "setting_tr": "Doğumhane Ameliyathanesi / Jinekoloji",
            "vitals": "RR 168/102 mmHg, HF 108/min, SpO2 98%, SSW 37+2, ASA IIIE, Thrombozyten 92.000/µl.",
            "vignette_de": (
                "Frau S., 31 Jahre, 37+2 SSW, wird mit schwerer Präeklampsie und akuter fetaler Bradykardie zur Notsectio in den Kreißsaal-OP gebracht. Sie ist nicht nüchtern und leidet unter starker Atemnot und Angst. Da die Thrombozyten bei 92.000/µl liegen und höchste Dringlichkeit besteht, entscheidet sich das Team gegen eine Spinalanästhesie und für eine Notfall-RSI.\n\n"
                "Die ATA lagert die Patientin umgehend in 15°-Linksseitenlage zur Vermeidung des Vena-Cava-Kompressionssyndroms, bereitet zwei großlumige Zugänge sowie das Notfall-Intubationsbesteck (inkl. kleinem Tubus ID 6,5–7,0 wegen Schleimhautödem) vor.\n\n"
                "Vor der Tür des OP-Bereichs wartet der Ehemann und fragt lautstark eine vorbeilaufende Mitarbeiterin nach den genauen Laborwerten und der Diagnose. Diese möchte am Telefon einem Bekannten Auskunft geben, was die ATA unterbindet (§ 203 StGB Schweigepflicht).\n\n"
                "Bei der Vorbereitung sticht sich ein Kollege versehentlich an einer benutzten Kanüle (Nadelstichverletzung), arbeitet aber aus Zeitdruck zunächst weiter, ohne die Verletzung zu melden.\n\n"
                "Nach Abnabelung des Kindes sinkt der Blutdruck der Mutter plötzlich auf 82/48 mmHg ab; eine sofortige Volumentherapie, Vasopressor-Gabe und Uterotonika-Vorbereitung sind erforderlich."
            ),
            "vignette_tr": (
                "31 yaşında, 37+2 haftalık gebe hasta ağır preeklampsi ve fetal bradikardi nedeniyle acil sezaryen (Notsectio) için doğumhane ameliyathanesine alınır. Hasta aç değildir, nefes darlığı ve yoğun panik içindedir. Trombosit değeri 92.000/µl olduğu ve aciliyet bulunduğu için spinal anestezi yerine acil RSI genel anesteziye karar verilir.\n\n"
                "ATA hastayı derhal Vena-Cava kompresyon sendromunu önlemek için 15° sol yan pozisyona alır, iki geniş damar yolu ve ödem ihtimaline karşı küçük boy tüplü (6,5–7,0) acil entübasyon setini hazırlar.\n\n"
                "Kapı önünde bekleyen hasta yakını, geçen bir personelden laboratuvar değerlerini ve tanıyı sorar; personel telefonda bilgi paylaşmak üzereyken ATA gizlilik yükümlülüğünü (§ 203 StGB Schweigepflicht) hatırlatarak durdurur.\n\n"
                "Hazırlık sırasında bir ekip arkadaşı kullanılmış iğneyle elini yaralar (Nadelstichverletzung) ancak zaman baskısı nedeniyle bildirim yapmadan çalışmaya devam etmek ister.\n\n"
                "Bebek doğurtulduktan hemen sonra annenin tansiyonu 82/48 mmHg'ya düşer; hızlı sıvı, vazopressör ve uterotonik hazırlığı gerekir."
            ),
        },
        {
            "key": "ambulant",
            "title_de": "Ambulante Leistenhernie: LMA, Entlassungskriterien & Patientenkommunikation",
            "title_tr": "Günübirlik Kasık Fıtığı: LMA, Taburculuk Kriterleri & Hasta İletişimi",
            "setting_de": "Ambulantes OP-Zentrum / Tagesklinik",
            "setting_tr": "Günübirlik Cerrahi Merkezi",
            "vitals": "RR 126/76 mmHg, HF 68/min, SpO2 99%, ASA I, 34 Jahre, 74 kg.",
            "vignette_de": (
                "Herr T., 34 Jahre, ASA I, wird ambulant zur Leistenhernien-Operation aufgenommen. Er ist seit 6 Stunden nüchtern, hat keine Vorerkrankungen und soll eine TIVA mit Propofol/Remifentanil über eine Larynxmaske (LMA) erhalten. Nach der OP möchte er möglichst schnell wieder allein mit dem Auto nach Hause fahren.\n\n"
                "Die ATA prüft das Narkosegerät im ambulanten OP-Zentrum, bereitet die TIVA-Spritzenpumpen nach dem 4-Augen-Prinzip vor und legt eine geeignete Larynxmaske (Größe 4/5) bereit.\n\n"
                "Im Aufklärungsgespräch zeigt sich, dass Herr T. nicht verstanden hat, warum er nach einer ambulanten Narkose 24 Stunden lang nicht aktiv am Straßenverkehr teilnehmen darf und eine Begleitperson benötigt.\n\n"
                "Im Aufwachraum tritt nach dem Erwachen leichtes Kältezittern (Shivering) auf; gleichzeitig ist die Dokumentation der Entlassungskriterien (PADSS / Aldrete) sicherzustellen.\n\n"
                "Bei der Flächendesinfektion zwischen zwei kurzen ambulanten Eingriffen möchte eine Hilfskraft den OP-Tisch bereits nach 10 Sekunden wieder abdecken, bevor die vorgeschriebene Einwirkzeit des Desinfektionsmittels abgelaufen ist."
            ),
            "vignette_tr": (
                "34 yaşında, ASA I erkek hasta günübirlik kasık fıtığı operasyonu için kabul edilir. 6 saattir açtır, ek hastalığı yoktur ve Laringeal Maske (LMA) ile Propofol/Remifentanil TIVA planlanmaktadır. Hasta ameliyattan hemen sonra kendi aracıyla eve dönmek istediğini söyler.\n\n"
                "ATA günübirlik merkezdeki anestezi cihazını kontrol eder, TIVA infüzyon pompalarını 4 göz prensibiyle hazırlar ve uygun boy LMA (4/5) hazır tutar.\n\n"
                "Görüşmede hastanın günübirlik anestezi sonrası 24 saat boyunca araç kullanamayacağını ve refakatçiye ihtiyacı olduğunu tam kavramadığı anlaşılır.\n\n"
                "Derlenme odasında (AWR) hastada hafif titreme (Shivering) gelişir; ayrıca taburculuk kriterlerinin (PADSS / Aldrete) eksiksiz belgelenmesi gerekir.\n\n"
                "İki günübirlik vaka arasındaki yüzey dezenfeksiyonunda bir yardımcı personel, dezenfektanın etki süresi dolmadan 10. saniyede masayı örtmek ister."
            ),
        },
    ]

    chosen = None
    if topic_l:
        for item in pool:
            if item["key"] in topic_l or ("gyn" in topic_l and item["key"] == "sectio") or ("hernie" in topic_l and item["key"] == "ambulant"):
                chosen = item
                break
    if chosen is None:
        chosen = random.choice(pool)

    return {
        "case_id": f"oral-mock-{chosen['key']}-{uuid.uuid4().hex[:6]}",
        "language": language,
        "is_mock": True,
        "title": chosen["title_de"] if is_de else chosen["title_tr"],
        "setting": chosen["setting_de"] if is_de else chosen["setting_tr"],
        "patient_vignette": chosen["vignette_de"] if is_de else chosen["vignette_tr"],
        "vitals_and_labs": chosen["vitals"],
        "prep_checklist": [
            "Intubationsmaterialien (ohne Medikamente) & schwieriger Atemweg (KB 1 / KB 2)" if is_de else "Entübasyon malzemeleri (ilaçsız) ve zor havayolu hazırlığı (KB 1 / KB 2)",
            "Patientensicherheit & Verwechslungsprävention / WHO Team Time-Out (KB 1 / KB 5)" if is_de else "Hasta güvenliği ve taraf karışıklığını önleme / WHO Team Time-Out (KB 1 / KB 5)",
            "Arbeitsrecht (Pflichten & ordentliche vs. außerordentliche Kündigung) (KB 5)" if is_de else "İş hukuku (işveren/çalışan yükümlülükleri & fesih türleri) (KB 5)",
            "ATA-OTA Konfliktmanagement & WHO 5 Momente der Händehygiene (KB 6 / KB 8)" if is_de else "ATA-OTA ekip çatışması ve WHO 5 an el hijyeni (KB 6 / KB 8)",
        ],
        "questions": [
            {
                "id": "q1",
                "kb_id": "KB1",
                "kb_label": "KB 1 – Strukturieren, Planen & Ausführen (200 Std.)",
                "question": (
                    "Welche Materialien (ohne Medikamente) benötigen Sie für die orale Intubation und welche Aufgabe haben sie? Nennen Sie zudem vier Intubationshilfen bei schwierigem Atemweg."
                    if is_de
                    else "Oral entübasyon için (ilaçlar hariç) hangi malzemelere ihtiyaç vardır ve görevleri nelerdir? Zor havayolu durumunda kullanılacak 4 entübasyon yardımcısını açıklayın."
                ),
                "hints": ["Laryngoskop, Endotrachealtubus, Führungsstab, Blockerspritze, Absaugung", "Videolaryngoskop, Bougie, McCoy, Larynxmaske/Fastrach"],
                "model_answer": (
                    "Materialien: Laryngoskop mit passendem Spatel (z.B. Macintosh 3), Endotrachealtubus (Blockung vorab geprüft) + Ersatzgröße, Führungsstab, 10-ml-Blockerspritze, Stethoskop + Kapnographie, Fixiermaterial, funktionstüchtige Absaugung mit Yankauer, Beatmungsbeutel/Maske. Hilfen bei schwierigem Atemweg: 1. Videolaryngoskop, 2. Einführhilfe/Bougie (Eschmann-Stab), 3. McCoy-Spatel oder andere Spatelgröße, 4. Supraglottische Atemwegshilfe (Larynxmaske/Larynxtubus) bzw. Fiberoptik."
                    if is_de
                    else "Malzemeler: Laringoskop ve uygun blade, endotrakeal tüp (kafı test edilmiş) + yedek boy, stile, 10 ml kaf enjektörü, stetoskop + kapnografi, tespit bandı, çalışır aspiratör (Yankauer), ambu + maske. Zor havayolu yardımcıları: 1. Video laringoskop, 2. Bougie (kılavuz), 3. McCoy veya farklı boy blade, 4. Supraglottik havayolu (LMA/laringeal tüp) veya fiberoptik."
                ),
            },
            {
                "id": "q2",
                "kb_id": "KB1",
                "kb_label": "KB 1 – Patientensicherheit & Ablauf",
                "question": (
                    "Im Fallbeispiel wäre es beinahe zu einer Verwechslung der Operationsseite gekommen. Welche konkreten Maßnahmen erhöhen die Patientensicherheit im OP?"
                    if is_de
                    else "Vakada neredeyse yanlış taraf cerrahisi yaşanacaktı. Ameliyathanede hasta güvenliğini artıran somut önlemler nelerdir?"
                ),
                "hints": ["WHO-Checkliste (Sign-In / Team Time-Out)", "Seitenmarkierung", "Patientenarmband & Aktenabgleich"],
                "model_answer": (
                    "Konsequente Anwendung der WHO-OP-Checkliste (Sign-In, Team Time-Out vor Schnitt, Sign-Out), eindeutige Patientenidentifikation über Armband + aktive Befragung, präoperative Seitenmarkierung durch den Operateur am wachen Patienten, Abgleich von OP-Plan und Aufklärungsbogen (bei Diskrepanz sofortiger Stopp bis zur Klärung durch Operateur)."
                    if is_de
                    else "WHO ameliyat güvenlik kontrol listesinin (Sign-In, kesi öncesi Team Time-Out, Sign-Out) eksiksiz uygulanması, bileklik ve sözlü doğrulama, hasta uyanıkken cerrah tarafından taraf işaretlemesi, OP planı ile onam formunun çapraz kontrolü (uyumsuzlukta cerrah netleştirene kadar durdurma)."
                ),
            },
            {
                "id": "q3",
                "kb_id": "KB2",
                "kb_label": "KB 2 – Diagnostik, Therapie & Pharmakologie (100 Std.)",
                "question": (
                    "Warum wird hier eine RSI durchgeführt und wie läuft sie ab? Erklären Sie außerdem das Prinzip der balancierten Anästhesie und nennen Sie die typischen Medikamentengruppen."
                    if is_de
                    else "Bu hastada neden RSI uygulanıyor ve adımları nelerdir? Ayrıca dengeli anestezi (balancierte Anästhesie) prensibini ve kullanılan ilaç gruplarını açıklayın."
                ),
                "hints": ["Aspirationsschutz (Reflux)", "Präoxygenierung, keine Zwischenbeatmung, Rocuronium/Succinylcholin", "Hypnotikum + Opioid + Relaxanz + Inhalationsanästhetikum"],
                "model_answer": (
                    "RSI wegen erhöhtem Aspirationsrisiko (Reflux + Flüssigkeit am Morgen): 3-5 Min. Präoxygenierung (FiO2 1,0), zügige Gabe von Hypnotikum (Propofol) + schnellem Relaxanz (Rocuronium 1,0–1,2 mg/kg oder Succinylcholin) + Opioid, Verzicht auf Maskenzwischenbeatmung, zügige Intubation unter Absaugbereitschaft. Balancierte Anästhesie: Kombination aus intravenösem Opioid (z.B. Sufentanil/Fentanyl), volatilem Anästhetikum (z.B. Sevofluran/Desfluran) zur Hypnose und Muskelrelaxanz (z.B. Rocuronium) zur optimalen Steuerbarkeit."
                    if is_de
                    else "RSI nedeni: Reflü ve sabah su alımı nedeniyle aspirasyon riski. Adımlar: 3-5 dk %100 O2 preoksijenasyon, hızlı hipnotik (Propofol) + hızlı kas gevşetici (Rocuronium 1.0-1.2 mg/kg veya Süksinilkolin) + opioid, ara maske ventilasyonu yapmadan aspiratör hazır şekilde hızlı entübasyon. Dengeli anestezi: İntravenöz opioid (Sufentanil/Fentanil) + volatil anestezik (Sevofluran/Desfluran) + kas gevşetici (Rocuronium) kombinasyonu."
                ),
            },
            {
                "id": "q4",
                "kb_id": "KB5",
                "kb_label": "KB 5 – Rechtliche Vorgaben & Arbeitsrecht (50 Std.)",
                "question": (
                    "Beschreiben Sie die wichtigsten Pflichten von Arbeitgeber und Arbeitnehmer im Arbeitsverhältnis und erklären Sie den Unterschied zwischen ordentlicher und außerordentlicher (fristloser) Kündigung."
                    if is_de
                    else "İş ilişkisinde işveren ve çalışanın temel yükümlülüklerini açıklayın; olağan (ordentliche) ve olağanüstü/derhal (außerordentliche/fristlose) fesih arasındaki farkı belirtin."
                ),
                "hints": ["Arbeitspflicht, Treuepflicht / Fürsorgepflicht, Vergütung", "Kündigungsfrist vs. wichtiger Grund (§ 626 BGB), Abmahnung"],
                "model_answer": (
                    "Arbeitnehmerpflichten: Arbeitspflicht, Gehorsams-/Weisungsfolgepflicht, Verschwiegenheit, Einhaltung von Hygiene- und Arbeitsschutzregeln. Arbeitgeberpflichten: Vergütungspflicht, Fürsorgepflicht (Schutz von Gesundheit/Sicherheit, Bereitstellung von Schutzkleidung). Ordentliche Kündigung: Einhaltung gesetzlicher/vertraglicher Kündigungsfristen. Außerordentliche (fristlose) Kündigung (§ 626 BGB): Beendigung ohne Frist aus wichtigem Grund (z.B. beharrliche Hygieneverstöße nach Abmahnung, Patientengefährdung)."
                    if is_de
                    else "Çalışan yükümlülükleri: İş görme, talimatlara uyma, sır saklama, hijyen ve iş güvenliği kurallarına uyma. İşveren yükümlülükleri: Ücret ödeme, gözetme/koruma borcu (koruyucu ekipman, iş sağlığı). Olağan fesih: Yasal/sözleşmesel ihbar sürelerine uyularak yapılır. Olağanüstü (derhal) fesih (§ 626 BGB): İhbar süresi olmadan haklı/ağır sebeple (örn. uyarılara rağmen ısrarlı hijyen ihlali, hasta güvenliğini tehlikeye atma) yapılır."
                ),
            },
            {
                "id": "q5",
                "kb_id": "KB6",
                "kb_label": "KB 6 – Kommunikation & Teamkonflikt (50 Std.)",
                "question": (
                    "Im Fallbeispiel entsteht ein Konflikt zwischen ATA und OTA. Beschreiben Sie Aufgaben und Erwartungen beider Berufsgruppen sowie typische Konfliktursachen im OP und Lösungsansätze."
                    if is_de
                    else "Vakada ATA ve OTA arasında bir çatışma yaşanıyor. İki meslek grubunun görev ve beklentilerini, ameliyathanedeki çatışma nedenlerini ve çözüm yollarını açıklayın."
                ),
                "hints": ["ATA: Patient & Narkose; OTA: Steriltisch & Instrumente", "Personalmangel, Zeitdruck, Rollenklärung, Ich-Botschaften"],
                "model_answer": (
                    "ATA fokussiert auf Patientensicherheit, Narkoseeinleitung, Monitoring und Atemweg; OTA auf sterile Tischvorbereitung, Instrumentarium und OP-Ablauf. Konfliktursachen: Personalmangel, Zeitdruck, fehlende Prioritätenabsprache, Missverständnisse über Zuständigkeiten. Lösung: Ruhige, sachliche Kommunikation (Ich-Botschaften), klare Priorisierung der Patientensicherheit, ggf. Hinzuziehen von Koordinator/Saalaufsicht."
                    if is_de
                    else "ATA hasta güvenliği, anestezi indüksiyonu, monitör ve havayoluna odaklanır; OTA steril masa, cerrahi aletler ve operasyon akışına odaklanır. Çatışma nedenleri: Personel eksikliği, zaman baskısı, görev belirsizliği. Çözüm: Sakin ve yapıcı iletişim (ben-dili), hasta güvenliğine göre önceliklendirme ve gerekirse sorumlu hemşire/koordinatör desteği."
                ),
            },
            {
                "id": "q6",
                "kb_id": "KB8",
                "kb_label": "KB 8 – Hygiene & Infektionsschutz (50 Std.)",
                "question": (
                    "Warum ist Hygiene im Krankenhaus so wichtig, welche Folgen hat mangelnde Hygiene und was sind die 4 wichtigsten Übertragungswege von Keimen?"
                    if is_de
                    else "Hastanede hijyen neden kritiktir, yetersiz hijyenin sonuçları nelerdir ve mikroorganizmaların 4 temel bulaşma yolu hangileridir?"
                ),
                "hints": ["Nosokomiale Infektionen, Sepsis, Kosten/Verweildauer", "Kontakt, Tröpfchen, Aerosol/Luft, Blut/Parenteral"],
                "model_answer": (
                    "Bedeutung: Schutz vor nosokomialen Infektionen (z.B. Wundinfektion, Pneumonie, Sepsis), Vermeidung von Morbidität, Mortalität und verlängerter Liegedauer. 4 Hauptübertragungswege: 1. Kontaktübertragung (direkt/indirekt über Hände/Flächen), 2. Tröpfchenübertragung, 3. Aerogene Übertragung (Aerosole), 4. Parenterale/Blut-Übertragung (z.B. Nadelstichverletzung)."
                    if is_de
                    else "Önemi: Nozokomiyal enfeksiyonları (yara enfeksiyonu, pnömoni, sepsis) önlemek, morbidite/mortalite ve yatış süresini azaltmak. 4 temel bulaşma yolu: 1. Temas (doğrudan/dolaylı el ve yüzeyler), 2. Damlacık, 3. Hava/Aerosol, 4. Parenteral/Kan yolu (örn. iğne batması)."
                ),
            },
            {
                "id": "q7",
                "kb_id": "KB8",
                "kb_label": "KB 8 – Händehygiene nach WHO (50 Std.)",
                "question": (
                    "Nennen Sie die 5 Momente der hygienischen Händedesinfektion nach WHO und die korrekte Einwirkzeit."
                    if is_de
                    else "WHO'ya göre hijyenik el dezenfeksiyonunun 5 anını (5 Momente) ve doğru etki süresini sayın."
                ),
                "hints": ["Vor/Nach Patientenkontakt", "Vor aseptischen Tätigkeiten", "Nach Kontakt mit infektiösem Material / Patientenumgebung"],
                "model_answer": (
                    "Die 5 Momente der WHO: 1. Vor Patientenkontakt, 2. Vor aseptischen Tätigkeiten (z.B. PVK, ZVK, Intubation), 3. Nach Kontakt mit potenziell infektiösem Material, 4. Nach Patientenkontakt, 5. Nach Kontakt mit der unmittelbaren Patientenumgebung. Einwirkzeit: i.d.R. 30 Sekunden mit ausreichend Alkoholpräparat."
                    if is_de
                    else "WHO 5 Anı: 1. Hasta temasından önce, 2. Aseptik işlemlerden önce (damar yolu, entübasyon vb.), 3. Enfeksiyöz materyal riski sonrası, 4. Hasta temasından sonra, 5. Hasta çevresiyle temastan sonra. Etki süresi: Yeterli miktarda alkol bazlı solüsyonla genellikle 30 saniye."
                ),
            },
        ],
    }


def _mock_evaluate_oral(
    case_data: Dict[str, Any],
    user_answers: Dict[str, str],
    user_summary: str = "",
    language: str = "de",
) -> Dict[str, Any]:
    questions = case_data.get("questions", [])
    kb_evals = []
    total_score = 0
    summary_text = (user_summary or "").strip()
    summary_pct = min(92, max(40, len(summary_text) // 2 + 42)) if summary_text else 20
    summary_eval = {
        "score_percent": summary_pct,
        "feedback": (
            "Strukturierte Fallvorstellung vorhanden; achte darauf Patientendaten, Risiken, Sicherheitsvorfall, Teamkonflikt und Hygiene in 4 klaren Sätzen zu nennen."
            if summary_text
            else "Keine einleitende Fallvorstellung eingegeben."
        )
        if language == "de"
        else (
            "Vaka özeti girilmiş; açılışta hasta bilgileri, anestezi riskleri, güvenlik olayı, ekip çatışması ve hijyen ihlalini 4 net başlıkta özetlemeye dikkat edin."
            if summary_text
            else "Başlangıç vaka özeti girilmedi."
        ),
        "model_summary": (
            "Es handelt sich um eine 72-jährige Patientin (ASA III) zur elektiven Knie-TEP mit Reflux und morgendlicher Flüssigkeitsaufnahme, weshalb eine RSI direkt im OP-Saal erfolgt. Kritisch sind eine Seiten-Diskrepanz zwischen OP-Plan und Aufklärung (linkes vs. rechtes Knie), ein Personalengpass-Konflikt zwischen ATA und OTA sowie ein beobachteter Händedesinfektionsverstoß."
            if language == "de"
            else "72 yaşında, ASA III kadın hasta; reflü ve sabah su alımı nedeniyle Knie-TEP ameliyatı için doğrudan salonda RSI planlanıyor. Kritik noktalar: OP planı ile onam formu arasındaki taraf tutarsızlığı (sol vs. sağ diz), personel eksikliğine bağlı ATA-OTA çatışması ve el hijyeni ihlali."
        ),
    }
    for i, q in enumerate(questions):
        qid = q.get("id") or f"q{i+1}"
        kb_id = q.get("kb_id", "")
        ans = ((user_answers or {}).get(qid) or (user_answers or {}).get(kb_id) or "").strip()
        length_score = min(92, max(35, len(ans) // 2 + 40)) if ans else 20
        grade = round(max(1.0, min(5.5, 5.5 - (length_score / 22.0))), 1)
        total_score += grade
        kb_evals.append({
            "id": qid,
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
        "summary_evaluation": summary_eval,
        "kb_evaluations": kb_evals,
        "strengths": ["Strukturierte Bearbeitung aller 5 Kompetenzbereiche" if language == "de" else "5 yetkinlik alanının tamamına yapılandırılmış yaklaşım"],
        "action_items": ["Musterlösungen mit eigenen Antworten abgleichen" if language == "de" else "Örnek çözümlerle kendi yanıtlarını karşılaştır"],
    }


def _mock_practical_scenario(domain: Dict[str, Any], urgency: str, language: str, custom_topic: str = "") -> Dict[str, Any]:
    is_de = language == "de"
    op_choice = custom_topic.strip() if custom_topic and custom_topic.strip() else random.choice(domain["typical_ops"])
    return {
        "scenario_id": f"prac-mock-{uuid.uuid4().hex[:6]}",
        "domain_id": domain["id"],
        "domain_title": domain["title_de"] if is_de else domain["title_tr"],
        "urgency": urgency,
        "language": language,
        "is_mock": True,
        "op_title": op_choice,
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
    model_name: str = "gemini-3.8-flash",
    provider: Optional[str] = None,
) -> Dict[str, Any]:
    if not case_data:
        return case_data
    is_mock_case = bool(case_data.get("is_mock")) or str(case_data.get("case_id", "")).startswith("oral-mock-")
    if is_mock_case or not api_key or len(api_key.strip()) < 10:
        if is_mock_case:
            cid = str(case_data.get("case_id", ""))
            hint_key = ""
            for k in ("knie", "chole", "sectio", "ambulant"):
                if f"-{k}-" in cid:
                    hint_key = k
                    break
            mock = _mock_oral_case(custom_topic=hint_key, language=target_language)
            mock["case_id"] = cid
            if case_data.get("ai_error"):
                mock["ai_error"] = case_data.get("ai_error")
            return mock
        res = dict(case_data)
        res["ai_error"] = "Gemini API key eksik olduğu için canlı çeviri yapılamadı."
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
        translated = await _call_gemini_json(prompt, api_key=api_key, model_name=model_name, temperature=0.2, provider=provider)
        translated["case_id"] = case_data.get("case_id", translated.get("case_id"))
        translated["language"] = target_language
        translated["is_mock"] = False
        return translated
    except Exception as exc:
        res = dict(case_data)
        res["ai_error"] = str(exc)
        return res


async def translate_practical_scenario(
    scenario_data: Dict[str, Any],
    target_language: str = "tr",
    api_key: str = "",
    model_name: str = "gemini-3.8-flash",
    provider: Optional[str] = None,
) -> Dict[str, Any]:
    if not scenario_data:
        return scenario_data
    is_mock_scen = bool(scenario_data.get("is_mock")) or str(scenario_data.get("scenario_id", "")).startswith("prac-mock-")
    if is_mock_scen or not api_key or len(api_key.strip()) < 10:
        if is_mock_scen:
            domain = next((d for d in PRACTICAL_DOMAINS if d["id"] == scenario_data.get("domain_id")), PRACTICAL_DOMAINS[0])
            mock = _mock_practical_scenario(domain, scenario_data.get("urgency", "elective"), target_language)
            mock["scenario_id"] = scenario_data.get("scenario_id")
            if scenario_data.get("ai_error"):
                mock["ai_error"] = scenario_data.get("ai_error")
            return mock
        res = dict(scenario_data)
        res["ai_error"] = "Gemini API key eksik olduğu için canlı çeviri yapılamadı."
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
        translated = await _call_gemini_json(prompt, api_key=api_key, model_name=model_name, temperature=0.2, provider=provider)
        translated["scenario_id"] = scenario_data.get("scenario_id", translated.get("scenario_id"))
        translated["domain_id"] = scenario_data.get("domain_id", translated.get("domain_id"))
        translated["urgency"] = scenario_data.get("urgency", translated.get("urgency"))
        translated["language"] = target_language
        translated["is_mock"] = False
        return translated
    except Exception as exc:
        res = dict(scenario_data)
        res["ai_error"] = str(exc)
        return res
