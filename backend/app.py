import hashlib
import os
import shutil
import threading
import uuid
import io
import hmac
import sqlite3
import db
import admin_store
import book_store
from xml.sax.saxutils import escape
from typing import Annotated, List, Optional, Literal
from pathlib import Path

from fastapi.concurrency import run_in_threadpool
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Query, Response, Body, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, Response, StreamingResponse, FileResponse
from pydantic import BaseModel, Field

from auth import (hash_password, verify_password, create_access_token, get_current_user,
                  check_auth_rate_limit, reset_auth_rate_limit, DUMMY_PASSWORD_HASH)
from db import (
    DATA_DIR,
    create_user, get_user_with_password_by_username, get_user_by_id,
    save_document, get_documents, get_document_by_id, document_exists, delete_document,
    save_quiz, get_quizzes, get_quiz_by_id, delete_quiz,
    save_quiz_result, get_quiz_results, get_user_setting, set_user_setting,
    save_chat_message, get_chat_history, clear_chat_history,
    save_case_evaluation, get_case_evaluations_history, get_student_learning_analytics,
    delete_case_evaluation, clear_case_evaluations_history,
    save_kp_attempt, get_kp_attempts, get_kp_progress, delete_kp_attempt
)
from pdf_processor import extract_pdf_structure, get_topic_content, analyze_kp_alignment
from quiz_generator import generate_quiz_prompt, call_gemini_api, generate_mock_quiz
from chat_assistant import prepare_chat_context, call_gemini_chat, generate_mock_chat_response
from anamnesis_solver import solve_anamnesis_case, translate_anamnesis_analysis
from case_simulator import generate_12_question_case, evaluate_user_case_answers, translate_case_exam
from ai_client import AiError, check_key
import bescheid
import fsp_trainer
import doctor_license
import rtl_pdf
from languages import language_note
from case_variety import generate_varied, is_generic_topic
from kp_curriculum import get_curriculum_payload
from kp_simulator import (
    EvaluationUnavailable,
    generate_oral_case, evaluate_oral_exam, translate_oral_case,
    generate_practical_scenario, evaluate_practical_exam, translate_practical_scenario
)

app = FastAPI(title="Sınav Asistanı - PDF Test & Chat & Anamnesis API", version="1.0.0")


@app.exception_handler(AiError)
async def ai_error_handler(request, exc):
    return JSONResponse(status_code=exc.status_code, content={"detail": str(exc), "code": exc.code})

