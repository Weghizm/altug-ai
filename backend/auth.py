import base64
import hashlib
import hmac
import json
import os
import secrets
import time
import threading
from collections import deque
from pathlib import Path
from typing import Dict, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from db import DATA_DIR, get_user_by_id

TOKEN_TTL_SECONDS = 7 * 24 * 60 * 60  # 7 days
_SECRET_FILE = DATA_DIR / ".auth_secret"
_bearer_scheme = HTTPBearer(auto_error=False)
_attempts = {}
_attempt_lock = threading.Lock()


def check_auth_rate_limit(kind: str, identity: str, limit: int, window: int):
    """Bounded, process-local sliding window. Deploy a shared limiter for multiple workers."""
    now = time.monotonic()
    key = (kind, identity)
    with _attempt_lock:
        if key not in _attempts and len(_attempts) >= 4096:
            for old_key in list(_attempts):
                times, expiry = _attempts[old_key]
                if expiry <= now:
                    del _attempts[old_key]
            if len(_attempts) >= 4096:
                raise HTTPException(429, "Too many authentication attempts.")
        times, _ = _attempts.get(key, (deque(), now + window))
        while times and times[0] <= now - window:
            times.popleft()
        if len(times) >= limit:
            raise HTTPException(429, "Too many authentication attempts.",
                                headers={"Retry-After": str(max(1, int(times[0] + window - now)))})
        times.append(now)
        _attempts[key] = (times, now + window)


def reset_auth_rate_limit(kind: str, identity: str):
    with _attempt_lock:
        _attempts.pop((kind, identity), None)


def _get_auth_secret() -> bytes:
    env_secret = os.environ.get("AUTH_SECRET", "").strip()
    if env_secret:
        return env_secret.encode("utf-8")

    os.makedirs(DATA_DIR, exist_ok=True)
    if _SECRET_FILE.exists():
        raw = _SECRET_FILE.read_text(encoding="utf-8").strip()
        if raw:
            return raw.encode("utf-8")

    generated = secrets.token_urlsafe(48)
    try:
        fd = os.open(_SECRET_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        raw = _SECRET_FILE.read_text(encoding="utf-8").strip()
        if not raw:
            raise RuntimeError("Authentication secret is not ready.")
        return raw.encode("utf-8")
    with os.fdopen(fd, "w", encoding="utf-8") as file:
        file.write(generated)
    return generated.encode("utf-8")


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode((data + padding).encode("ascii"))


DUMMY_PASSWORD_HASH = "scrypt$" + _b64url_encode(bytes(16)) + "$" + _b64url_encode(bytes(32))


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
    return f"scrypt${_b64url_encode(salt)}${_b64url_encode(derived)}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, salt_b64, hash_b64 = stored_hash.split("$", 2)
        if scheme != "scrypt":
            return False
        salt = _b64url_decode(salt_b64)
        expected = _b64url_decode(hash_b64)
        derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=len(expected))
        return hmac.compare_digest(derived, expected)
    except Exception:
        return False


def create_access_token(user_id: str, username: str, ttl_seconds: int = TOKEN_TTL_SECONDS, token_version: int = 0) -> str:
    now = int(time.time())
    payload = {
        "sub": user_id,
        "username": username,
        "iat": now,
        "exp": now + ttl_seconds,
        "ver": token_version,
    }
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    sig = hmac.new(_get_auth_secret(), payload_b64.encode("ascii"), hashlib.sha256).digest()
    return f"{payload_b64}.{_b64url_encode(sig)}"


def decode_access_token(token: str) -> Optional[Dict]:
    try:
        parts = token.split(".")
        if len(parts) != 2:
            return None
        payload_b64, sig_b64 = parts
        expected_sig = hmac.new(_get_auth_secret(), payload_b64.encode("ascii"), hashlib.sha256).digest()
        actual_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, actual_sig):
            return None
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        if not payload.get("sub"):
            return None
        return payload
    except Exception:
        return None


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
) -> Dict:
    if not credentials or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Oturum açmanız gerekiyor.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload = decode_access_token(credentials.credentials)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Geçersiz veya süresi dolmuş oturum.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = get_user_by_id(payload["sub"])
    if not user or user["status"] != "approved" or payload.get("ver", 0) != user["token_version"]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Kullanıcı bulunamadı.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user
