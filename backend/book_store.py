"""Kitapların çıkarılmış metnini saklar.

Uygulama PDF'in yalnızca metnini kullanır. Metin ayrı saklanınca PDF'i her soruda yeniden
açmak gerekmez ve tarayıcı, sunucu verisi silinse bile kitabı küçük bir yedekten geri yükleyebilir.
"""
import gzip
import io
import json
import os
import uuid
import zlib
from typing import Any, Dict, List

SUFFIX = ".book.json.gz"
MAX_COMPRESSED = 30 * 1024 * 1024
MAX_TEXT = 60 * 1024 * 1024
MAX_PAGES = 6000
MAX_TOPICS = 6000


class InvalidBackup(ValueError):
    pass


def is_text_book(filepath: str) -> bool:
    return str(filepath).endswith(SUFFIX)


def write_book(filepath: str, filename: str, file_size: int, topics: List[Dict], pages: List[str]) -> None:
    data = {"version": 1, "filename": filename, "file_size": file_size, "topics": topics, "pages": pages}
    tmp = f"{filepath}.{uuid.uuid4().hex}.tmp"
    try:
        # mtime=0: aynı kitap her zaman aynı baytları üretir.
        with open(tmp, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=6, mtime=0) as out:
            out.write(json.dumps(data, ensure_ascii=False).encode("utf-8", "replace"))
        os.replace(tmp, filepath)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def read_pages(filepath: str) -> List[str]:
    with gzip.open(filepath, "rb") as source:
        return json.loads(source.read())["pages"]


def _page(value: Any, page_count: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise InvalidBackup("Sayfa numarası geçersiz.")
    return max(1, min(value, page_count))


def parse_backup(raw: bytes) -> Dict[str, Any]:
    """Tarayıcıdan gelen yedeği doğrular. İçerik kullanıcıdan geldiği için hiçbir alana güvenilmez."""
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as source:
            text = source.read(MAX_TEXT + 1)
        if len(text) > MAX_TEXT:
            raise InvalidBackup("Yedek çok büyük.")
        data = json.loads(text)
    except InvalidBackup:
        raise
    except (OSError, EOFError, zlib.error, ValueError, RecursionError):
        raise InvalidBackup("Yedek okunamadı.") from None

    if not isinstance(data, dict) or data.get("version") != 1:
        raise InvalidBackup("Yedek biçimi desteklenmiyor.")
    pages, topics, name = data.get("pages"), data.get("topics"), data.get("filename")
    if not isinstance(pages, list) or not 1 <= len(pages) <= MAX_PAGES or not all(isinstance(p, str) for p in pages):
        raise InvalidBackup("Yedekteki sayfalar geçersiz.")
    if not isinstance(topics, list) or len(topics) > MAX_TOPICS or not all(isinstance(t, dict) for t in topics):
        raise InvalidBackup("Yedekteki konular geçersiz.")
    if not isinstance(name, str) or not name.strip():
        raise InvalidBackup("Yedekteki dosya adı geçersiz.")
    size = data.get("file_size")
    clean_topics = []
    for t in topics:
        start = _page(t.get("start_page"), len(pages))
        level = t.get("level")
        clean_topics.append({
            "id": str(t.get("id", ""))[:80],
            "title": str(t.get("title", ""))[:500],
            "level": level if isinstance(level, int) else 1,
            "start_page": start,
            "end_page": max(start, _page(t.get("end_page"), len(pages))),
            "source": str(t.get("source", ""))[:20],
            "preview": str(t.get("preview", ""))[:300],
            "kp_tags": [str(tag)[:40] for tag in (t.get("kp_tags") if isinstance(t.get("kp_tags"), list) else [])[:20]],
        })
    return {
        "filename": name.replace("\\", "/").split("/")[-1][:300],
        "file_size": size if isinstance(size, int) and size >= 0 else 0,
        "topics": clean_topics,
        "pages": pages,
    }