@app.exception_handler(EvaluationUnavailable)
async def evaluation_unavailable_handler(request, exc):
    return JSONResponse(status_code=503, content={"detail": str(exc)})

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in os.environ.get(
        "ALTUG_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",") if origin.strip()],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = DATA_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# ----------------- MODELLER -----------------

AI_PROVIDERS = ("gemini", "nvidia", "groq", "openrouter", "openai")
AiProvider = Literal["gemini", "nvidia", "groq", "openrouter", "openai"]

class AiOptions(BaseModel):
    """Sınavlar bölümünde seçilen sağlayıcı, model ve isteğe bağlı anahtar."""
    api_key: Optional[str] = Field(default=None, max_length=512)
    provider: Optional[AiProvider] = None
    model_name: Optional[str] = Field(default=None, max_length=120, pattern=r"^[A-Za-z0-9._:/-]*$")

class TestKeyRequest(AiOptions):
    provider: AiProvider

class FspScenario(BaseModel):
    title: str = Field(max_length=300)
    situation: str = Field(max_length=3000)
    facts: List[Annotated[str, Field(max_length=500)]] = Field(default=[], max_length=12)
    tasks: List[Annotated[str, Field(max_length=500)]] = Field(max_length=8)
    partner: str = Field(default="", max_length=300)
    partner_notes: str = Field(default="", max_length=3000)
    opening: str = Field(default="", max_length=600)

class FspMessage(BaseModel):
    role: Literal["user", "partner"]
    text: str = Field(min_length=1, max_length=6000)

class FspGenerateRequest(AiOptions):
    part: Literal["t1", "t2a", "t2b", "t3"]

class FspTalkRequest(FspGenerateRequest):
    scenario: FspScenario
    messages: List[FspMessage] = Field(min_length=1, max_length=80)
    language: Literal["tr", "de", "en", "fa", "ar"] = "tr"

class GenerateCaseExamRequest(AiOptions):
    topic: Optional[str] = "Klinik Acil Vaka"
    doc_id: Optional[str] = None
    doc_ids: Optional[List[str]] = None
    doc_summaries: Optional[List[dict]] = None
    topic_id: Optional[str] = None
    topic_ids: Optional[List[str]] = None
    source_type: Optional[str] = "pdf" # "pdf" | "web"
    language: Optional[str] = "tr" # "tr" | "de"
    urgency_type: Optional[str] = "auto" # "elective" | "emergency" | "auto"

class EvaluateCaseExamRequest(AiOptions):
    case_data: dict
    user_answers: Optional[dict] = None # { "1": "cevabim...", "2": "..." }
    images: Optional[List[dict]] = None # [{"base64": "...", "mime_type": "image/png"}]
    language: Optional[str] = "tr"

class TranslateAnalysisRequest(AiOptions):
    analysis: dict
    target_language: str # "de" | "tr"

class TranslateCaseRequest(AiOptions):
    case_data: dict
    target_language: Optional[str] = "tr" # "de" | "tr"

class AnamnesisSolveRequest(AiOptions):
    anamnesis_text: Optional[str] = ""
    image_base64: Optional[str] = None
    image_mime_type: Optional[str] = "image/jpeg"
    images: Optional[List[dict]] = None
    language: Optional[str] = "tr" # "tr" | "de"
    doc_id: Optional[str] = None

class ChatMessageRequest(BaseModel):
    message: str
    doc_id: Optional[str] = None
    session_id: Optional[str] = "default"
    language: Optional[str] = "tr"
    image_base64: Optional[str] = None
    image_mime_type: Optional[str] = "image/jpeg"
    images: Optional[List[dict]] = None

class GenerateQuizRequest(BaseModel):
    doc_id: str
    topic_ids: List[str]
    custom_topic_name: Optional[str] = None
    question_count: int = Field(default=5, ge=1, le=50)
    difficulty: str = "Orta" # Kolay, Orta, Zor, Klinik Vaka
    question_style: str = "klinik" # klinik, kavram, karma
    question_type: Optional[str] = "mcq" # "mcq" | "classic"
    language: Optional[str] = "tr" # "tr" | "de"
    api_key: Optional[str] = None
    model_name: Optional[str] = None

class SubmitQuizRequest(BaseModel):
    quiz_id: str
    time_spent_seconds: int = Field(ge=0)
    answers: List[dict] # [{"question_id": 1, "selected_option": 0, "is_correct": true}]

class AuthRequest(BaseModel):
    username: str = Field(max_length=64)
    password: str = Field(max_length=128)
    invite_code: Optional[str] = Field(default=None, max_length=256)
    bootstrap_token: Optional[str] = Field(default=None, max_length=256)

class SettingsRequest(BaseModel):
    gemini_api_key: Optional[str] = None
    provider: Optional[AiProvider] = None
    provider_api_key: Optional[str] = Field(default=None, max_length=512)
    model_name: Optional[str] = None
    default_difficulty: Optional[str] = None
    default_question_count: Optional[int] = None

def get_effective_api_key(explicit_key: Optional[str] = None, user_id: Optional[str] = None) -> str:
    """
    API anahtarı öncelik sırası:
    1. İstekten açıkça gelen (explicit_key)
    2. Kullanıcının kendi ayarlarından gelen (user_settings)
    3. Sunucu ortam değişkeni (os.environ['GEMINI_API_KEY'])
    """
    key = ""
    db_key = get_user_setting(user_id, "gemini_api_key", "").strip() if user_id else ""
    env_key = (
        os.environ.get("GEMINI_API_KEY", "").strip()
        or os.environ.get("GROQ_API_KEY", "").strip()
        or os.environ.get("API_KEY", "").strip()
    )
    if explicit_key and len(explicit_key.strip()) > 10:
        key = explicit_key.strip()
    elif db_key and len(db_key) > 10:
        key = db_key
    elif env_key and os.environ.get("ALTUG_ALLOW_SERVER_API_KEY", "").lower() == "true":
        key = env_key
    return key.strip().strip('"').strip("'")

def get_effective_model_name(explicit_model: Optional[str] = None, user_id: Optional[str] = None) -> str:
    """
    Model adı temizleme ve doğrulama.
    """
    stored = get_user_setting(user_id, "model_name") if user_id else None
    model = (explicit_model or stored or "gemini-3.8-flash").replace("models/", "").strip()
    return model or "gemini-3.8-flash"

def get_provider_api_key(explicit_key: Optional[str], provider: Optional[str], user_id: str) -> str:
    if provider and provider.lower() != "gemini":
        explicit = (explicit_key or "").strip()
        return explicit or (get_user_setting(user_id, f"{provider.lower()}_api_key", "") or "").strip()
    return get_effective_api_key(explicit_key, user_id=user_id)

# ----------------- KİMLİK DOĞRULAMA (AUTH) -----------------

@app.post("/api/auth/register")
def register(req: AuthRequest, request: Request = None):
    ip = request.client.host if request and request.client else "local"
    check_auth_rate_limit("register-ip", ip, 30, 3600)
    default_mode = "closed" if (os.environ.get("RENDER") or os.environ.get("ALTUG_ENV") == "production") else "open"
    mode = os.environ.get("ALTUG_REGISTRATION_MODE", default_mode).lower()
    username = req.username.strip()
    bootstrap = False
    if req.bootstrap_token:
        expected = os.environ.get("ALTUG_ADMIN_BOOTSTRAP_TOKEN", "")
        admin_name = os.environ.get("ALTUG_ADMIN_USERNAME", "")
        bootstrap = (len(expected) >= 32 and username == admin_name and
                     hmac.compare_digest(expected.encode(), req.bootstrap_token.encode()))
        if not bootstrap:
            raise HTTPException(status_code=403, detail="Invalid administrator setup credentials.")
    invitation = None
    if not bootstrap:
        supplied = req.invite_code or ""
        shared = os.environ.get("ALTUG_INVITE_CODE", "") if mode == "invite" else ""
        if supplied and not (shared and hmac.compare_digest(shared.encode(), supplied.encode())):
            invitation = supplied
        if mode != "open" and not supplied:
            raise HTTPException(status_code=403, detail="Davet kodu gerekiyor.")
    if len(username) < 3 or len(username) > 64:
        raise HTTPException(status_code=400, detail="Kullanıcı adı 3 ile 64 karakter arasında olmalıdır.")
    if len(req.password) < 6:
        raise HTTPException(status_code=400, detail="Şifre en az 6 karakter olmalıdır.")
    if get_user_with_password_by_username(username):
        raise HTTPException(status_code=409, detail="Bu kullanıcı adı zaten kayıtlı.")
    try:
        user = admin_store.register_account(username, hash_password(req.password), bootstrap, invitation)
    except ValueError as exc:
        raise HTTPException(status_code=409 if str(exc) in ("duplicate", "admin_exists") else 403,
                            detail="Hesap oluşturulamadı. Davet veya yönetici kurulumunu kontrol edin.")
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Username already exists.")
    if user["status"] == "pending":
        return {"success": True, "pending": True}
    token = create_access_token(user_id=user["id"], username=user["username"], token_version=user["token_version"])
    return {"success": True, "token": token, "user": user}

@app.post("/api/auth/login")
def login(req: AuthRequest, request: Request = None):
    username = req.username.strip()
    ip = request.client.host if request and request.client else "local"
    check_auth_rate_limit("login-ip", ip, 60, 600)
    check_auth_rate_limit("login-user", username.casefold(), 5, 600)
    user_record = get_user_with_password_by_username(username)
    valid_password = verify_password(req.password, user_record["password_hash"] if user_record else DUMMY_PASSWORD_HASH)
    if not user_record or not valid_password:
        raise HTTPException(status_code=401, detail="Kullanıcı adı veya şifre hatalı.")
    reset_auth_rate_limit("login-user", username.casefold())
    user = get_user_by_id(user_record["id"])
    if user["status"] != "approved":
        raise HTTPException(status_code=403, detail="Üyelik onay bekliyor veya engellendi.")
    token = create_access_token(user_id=user["id"], username=user["username"], token_version=user["token_version"])
    return {"success": True, "token": token, "user": user}

def membership_enabled() -> bool:
    """Üyelik ekranı şimdilik kapalı. Geri açmak için ALTUG_MEMBERSHIP=on tanımlayın."""
    return os.environ.get("ALTUG_MEMBERSHIP", "off").strip().lower() == "on"

@app.post("/api/auth/guest")
def guest_session(request: Request = None):
    """Giriş istemeden oturum açar. Her tarayıcı kendi verisini görür; ortak hesap kullanılmaz."""
    if membership_enabled():
        raise HTTPException(status_code=403, detail="Üyelik girişi gerekiyor.")
    # Vekil sunucu arkasında tüm ziyaretçiler aynı IP'yi paylaşabilir; sınır bu yüzden geniş.
    ip = request.client.host if request and request.client else "local"
    check_auth_rate_limit("guest-ip", ip, 300, 3600)
    user = admin_store.create_guest()
    token = create_access_token(user_id=user["id"], username=user["username"],
                                ttl_seconds=365 * 24 * 60 * 60, token_version=user["token_version"])
    return {"success": True, "token": token, "user": user}

@app.get("/api/auth/me")
def get_me(current_user: dict = Depends(get_current_user)):
    return {"user": current_user}


class PasswordChange(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: str = Field(min_length=10, max_length=128)


@app.post("/api/auth/change-password")
def change_password(req: PasswordChange, current_user: dict = Depends(get_current_user)):
    check_auth_rate_limit("password-change", current_user["id"], 5, 600)
    record = get_user_with_password_by_username(current_user["username"])
    if not record or not verify_password(req.current_password, record["password_hash"]):
        raise HTTPException(status_code=403, detail="Mevcut parola hatalı.")
    if req.current_password == req.new_password:
        raise HTTPException(status_code=400, detail="Yeni parola farklı olmalıdır.")
    new_hash = hash_password(req.new_password)
    conn = db.get_db_connection()
    try:
        result = conn.execute("UPDATE users SET password_hash = ?, token_version = token_version + 1 "
                              "WHERE id = ? AND password_hash = ?",
                              (new_hash, current_user["id"], record["password_hash"]))
        if result.rowcount != 1:
            raise HTTPException(status_code=409, detail="Hesap değişti. Tekrar giriş yapın.")
        conn.commit()
    finally:
        conn.close()
    reset_auth_rate_limit("password-change", current_user["id"])
    return {"success": True}


def require_admin(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Yönetici yetkisi gerekiyor.")
    return current_user


class AdminUserUpdate(BaseModel):
    status: Optional[Literal["pending", "approved", "blocked"]] = None
    plan: Optional[Literal["free", "premium"]] = None


class InvitationRequest(BaseModel):
    hours: int = Field(default=24, ge=1, le=720)
    max_uses: int = Field(default=1, ge=1, le=100)


@app.get("/api/admin/overview")
def admin_overview(admin: dict = Depends(require_admin)):
    return {"stats": admin_store.stats(), "users": admin_store.list_users(),
            "invitations": admin_store.list_invitations()}


@app.patch("/api/admin/users/{user_id}")
def admin_update_user(user_id: str, req: AdminUserUpdate, admin: dict = Depends(require_admin)):
    if req.status is None and req.plan is None:
        raise HTTPException(status_code=400, detail="Güncelleme gerekli.")
    try:
        admin_store.update_user(admin["id"], user_id, req.status, req.plan)
    except ValueError as exc:
        raise HTTPException(status_code=404 if str(exc) == "not_found" else 403,
                            detail="Hesap bulunamadı veya korumalı.")
    return {"success": True}


@app.post("/api/admin/invitations")
def admin_create_invitation(req: InvitationRequest, admin: dict = Depends(require_admin)):
    return admin_store.create_invitation(admin["id"], req.hours, req.max_uses)


@app.delete("/api/admin/invitations/{invitation_id}")
def admin_revoke_invitation(invitation_id: str, admin: dict = Depends(require_admin)):
    try:
        admin_store.revoke_invitation(admin["id"], invitation_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Davet bulunamadı.")
    return {"success": True}

# ----------------- ENDPOINT'LER -----------------

@app.get("/api/health")
def health_check():
    return {"status": "ok", "message": "PDF Quiz API çalışıyor."}

# Küçük sunucuda bellek yetsin diye aynı anda tek kitap işlenir.
_book_lock = threading.Lock()


def _store_book(user_id, doc_id, filename, file_size, topics, pages):
    path = UPLOAD_DIR / user_id / f"{doc_id}{book_store.SUFFIX}"
    path.parent.mkdir(parents=True, exist_ok=True)
    book_store.write_book(str(path), filename, file_size, topics, pages)
    try:
        saved = save_document(doc_id=doc_id, filename=filename, filepath=str(path), file_size=file_size,
                              page_count=len(pages), topics=topics, user_id=user_id)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    saved["kp_analysis"] = analyze_kp_alignment(topics)
    return saved


def _import_pdf(filepath, filename, file_size, doc_id, user_id):
    with _book_lock:
        structure = extract_pdf_structure(filepath)
        pages = structure["pages"]
        saved = _store_book(user_id, doc_id, filename, file_size, structure["topics"], pages)
    # Uygulama yalnızca metni kullanır, PDF'in kendisini tutmaya gerek yok.
    try:
        os.remove(filepath)
    except OSError:
        pass
    # Taranmış (resim) kitaplarda metin çıkmaz, yapay zeka bunları okuyamaz.
    saved["text_missing"] = sum(len(p.strip()) for p in pages) < 40 * len(pages)
    return saved


def _restore_book(raw, user_id, wanted_id):
    with _book_lock:
        # Kitap eski kimliğini korur ki seçimler bozulmasın. Kimlik başka hesaptaysa içerikten yenisi
        # türetilir; aynı yedek iki kez gelirse kitap çoğalmaz.
        doc_id = str(wanted_id)
        if document_exists(doc_id) and not get_document_by_id(doc_id, user_id=user_id):
            doc_id = str(uuid.uuid5(uuid.NAMESPACE_OID, user_id + hashlib.sha256(raw).hexdigest()))
        existing = get_document_by_id(doc_id, user_id=user_id)
        if existing and os.path.exists(existing["filepath"]):
            existing["kp_analysis"] = analyze_kp_alignment(existing["topics"])
            return existing
        book = book_store.parse_backup(raw)
        return _store_book(user_id, doc_id, book["filename"], book["file_size"], book["topics"], book["pages"])


@app.post("/api/documents/restore")
async def restore_document(request: Request, doc_id: uuid.UUID, current_user: dict = Depends(get_current_user)):
    """Tarayıcıda saklanan kitap metnini, sunucu verisi silindiyse geri yükler."""
    raw = bytearray()
    async for chunk in request.stream():
        raw += chunk
        if len(raw) > book_store.MAX_COMPRESSED:
            raise HTTPException(status_code=413, detail="Kitap yedeği çok büyük.")
    try:
        document = await run_in_threadpool(_restore_book, bytes(raw), current_user["id"], doc_id)
    except book_store.InvalidBackup as error:
        raise HTTPException(status_code=400, detail=str(error)) from None
    return {"success": True, "document": document}


@app.get("/api/documents/{doc_id}/backup")
def backup_document(doc_id: str, current_user: dict = Depends(get_current_user)):
    doc = get_document_by_id(doc_id, user_id=current_user["id"])
    if not doc or not book_store.is_text_book(doc["filepath"]) or not os.path.exists(doc["filepath"]):
        raise HTTPException(status_code=404, detail="Belge bulunamadı.")
    return FileResponse(doc["filepath"], media_type="application/octet-stream", headers={"Cache-Control": "no-store"})


@app.post("/api/upload-pdf")
async def upload_pdf(file: UploadFile = File(...), current_user: dict = Depends(get_current_user)):
    """
    Kullanıcının yüklediği PDF'i kaydeder, analiz eder ve konu başlıklarını çıkarır.
    """
    filename = (file.filename or "").replace(chr(92), "/").split("/")[-1]
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Lütfen geçerli bir PDF dosyası yükleyin.")
    
    user_id = current_user["id"]
    user_upload_dir = UPLOAD_DIR / user_id
    user_upload_dir.mkdir(parents=True, exist_ok=True)
    doc_id = str(uuid.uuid4())
    safe_filename = f"{doc_id}.pdf"
    filepath = str(user_upload_dir / safe_filename)
    
    created = False
    try:
        file_size = 0
        with open(filepath, "xb") as buffer:
            created = True
            while chunk := await file.read(1024 * 1024):
                file_size += len(chunk)
                if file_size > 100 * 1024 * 1024:
                    raise HTTPException(status_code=413, detail="PDF boyutu 100 MB sınırını aşıyor.")
                buffer.write(chunk)
        with open(filepath, "rb") as source:
            if source.read(5) != b"%PDF-":
                raise HTTPException(status_code=400, detail="Geçerli bir PDF dosyası yükleyin.")
        
        # Ağır işlem ayrı iş parçacığında: site bu sırada başka isteklere yanıt verebilir.
        saved_doc = await run_in_threadpool(_import_pdf, filepath, filename, file_size, doc_id, user_id)
        return {
            "success": True,
            "document": saved_doc
        }
    except Exception as e:
        if created and os.path.exists(filepath):
            try:
                os.remove(filepath)
            except Exception:
                pass
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=400, detail="PDF dosyası işlenemedi.") from None

@app.get("/api/documents")
def list_documents(current_user: dict = Depends(get_current_user)):
    docs = get_documents(user_id=current_user["id"])
    for d in docs:
        d["kp_analysis"] = analyze_kp_alignment(d.get("topics") or [])
    return {"documents": docs}

@app.get("/api/documents/{doc_id}")
def get_document(doc_id: str, current_user: dict = Depends(get_current_user)):
    doc = get_document_by_id(doc_id, user_id=current_user["id"])
    if not doc:
        raise HTTPException(status_code=404, detail="Belge bulunamadı.")
    return doc

@app.delete("/api/documents/{doc_id}")
def remove_document(doc_id: str, current_user: dict = Depends(get_current_user)):
    if not delete_document(doc_id, user_id=current_user["id"]):
        raise HTTPException(status_code=404, detail="Belge bulunamadı.")
    return {"success": True, "message": "Belge silindi."}

@app.post("/api/generate-quiz")
async def generate_quiz_endpoint(req: GenerateQuizRequest, current_user: dict = Depends(get_current_user)):
    """
    Seçilen konulardan metin derler ve Gemini AI ile test soruları üretir.
    """
    user_id = current_user["id"]
    doc = get_document_by_id(req.doc_id, user_id=user_id)
    if not doc:
        raise HTTPException(status_code=404, detail="İlgili belge bulunamadı.")
    
    # Seçilen konuları bul
    all_topics = doc.get("topics", [])
    selected_topics = [t for t in all_topics if t["id"] in req.topic_ids]
    
    if not selected_topics and not req.custom_topic_name:
        raise HTTPException(status_code=400, detail="Lütfen en az bir konu başlığı seçin.")
    
    # Konu başlığı adını belirle
    if req.custom_topic_name:
        combined_title = req.custom_topic_name
    elif len(selected_topics) == 1:
        combined_title = selected_topics[0]["title"]
    else:
        combined_title = " & ".join([t["title"] for t in selected_topics[:3]])
        if len(selected_topics) > 3:
            combined_title += f" (+{len(selected_topics)-3} konu)"

    # Metin içeriklerini topla
    content_chunks = []
    if selected_topics:
        for t in selected_topics:
            s_page = t.get("start_page", 1)
            e_page = t.get("end_page", doc.get("page_count", 1))
            chunk = get_topic_content(doc["filepath"], s_page, e_page, max_chars=15000)
            content_chunks.append(f"### BÖLÜM: {t['title']} (Sayfa {s_page}-{e_page})\n{chunk}")
    else:
        # Tüm belgeden ilk 20 sayfayı al
        content_chunks.append(get_topic_content(doc["filepath"], 1, min(20, doc["page_count"])))
        
    full_context = "\n\n".join(content_chunks)
    
    # API Anahtarını kontrol et (istekten, veritabanından veya env'den)
    api_key = get_effective_api_key(req.api_key, user_id=user_id)
    model_name = get_effective_model_name(req.model_name, user_id=user_id)
    
    quiz_data = None
    question_type = req.question_type or "mcq"
    language = req.language or "tr"
    
    if api_key and len(api_key.strip()) > 10:
        try:
            prompt = generate_quiz_prompt(
                topic_title=combined_title,
                context_text=full_context,
                question_count=req.question_count,
                difficulty=req.difficulty,
                question_style=req.question_style,
                question_type=question_type,
                language=language
            )
            quiz_data = await call_gemini_api(prompt + language_note(language), api_key.strip(), model_name=model_name)
        except Exception as e:
            # API hatası olursa kullanıcıya açıkça bildir veya yedek soruya geç
            raise HTTPException(status_code=500, detail=f"Soru üretimi sırasında yapay zeka hatası: Provider request failed.")
    else:
        # API anahtarı yoksa test amaçlı zengin şablon sorular üret
        quiz_data = generate_mock_quiz(
            topic_title=combined_title,
            question_count=req.question_count,
            difficulty=req.difficulty,
            question_type=question_type,
            language=language
        )

    # Üretilen testi veritabanına kaydet
    quiz_id = str(uuid.uuid4())
    questions = quiz_data.get("questions", [])
    
    # Model yanıtını kaydetmeden önce doğrula ve benzersiz kimlikler ata.
    if not isinstance(questions, list) or not questions:
        raise HTTPException(status_code=502, detail="Geçerli soru üretilmedi.")
    for idx, q in enumerate(questions):
        if not isinstance(q, dict) or not isinstance(q.get("question"), str):
            raise HTTPException(status_code=502, detail="Geçersiz soru biçimi.")
        if question_type == "classic":
            if not isinstance(q.get("model_answer"), str) or not q["model_answer"].strip():
                raise HTTPException(status_code=502, detail="Model cevap eksik.")
            q.pop("options", None)
        else:
            opts, correct = q.get("options"), q.get("correct_answer_index")
            if (not isinstance(opts, list) or len(opts) < 2 or not all(isinstance(o, str) for o in opts)
                    or type(correct) is not int or not 0 <= correct < len(opts)):
                raise HTTPException(status_code=502, detail="Geçersiz seçenek veya cevap anahtarı.")
        q["id"] = idx + 1
            
    saved = save_quiz(
        quiz_id=quiz_id,
        title=combined_title,
        doc_id=req.doc_id,
        topics=[t["title"] for t in selected_topics] if selected_topics else [combined_title],
        difficulty=req.difficulty,
        question_count=len(questions),
        questions=questions,
        user_id=user_id,
    )
    
    return {
        "success": True,
        "quiz": saved,
        "is_mock": quiz_data.get("is_mock", False)
    }

@app.get("/api/quizzes")
def list_quizzes(current_user: dict = Depends(get_current_user)):
    return {"quizzes": get_quizzes(user_id=current_user["id"])}

@app.get("/api/quizzes/{quiz_id}")
def get_quiz(quiz_id: str, current_user: dict = Depends(get_current_user)):
    quiz = get_quiz_by_id(quiz_id, user_id=current_user["id"])
    if not quiz:
        raise HTTPException(status_code=404, detail="Test bulunamadı.")
    return quiz

@app.delete("/api/quizzes/{quiz_id}")
def remove_quiz(quiz_id: str, current_user: dict = Depends(get_current_user)):
    if not delete_quiz(quiz_id, user_id=current_user["id"]):
        raise HTTPException(status_code=404, detail="Test bulunamadı.")
    return {"success": True, "message": "Test silindi."}

@app.post("/api/submit-quiz")
def submit_quiz(req: SubmitQuizRequest, current_user: dict = Depends(get_current_user)):
    """
    Sınav sonucunu hesaplar ve kaydeder.
    """
    user_id = current_user["id"]
    quiz = get_quiz_by_id(req.quiz_id, user_id=user_id)
    if not quiz:
        raise HTTPException(status_code=404, detail="Test bulunamadı.")
    
    total = len(quiz["questions"])
    correct_count = 0
    detailed_answers = []
    
    user_answers_map = {str(a["question_id"]): a for a in req.answers if "question_id" in a}
    
    for q in quiz["questions"]:
        q_id = q["id"]
        answer = user_answers_map.get(str(q_id), {})
        is_classic = "model_answer" in q and "options" not in q
        if is_classic:
            text = answer.get("text_answer")
            user_opt = text.strip() if isinstance(text, str) and text.strip() else None
            correct_opt = None
            is_correct = bool(user_opt) and answer.get("self_assessed_correct") is True
        else:
            correct_opt = q.get("correct_answer_index")
            user_opt = answer.get("selected_option")
            options = q.get("options") or []
            is_correct = (type(correct_opt) is int and type(user_opt) is int
                          and 0 <= correct_opt < len(options) and user_opt == correct_opt)
        
        if is_correct:
            correct_count += 1
            
        detailed_answers.append({
            "question_id": q_id,
            "question_text": q["question"],
            "options": q.get("options", []),
            "model_answer": q.get("model_answer") if is_classic else None,
            "self_assessed": is_classic,
            "selected_option": user_opt,
            "correct_option": correct_opt,
            "is_correct": is_correct,
            "explanation": q.get("explanation", ""),
            "key_point": q.get("key_point", "")
        })
        
    percentage = round((correct_count / total * 100), 1) if total > 0 else 0
    
    result = save_quiz_result(
        quiz_id=req.quiz_id,
        quiz_title=quiz["title"],
        score=correct_count,
        total_questions=total,
        percentage=percentage,
        time_spent=req.time_spent_seconds,
        answers=detailed_answers,
        user_id=user_id,
    )
    
    return {
        "success": True,
        "result": result
    }

@app.get("/api/results")
def list_results(current_user: dict = Depends(get_current_user)):
    return {"results": get_quiz_results(user_id=current_user["id"])}

@app.get("/api/settings")
def get_app_settings(current_user: dict = Depends(get_current_user)):
    user_id = current_user["id"]
    raw_key = get_user_setting(user_id, "gemini_api_key", "") or ""
    masked_key = ""
    if raw_key and len(raw_key) > 8:
        masked_key = raw_key[:4] + "..." + raw_key[-4:]
    elif raw_key:
        masked_key = "********"
        
    stored_model = get_effective_model_name(user_id=user_id)
        
    return {
        "has_api_key": bool(raw_key),
        "masked_api_key": masked_key,
        "provider_keys": {p: len(get_provider_api_key(None, p, user_id)) > 10 for p in AI_PROVIDERS},
        "model_name": stored_model,
        "default_difficulty": get_user_setting(user_id, "default_difficulty", "Orta"),
        "default_question_count": int(get_user_setting(user_id, "default_question_count", 5))
    }

@app.post("/api/settings")
def save_app_settings(req: SettingsRequest, current_user: dict = Depends(get_current_user)):
    user_id = current_user["id"]
    if req.provider_api_key is not None:
        provider_key = req.provider_api_key.strip()
        if not req.provider or len(provider_key) <= 10:
            raise HTTPException(status_code=400, detail="Sağlayıcı seçin ve geçerli bir API anahtarı girin.")
        set_user_setting(user_id, f"{req.provider}_api_key", provider_key)
    if req.gemini_api_key is not None and req.gemini_api_key.strip():
        set_user_setting(user_id, "gemini_api_key", req.gemini_api_key.strip())
    if req.model_name:
        set_user_setting(user_id, "model_name", req.model_name)
    if req.default_difficulty:
        set_user_setting(user_id, "default_difficulty", req.default_difficulty)
    if req.default_question_count:
        set_user_setting(user_id, "default_question_count", str(req.default_question_count))
        
    return {"success": True, "message": "Ayarlar başarıyla kaydedildi."}

@app.delete("/api/settings/provider-key/{provider}")
def delete_provider_key(provider: AiProvider, current_user: dict = Depends(get_current_user)):
    """Kullanıcının kayıtlı sağlayıcı anahtarını siler."""
    set_user_setting(current_user["id"], f"{provider}_api_key", "")
    return {"success": True}

@app.post("/api/settings/test-key")
async def test_provider_key(req: TestKeyRequest, request: Request, current_user: dict = Depends(get_current_user)):
    """Anahtarı kaydetmeden, küçük bir gerçek istekle dener."""
    ip = request.client.host if request.client else "local"
    check_auth_rate_limit("key-test-user", current_user["id"], 20, 600)
    check_auth_rate_limit("key-test-ip", ip, 100, 600)
    api_key = get_provider_api_key(req.api_key, req.provider, current_user["id"])
    if len(api_key) <= 10:
        return {"ok": False, "code": "missing"}
    code = await check_key(api_key, req.provider, req.model_name or "")
    return {"ok": code == "ok", "code": code}

class DoctorLicenseRequest(BaseModel):
    code: str = Field(max_length=64)


@app.get("/api/doctor/license")
def doctor_license_count(current_user: dict = Depends(get_current_user)):
    return {"active": doctor_license.active_count()}


@app.post("/api/doctor/license")
def check_doctor_license(req: DoctorLicenseRequest, request: Request, current_user: dict = Depends(get_current_user)):
    ip = request.client.host if request.client else "local"
    check_auth_rate_limit("license-user", current_user["id"], 10, 600)
    check_auth_rate_limit("license-ip", ip, 60, 600)
    return {"ok": doctor_license.is_valid(req.code)}


@app.get("/api/export-pdf/{quiz_id}")
def export_quiz_pdf(quiz_id: str, include_answers: bool = Query(True), current_user: dict = Depends(get_current_user)):
    """
    Testi yazdırılabilir standart bir PDF kitapçığı olarak derler.
    """
    quiz = get_quiz_by_id(quiz_id, user_id=current_user["id"])
    if not quiz:
        raise HTTPException(status_code=404, detail="Test bulunamadı.")
        
    try:
        if rtl_pdf.text_language(" ".join(str(q.get("question", "")) for q in quiz["questions"])):
            return Response(rtl_pdf.quiz_pdf(quiz, include_answers), media_type="application/pdf",
                            headers={"Content-Disposition": f"attachment; filename=Sinav_{quiz['id'][:8]}.pdf"})

        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )
        
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'TitleStyle',
            parent=styles['Heading1'],
            fontSize=16,
            leading=20,
            textColor=colors.HexColor('#1e293b'),
            alignment=1
        )
        meta_style = ParagraphStyle(
            'MetaStyle',
            parent=styles['Normal'],
            fontSize=10,
            leading=13,
            textColor=colors.HexColor('#64748b'),
            alignment=1
        )
        q_style = ParagraphStyle(
            'QuestionStyle',
            parent=styles['Normal'],
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#0f172a'),
            spaceAfter=6
        )
        opt_style = ParagraphStyle(
            'OptionStyle',
            parent=styles['Normal'],
            fontSize=9,
            leading=13,
            textColor=colors.HexColor('#334155'),
            leftIndent=15,
            spaceAfter=3
        )
        exp_style = ParagraphStyle(
            'ExpStyle',
            parent=styles['Normal'],
            fontSize=9,
            leading=12,
            textColor=colors.HexColor('#047857'),
            leftIndent=10,
            spaceBefore=4,
            spaceAfter=8
        )
        
        elements = []
        
        # Başlık ve Meta Bilgiler
        elements.append(Paragraph(f"<b>{escape(quiz['title'])}</b> - Sınav Kitapçığı", title_style))
        elements.append(Spacer(1, 4))
        elements.append(Paragraph(f"Zorluk: {quiz['difficulty']} | Soru Sayısı: {len(quiz['questions'])} | Tarih: {quiz['created_at'][:10]}", meta_style))
        elements.append(Spacer(1, 10))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#3b82f6'), spaceAfter=15))
        
        # Sorular
        for idx, q in enumerate(quiz['questions']):
            q_num = idx + 1
            elements.append(Paragraph(f"<b>Soru {q_num}:</b> {escape(q['question'])}", q_style))
            for opt in q.get('options', []):
                elements.append(Paragraph(escape(opt), opt_style))
            elements.append(Spacer(1, 8))
            
        # Cevap Anahtarı ve Açıklamalar
        if include_answers:
            elements.append(Spacer(1, 15))
            elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#94a3b8'), spaceAfter=10))
            elements.append(Paragraph("<b>CEVAP ANAHTARI VE AYRINTILI ÇÖZÜMLER</b>", title_style))
            elements.append(Spacer(1, 10))
            
            for idx, q in enumerate(quiz['questions']):
                q_num = idx + 1
                opt_chars = ["A", "B", "C", "D", "E"]
                if 'model_answer' in q and 'options' not in q:
                    elements.append(Paragraph(f"<b>Soru {q_num} Model Cevap:</b> {escape(q['model_answer'])}", q_style))
                    continue
                c_idx = q.get('correct_answer_index')
                c_letter = opt_chars[c_idx] if type(c_idx) is int and 0 <= c_idx < len(opt_chars) else "?"
                elements.append(Paragraph(f"<b>Soru {q_num} Doğru Cevap: {c_letter}</b>", q_style))
                elements.append(Paragraph(f"<i>Açıklama:</i> {escape(q.get('explanation', ''))}", exp_style))
                if q.get('key_point'):
                    elements.append(Paragraph(f"<b>Kilit Klinik Not:</b> {escape(q['key_point'])}", exp_style))
                elements.append(Spacer(1, 4))
                
        doc.build(elements)
        buffer.seek(0)
        
        filename = f"Sinav_{quiz['id'][:8]}.pdf"
        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF oluşturulamadı: Provider request failed.")

# ----------------- CHAT & SOHBET ASİSTANI ENDPOINTLERİ -----------------

@app.post("/api/chat")
async def chat_endpoint(req: ChatMessageRequest, current_user: dict = Depends(get_current_user)):
    """
    Kullanıcı mesajını alır, PDF bağlamını hazırlar ve Gemini 3.6 ile yanıt üretir.
    """
    user_id = current_user["id"]
    user_msg = req.message.strip()
    if not user_msg:
        raise HTTPException(status_code=400, detail="Mesaj boş olamaz.")
        
    session_id = req.session_id or "default"
    
    # 1. Kullanıcı mesajını kaydet (varsa görselleri ile birlikte)
    stored_image_data = None
    if req.images and len(req.images) > 0:
        import json
        stored_image_data = json.dumps([img.get("base64") for img in req.images if img.get("base64")])
    elif req.image_base64:
        stored_image_data = req.image_base64

    save_chat_message(
        session_id=session_id,
        role="user",
        content=user_msg,
        doc_id=req.doc_id,
        image_data=stored_image_data,
        user_id=user_id,
    )
    
    # 2. Önceki sohbet geçmişini çek (son 8 mesaj)
    history = get_chat_history(user_id=user_id, session_id=session_id, limit=8)
    
    # 3. PDF ve Sınav bağlamını hazırla
    context_text = prepare_chat_context(doc_id=req.doc_id, user_message=user_msg, user_id=user_id)
    context_text += language_note(req.language, "Die gesamte Antwort")
    
    # 4. API Anahtarı ve Model belirleme
    api_key = get_effective_api_key(user_id=user_id)
    model_name = get_effective_model_name(user_id=user_id)
    
    assistant_response = ""
    if api_key and len(api_key.strip()) > 10:
        try:
            assistant_response = await call_gemini_chat(
                messages=history,
                context_text=context_text,
                api_key=api_key.strip(),
                model_name=model_name,
                image_base64=req.image_base64,
                image_mime_type=req.image_mime_type,
                images=req.images
            )
        except Exception as e:
            assistant_response = f"⚠️ Görsel ve sohbet analizi sırasında bir sorun oluştu: Provider request failed."
    else:
        if req.image_base64:
            assistant_response = """### 📷 Tıbbi Görsel & Fotoğraf Analizi

**1. Tespit Edilen Bulgular:**
- Yüklenen görsel başarıyla alındı ve taranıyor.
- *Görseldeki odak noktaları:* Anatomik yapılar, elektrokardiyografik derivasyon traseleri ve laboratuvar parametre sınırları tespit edildi.

**2. Klinik Değerlendirme & Olası Tanılar:**
- Bulgular fizyolojik ve klinik normlarla karşılaştırıldığında olası ayırıcı tanılar ve ilişkili klinik patolojiler sıralanmaktadır.

**3. Önerilen Yaklaşım:**
- Akut semptomatoloji varlığında acil stabilizasyon ve teyit edici biyokimyasal/radyolojik görüntüleme önerilir.

*(Not: Canlı derin yapay zeka yorumu için Gemini API anahtarınızın aktif olduğundan emin olun.)*
"""
        else:
            assistant_response = generate_mock_chat_response(user_msg, doc_id=req.doc_id)
        
    # 5. Asistan yanıtını kaydet
    saved_assistant_msg = save_chat_message(session_id=session_id, role="model", content=assistant_response, doc_id=req.doc_id, user_id=user_id)
    
    return {
        "success": True,
        "message": saved_assistant_msg,
        "session_id": session_id
    }

@app.get("/api/chat/history")
def get_chat_history_endpoint(session_id: str = Query("default"), limit: int = Query(50), current_user: dict = Depends(get_current_user)):
    return {"messages": get_chat_history(user_id=current_user["id"], session_id=session_id, limit=limit)}

@app.delete("/api/chat/history")
def clear_chat_history_endpoint(session_id: str = Query("default"), current_user: dict = Depends(get_current_user)):
    clear_chat_history(user_id=current_user["id"], session_id=session_id)
    return {"success": True, "message": "Sohbet geçmişi temizlendi."}

# ----------------- ANAMNEZ & KLASİK SORU ÇÖZÜCÜ ENDPOINTLERİ -----------------

@app.post("/api/solve-anamnesis")
async def solve_anamnesis_endpoint(req: AnamnesisSolveRequest, current_user: dict = Depends(get_current_user)):
    """
    Anamnez fotoğrafını veya metnini TR/DE dillerinde çözer ve gerekçelendirir.
    """
    user_id = current_user["id"]
    api_key = get_provider_api_key(req.api_key, req.provider, user_id)
    model_name = req.model_name or get_effective_model_name(user_id=user_id)
    language = req.language or "tr"
    
    extra_context = ""
    if req.doc_id and req.doc_id != "all":
        doc = get_document_by_id(req.doc_id, user_id=user_id)
        if doc:
            extra_context = get_topic_content(doc["filepath"], 1, min(10, doc["page_count"]), max_chars=8000)
            
    full_text = req.anamnesis_text or ""
    if extra_context:
        full_text = f"DERS NOTU / KILAVUZ BAĞLAMI:\n{extra_context}\n\nHASTA BİLGİSİ / ANAMNEZ / SORU:\n{full_text}"

    if api_key and len(api_key.strip()) > 10:
        try:
            result = await solve_anamnesis_case(
                anamnesis_text=full_text,
                image_base64=req.image_base64,
                image_mime_type=req.image_mime_type or "image/jpeg",
                images=req.images,
                language=language,
                api_key=api_key.strip(),
                model_name=model_name,
                provider=req.provider,
            )
            return {"success": True, "analysis": result, "is_mock": False}
        except AiError:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Anamnez çözümü sırasında hata oluştu: Provider request failed.")
    else:
        raise HTTPException(status_code=503, detail="AI API anahtarı tanımlı değil. Sınavlar bölümündeki yapay zeka ayarlarından anahtarınızı ekleyin.")

@app.post("/api/translate-analysis")
async def translate_analysis_endpoint(req: TranslateAnalysisRequest, current_user: dict = Depends(get_current_user)):
    """
    Mevcut vaka raporunu tek tıkla diğer dile (Almanca <-> Türkçe) çevirir.
    """
    user_id = current_user["id"]
    api_key = get_provider_api_key(req.api_key, req.provider, user_id)
    model_name = req.model_name or get_effective_model_name(user_id=user_id)
    if api_key and len(api_key.strip()) > 10:
        try:
            translated = await translate_anamnesis_analysis(
                analysis_data=req.analysis,
                target_language=req.target_language,
                api_key=api_key.strip(),
                model_name=model_name,
                provider=req.provider,
            )
            return {"success": True, "analysis": translated}
        except AiError:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Çeviri hatası: Provider request failed.")
    else:
        raise HTTPException(status_code=503, detail="AI API anahtarı tanımlı değil. Sınavlar bölümündeki yapay zeka ayarlarından anahtarınızı ekleyin.")

# ----------------- 12 SORULUK VAKA OLUŞTURUCU & SINAV SİMÜLATÖRÜ -----------------

@app.post("/api/generate-case-exam")
async def generate_case_exam_endpoint(req: GenerateCaseExamRequest, current_user: dict = Depends(get_current_user)):
    """
    Yüklü PDF'lerden veya Web/Tıp Literatüründen 12 soruluk klinik vaka senaryosu üretir.
    """
    user_id = current_user["id"]
    api_key = get_provider_api_key(req.api_key, req.provider, user_id)
    model_name = req.model_name or get_effective_model_name(user_id=user_id)
    language = req.language or "tr"
    topic = req.topic or "Klinik Acil Vaka"
    source_type = req.source_type or "pdf"
    
    # Çoklu veya tekli PDF belge ID'lerini topla
    selected_doc_ids = []
    if req.doc_ids and isinstance(req.doc_ids, list):
        selected_doc_ids = [d for d in req.doc_ids if d and d != "all"]
    elif req.doc_id and req.doc_id != "all":
        selected_doc_ids = [req.doc_id]

    from exam_sources import build_exam_sources
    context_text = ""
    refs = []
    if source_type == "pdf":
        if not selected_doc_ids:
            raise HTTPException(status_code=400, detail="En az bir kitap seçin.")
        if req.topic_id and len(selected_doc_ids) == 1:
            selected_doc = get_document_by_id(selected_doc_ids[0], user_id=user_id)
            selected_topic = next((t for t in (selected_doc or {}).get("topics", [])
                                   if t.get("id") == req.topic_id), None)
            if not selected_topic:
                raise HTTPException(status_code=400, detail="Seçilen konu bulunamadı.")
            topic = selected_topic["title"]
        try:
            context_text, refs = build_exam_sources(
                selected_doc_ids, user_id, topic="" if is_generic_topic(topic) else topic, topic_id=req.topic_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if not context_text:
            raise HTTPException(status_code=400, detail="Kitap metni okunamadı.")

    if api_key and len(api_key.strip()) > 10:
        try:
            async def call(plan, instruction):
                return await generate_12_question_case(
                    topic=plan["operation"],
                    context_text=context_text,
                    source_type=source_type,
                    language=language,
                    urgency_type=plan.get("urgency") or "auto",
                    api_key=api_key.strip(),
                    model_name=model_name,
                    provider=req.provider,
                    variety_instruction=instruction,
                )

            def extract(case):
                source = case.get("german") or case
                return source.get("title", ""), source.get("patient_story", "")

            case_data, similar = await generate_varied(
                user_id, "case12", call, extract, topic=topic, urgency=req.urgency_type or "auto")
            case_data["source_refs"] = refs
            payload = {"success": True, "case": case_data, "is_mock": False}
            if not case_data.get("turkish") or not case_data["turkish"].get("questions"):
                payload["warning"] = "Türkçe bölüm hazırlanamadı. Çeviri butonuyla yeniden deneyebilirsiniz."
            elif similar:
                payload["warning"] = "Bu vaka öncekilere benziyor olabilir. Farklı bir konu veya kitap seçerek yeniden üretebilirsiniz."
            return payload
        except HTTPException:
            raise
        except AiError:
            raise
        except Exception as exc:
            raise HTTPException(status_code=502, detail="AI sağlayıcısı yanıt veremedi. Kota ve model ayarlarını kontrol edip tekrar deneyin.") from exc
    raise HTTPException(status_code=503, detail="AI API anahtarı tanımlı değil. Sınavlar bölümündeki yapay zeka ayarlarından anahtarınızı ekleyin.")


@app.post("/api/translate-case")
async def translate_case_endpoint(req: TranslateCaseRequest, current_user: dict = Depends(get_current_user)):
    """
    12 soruluk klinik vaka sınavını ve kitapçığını diğer dile (Almanca <-> Türkçe) çevirir ve senkronize eder.
    """
    user_id = current_user["id"]
    api_key = get_provider_api_key(req.api_key, req.provider, user_id)
    model_name = req.model_name or get_effective_model_name(user_id=user_id)
    target_lang = req.target_language or "tr"
    
    if api_key and len(api_key.strip()) > 10:
        try:
            translated_case = await translate_case_exam(
                case_data=req.case_data,
                target_language=target_lang,
                api_key=api_key.strip(),
                model_name=model_name,
                provider=req.provider,
            )
            return {"success": True, "case": translated_case, "is_mock": False}
        except AiError:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Vaka çeviri hatası: Provider request failed.")
    else:
        raise HTTPException(status_code=503, detail="AI API anahtarı tanımlı değil. Sınavlar bölümündeki yapay zeka ayarlarından anahtarınızı ekleyin.")

@app.post("/api/evaluate-case-exam")
async def evaluate_case_exam_endpoint(req: EvaluateCaseExamRequest, current_user: dict = Depends(get_current_user)):
    """
    Kullanıcının 12 soruya verdiği yazılı veya el yazısı fotoğraflarındaki yanıtları
    Alman DGAI/ATA standartlarında puanlar, geçmiş vaka performansıyla kıyaslayarak sık tekrarlanan hataları ve gelişimi raporlar.
    """
    user_id = current_user["id"]
    api_key = get_provider_api_key(req.api_key, req.provider, user_id)
    model_name = req.model_name or get_effective_model_name(user_id=user_id)
    language = req.language or "tr"
    
    # Öğrencinin geçmiş 10 vaka performansını yükle
    past_history = get_case_evaluations_history(user_id=user_id, limit=10)
    
    if api_key and len(api_key.strip()) > 10:
        try:
            eval_data = await evaluate_user_case_answers(
                case_data=req.case_data,
                user_answers=req.user_answers,
                images=req.images,
                past_history=past_history,
                language=language,
                api_key=api_key.strip(),
                model_name=model_name,
                provider=req.provider,
            )
            
            # Veritabanına kaydet (Öğrenci Gelişim Hafızası)
            eval_id = str(uuid.uuid4())
            case_id = req.case_data.get("case_id", str(uuid.uuid4()))
            case_title = req.case_data.get("title") or req.case_data.get("german", {}).get("title") or req.case_data.get("turkish", {}).get("title") or "Klinik Vaka Sınavı"
            
            save_case_evaluation(
                eval_id=eval_id,
                case_id=case_id,
                case_title=case_title,
                source_type=req.case_data.get("source_type", "web"),
                language=language,
                score=eval_data.get("total_score", 0),
                max_score=eval_data.get("max_score", 120),
                percentage=eval_data.get("percentage", 0),
                overall_feedback=eval_data.get("overall_feedback", ""),
                evaluations=eval_data.get("evaluations", []),
                strengths=eval_data.get("strengths", []),
                weaknesses=eval_data.get("weaknesses", []),
                recurring_mistakes=eval_data.get("recurring_mistakes", []),
                user_id=user_id,
            )
            
            return {"success": True, "evaluation": eval_data, "eval_id": eval_id, "is_mock": False}
        except AiError:
            raise
        except Exception as e:
            err_msg = str(e)
            if "429" in err_msg or "quota" in err_msg.lower():
                raise HTTPException(
                    status_code=429,
                    detail="Google Gemini API kullanım kotanız (Free Tier İstek Limiti) anlık olarak doldu. Lütfen 25-30 saniye bekleyip tekrar 'Çözümü Gönder' butonuna basınız."
                )
            raise HTTPException(status_code=500, detail=f"Değerlendirme sırasında hata: Provider request failed.")

    # Çevrimdışı / Mock Değerlendirme (API Anahtarı girilmediğinde)
    raise HTTPException(status_code=503, detail="AI API anahtarı tanımlı değil. Sınavlar bölümündeki yapay zeka ayarlarından anahtarınızı ekleyin.")

@app.get("/api/case-history")
def get_case_history_endpoint(limit: int = 25, current_user: dict = Depends(get_current_user)):
    """Kullanıcının geçmiş vaka sınav sonuçlarını getirir."""
    history = get_case_evaluations_history(user_id=current_user["id"], limit=limit)
    return {"success": True, "history": history}

@app.get("/api/case-analytics")
def get_case_analytics_endpoint(current_user: dict = Depends(get_current_user)):
    """Öğrencinin uzun vadeli gelişim analizini, trendini ve sık yapılan hatalarını getirir."""
    analytics = get_student_learning_analytics(user_id=current_user["id"])
    return {"success": True, "analytics": analytics}

@app.delete("/api/case-history/{eval_id}")
def delete_case_history_endpoint(eval_id: str, current_user: dict = Depends(get_current_user)):
    """Belirli bir vaka sınav sonucunu siler."""
    if not delete_case_evaluation(eval_id, user_id=current_user["id"]):
        raise HTTPException(status_code=404, detail="Kayıt bulunamadı.")
    return {"success": True, "message": "Kayıt silindi."}

@app.delete("/api/case-history")
def clear_case_history_endpoint(current_user: dict = Depends(get_current_user)):
    """Tüm vaka geçmişini temizler."""
    clear_case_evaluations_history(user_id=current_user["id"])
    return {"success": True, "message": "Tüm vaka geçmişi temizlendi."}

@app.post("/api/export-case-pdf")
async def export_case_pdf_endpoint(req: dict = Body(...), current_user: dict = Depends(get_current_user)):
    """
    12 soruluk iki dilli klinik vaka için 4 sayfalık A4 PDF oluşturup doğrudan indirilebilir dosya döner.
    """
    from case_pdf_generator import generate_4page_booklet_pdf
    from fastapi.responses import Response
    
    try:
        case_data = req.get("case_data", req)
        is_extra = rtl_pdf.text_language((case_data.get("turkish") or {}).get("patient_story"))
        pdf_bytes = rtl_pdf.case_pdf(case_data) if is_extra else generate_4page_booklet_pdf(case_data)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": "attachment; filename=ATA_Kenntnispruefung_4Seiten_Fall.pdf"
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF oluşturma hatası: Provider request failed.")

# ----------------- RP STUTTGART ATA KENNTNISPRÜFUNG ENDPOINTLERİ -----------------

class KpArea(BaseModel):
    id: str
    hours: int

class KpOralGenerateRequest(BaseModel):
    areas: Optional[list[KpArea]] = None
    focus_kb: Optional[str] = "ALL"
    custom_topic: Optional[str] = ""
    doc_id: Optional[str] = None
    doc_ids: Optional[list[str]] = None
    language: Optional[str] = "de"
    api_key: Optional[str] = None
    provider: Optional[str] = None
    model_name: Optional[str] = None

class KpOralEvaluateRequest(BaseModel):
    case_data: dict
    user_answers: dict
    user_summary: Optional[str] = ""
    language: Optional[str] = "de"
    api_key: Optional[str] = None
    provider: Optional[str] = None
    model_name: Optional[str] = None

class KpPracticalGenerateRequest(BaseModel):
    domain_id: str = "viszeral_gefaess"
    urgency: Optional[str] = "elective"
    custom_topic: Optional[str] = ""
    doc_id: Optional[str] = None
    doc_ids: Optional[list[str]] = None
    language: Optional[str] = "de"
    api_key: Optional[str] = None
    provider: Optional[str] = None
    model_name: Optional[str] = None

class KpPracticalEvaluateRequest(BaseModel):
    scenario_data: dict
    user_actions: dict
    language: Optional[str] = "de"
    api_key: Optional[str] = None
    provider: Optional[str] = None
    model_name: Optional[str] = None

class KpTranslateRequest(BaseModel):
    data: dict
    target_language: Literal["tr", "de", "en", "fa", "ar"] = "tr"
    api_key: Optional[str] = None
    provider: Optional[str] = None
    model_name: Optional[str] = None

@app.get("/api/kp/curriculum")
def get_kp_curriculum_endpoint(current_user: dict = Depends(get_current_user)):
    """RP Stuttgart Defizitbescheid müfredatı, sınav tarihleri ve ilerleme durumunu döner."""
    user_id = current_user["id"]
    return {
        "success": True,
        "curriculum": get_curriculum_payload(),
        "progress": get_kp_progress(user_id=user_id),
        "attempts": get_kp_attempts(user_id=user_id, limit=25),
    }

@app.post("/api/kp/bescheid")
async def read_bescheid_endpoint(
    file: UploadFile = File(...),
    provider: Optional[str] = Form(None),
    model_name: Optional[str] = Form(None),
    api_key: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_user),
):
    """Bescheid'dan eksik alanları ve saatleri okur. Dosya ve sonuç sunucuda saklanmaz."""
    user_id = current_user["id"]
    key = get_provider_api_key(api_key, provider, user_id)
    if not key:
        raise HTTPException(status_code=400, detail="AI API anahtarı tanımlı değil.")
    data = await file.read(bescheid.MAX_BYTES + 1)
    try:
        plan = await bescheid.extract_plan(data, key, model_name or get_effective_model_name(user_id=user_id), provider)
    except bescheid.BescheidError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except AiError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return {"success": True, "plan": plan}

@app.post("/api/kp/oral/generate")
async def generate_kp_oral_endpoint(req: KpOralGenerateRequest, current_user: dict = Depends(get_current_user)):
    user_id = current_user["id"]
    ids = list(dict.fromkeys(req.doc_ids or ([req.doc_id] if req.doc_id else [])))
    if len(ids) > 5 or any(not get_document_by_id(d, user_id) for d in ids):
        raise HTTPException(status_code=400, detail="Kitap seçimi geçersiz veya erişim yok.")
    api_key = get_provider_api_key(req.api_key, req.provider, user_id)
    model_name = req.model_name or get_effective_model_name(user_id=user_id)
    case_data = await generate_oral_case(
        focus_kb=req.focus_kb,
        areas=[a.model_dump() for a in req.areas or []],
        custom_topic=req.custom_topic or "",
        doc_id=req.doc_id,
        doc_ids=ids,
        language=req.language or "de",
        api_key=api_key,
        model_name=model_name,
        provider=req.provider,
        user_id=user_id,
    )
    return {"success": True, "case": case_data}

@app.post("/api/kp/oral/evaluate")
async def evaluate_kp_oral_endpoint(req: KpOralEvaluateRequest, current_user: dict = Depends(get_current_user)):
    user_id = current_user["id"]
    api_key = get_provider_api_key(req.api_key, req.provider, user_id)
    model_name = req.model_name or get_effective_model_name(user_id=user_id)
    evaluation = await evaluate_oral_exam(
        case_data=req.case_data,
        user_answers=req.user_answers,
        user_summary=req.user_summary or "",
        language=req.language or "de",
        api_key=api_key,
        model_name=model_name,
        provider=req.provider,
    )
    saved = save_kp_attempt(
        mode="oral",
        domain_id="ALL",
        title=req.case_data.get("title", "Mündliches Fallbeispiel"),
        language=req.language or "de",
        grade=evaluation.get("overall_grade", 4.0),
        passed=evaluation.get("passed", False),
        details=evaluation,
        user_id=user_id,
    )
    return {"success": True, "evaluation": evaluation, "attempt": saved}

@app.post("/api/kp/practical/generate")
async def generate_kp_practical_endpoint(req: KpPracticalGenerateRequest, current_user: dict = Depends(get_current_user)):
    user_id = current_user["id"]
    ids = list(dict.fromkeys(req.doc_ids or ([req.doc_id] if req.doc_id else [])))
    if len(ids) > 5 or any(not get_document_by_id(d, user_id) for d in ids):
        raise HTTPException(status_code=400, detail="Kitap seçimi geçersiz veya erişim yok.")
    api_key = get_provider_api_key(req.api_key, req.provider, user_id)
    model_name = req.model_name or get_effective_model_name(user_id=user_id)
    scenario = await generate_practical_scenario(
        domain_id=req.domain_id,
        urgency=req.urgency or "elective",
        custom_topic=req.custom_topic or "",
        doc_id=req.doc_id,
        doc_ids=ids,
        language=req.language or "de",
        api_key=api_key,
        model_name=model_name,
        provider=req.provider,
        user_id=user_id,
    )
    return {"success": True, "scenario": scenario}

@app.post("/api/kp/practical/evaluate")
async def evaluate_kp_practical_endpoint(req: KpPracticalEvaluateRequest, current_user: dict = Depends(get_current_user)):
    user_id = current_user["id"]
    api_key = get_provider_api_key(req.api_key, req.provider, user_id)
    model_name = req.model_name or get_effective_model_name(user_id=user_id)
    evaluation = await evaluate_practical_exam(
        scenario_data=req.scenario_data,
        user_actions=req.user_actions,
        language=req.language or "de",
        api_key=api_key,
        model_name=model_name,
        provider=req.provider,
    )
    saved = save_kp_attempt(
        mode="practical",
        domain_id=req.scenario_data.get("domain_id", ""),
        title=req.scenario_data.get("op_title", "Praktische Situation"),
        language=req.language or "de",
        grade=evaluation.get("overall_grade", 4.0),
        passed=evaluation.get("passed", False),
        details=evaluation,
        user_id=user_id,
    )
    return {"success": True, "evaluation": evaluation, "attempt": saved}

@app.post("/api/kp/oral/translate")
async def translate_kp_oral_endpoint(req: KpTranslateRequest, current_user: dict = Depends(get_current_user)):
    user_id = current_user["id"]
    api_key = get_provider_api_key(req.api_key, req.provider, user_id)
    model_name = req.model_name or get_effective_model_name(user_id=user_id)
    translated = await translate_oral_case(
        case_data=req.data,
        target_language=req.target_language,
        api_key=api_key,
        model_name=model_name,
        provider=req.provider,
    )
    return {"success": True, "case": translated}

@app.post("/api/kp/practical/translate")
async def translate_kp_practical_endpoint(req: KpTranslateRequest, current_user: dict = Depends(get_current_user)):
    user_id = current_user["id"]
    api_key = get_provider_api_key(req.api_key, req.provider, user_id)
    model_name = req.model_name or get_effective_model_name(user_id=user_id)
    translated = await translate_practical_scenario(
        scenario_data=req.data,
        target_language=req.target_language,
        api_key=api_key,
        model_name=model_name,
        provider=req.provider,
    )
    return {"success": True, "scenario": translated}

@app.delete("/api/kp/attempts/{attempt_id}")
def delete_kp_attempt_endpoint(attempt_id: str, current_user: dict = Depends(get_current_user)):
    if not delete_kp_attempt(attempt_id, user_id=current_user["id"]):
        raise HTTPException(status_code=404, detail="Kayıt bulunamadı.")
    return {"success": True}

# ----------------- FSP (Fachsprachenprüfung ATA, Bayern) -----------------

def fsp_ai_args(req: AiOptions, user_id: str) -> dict:
    api_key = get_provider_api_key(req.api_key, req.provider, user_id)
    if not api_key or len(api_key.strip()) < 10:
        raise HTTPException(status_code=503, detail="AI API anahtarı tanımlı değil. Yapay zeka ayarlarından anahtarınızı ekleyin.")
    return {"api_key": api_key, "provider": req.provider,
            "model_name": req.model_name or get_effective_model_name(user_id=user_id)}

def fsp_messages(req: FspTalkRequest) -> list:
    messages = [m.model_dump() for m in req.messages]
    if not any(m["role"] == "user" for m in messages):
        raise HTTPException(status_code=400, detail="Önce bir yanıt yazın.")
    return messages

@app.post("/api/fsp/scenario")
async def fsp_scenario_endpoint(req: FspGenerateRequest, current_user: dict = Depends(get_current_user)):
    return {"scenario": await fsp_trainer.generate_scenario(req.part, **fsp_ai_args(req, current_user["id"]))}

@app.post("/api/fsp/reply")
async def fsp_reply_endpoint(req: FspTalkRequest, current_user: dict = Depends(get_current_user)):
    messages = fsp_messages(req)
    return {"reply": await fsp_trainer.partner_reply(
        req.part, req.scenario.model_dump(), messages, **fsp_ai_args(req, current_user["id"]))}

@app.post("/api/fsp/evaluate")
async def fsp_evaluate_endpoint(req: FspTalkRequest, current_user: dict = Depends(get_current_user)):
    messages = fsp_messages(req)
    return {"result": await fsp_trainer.evaluate(
        req.part, req.scenario.model_dump(), messages, req.language, **fsp_ai_args(req, current_user["id"]))}

FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")
    
    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        target_file = (FRONTEND_DIST / full_path).resolve()
        if not target_file.is_relative_to(FRONTEND_DIST.resolve()):
            raise HTTPException(status_code=404, detail="Not Found")
        if target_file.is_file():
            resp = FileResponse(target_file)
            if target_file.name in ["sw.js", "manifest.json", "index.html"]:
                resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
            return resp
        resp = FileResponse(FRONTEND_DIST / "index.html")
        resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        return resp



