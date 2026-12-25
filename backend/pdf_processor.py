import os
import re
import fitz  # PyMuPDF
from typing import List, Dict, Any, Optional

from book_store import is_text_book, read_pages

def extract_pdf_structure(filepath: str) -> Dict[str, Any]:
    """
    PDF dosyasını analiz eder, sayfa sayısını, meta verileri ve konu başlıklarını çıkarır.
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"PDF dosyası bulunamadı: {filepath}")

    doc = fitz.open(filepath)
    page_count = len(doc)
    pages = []
    for page in doc:
        pages.append(page.get_text("text"))
        # MuPDF önbelleği büyük kitaplarda sunucu belleğini doldurmasın.
        if len(pages) % 25 == 0:
            fitz.TOOLS.store_shrink(100)
    
    # 1. Adım: PDF Dahili İçindekiler Tablosu (TOC / Bookmarks) Kontrolü
    toc = doc.get_toc(simple=True)
    topics = []
    
    if toc and len(toc) > 0:
        for i, item in enumerate(toc):
            lvl, title, page = item
            title = title.strip()
            if not title:
                continue
            
            # Sonraki konunun başlangıç sayfasına göre bitiş sayfası belirleme
            next_page = page_count
            for next_item in toc[i+1:]:
                if next_item[2] >= page:
                    next_page = next_item[2]
                    break
            
            # Önizleme metni çek
            start_p = max(1, min(page, page_count))
            end_p = max(start_p, min(next_page, page_count))
            preview_text = join_pages(pages, start_p, min(start_p + 1, end_p))[:300]
            
            topics.append({
                "id": f"toc_{i+1}",
                "title": title,
                "level": lvl,
                "start_page": start_p,
                "end_page": end_p,
                "source": "toc",
                "preview": preview_text.strip()
            })
            
    # 2. Adım: Eğer TOC yoksa veya çok az konu varsa, Başlık ve Font Analizi Yap
    if len(topics) < 2:
        detected_topics = detect_headings_by_text(doc, pages)
        if detected_topics and len(detected_topics) > len(topics):
            topics = detected_topics
            
    # 3. Adım: Eğer hala konu bulunamadıysa mantıksal sayfa bloklarına böl
    if len(topics) == 0:
        topics = create_fallback_page_chunks(pages)
        
    doc.close()
    fitz.TOOLS.store_shrink(100)

    kp_analysis = analyze_kp_alignment(topics)

    return {
        "page_count": page_count,
        "topics": topics,
        "kp_analysis": kp_analysis,
        "pages": pages,
    }

def detect_headings_by_text(doc: fitz.Document, pages: List[str]) -> List[Dict[str, Any]]:
    """
    Sayfaları tarayarak font büyüklüğü, kalınlık ve başlık kalıplarına göre konuları tespit eder.
    """
    candidates = []
    heading_patterns = [
        re.compile(r'^(BÖLÜM|Bölüm|CHAPTER|Chapter|ÜNİTE|Ünite|KONU|Konu)\s*([0-9IVXLCDM]+)?[:.\s\-]+(.+)', re.IGNORECASE),
        re.compile(r'^([0-9]{1,2}\.[0-9]{0,2})\s+([A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜa-z0-9\s,\-–/()]{3,80})$'),
        re.compile(r'^([A-ZÇĞİÖŞÜ0-9\s,\-–/()]{4,70})$'), # Tümü büyük harf başlıklar
    ]
    
    for page_idx in range(len(doc)):
        page_num = page_idx + 1
        page = doc[page_idx]
        # Resimler istenmez: taranmış sayfalarda belleği şişirirler.
        blocks = page.get_text("dict", flags=fitz.TEXTFLAGS_TEXT).get("blocks", [])
        if page_num % 25 == 0:
            fitz.TOOLS.store_shrink(100)
        
        for b in blocks:
            if b.get("type") != 0: # Sadece metin blokları
                continue
            for line in b.get("lines", []):
                line_text = "".join(span.get("text", "") for span in line.get("spans", [])).strip()
                if not line_text or len(line_text) < 4 or len(line_text) > 90:
                    continue
                
                # Sayfa numarası veya üstbilgi/altbilgi elenmesi
                if line_text.isdigit() or re.match(r'^(sayfa|page|\d+/\d+)', line_text, re.IGNORECASE):
                    continue
                
                # İlk span'in font boyutu ve kalınlığı
                spans = line.get("spans", [])
                max_size = max((s.get("size", 10) for s in spans), default=10)
                is_bold = any(("bold" in s.get("font", "").lower() or s.get("flags", 0) & 2 != 0) for s in spans)
                
                is_heading = False
                matched_title = line_text
                
                for pat in heading_patterns:
                    match = pat.match(line_text)
                    if match:
                        is_heading = True
                        break
                
                # Font boyutu belirgin şekilde büyükse (örn >= 13pt) ve kalınsa başlık say
                if max_size >= 14.0 or (max_size >= 12.0 and is_bold):
                    is_heading = True
                
                if is_heading:
                    # Yinelenen başlık kontrolü
                    if not any(c["title"].lower() == matched_title.lower() for c in candidates):
                        candidates.append({
                            "title": matched_title,
                            "page": page_num,
                            "size": max_size
                        })

    # Konu aralıklarını yapılandır
    topics = []
    page_count = len(doc)
    
    # En fazla 40 anlamlı konu başlığı al
    candidates = candidates[:40]
    
    for i, c in enumerate(candidates):
        start_p = c["page"]
        next_p = candidates[i+1]["page"] if i + 1 < len(candidates) else page_count
        end_p = max(start_p, next_p)
        
        preview = join_pages(pages, start_p, min(start_p + 1, end_p))[:250]
        
        topics.append({
            "id": f"head_{i+1}",
            "title": c["title"],
            "level": 1,
            "start_page": start_p,
            "end_page": end_p,
            "source": "heuristic",
            "preview": preview.strip()
        })
        
    return topics

def create_fallback_page_chunks(pages: List[str]) -> List[Dict[str, Any]]:
    """
    Eğer hiç başlık bulunamazsa belgeyi 5-10 sayfalık mantıksal bölümlere ayırır.
    """
    topics = []
    page_count = len(pages)
    chunk_size = 5 if page_count <= 30 else 10
    
    idx = 1
    for start_p in range(1, page_count + 1, chunk_size):
        end_p = min(start_p + chunk_size - 1, page_count)
        
        # İlk sayfanın ilk anlamlı satırını başlık yapmaya çalış
        first_page = pages[start_p - 1]
        text_lines = [l.strip() for l in first_page.split("\n") if l.strip() and len(l.strip()) > 3]
        title_candidate = text_lines[0] if text_lines else f"Bölüm {idx} (Sayfa {start_p}-{end_p})"
        if len(title_candidate) > 60:
            title_candidate = title_candidate[:57] + "..."
            
        topics.append({
            "id": f"chunk_{idx}",
            "title": f"{idx}. Kısım: {title_candidate}",
            "level": 1,
            "start_page": start_p,
            "end_page": end_p,
            "source": "chunk",
            "preview": first_page[:250].strip()
        })
        idx += 1
        
    return topics

def join_pages(pages: List[str], start_page: int, end_page: int) -> str:
    return "\n\n".join(
        f"--- Sayfa {number} ---\n{pages[number - 1]}"
        for number in range(max(1, start_page), min(len(pages), end_page) + 1)
        if pages[number - 1]
    )

def get_text_range(doc: fitz.Document, start_page: int, end_page: int) -> str:
    """
    Belirli sayfa aralığındaki metni temizleyip birleştirir.
    """
    text_parts = []
    start_idx = max(0, start_page - 1)
    end_idx = min(len(doc), end_page)
    
    for p in range(start_idx, end_idx):
        page_text = doc[p].get_text("text")
        if page_text:
            text_parts.append(f"--- Sayfa {p + 1} ---\n" + page_text)
            
    return "\n\n".join(text_parts)

def get_topic_content(filepath: str, start_page: int, end_page: int, max_chars: int = 40000) -> str:
    """
    Verilen PDF ve sayfa aralığından test üretimi için gereken metin içeriğini çeker.
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"PDF bulunamadı: {filepath}")
        
    if is_text_book(filepath):
        content = join_pages(read_pages(filepath), start_page, end_page)
    else:
        doc = fitz.open(filepath)
        content = get_text_range(doc, start_page, end_page)
        doc.close()
    
    if len(content) > max_chars:
        # Karakter limiti aşıldığında anlamlı özetleme/kırpma
        content = content[:max_chars] + "\n\n[...Metin devamı sınırlandı...]"
        
    return content


