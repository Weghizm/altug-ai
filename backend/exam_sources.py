"""Select bounded, user-owned textbook excerpts for varied exam generation."""
import random
import re
from collections import defaultdict, deque

from db import get_document_by_id
from pdf_processor import get_topic_content

_recent = defaultdict(lambda: deque(maxlen=60))
_rng = random.SystemRandom()


def build_exam_sources(doc_ids, user_id, target_tags=(), topic="", topic_id=None):
    ids = list(dict.fromkeys(doc_ids or []))
    if len(ids) > 12:
        raise ValueError("En fazla 12 kitap seçebilirsiniz.")
    if not ids:
        return "", []
    documents = []
    for doc_id in ids:
        doc = get_document_by_id(doc_id, user_id)
        if not doc:
            raise ValueError("Seçilen kitap bulunamadı veya erişiminiz yok.")
        documents.append(doc)
    budget = 12000 // len(documents)
    excerpts, references = [], []
    words = set(re.findall(r"\w{4,}", topic.lower()))
    for doc in documents:
        candidates = []
        for t in doc.get("topics") or []:
            if topic_id and len(documents) == 1 and t.get("id") != topic_id:
                continue
            start = int(t.get("start_page", 1))
            end = max(start, int(t.get("end_page", start)))
            title = str(t.get("title", ""))
            tags = set(t.get("kp_tags") or [])
            # Tek eşleşme yeterli: etiket sayısını toplamak, genel bölümleri her seferinde kazandırıyordu.
            relevance = 3 if tags.intersection(target_tags) else 0
            relevance += 3 * min(3, len(words.intersection(re.findall(r"\w{4,}", title.lower()))))
            # Sample throughout long chapters as well as across chapters.
            page = _rng.randint(start, end)
            key = (doc["id"], t.get("id") or title, start)
            penalty = 6 if key in _recent[user_id] else 0
            candidates.append((relevance - penalty + _rng.random() * 4, title, page, end, key))
        candidates.sort(key=lambda c: c[0], reverse=True)
        used = set()
        for _, title, page, end, key in candidates:
            if page in used:
                continue
            try:
                stop = min(end, page + 2)
                content = get_topic_content(doc["filepath"], page, stop, max_chars=max(500, budget // 2 - 200))
            except (OSError, RuntimeError, ValueError):
                continue
            if not content.strip():
                continue
            ref = {"document_id": doc["id"], "filename": doc["filename"], "title": title,
                   "start_page": page, "end_page": stop}
            excerpts.append(f"[{doc['filename']} | {title} | pp. {page}-{stop}]\n{content}")
            references.append(ref)
            _recent[user_id].append(key)
            used.add(page)
            if len(used) == 2:
                break
        if not used:
            raise ValueError("Seçilen kitaplardan birinde okunabilir metin bulunamadı. OCR gerekebilir.")
    return "\n\n".join(excerpts), references
