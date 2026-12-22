"""Endpointy uwierzytelniania kont."""
from __future__ import annotations

import re
import secrets
import sqlite3
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Header, Request

try:
    from server.core.deps import (
        DomainException,
        _get_setting_value,
        _issue_token_response,
        log_audit,
        require_current_user,
    )
    from server.core.rate_limit import (
        LOGIN_LIMIT,
        LOGIN_WINDOW_SECONDS,
        ROLE_LOGIN_LIMIT,
        ROLE_LOGIN_WINDOW_SECONDS,
        enforce_rate_limit,
        limiter,
    )
    from server.core.schemas import (
        LoginRequest,
        RoleLoginRequest,
    )
    from server.core.utils import hash_password, password_needs_rehash, utc_now, verify_password
    from server.db.database import (
        get_db,
        hash_token,
    )
except ImportError:
    from core.deps import (
        DomainException,
        _get_setting_value,
        _issue_token_response,
        log_audit,
        require_current_user,
    )
    from core.rate_limit import (
        LOGIN_LIMIT,
        LOGIN_WINDOW_SECONDS,
        ROLE_LOGIN_LIMIT,
        ROLE_LOGIN_WINDOW_SECONDS,
        enforce_rate_limit,
        limiter,
    )
    from core.schemas import (
        LoginRequest,
        RoleLoginRequest,
    )
    from core.utils import hash_password, password_needs_rehash, utc_now, verify_password
    from db.database import (
        get_db,
        hash_token,
    )

router = APIRouter()

# ==============================================================================
# 6.2 Uwierzytelnianie kont
# ==============================================================================
@router.post("/api/v1/auth/login", tags=["Auth"])
def login(req: LoginRequest, request: Request, db: sqlite3.Connection = Depends(get_db)):
    rate_key = enforce_rate_limit(request, "login", LOGIN_LIMIT, LOGIN_WINDOW_SECONDS)
    cursor = db.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ? AND is_active = 1", (req.username.strip(),))
    user = cursor.fetchone()
    
    if not user or not verify_password(req.password, user["password_hash"]):
        raise DomainException(401, "UNAUTHENTICATED", "Niepoprawny login lub hasło.")
    limiter.reset(rate_key)
    if password_needs_rehash(user["password_hash"]):
        cursor.execute(
            "UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?",
            (hash_password(req.password), utc_now(), user["id"]),
        )

    token = secrets.token_urlsafe(32)
    now_dt = datetime.now(UTC)
    expires_dt = now_dt + timedelta(days=7)
    
    cursor.execute("""
        INSERT INTO auth_tokens (token, user_id, created_at, expires_at)
        VALUES (?, ?, ?, ?)
    """, (hash_token(token), user["id"], utc_now(), expires_dt.strftime("%Y-%m-%dT%H:%M:%SZ")))
    db.commit()

    log_audit(db, "user", user["id"], "user_logged_in", "user", user["id"])

    return {
        "access_token": token,
        "token": token,
        "token_type": "Bearer",
        "user": {
            "id": user["id"],
            "username": user["username"],
            "display_name": user["display_name"],
            "role": user["role"],
            "room_id": user["room_id"]
        }
    }


@router.get("/api/v1/public/login-config", tags=["Auth"])
def public_login_config(db: sqlite3.Connection = Depends(get_db)):
    mode = _get_setting_value(db, "login_mode", "classic")
    return {
        "login_mode": mode,
        "guide_available": bool(_get_setting_value(db, "guide_shared_password_hash")),
        "operator_available": bool(_get_setting_value(db, "operator_shared_password_hash")),
    }

