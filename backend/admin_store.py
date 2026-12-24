"""Account approval and invitation storage. All mutations are transactional."""
import hashlib
import secrets
import time
import uuid
from datetime import datetime, timezone

import db


def _now():
    return datetime.now(timezone.utc).isoformat()


def _audit(conn, actor, action, target):
    conn.execute("INSERT INTO admin_audit VALUES (?, ?, ?, ?, ?)",
                 (str(uuid.uuid4()), actor, action, target, _now()))


def _hash(code):
    return hashlib.sha256(code.encode()).hexdigest()


def register_account(username, password_hash, bootstrap=False, invitation=None):
    conn = db.get_db_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
            raise ValueError("duplicate")
        if bootstrap and conn.execute("SELECT 1 FROM users WHERE role = 'admin'").fetchone():
            raise ValueError("admin_exists")
        if invitation:
            row = conn.execute("SELECT * FROM invitations WHERE code_hash = ?", (_hash(invitation),)).fetchone()
            if not row or row["revoked"] or row["expires_at"] <= int(time.time()) or row["uses"] >= row["max_uses"]:
                raise ValueError("invalid_invite")
            conn.execute("UPDATE invitations SET uses = uses + 1 WHERE id = ?", (row["id"],))
        uid = str(uuid.uuid4())
        role, status = ("admin", "approved") if bootstrap else ("user", "pending")
        conn.execute("INSERT INTO users (id, username, password_hash, created_at, role, status, plan) "
                     "VALUES (?, ?, ?, ?, ?, ?, 'free')", (uid, username, password_hash, _now(), role, status))
        if bootstrap:
            _audit(conn, uid, "bootstrap", uid)
        conn.commit()
        return db.get_user_by_id(uid)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def create_guest():
    """Parolasız misafir hesabı. Parola özeti geçersiz olduğu için bu hesapla giriş yapılamaz."""
    uid = str(uuid.uuid4())
    conn = db.get_db_connection()
    try:
        conn.execute("INSERT INTO users (id, username, password_hash, created_at, role, status, plan) "
                     "VALUES (?, ?, '!', ?, 'guest', 'approved', 'free')", (uid, "misafir-" + uid[:12], _now()))
        conn.commit()
    finally:
        conn.close()
    return db.get_user_by_id(uid)


def list_users():
    conn = db.get_db_connection()
    try:
        return [dict(row) for row in conn.execute(
            "SELECT id, username, created_at, role, status, plan FROM users ORDER BY created_at DESC")]
    finally:
        conn.close()


def update_user(actor, target, status=None, plan=None):
    conn = db.get_db_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT role FROM users WHERE id = ?", (target,)).fetchone()
        if not row:
            raise ValueError("not_found")
        if row["role"] == "admin":
            raise ValueError("admin_protected")
        if status is not None:
            conn.execute("UPDATE users SET status = ? WHERE id = ?", (status, target))
        if plan is not None:
            conn.execute("UPDATE users SET plan = ? WHERE id = ?", (plan, target))
        _audit(conn, actor, "update:" + str(status or "") + ":" + str(plan or ""), target)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def create_invitation(actor, hours, max_uses):
    code = secrets.token_urlsafe(24)
    iid = str(uuid.uuid4())
    conn = db.get_db_connection()
    try:
        expires = int(time.time()) + hours * 3600
        conn.execute("INSERT INTO invitations (id, code_hash, created_by, created_at, expires_at, max_uses) "
                     "VALUES (?, ?, ?, ?, ?, ?)", (iid, _hash(code), actor, _now(), expires, max_uses))
        _audit(conn, actor, "create_invitation", iid)
        conn.commit()
        return {"id": iid, "code": code, "expires_at": expires, "max_uses": max_uses}
    finally:
        conn.close()


def list_invitations():
    conn = db.get_db_connection()
    try:
        return [dict(row) for row in conn.execute(
            "SELECT id, created_at, expires_at, max_uses, uses, revoked FROM invitations ORDER BY created_at DESC")]
    finally:
        conn.close()


def revoke_invitation(actor, iid):
    conn = db.get_db_connection()
    try:
        result = conn.execute("UPDATE invitations SET revoked = 1 WHERE id = ?", (iid,))
        if not result.rowcount:
            raise ValueError("not_found")
        _audit(conn, actor, "revoke_invitation", iid)
        conn.commit()
    finally:
        conn.close()


def stats():
    conn = db.get_db_connection()
    try:
        return {
            "users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
            "pending": conn.execute("SELECT COUNT(*) FROM users WHERE status = 'pending'").fetchone()[0],
            "approved": conn.execute("SELECT COUNT(*) FROM users WHERE status = 'approved'").fetchone()[0],
            "premium": conn.execute("SELECT COUNT(*) FROM users WHERE plan = 'premium'").fetchone()[0],
            "documents": conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0],
            "quiz_results": conn.execute("SELECT COUNT(*) FROM quiz_results").fetchone()[0],
        }
    finally:
        conn.close()
