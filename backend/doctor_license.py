"""Doktor lisansları. Kodlar Render'daki DOCTOR_LICENSE_CODES değişkeninde, virgülle ayrılmış durur."""
import hmac
import os
from typing import Set

MIN_LENGTH = 8


def _codes() -> Set[str]:
    raw = os.environ.get("DOCTOR_LICENSE_CODES", "")
    return {c.strip().upper() for c in raw.split(",") if len(c.strip()) >= MIN_LENGTH}


def active_count() -> int:
    return len(_codes())


def is_valid(code: str) -> bool:
    given = code.strip().upper().encode()
    # any() yerine liste: süre, kodun listedeki yerini belli etmesin.
    return any([hmac.compare_digest(given, c.encode()) for c in _codes()])
