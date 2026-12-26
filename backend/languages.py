"""Site dilleri. İngilizce, Farsça ve Arapça, Türkçe istemin sonuna eklenen kısa bir dil talimatıyla üretilir."""
import re
from typing import Any, Optional

# Türkçe ve Almanca dışındaki diller
EXTRA_NAMES = {"en": "Englisch", "fa": "Persisch (Farsi)", "ar": "Arabisch (modernes Hocharabisch)"}
_ENGLISH = re.compile(r"\b(?:the|what|which|with|and|is|are|of|for)\b", re.I)
_ARABIC = re.compile(r"[\u0600-\u06FF]")


def language_note(language: str, scope: str = "Alle Textfelder") -> str:
    """Yalnızca en/fa/ar için talimat döner; diğer dillerde istem değişmez."""
    name = EXTRA_NAMES.get((language or "").lower())
    if not name:
        return ""
    return (
        f"\n\nWICHTIGSTE SPRACHREGEL (geht allen anderen Sprachvorgaben vor): {scope} auf {name} schreiben, "
        "nicht auf Türkisch. Wichtige deutsche Prüfungs- und Fachbegriffe in Klammern dahinter angeben. "
        "JSON-Schlüssel, IDs und Medikamentennamen unverändert lassen, Ziffern als 0-9 schreiben.\n"
    )


def has_arabic_script(value: Any) -> bool:
    return bool(_ARABIC.search(str(value or "")))


def looks_english(value: Any) -> bool:
    """Türkçe ve Almancada bulunmayan sık İngilizce sözcüklere bakar."""
    return len({w.lower() for w in _ENGLISH.findall(str(value or ""))}) >= 2


def is_written_in(value: Any, language: str) -> bool:
    return looks_english(value) if language == "en" else has_arabic_script(value)


_WORDS = {
    "de": {"der", "die", "das", "und", "ist", "mit", "für", "nicht", "wird", "eine", "bei", "den"},
    "tr": {"ve", "bir", "ile", "için", "olarak", "hasta", "olan", "bu", "da", "de", "hastanın", "nasıl"},
    "en": {"the", "and", "with", "of", "is", "for", "are", "to", "which", "you"},
}


def detect_language(value: Any) -> Optional[str]:
    """Metnin dili. Parantez içindeki Almanca terimler sayılmaz; emin olunamazsa None."""
    text = re.sub(r"\([^)]*\)", " ", str(value or ""))
    arabic, latin = len(_ARABIC.findall(text)), len(re.findall(r"[a-zçğıöşüäß]", text, re.I))
    if arabic > 20 and arabic > latin / 2:
        return "fa" if re.search("[پچژگ]|ی", text) else "ar"
    words = re.findall(r"[a-zçğıöşüäß]+", text.lower())
    counts = sorted(((sum(w in known for w in words), code) for code, known in _WORDS.items()), reverse=True)
    return counts[0][1] if counts[0][0] >= 3 and counts[0][0] >= 2 * counts[1][0] else None


def output_language_rule(language: str, scope: str = "alle Textwerte im JSON") -> str:
    """Almanca istemin en sonuna eklenir; ortadaki dil talimatını küçük modeller atlıyor."""
    name = {"tr": "Türkisch", **EXTRA_NAMES}.get((language or "").lower())
    if not name:
        return ""
    return (
        f"\n\nAUSGABESPRACHE (wichtigste Regel): Dieser Auftrag ist nur zur Erklärung auf Deutsch. Schreibe {scope} "
        f"vollständig auf {name}, auch wenn Vorlage, Fallplan oder Antworten deutsch sind. Deutsche Fachbegriffe nur "
        "in Klammern dahinter. JSON-Schlüssel und IDs bleiben unverändert."
        + (" Tüm metinleri Türkçe yaz." if language == "tr" else "")
    )
