"""Site dilleri. Farsça ve Arapça, Türkçe istemin sonuna eklenen kısa bir dil talimatıyla üretilir."""
import re
from typing import Any

RTL_NAMES = {"fa": "Persisch (Farsi)", "ar": "Arabisch (modernes Hocharabisch)"}
_ARABIC = re.compile(r"[\u0600-\u06FF]")


def language_note(language: str, scope: str = "Alle Textfelder") -> str:
    """Yalnızca fa/ar için talimat döner; diğer dillerde istem değişmez."""
    name = RTL_NAMES.get((language or "").lower())
    if not name:
        return ""
    return (
        f"\n\nWICHTIGSTE SPRACHREGEL (geht allen anderen Sprachvorgaben vor): {scope} auf {name} schreiben, "
        "nicht auf Türkisch. Wichtige deutsche Prüfungs- und Fachbegriffe in Klammern dahinter angeben. "
        "JSON-Schlüssel, IDs und Medikamentennamen unverändert lassen, Ziffern als 0-9 schreiben.\n"
    )


def has_arabic_script(value: Any) -> bool:
    return bool(_ARABIC.search(str(value or "")))