@router.post("/api/v1/auth/role-login", tags=["Auth"])
def role_login(req: RoleLoginRequest, request: Request, db: sqlite3.Connection = Depends(get_db)):
    rate_key = enforce_rate_limit(request, "role-login", ROLE_LOGIN_LIMIT, ROLE_LOGIN_WINDOW_SECONDS)
    if _get_setting_value(db, "login_mode", "classic") != "tabbed":
        raise DomainException(403, "FEATURE_DISABLED", "Logowanie w zakładkach jest wyłączone.")

    if req.mode == "guide":
        stored = _get_setting_value(db, "guide_shared_password_hash", "")
        if not stored or not verify_password(req.password, stored):
            raise DomainException(401, "UNAUTHENTICATED", "Niepoprawne hasło oprowadzającego.")
        if password_needs_rehash(stored):
            db.execute(
                "UPDATE system_settings SET value = ? WHERE key = 'guide_shared_password_hash'",
                (hash_password(req.password),),
            )
            db.commit()
        if req.user_id:
            existing = db.execute(
                "SELECT * FROM users WHERE id = ? AND role = 'guide' AND is_active = 1",
                (req.user_id,),
            ).fetchone()
            if existing:
                limiter.reset(rate_key)
                return _issue_token_response(db, existing)
        numbers = []
        for row in db.execute("SELECT username FROM users WHERE username LIKE 'guide_%'"):
            suffix = row["username"].split("_")[-1]
            if suffix.isdigit():
                numbers.append(int(suffix))
        number = (max(numbers) + 1) if numbers else 0
        now = utc_now()
        user_id = str(uuid.uuid4())
        db.execute("""
            INSERT INTO users (id, username, password_hash, display_name, role, room_id, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, 'guide', NULL, 1, ?, ?)
        """, (user_id, f"guide_{number}", stored, f"Oprowadzający {number}", now, now))
        db.commit()
        user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        limiter.reset(rate_key)
        return _issue_token_response(db, user)

    stored = _get_setting_value(db, "operator_shared_password_hash", "")
    if not stored or not verify_password(req.password, stored):
        raise DomainException(401, "UNAUTHENTICATED", "Niepoprawne hasło operatora.")
    if password_needs_rehash(stored):
        db.execute(
            "UPDATE system_settings SET value = ? WHERE key = 'operator_shared_password_hash'",
            (hash_password(req.password),),
        )
        db.commit()
    if not req.room_id:
        raise DomainException(400, "VALIDATION_ERROR", "Wybierz salę.")
    room = db.execute("SELECT id FROM rooms WHERE id = ?", (req.room_id,)).fetchone()
    if not room:
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Sala nie istnieje.")
    user = db.execute(
        "SELECT * FROM users WHERE role = 'operator' AND room_id = ? AND is_active = 1",
        (req.room_id,),
    ).fetchone()
    if not user:
        now = utc_now()
        user_id = str(uuid.uuid4())
        username = "operator_" + re.sub(r"[^A-Za-z0-9]+", "_", req.room_id).strip("_").lower()
        db.execute("""
            INSERT INTO users (id, username, password_hash, display_name, role, room_id, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, 'operator', ?, 1, ?, ?)
        """, (user_id, username, stored, f"Operator Sali {req.room_id}", req.room_id, now, now))
        db.commit()
        user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    limiter.reset(rate_key)
    return _issue_token_response(db, user)

@router.post("/api/v1/auth/logout", tags=["Auth"])
def logout(authorization: str | None = Header(None), db: sqlite3.Connection = Depends(get_db)):
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ")[1]
        cursor = db.cursor()
        cursor.execute("DELETE FROM auth_tokens WHERE token = ?", (hash_token(token),))
        db.commit()
    return {"status": "success", "message": "Wylogowano pomyślnie."}

@router.post("/api/v1/auth/refresh", tags=["Auth"])
def refresh_token(authorization: str | None = Header(None), db: sqlite3.Connection = Depends(get_db)):
    if not authorization or not authorization.startswith("Bearer "):
        raise DomainException(401, "UNAUTHENTICATED", "Brak tokena do odświeżenia.")
    token = authorization.split(" ")[1]
    cursor = db.cursor()
    cursor.execute("""
        SELECT a.*, u.id as u_id, u.username, u.display_name, u.role, u.room_id
        FROM auth_tokens a
        JOIN users u ON a.user_id = u.id
        WHERE a.token = ? AND a.expires_at > ? AND u.is_active = 1
    """, (hash_token(token), utc_now()))
    row = cursor.fetchone()
    if not row:
        raise DomainException(401, "UNAUTHENTICATED", "Token wygasł lub jest nieprawidłowy.")
    
    new_token = secrets.token_urlsafe(32)
    now_dt = datetime.now(UTC)
    expires_dt = now_dt + timedelta(days=7)
    cursor.execute("DELETE FROM auth_tokens WHERE token = ?", (hash_token(token),))
    cursor.execute("""
        INSERT INTO auth_tokens (token, user_id, created_at, expires_at)
        VALUES (?, ?, ?, ?)
    """, (hash_token(new_token), row["u_id"], utc_now(), expires_dt.strftime("%Y-%m-%dT%H:%M:%SZ")))
    db.commit()
    return {
        "access_token": new_token,
        "token": new_token,
        "token_type": "Bearer",
        "user": {
            "id": row["u_id"],
            "username": row["username"],
            "display_name": row["display_name"],
            "role": row["role"],
            "room_id": row["room_id"]
        }
    }

@router.get("/api/v1/auth/me", tags=["Auth"])
def get_me(user: sqlite3.Row = Depends(require_current_user)):
    return {
        "id": user["id"],
        "username": user["username"],
        "display_name": user["display_name"],
        "role": user["role"],
        "room_id": user["room_id"],
        "is_active": bool(user["is_active"])
    }

