import sqlite3
import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

DATA_DIR = Path(os.environ.get("ALTUG_DATA_DIR", Path(__file__).resolve().parent.parent / "data")).resolve()
DB_PATH = DATA_DIR / "app_data.db"

def get_db_connection():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def _ensure_column(cursor, table: str, column: str, col_type: str = "TEXT"):
    cursor.execute(f"PRAGMA table_info({table})")
    cols = {row[1] for row in cursor.fetchall()}
    if column not in cols:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Kullanıcılar tablosu
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """)

    # Kullanıcıya özel ayarlar tablosu
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user_settings (
        user_id TEXT NOT NULL,
        key TEXT NOT NULL,
        value TEXT NOT NULL,
        PRIMARY KEY (user_id, key)
    )
    """)
    
    # PDF Belgeleri tablosu
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS documents (
        id TEXT PRIMARY KEY,
        user_id TEXT,
        filename TEXT NOT NULL,
        filepath TEXT NOT NULL,
        file_size INTEGER NOT NULL,
        page_count INTEGER NOT NULL,
        uploaded_at TEXT NOT NULL,
        topics_json TEXT NOT NULL
    )
    """)
    
    # Üretilen Testler tablosu
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS quizzes (
        id TEXT PRIMARY KEY,
        user_id TEXT,
        title TEXT NOT NULL,
        doc_id TEXT,
        topics_json TEXT NOT NULL,
        difficulty TEXT NOT NULL,
        question_count INTEGER NOT NULL,
        created_at TEXT NOT NULL,
        questions_json TEXT NOT NULL
    )
    """)
    
    # Çözülen Test Sonuçları / Geçmiş tablosu
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS quiz_results (
        id TEXT PRIMARY KEY,
        user_id TEXT,
        quiz_id TEXT NOT NULL,
        quiz_title TEXT NOT NULL,
        score INTEGER NOT NULL,
        total_questions INTEGER NOT NULL,
        percentage REAL NOT NULL,
        time_spent_seconds INTEGER NOT NULL,
        completed_at TEXT NOT NULL,
        answers_json TEXT NOT NULL,
        FOREIGN KEY(quiz_id) REFERENCES quizzes(id)
    )
    """)
    
    # Uygulama Ayarları tablosu (eski global ayarlar - geriye dönük uyumluluk)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """)
    
    # Sohbet Geçmişi tablosu
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS chat_messages (
        id TEXT PRIMARY KEY,
        user_id TEXT,
        session_id TEXT NOT NULL,
        doc_id TEXT,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        image_data TEXT,
        created_at TEXT NOT NULL
    )
    """)
    
    # Klinik Vaka Sınav & Değerlendirme Geçmişi (Öğrenci Gelişim Hafızası)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS case_evaluations (
        id TEXT PRIMARY KEY,
        user_id TEXT,
        case_id TEXT,
        case_title TEXT NOT NULL,
        source_type TEXT NOT NULL,
        language TEXT NOT NULL,
        score INTEGER NOT NULL,
        max_score INTEGER NOT NULL,
        percentage REAL NOT NULL,
        overall_feedback TEXT,
        evaluations_json TEXT NOT NULL,
        strengths_json TEXT,
        weaknesses_json TEXT,
        recurring_mistakes_json TEXT,
        completed_at TEXT NOT NULL
    )
    """)

    # RP Stuttgart ATA Kenntnisprüfung (Sözlü & Pratik) Deneme Geçmişi
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS kp_attempts (
        id TEXT PRIMARY KEY,
        user_id TEXT,
        mode TEXT NOT NULL,
        domain_id TEXT,
        title TEXT NOT NULL,
        language TEXT NOT NULL,
        grade REAL NOT NULL,
        passed INTEGER NOT NULL,
        details_json TEXT NOT NULL,
        completed_at TEXT NOT NULL
    )
    """)

    # Mevcut tablolara user_id sütununu güvenli şekilde ekle
    for tbl in ("documents", "quizzes", "quiz_results", "chat_messages", "case_evaluations", "kp_attempts"):
        _ensure_column(cursor, tbl, "user_id", "TEXT")
    _ensure_column(cursor, "users", "role", "TEXT NOT NULL DEFAULT 'user'")
    _ensure_column(cursor, "users", "status", "TEXT NOT NULL DEFAULT 'approved'")
    _ensure_column(cursor, "users", "plan", "TEXT NOT NULL DEFAULT 'free'")
    _ensure_column(cursor, "users", "token_version", "INTEGER NOT NULL DEFAULT 0")
    cursor.execute("""CREATE TABLE IF NOT EXISTS invitations (
        id TEXT PRIMARY KEY, code_hash TEXT UNIQUE NOT NULL, created_by TEXT NOT NULL,
        created_at TEXT NOT NULL, expires_at INTEGER NOT NULL, max_uses INTEGER NOT NULL,
        uses INTEGER NOT NULL DEFAULT 0, revoked INTEGER NOT NULL DEFAULT 0
    )""")
    cursor.execute("""CREATE TABLE IF NOT EXISTS admin_audit (
        id TEXT PRIMARY KEY, actor_id TEXT NOT NULL, action TEXT NOT NULL,
        target_id TEXT, created_at TEXT NOT NULL
    )""")
    
    conn.commit()
    conn.close()

# ----------------- KULLANICI YÖNETİMİ -----------------

def create_user(username: str, password_hash: str) -> Dict[str, Any]:
    conn = get_db_connection()
    cursor = conn.cursor()
    user_id = str(uuid.uuid4())
    now = datetime.now().isoformat()
    cursor.execute(
        "INSERT INTO users (id, username, password_hash, created_at) VALUES (?, ?, ?, ?)",
        (user_id, username, password_hash, now),
    )
    conn.commit()
    conn.close()
    return {"id": user_id, "username": username, "created_at": now}

def get_user_with_password_by_username(username: str) -> Optional[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, username, password_hash, created_at FROM users WHERE username = ?",
        (username,),
    )
    r = cursor.fetchone()
    conn.close()
    return dict(r) if r else None

def get_user_by_id(user_id: str) -> Optional[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, username, created_at, role, status, plan, token_version FROM users WHERE id = ?",
        (user_id,),
    )
    r = cursor.fetchone()
    conn.close()
    return dict(r) if r else None

def save_document(doc_id: str, filename: str, filepath: str, file_size: int, page_count: int, topics: List[Dict], user_id: str) -> Dict:
    conn = get_db_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    cursor.execute("""
    INSERT OR REPLACE INTO documents (id, user_id, filename, filepath, file_size, page_count, uploaded_at, topics_json)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (doc_id, user_id, filename, filepath, file_size, page_count, now, json.dumps(topics, ensure_ascii=False)))
    conn.commit()
    conn.close()
    return {
        "id": doc_id,
        "filename": filename,
        "file_size": file_size,
        "page_count": page_count,
        "uploaded_at": now,
        "topics": topics
    }