KP_TAG_KEYWORDS = {
    "KB1": [
        "gerätecheck", "narkosegerät", "arbeitsplatz", "vorbereitung", "einleitung",
        "ausleitung", "lagerung", "checkliste", "nüchtern", "prämedikation", "asa",
        "monitoring", "ambulant", "tagesklinik", "aufwachraum", "awr", "verlegung",
        "cihaz", "hazırlık", "pozisyon", "derlenme"
    ],
    "KB2": [
        "anästhesie", "narkose", "pharmakologie", "medikament", "propofol", "opioid",
        "sufentanil", "fentanyl", "remifentanil", "relaxanz", "rocuronium", "sugammadex",
        "intubation", "atemweg", "larynxmaske", "rsi", "mallampati", "regionalanästhesie",
        "spinal", "peridural", "pda", "plexus", "bga", "säure-basen", "komplikation",
        "notfall", "maligne hyperthermie", "anaphylaxie", "thromboembolie", "schmerz",
        "anestezi", "ilaç", "entübasyon", "havayolu", "acil"
    ],
    "KB3": ["interprofessionell", "interdisziplinär", "schnittstelle", "crew resource", "teamarbeit", "ekip"],
    "KB4": ["lebenslang", "fortbildung", "selbstverständnis", "reflexion", "stressbewältigung", "praxisanleitung"],
    "KB7": ["reanimation", "katastroph", "brandschutz", "evakuierung", "massenanfall", "schockraum", "krisen", "resüsitasyon"],
    "KB5": [
        "recht", "gesetz", "btmg", "aufklärung", "einwilligung", "schweigepflicht",
        "patientenverfügung", "vorsorgevollmacht", "arbeitsrecht", "kündigung", "haftung",
        "qualität", "cirs", "pdca", "team time-out", "dokumentation", "delegation",
        "mpbetreibv", "ata-ota", "hukuk", "kalite", "onam"
    ],
    "KB6": [
        "kommunikation", "angst", "schulz von thun", "nonverbal", "empathie", "konflikt",
        "interdisziplinär", "team", "pädiatrie", "neugeborene", "säugling", "geriatrie",
        "delir", "ethik", "kulturell", "übergabe", "sbar", "iletişim", "çocuk", "etik"
    ],
    "KB8": [
        "hygiene", "asepsis", "antisepsis", "desinfektion", "händedesinfektion", "who",
        "sterilisation", "aemp", "zsva", "rki", "krinko", "nosokomial", "mrsa", "mrgn",
        "nadelstich", "übertragungsweg", "hijyen", "sterilizasyon", "dezenfeksiyon"
    ],
    "viszeral_gefaess": [
        "viszeral", "cholezystektomie", "laparoskop", "ileus", "kolon", "magen-darm",
        "gefäß", "aorta", "carotis", "bypass", "abdomen", "laparotomie"
    ],
    "unfall_ortho": [
        "unfall", "orthopädie", "fraktur", "tep", "hüfte", "knie", "arthroskopie",
        "schulter", "polytrauma", "wirbelsäule", "ortopedi", "travma"
    ],
    "gyn_uro": [
        "gynäkologie", "sectio", "schwangerschaft", "vena-cava", "hysterektomie",
        "urologie", "tur-p", "tur-b", "niere", "prostata", "jinekoloji", "üroloji"
    ],
    "ambulant": [
        "ambulant", "tagesklinik", "praxis", "fast-track", "hernie", "entlassung", "günübirlik"
    ],
}


