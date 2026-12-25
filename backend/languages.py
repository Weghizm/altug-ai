"""Site dilleri. İngilizce, Farsça ve Arapça, Türkçe istemin sonuna eklenen kısa bir dil talimatıyla üretilir."""
import re
from typing import Any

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