def get_documents(user_id: str) -> List[Dict]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, filename, filepath, file_size, page_count, uploaded_at, topics_json FROM documents WHERE user_id = ? ORDER BY uploaded_at DESC",
        (user_id,),
    )
    rows = cursor.fetchall()
    docs = []
    for r in rows:
        docs.append({
            "id": r["id"],
            "filename": r["filename"],
            "filepath": r["filepath"],
            "file_size": r["file_size"],
            "page_count": r["page_count"],
            "uploaded_at": r["uploaded_at"],
            "topics": json.loads(r["topics_json"])
        })
    conn.close()
    return docs

def get_document_by_id(doc_id: str, user_id: str) -> Optional[Dict]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, filename, filepath, file_size, page_count, uploaded_at, topics_json FROM documents WHERE id = ? AND user_id = ?",
        (doc_id, user_id),
    )
    r = cursor.fetchone()
    conn.close()
    if not r:
        return None
    return {
        "id": r["id"],
        "filename": r["filename"],
        "filepath": r["filepath"],
        "file_size": r["file_size"],
        "page_count": r["page_count"],
        "uploaded_at": r["uploaded_at"],
        "topics": json.loads(r["topics_json"])
    }

def document_exists(doc_id: str) -> bool:
    conn = get_db_connection()
    try:
        return conn.execute("SELECT 1 FROM documents WHERE id = ?", (doc_id,)).fetchone() is not None
    finally:
        conn.close()

