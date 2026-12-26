"""Vaka çevirisi. Model yalnızca numaralı metinleri çevirir; yapı ve kimlikler sunucuda kalır."""
import copy
import json
import re
from typing import Any, Callable, Dict, List, Optional, Tuple

from ai_client import AiError, call_ai_json
from kp_simulator import _extract_json

TARGETS = {
    "de": "professionelles medizinisches Deutsch (DGAI/RKI/ATA-OTA-APrV-Standard)",
    "tr": "Türkisch (flüssige medizinische Fachsprache)",
    "en": "Englisch (britische medizinische Fachsprache)",
    "fa": "Persisch (Farsi)",
    "ar": "Arabisch (modernes Hocharabisch)",
}
TEXT_KEYS = {
    "title", "setting", "patient_vignette", "vitals_and_labs", "prep_checklist", "kb_label", "question", "hints",
    "model_answer", "domain_title", "op_title", "patient_summary", "vitals_baseline", "situation_prompt",
    "critical_checkpoints", "model_action",
}
ROUNDS = 3
# Bozuk JSON'dan "3": "metin" çiftlerini kurtarır; metnin içindeki kaçışsız tırnağa ve yarım kalan sona dayanır.
_PAIR = re.compile(r'"(\d+)"\s*:\s*"(.*?)"\s*(?=,\s*"\d+"\s*:|,?\s*\}\s*(?:```)?\s*$)', re.S)

Slot = Tuple[Any, Any]


def _slots(node: Any, inside: bool = False) -> List[Slot]:
    """Çevrilecek metinlerin (kap, anahtar) konumları."""
    found: List[Slot] = []
    pairs = node.items() if isinstance(node, dict) else enumerate(node)
    for key, value in pairs:
        wanted = inside or key in TEXT_KEYS
        if isinstance(value, str):
            if wanted and value.strip():
                found.append((node, key))
        elif isinstance(value, list) and (wanted or key in ("questions", "phases")):
            found += _slots(value, wanted)
        elif isinstance(value, dict) and isinstance(node, list):
            found += _slots(value)
    return found


def _all_slots(node: Any) -> List[Slot]:
    """İç içe bütün metinler (anamnez analizi)."""
    found: List[Slot] = []
    for key, value in (node.items() if isinstance(node, dict) else enumerate(node)):
        if isinstance(value, (dict, list)):
            found += _all_slots(value)
        elif isinstance(value, str) and value.strip():
            found.append((node, key))
    return found


def feedback_slots(result: Any) -> List[Slot]:
    """Değerlendirmede çevrilecek metinler; örnek vaka sunumu Almanca kalır."""
    summary = result.get("summary_evaluation")
    groups = [result, *([summary] if summary else []), *result.get("kb_evaluations", []), *result.get("phase_evaluations", [])]
    found = [(g, k) for g in groups for k in ("overall_feedback", "feedback") if g.get(k)]
    return found + [(result[k], i) for k in ("strengths", "action_items", "safety_alerts") for i in range(len(result[k]))]


def _unescape(text: str) -> str:
    try:
        return json.loads(f'"{text}"', strict=False)
    except ValueError:
        return text.replace("\\n", "\n").replace('\\"', '"')


def read_numbered(raw: str) -> Dict[str, str]:
    try:
        data = _extract_json(raw)
    except ValueError:
        data = {number: _unescape(text) for number, text in _PAIR.findall(raw)}
    return {str(k): v.strip() for k, v in data.items() if isinstance(v, str) and v.strip()}


def _prompt(texts: Dict[str, str], language: str) -> str:
    return f"""Übersetze jeden Wert des folgenden JSON-Objekts vollständig ins Zielformat: {TARGETS[language]}.
- Es sind Texte eines ATA-Prüfungsfalls. Nichts kürzen, nichts ergänzen, Absätze (\\n) beibehalten.
- {"Alles auf Deutsch." if language == "de" else "Wichtige deutsche Prüfungsbegriffe dürfen in Klammern dahinter stehen."}
- Medikamentennamen, Einheiten und Messwerte unverändert lassen, Ziffern als 0-9 schreiben.
- Dieselben Nummern als Schlüssel verwenden. In den Texten keine doppelten Anführungszeichen benutzen.

{json.dumps(texts, ensure_ascii=False)}

Antworte AUSSCHLIESSLICH mit dem JSON-Objekt {{"0": "...", "1": "..."}}."""


async def translate_case(
    data: Dict[str, Any], language: str, api_key: str, model_name: str = "", provider: Optional[str] = None,
    find: Callable[[Any], List[Slot]] = _slots,
) -> Dict[str, Any]:
    """Çevrilmiş kopyayı döner. Eksik kalan metin olursa AiError yükseltir; yarı çevrilmiş vaka dönmez."""
    result = copy.deepcopy(data)
    result.pop("ai_error", None)
    slots = find(result)
    texts = {str(i): node[key] for i, (node, key) in enumerate(slots)}
    done: Dict[str, str] = {}
    unchanged: Dict[str, str] = {}
    for _ in range(ROUNDS):
        missing = {n: t for n, t in texts.items() if n not in done}
        if not missing:
            break
        try:
            answer = await call_ai_json(_prompt(missing, language), api_key, model_name, provider, parse=read_numbered)
        except AiError as exc:
            if exc.code != "bad_output":
                raise
            continue
        for number, text in answer.items():
            if number not in missing:
                continue
            # Uzun metin aynen döndüyse çevrilmemiştir; ölçüm satırı gibi kısa metinler aynı kalabilir.
            if len(text) > 60 and text == missing[number].strip():
                unchanged[number] = text
            else:
                done[number] = text
    if texts and (not done or any(n not in done and n not in unchanged for n in texts)):
        raise AiError("bad_output")
    for number, (node, key) in enumerate(slots):
        node[key] = done.get(str(number)) or unchanged[str(number)]
    result["language"] = language
    result["is_mock"] = False
    return result


async def translate_analysis(
    data: Dict[str, Any], language: str, api_key: str, model_name: str = "", provider: Optional[str] = None,
) -> Dict[str, Any]:
    source = {k: v for k, v in data.items() if k not in ("language", "is_mock")}
    return await translate_case(source, language, api_key, model_name, provider, find=_all_slots)