def analyze_kp_alignment(topics: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    PDF içindeki konu başlıklarını RP Stuttgart ATA Kenntnisprüfung
    5 Kompetenzbereich ve 4 Pratik Cerrahi Alan ile eşleştirir.
    """
    kb_counts = {"KB1": 0, "KB2": 0, "KB5": 0, "KB6": 0, "KB8": 0}
    domain_counts = {"viszeral_gefaess": 0, "unfall_ortho": 0, "gyn_uro": 0, "ambulant": 0}

    for topic in topics:
        haystack = f"{topic.get('title', '')} {topic.get('preview', '')}".lower()
        tags = []
        for tag, keywords in KP_TAG_KEYWORDS.items():
            if any(kw in haystack for kw in keywords):
                tags.append(tag)
                if tag in kb_counts:
                    kb_counts[tag] += 1
                elif tag in domain_counts:
                    domain_counts[tag] += 1
        topic["kp_tags"] = tags

    covered_kbs = [k for k, v in kb_counts.items() if v > 0]
    covered_domains = [d for d, v in domain_counts.items() if v > 0]

    # Uyumluluk skoru: KB kapsama (%70) + Pratik alan kapsama (%30)
    kb_score = (len(covered_kbs) / 5.0) * 70.0
    dom_score = (len(covered_domains) / 4.0) * 30.0
    suitability = int(round(min(100, kb_score + dom_score)))

    return {
        "suitability_score": suitability,
        "covered_kbs": covered_kbs,
        "covered_domains": covered_domains,
        "kb_counts": kb_counts,
        "domain_counts": domain_counts,
    }


def get_relevant_kp_context(
    filepath: str,
    topics: List[Dict[str, Any]],
    target_kb: Optional[str] = None,
    target_domain: Optional[str] = None,
    max_chars: int = 7000,
) -> str:
    """
    Yüklü PDF'ten hedef Kompetenzbereich veya Pratik Alana en uygun bölümlerin metnini çeker.
    """
    if not filepath or not os.path.exists(filepath) or not topics:
        return ""

    target_tags = []
    if target_kb and target_kb != "ALL":
        target_tags.append(target_kb)
    if target_domain:
        target_tags.append(target_domain)

    scored: List[tuple] = []
    for t in topics:
        tags = t.get("kp_tags") or []
        score = sum(2 for tg in target_tags if tg in tags) + len(tags)
        scored.append((score, t))

    scored.sort(key=lambda x: x[0], reverse=True)
    chosen = [t for _, t in scored[:3]]

    chunks = []
    per_chunk = max(1500, max_chars // max(1, len(chosen)))
    for t in chosen:
        sp = int(t.get("start_page", 1))
        ep = int(t.get("end_page", sp))
        ep = min(ep, sp + 6)
        try:
            txt = get_topic_content(filepath, sp, ep, max_chars=per_chunk)
            if txt:
                chunks.append(f"[{t.get('title', 'Bölüm')} | S.{sp}-{ep}]\n{txt}")
        except Exception:
            continue

    combined = "\n\n".join(chunks)
    return combined[:max_chars]