def delete_document(doc_id: str, user_id: str) -> bool:
    doc = get_document_by_id(doc_id, user_id)
    if not doc:
        return False
    if doc and os.path.exists(doc["filepath"]):
        try:
            os.remove(doc["filepath"])
        except Exception:
            pass
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM documents WHERE id = ? AND user_id = ?", (doc_id, user_id))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return deleted

def save_quiz(quiz_id: str, title: str, doc_id: Optional[str], topics: List[str], difficulty: str, question_count: int, questions: List[Dict], user_id: str) -> Dict:
    conn = get_db_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    cursor.execute("""
    INSERT OR REPLACE INTO quizzes (id, user_id, title, doc_id, topics_json, difficulty, question_count, created_at, questions_json)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (quiz_id, user_id, title, doc_id, json.dumps(topics, ensure_ascii=False), difficulty, question_count, now, json.dumps(questions, ensure_ascii=False)))
    conn.commit()
    conn.close()
    return {
        "id": quiz_id,
        "title": title,
        "doc_id": doc_id,
        "topics": topics,
        "difficulty": difficulty,
        "question_count": question_count,
        "created_at": now,
        "questions": questions
    }

def get_quizzes(user_id: str) -> List[Dict]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, title, doc_id, topics_json, difficulty, question_count, created_at, questions_json FROM quizzes WHERE user_id = ? ORDER BY created_at DESC",
        (user_id,),
    )
    rows = cursor.fetchall()
    quizzes = []
    for r in rows:
        quizzes.append({
            "id": r["id"],
            "title": r["title"],
            "doc_id": r["doc_id"],
            "topics": json.loads(r["topics_json"]),
            "difficulty": r["difficulty"],
            "question_count": r["question_count"],
            "created_at": r["created_at"],
            "questions": json.loads(r["questions_json"])
        })
    conn.close()
    return quizzes

def get_quiz_by_id(quiz_id: str, user_id: str) -> Optional[Dict]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, title, doc_id, topics_json, difficulty, question_count, created_at, questions_json FROM quizzes WHERE id = ? AND user_id = ?",
        (quiz_id, user_id),
    )
    r = cursor.fetchone()
    conn.close()
    if not r:
        return None
    return {
        "id": r["id"],
        "title": r["title"],
        "doc_id": r["doc_id"],
        "topics": json.loads(r["topics_json"]),
        "difficulty": r["difficulty"],
        "question_count": r["question_count"],
        "created_at": r["created_at"],
        "questions": json.loads(r["questions_json"])
    }

def delete_quiz(quiz_id: str, user_id: str) -> bool:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM quizzes WHERE id = ? AND user_id = ?", (quiz_id, user_id))
    deleted = cursor.rowcount > 0
    if deleted:
        cursor.execute("DELETE FROM quiz_results WHERE quiz_id = ? AND user_id = ?", (quiz_id, user_id))
    conn.commit()
    conn.close()
    return deleted

def save_quiz_result(quiz_id: str, quiz_title: str, score: int, total_questions: int, percentage: float, time_spent: int, answers: List[Dict], user_id: str) -> Dict:
    conn = get_db_connection()
    cursor = conn.cursor()
    result_id = str(uuid.uuid4())
    now = datetime.now().isoformat()
    cursor.execute("""
    INSERT INTO quiz_results (id, user_id, quiz_id, quiz_title, score, total_questions, percentage, time_spent_seconds, completed_at, answers_json)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (result_id, user_id, quiz_id, quiz_title, score, total_questions, percentage, time_spent, now, json.dumps(answers, ensure_ascii=False)))
    conn.commit()
    conn.close()
    return {
        "id": result_id,
        "quiz_id": quiz_id,
        "quiz_title": quiz_title,
        "score": score,
        "total_questions": total_questions,
        "percentage": percentage,
        "time_spent_seconds": time_spent,
        "completed_at": now,
        "answers": answers
    }

