"""Select bounded, user-owned textbook excerpts for varied exam generation."""
import random
import re
import secrets
from collections import defaultdict, deque

from db import get_document_by_id
from pdf_processor import get_topic_content

_recent = defaultdict(lambda: deque(maxlen=12))
_stories = defaultdict(lambda: deque(maxlen=12))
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
            relevance = 3 * len(tags.intersection(target_tags))
            relevance += len(words.intersection(re.findall(r"\w{4,}", title.lower()))) * 3
            # Sample throughout long chapters as well as across chapters.
            page = _rng.randint(start, end)
            key = (doc["id"], page)
            penalty = 5 if key in _recent[user_id] else 0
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


def variation_instruction():
    return ("Neue, eigenständige Prüfung erstellen. Variiere klinisch plausibel Alter, "
            "Vorerkrankungen, Eingriff, Setting, Verlauf und Prüfungsfragen. "
            "Nutze die angegebenen Quellen gemeinsam und kennzeichne Unsicherheit. "
            "Keine wörtlichen längeren Buchpassagen übernehmen. "
            f"Wenn klinisch passend, bevorzuge die Altersgruppe {_rng.choice(['18–30', '31–45', '46–60', '61–75', '76+'])}. "
            f"Variationskennung: {secrets.token_hex(8)}.")


def repeated_case(case, user_id):
    """Reject near-identical generated stories within this process."""
    story = (case.get("german") or case).get("patient_story", "")
    words = re.findall(r"\w+", str(story).lower())
    if len(words) < 20:
        return False
    grams = {hash(tuple(words[i:i + 4])) for i in range(len(words) - 3)}
    for previous in _stories[user_id]:
        if len(grams & previous) / max(1, len(grams | previous)) > 0.72:
            return True
    _stories[user_id].append(grams)
    return False
