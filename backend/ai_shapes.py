"""Model yanıtlarını arayüzün beklediği biçime getirir. Metin yerine liste veya nesne gelirse sayfa çökmesin."""
import math
import re
from typing import Any, Dict, List, Optional


def text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, dict):
        return ", ".join(f"{k}: {t}" for k, v in value.items() if (t := text(v)))
    if isinstance(value, (list, tuple)):
        return "\n".join(t for v in value if (t := text(v)))
    return str(value).strip()


def texts(value: Any) -> List[str]:
    if isinstance(value, dict):
        return [f"{k}: {t}" for k, v in value.items() if (t := text(v))]
    if isinstance(value, str):
        value = value.split("\n")
    if not isinstance(value, (list, tuple)):
        value = [value]
    return [t for v in value if (t := text(v))]


def items(value: Any) -> List[Dict[str, Any]]:
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def number(value: Any, low: float, high: float) -> Optional[float]:
    """'2,3' veya '82 %' de okunur; aralık dışı ve okunamayan değer None olur."""
    match = re.fullmatch(r"\s*(-?\d+(?:[.,]\d+)?)\s*%?\s*", str(value))
    result = float(match.group(1).replace(",", ".")) if match else math.nan
    return round(result, 1) if low <= result <= high else None