def get_quiz_results(user_id: str) -> List[Dict]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, quiz_id, quiz_title, score, total_questions, percentage, time_spent_seconds, completed_at, answers_json FROM quiz_results WHERE user_id = ? ORDER BY completed_at DESC",
        (user_id,),
    )
    rows = cursor.fetchall()
    results = []
    for r in rows:
        results.append({
            "id": r["id"],
            "quiz_id": r["quiz_id"],
            "quiz_title": r["quiz_title"],
            "score": r["score"],
            "total_questions": r["total_questions"],
            "percentage": r["percentage"],
            "time_spent_seconds": r["time_spent_seconds"],
            "completed_at": r["completed_at"],
            "answers": json.loads(r["answers_json"])
        })
    conn.close()
    return results

def get_user_setting(user_id: str, key: str, default: Any = None) -> Any:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM user_settings WHERE user_id = ? AND key = ?", (user_id, key))
    r = cursor.fetchone()
    conn.close()
    if r:
        return r["value"]
    return default

def set_user_setting(user_id: str, key: str, value: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO user_settings (user_id, key, value) VALUES (?, ?, ?)", (user_id, key, value))
    conn.commit()
    conn.close()

def get_setting(key: str, default: Any = None) -> Any:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
    r = cursor.fetchone()
    conn.close()
    if r:
        return r["value"]
    return default

def set_setting(key: str, value: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
    conn.commit()
    conn.close()

def save_chat_message(session_id: str, role: str, content: str, doc_id: Optional[str] = None, image_data: Optional[str] = None, user_id: str = "") -> Dict:
    conn = get_db_connection()
    cursor = conn.cursor()
    msg_id = str(uuid.uuid4())
    now = datetime.now().isoformat()
    try:
        cursor.execute("""
        INSERT INTO chat_messages (id, user_id, session_id, doc_id, role, content, image_data, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (msg_id, user_id, session_id, doc_id, role, content, image_data, now))
    except sqlite3.OperationalError:
        cursor.execute("ALTER TABLE chat_messages ADD COLUMN image_data TEXT")
        cursor.execute("""
        INSERT INTO chat_messages (id, user_id, session_id, doc_id, role, content, image_data, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (msg_id, user_id, session_id, doc_id, role, content, image_data, now))
        
    conn.commit()
    conn.close()
    return {
        "id": msg_id,
        "session_id": session_id,
        "doc_id": doc_id,
        "role": role,
        "content": content,
        "image_data": image_data,
        "created_at": now
    }

def get_chat_history(user_id: str, session_id: str = "default", limit: int = 50) -> List[Dict]:
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
        SELECT id, session_id, doc_id, role, content, image_data, created_at
        FROM chat_messages
        WHERE user_id = ? AND session_id = ?
        ORDER BY created_at DESC, rowid DESC
        LIMIT ?
        """, (user_id, session_id, limit))
    except sqlite3.OperationalError:
        cursor.execute("""
        SELECT id, session_id, doc_id, role, content, created_at
        FROM chat_messages
        WHERE user_id = ? AND session_id = ?
        ORDER BY created_at DESC, rowid DESC
        LIMIT ?
        """, (user_id, session_id, limit))
        
    rows = cursor.fetchall()
    history = [dict(r) for r in reversed(rows)]  # son mesajlar, eskiden yeniye
    conn.close()
    return history

def clear_chat_history(user_id: str, session_id: str = "default"):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM chat_messages WHERE user_id = ? AND session_id = ?", (user_id, session_id))
    conn.commit()
    conn.close()

# ----------------- KLİNİK VAKA GEÇMİŞİ & ÖĞRENCİ GELİŞİM HAFIZASI -----------------

def save_case_evaluation(
    eval_id: str,
    case_id: str,
    case_title: str,
    source_type: str,
    language: str,
    score: int,
    max_score: int,
    percentage: float,
    overall_feedback: str,
    evaluations: List[Dict],
    strengths: Optional[List[str]] = None,
    weaknesses: Optional[List[str]] = None,
    recurring_mistakes: Optional[List[str]] = None,
    user_id: str = "",
) -> Dict:
    conn = get_db_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    cursor.execute("""
    INSERT OR REPLACE INTO case_evaluations (
        id, user_id, case_id, case_title, source_type, language, score, max_score, percentage,
        overall_feedback, evaluations_json, strengths_json, weaknesses_json, recurring_mistakes_json, completed_at
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        eval_id,
        user_id,
        case_id or str(uuid.uuid4()),
        case_title,
        source_type or "web",
        language or "tr",
        score,
        max_score,
        percentage,
        overall_feedback,
        json.dumps(evaluations, ensure_ascii=False),
        json.dumps(strengths or [], ensure_ascii=False),
        json.dumps(weaknesses or [], ensure_ascii=False),
        json.dumps(recurring_mistakes or [], ensure_ascii=False),
        now
    ))
    conn.commit()
    conn.close()
    return {
        "id": eval_id,
        "case_id": case_id,
        "case_title": case_title,
        "score": score,
        "max_score": max_score,
        "percentage": percentage,
        "completed_at": now
    }

def get_case_evaluations_history(user_id: str, limit: int = 25) -> List[Dict]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT id, case_id, case_title, source_type, language, score, max_score, percentage,
           overall_feedback, evaluations_json, strengths_json, weaknesses_json, recurring_mistakes_json, completed_at
    FROM case_evaluations
    WHERE user_id = ?
    ORDER BY completed_at DESC
    LIMIT ?
    """, (user_id, limit))
    rows = cursor.fetchall()
    history = []
    for r in rows:
        d = dict(r)
        d["evaluations"] = json.loads(d["evaluations_json"]) if d["evaluations_json"] else []
        d["strengths"] = json.loads(d["strengths_json"]) if d["strengths_json"] else []
        d["weaknesses"] = json.loads(d["weaknesses_json"]) if d["weaknesses_json"] else []
        d["recurring_mistakes"] = json.loads(d["recurring_mistakes_json"]) if d["recurring_mistakes_json"] else []
        history.append(d)
    conn.close()
    return history

def get_student_learning_analytics(user_id: str) -> Dict[str, Any]:
    """
    Öğrencinin geçmiş tüm vaka çözümlerini analiz ederek gelişim trendini ve sık yapılan hataları hesaplar.
    """
    history = get_case_evaluations_history(user_id=user_id, limit=50)
    if not history:
        return {
            "total_cases_solved": 0,
            "average_score": 0,
            "average_percentage": 0,
            "recent_trend": "neutral",
            "top_recurring_mistakes": [],
            "recent_scores": [],
            "overall_summary": "Henüz çözülmüş bir vaka bulunmuyor. İlk vakanızı çözerek gelişiminizi takip etmeye başlayabilirsiniz."
        }
    
    total_cases = len(history)
    total_score = sum(h["score"] for h in history)
    total_max = sum(h["max_score"] for h in history)
    avg_percentage = round((total_score / total_max * 100), 1) if total_max > 0 else 0
    
    # Skor geçmişi (Zaman sırasına göre)
    sorted_history = sorted(history, key=lambda x: x["completed_at"])
    recent_scores = [
        {
            "id": h["id"],
            "title": h["case_title"],
            "score": h["score"],
            "max_score": h["max_score"],
            "percentage": h["percentage"],
            "date": h["completed_at"][:10]
        }
        for h in sorted_history[-10:]
    ]
    
    # Trend hesaplama (Son 3 vs İlk 3)
    recent_trend = "neutral"
    if len(recent_scores) >= 3:
        first_half = sum(s["percentage"] for s in recent_scores[:len(recent_scores)//2]) / (len(recent_scores)//2)
        second_half = sum(s["percentage"] for s in recent_scores[len(recent_scores)//2:]) / (len(recent_scores) - len(recent_scores)//2)
        if second_half > first_half + 5:
            recent_trend = "improving"
        elif second_half < first_half - 5:
            recent_trend = "declining"
    
    # Sık tekrarlanan hata maddelerini topla
    all_weaknesses = []
    for h in history:
        all_weaknesses.extend(h.get("weaknesses", []))
        all_weaknesses.extend(h.get("recurring_mistakes", []))
        
    return {
        "total_cases_solved": total_cases,
        "average_score": round(total_score / total_cases, 1),
        "average_percentage": avg_percentage,
        "recent_trend": recent_trend,
        "recent_scores": recent_scores,
        "top_recurring_mistakes": all_weaknesses[-6:] if all_weaknesses else [],
        "overall_summary": f"Toplam {total_cases} vaka tamamlandı. Ortalama başarı: %{avg_percentage}."
    }

def delete_case_evaluation(eval_id: str, user_id: str) -> bool:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM case_evaluations WHERE id = ? AND user_id = ?", (eval_id, user_id))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return deleted

def clear_case_evaluations_history(user_id: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM case_evaluations WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

# ----------------- ATA KENNTNISPRÜFUNG (RP STUTTGART) -----------------

def save_kp_attempt(
    mode: str,
    domain_id: Optional[str],
    title: str,
    language: str,
    grade: float,
    passed: bool,
    details: Dict[str, Any],
    user_id: str = "",
) -> Dict[str, Any]:
    conn = get_db_connection()
    cursor = conn.cursor()
    attempt_id = str(uuid.uuid4())
    now = datetime.now().isoformat()
    cursor.execute("""
    INSERT INTO kp_attempts (id, user_id, mode, domain_id, title, language, grade, passed, details_json, completed_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        attempt_id,
        user_id,
        mode,
        domain_id or "",
        title,
        language,
        float(grade),
        1 if passed else 0,
        json.dumps(details, ensure_ascii=False),
        now,
    ))
    conn.commit()
    conn.close()
    return {
        "id": attempt_id,
        "mode": mode,
        "domain_id": domain_id or "",
        "title": title,
        "language": language,
        "grade": float(grade),
        "passed": bool(passed),
        "details": details,
        "completed_at": now,
    }

def get_kp_attempts(user_id: str, limit: int = 30) -> List[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT id, mode, domain_id, title, language, grade, passed, details_json, completed_at
    FROM kp_attempts
    WHERE user_id = ?
    ORDER BY completed_at DESC
    LIMIT ?
    """, (user_id, limit))
    rows = cursor.fetchall()
    conn.close()
    results = []
    for r in rows:
        results.append({
            "id": r["id"],
            "mode": r["mode"],
            "domain_id": r["domain_id"],
            "title": r["title"],
            "language": r["language"],
            "grade": r["grade"],
            "passed": bool(r["passed"]),
            "details": json.loads(r["details_json"]),
            "completed_at": r["completed_at"],
        })
    return results

def get_kp_progress(user_id: str) -> Dict[str, Any]:
    attempts = get_kp_attempts(user_id=user_id, limit=200)
    oral_attempts = [a for a in attempts if a["mode"] == "oral"]
    practical_attempts = [a for a in attempts if a["mode"] == "practical"]

    kb_stats: Dict[str, Dict[str, Any]] = {}
    for a in oral_attempts:
        for kb in a.get("details", {}).get("kb_evaluations", []):
            kb_id = kb.get("kb_id")
            if not kb_id:
                continue
            entry = kb_stats.setdefault(kb_id, {"attempts": 0, "grades": [], "best_grade": None})
            entry["attempts"] += 1
            g = float(kb.get("grade", a["grade"]))
            entry["grades"].append(g)
            entry["best_grade"] = g if entry["best_grade"] is None else min(entry["best_grade"], g)

    for kb_id, entry in kb_stats.items():
        entry["avg_grade"] = round(sum(entry["grades"]) / len(entry["grades"]), 1)
        del entry["grades"]

    practical_stats: Dict[str, Dict[str, Any]] = {}
    for a in practical_attempts:
        did = a.get("domain_id") or "other"
        entry = practical_stats.setdefault(did, {"attempts": 0, "passed_count": 0, "best_grade": None})
        entry["attempts"] += 1
        if a["passed"]:
            entry["passed_count"] += 1
        g = float(a["grade"])
        entry["best_grade"] = g if entry["best_grade"] is None else min(entry["best_grade"], g)

    return {
        "total_attempts": len(attempts),
        "oral_count": len(oral_attempts),
        "oral_passed_count": sum(1 for a in oral_attempts if a["passed"]),
        "practical_count": len(practical_attempts),
        "practical_passed_count": sum(1 for a in practical_attempts if a["passed"]),
        "kb_stats": kb_stats,
        "practical_stats": practical_stats,
    }

def delete_kp_attempt(attempt_id: str, user_id: str) -> bool:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM kp_attempts WHERE id = ? AND user_id = ?", (attempt_id, user_id))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return deleted

# Veritabanını ilk başlatmada hazırla
init_db()


# ----------------- ÖĞRENCİ KAYITLARININ YEDEĞİ -----------------
# Ücretsiz sunucu uykuya geçince veritabanı silinir. Kayıtlar tarayıcıda yedeklenir ve geri yüklenir.

_RECORD_COLUMNS = {
    "quizzes": {"id": str, "title": str, "doc_id": str, "topics_json": list, "difficulty": str,
                "question_count": int, "created_at": str, "questions_json": list},
    "quiz_results": {"id": str, "quiz_id": str, "quiz_title": str, "score": int, "total_questions": int,
                     "percentage": float, "time_spent_seconds": int, "completed_at": str, "answers_json": list},
    "kp_attempts": {"id": str, "mode": str, "domain_id": str, "title": str, "language": str, "grade": float,
                    "passed": int, "details_json": dict, "completed_at": str},
}
_RECORD_LIMIT = 100


def export_records(user_id: str) -> Dict[str, List[Dict]]:
    conn = get_db_connection()
    try:
        result = {}
        for table, columns in _RECORD_COLUMNS.items():
            date = "created_at" if table == "quizzes" else "completed_at"
            rows = conn.execute(f"SELECT {', '.join(columns)} FROM {table} WHERE user_id = ? ORDER BY {date} DESC LIMIT ?",
                                (user_id, _RECORD_LIMIT)).fetchall()
            result[table] = [dict(zip(columns, row)) for row in rows]
        return result
    finally:
        conn.close()


def _record_value(value: Any, kind: type):
    if kind in (list, dict):
        data = json.loads(value)
        if not isinstance(data, kind) or (kind is list and not all(isinstance(x, (dict, str)) for x in data)):
            raise ValueError("Beklenmeyen kayıt biçimi")
        return value
    if kind is str:
        if value is not None and not isinstance(value, str):
            raise ValueError("Beklenmeyen kayıt biçimi")
        return value
    return kind(value)


def import_records(user_id: str, records: Dict[str, Any]) -> int:
    """Eksik kayıtları ekler, var olanlara dokunmaz. Bozuk satır atlanır."""
    added = 0
    conn = get_db_connection()
    try:
        for table, columns in _RECORD_COLUMNS.items():
            rows = records.get(table)
            for row in (rows if isinstance(rows, list) else [])[:_RECORD_LIMIT]:
                try:
                    values = [_record_value(row.get(name), kind) for name, kind in columns.items()]
                    added += conn.execute(
                        f"INSERT INTO {table} (user_id, {', '.join(columns)}) VALUES (?{', ?' * len(columns)}) ON CONFLICT(id) DO NOTHING",
                        [user_id, *values]).rowcount
                except (AttributeError, TypeError, ValueError, OverflowError, sqlite3.IntegrityError):
                    continue
        conn.commit()
    finally:
        conn.close()
    return added
