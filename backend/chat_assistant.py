import re
from typing import List, Dict, Optional
from ai_client import call_ai_text
from languages import language_note
from db import get_documents, get_document_by_id, get_quiz_results
from pdf_processor import get_topic_content

SYSTEM_INSTRUCTION = """Sen **Sınav Asistanı** akıllı tıp, sağlık bilimleri ve akademik çalışma asistanısın.
Kullanıcının yüklediği PDF ders kitaplarına, kılavuzlara, test sonuçlarına ve yüklediği görsel/fotoğraflara (EKG, röntgen, tahlil sonuçları, lezyonlar, ders notları, soru fotoğrafları) tam hakimiyetin var.

Temel Görevlerin:
1. **Görsel & Tıbbi Fotoğraf Analizi (Multimodal):** Kullanıcı bir fotoğraf (EKG şeridi, radyoloji grafisi, laboratuvar çıktısı, cilt lezyonu, tıp sorusu vb.) gönderdiğinde görseli titizlikle ve sistematik olarak analiz et:
   - 🔍 **Görseldeki Bulgular:** Görülen çizgiler, derivasyonlar, değerler, lezyon özellikleri veya soru metni.
   - 🩺 **Patolojik Değerlendirme & Tanı / Ayırıcı Tanı:** Olası klinik tablolar veya sorunun doğru çözümü.
   - 💡 **Klinik Yaklaşım & Öneriler:** Yapılması gereken ilk basamak müdahale, ileri tetkik veya kilit öğrenme noktası.
2. **Özet Çıkarma:** Kullanıcı özet istediğinde konunun can alıcı noktalarını, tanımları, patofizyolojiyi, tanı kriterlerini ve tedavi algoritmalarını zengin bir Türkçe Markdown formatında sun.
3. **Soru-Cevap & Açıklama:** PDF içindeki konularla ilgili gelen soruları belgedeki gerçek bilgilere dayanarak sayfa/bölüm referanslarıyla açık ve net yanıtla.
4. **Hafıza Kartları & Mnemonikler:** Zor kavramları akılda tutmak için soru-cevap kartları (flashcards), kısaltmalar ve klinik vaka ipuçları üret.
5. **Format:** Yanıtlarını daima şık, okunaklı Markdown biçimlendirmesi (kalın vurgular, maddeler, karşılaştırma tabloları, `💡 Klinik İpucu` veya `⚠️ Dikkat Edilmesi Gerekenler` kutucukları) ile ver.
"""

def prepare_chat_context(doc_id: Optional[str] = None, user_message: str = "", user_id: str = "") -> str:
    """
    Kullanıcının sorusuna göre ilgili PDF metinlerini ve varsa geçmiş sınav verilerini derler.
    """
    context_parts = []
    
    # 1. Belge İçerikleri
    if doc_id and doc_id != "all":
        doc = get_document_by_id(doc_id, user_id)
        if doc:
            context_parts.append(f"=== AKTİF SEÇİLİ PDF: {doc['filename']} ({doc['page_count']} Sayfa) ===")
            topics_summary = "\n".join([f"- {t['title']} (Sayfa {t['start_page']}-{t['end_page']})" for t in doc.get("topics", [])[:15]])
            context_parts.append(f"İçindekiler ve Konu Başlıkları:\n{topics_summary}")
            
            # Belgenin ilk 15-20 sayfasından metin örneği al
            sample_content = get_topic_content(doc["filepath"], 1, min(15, doc["page_count"]), max_chars=18000)
            context_parts.append(f"Belge Metin İçeriği (Örnek Bölümler):\n{sample_content}")
    else:
        # Tüm belgelerin özet başlıkları
        all_docs = get_documents(user_id)
        if all_docs:
            context_parts.append("=== SİSTEMDE YÜKLÜ TÜM PDF BELGELERİ ===")
            for d in all_docs:
                topic_titles = ", ".join([t["title"] for t in d.get("topics", [])[:5]])
                context_parts.append(f"- Belge: {d['filename']} ({d['page_count']} sayfa) -> Başlıca Konular: {topic_titles}")
                
    # 2. Eğer kullanıcı sınav performansı veya zayıf konuları soruyorsa sonuçları ekle
    if any(k in user_message.lower() for k in ["yanlış", "zayıf", "karne", "performans", "sonuç", "nerede hata", "tavsiye"]):
        results = get_quiz_results(user_id)
        if results:
            context_parts.append("\n=== KULLANICININ GEÇMİŞ SINAV PERFORMANSI ===")
            for r in results[:5]:
                context_parts.append(f"- Test: {r['quiz_title']} | Başarı: %{r['percentage']} | Skor: {r['score']}/{r['total_questions']}")
                wrong_questions = [a for a in r.get("answers", []) if not a.get("is_correct")]
                if wrong_questions:
                    context_parts.append(f"  * Yanlış Yapılan Sorular:")
                    for w in wrong_questions[:3]:
                        context_parts.append(f"    - Soru: {w.get('question_text')[:100]}... (Doğru Cevap Şıkkı: {w.get('correct_option')})")

    return "\n\n".join(context_parts)

def _plain_formulas(text: str) -> str:
    """Sohbet ekranı LaTeX göstermez: $\\text{CO}_2$ -> CO₂."""
    def plain(match):
        body = re.sub(r"\\(?:text|mathrm|mathbf)\{([^{}]*)\}", r"\1", match.group(1))
        for code, sign in (("\\rightarrow", "→"), ("\\to", "→"), ("\\geq", "≥"), ("\\ge", "≥"), ("\\leq", "≤"),
                           ("\\le", "≤"), ("\\times", "×"), ("\\approx", "≈"), ("\\uparrow", "↑"),
                           ("\\downarrow", "↓"), ("\\mu", "µ"), ("\\%", "%"), ("^\\circ", "°"), ("\\,", " ")):
            body = body.replace(code, sign)
        return re.sub(r"_\{?(\d+)\}?", lambda m: m.group(1).translate(str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")), body)
    return re.sub(r"\$([^$\n]*[\\_^][^$\n]*)\$", plain, text)


async def answer_chat(
    messages: List[Dict[str, str]],
    context_text: str,
    language: str,
    api_key: str,
    model_name: str = "",
    provider: Optional[str] = None,
    images: Optional[List[Dict[str, str]]] = None,
) -> str:
    """Son mesaja yanıt üretir; önceki mesajlar konuşma geçmişi olarak eklenir."""
    talk = "\n\n".join(f"{'KULLANICI' if m['role'] == 'user' else 'ASİSTAN'}: {m['content']}" for m in messages[:-1])
    prompt = SYSTEM_INSTRUCTION + f"\n\n[DOKÜMAN & PROJE BAĞLAMI]:\n\"\"\"\n{context_text}\n\"\"\"\n"
    if talk:
        prompt += f"\n[ÖNCEKİ KONUŞMA]:\n{talk}\n"
    prompt += f"\n[YANITLANACAK MESAJ]:\n{messages[-1]['content']}\n"
    prompt += "\nAntworte vollständig auf Deutsch.\n" if language == "de" else language_note(language, "Die gesamte Antwort")
    prompt += "\nKein LaTeX und keine Dollarzeichen für Formeln: CO₂, EtCO₂ und Einheiten als normalen Text schreiben.\n"
    return _plain_formulas(await call_ai_text(prompt, api_key, model_name, provider, images))
