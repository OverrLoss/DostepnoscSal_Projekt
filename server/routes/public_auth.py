"""Wszystkie endpointy API."""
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
        format_active_session,
        log_audit,
        require_current_user,
    )
    from server.core.rate_limit import (
        CLAIM_LIMIT,
        CLAIM_WINDOW_SECONDS,
        LOGIN_LIMIT,
        LOGIN_WINDOW_SECONDS,
        ROLE_LOGIN_LIMIT,
        ROLE_LOGIN_WINDOW_SECONDS,
        enforce_rate_limit,
        limiter,
    )
    from server.core.schemas import (
        DeviceClaimRequest,
        LoginRequest,
        RoleLoginRequest,
    )
    from server.core.utils import hash_password, password_needs_rehash, utc_now, verify_password
    from server.db.database import (
        DEVICE_TYPES,
        get_db,
        hash_token,
        new_pair_code,
    )
except ImportError:
    from core.deps import (
        DomainException,
        _get_setting_value,
        _issue_token_response,
        format_active_session,
        log_audit,
        require_current_user,
    )
    from core.rate_limit import (
        CLAIM_LIMIT,
        CLAIM_WINDOW_SECONDS,
        LOGIN_LIMIT,
        LOGIN_WINDOW_SECONDS,
        ROLE_LOGIN_LIMIT,
        ROLE_LOGIN_WINDOW_SECONDS,
        enforce_rate_limit,
        limiter,
    )
    from core.schemas import (
        DeviceClaimRequest,
        LoginRequest,
        RoleLoginRequest,
    )
    from core.utils import hash_password, password_needs_rehash, utc_now, verify_password
    from db.database import (
        DEVICE_TYPES,
        get_db,
        hash_token,
        new_pair_code,
    )

router = APIRouter()

@router.post("/api/v1/public/devices/claim", tags=["Public"])
def claim_device(req: DeviceClaimRequest, request: Request, db: sqlite3.Connection = Depends(get_db)):
    """Rejestracja wyświetlacza/TV bez konta — kod identyfikacyjny nadaje serwer."""
    enforce_rate_limit(request, "device-claim", CLAIM_LIMIT, CLAIM_WINDOW_SECONDS)
    device_type = (req.device_type or "kiosk").lower()
    if device_type not in DEVICE_TYPES:
        raise DomainException(400, "INVALID_DEVICE_TYPE", "Nieprawidłowy typ urządzenia.")
    cursor = db.cursor()
    now = utc_now()
    name = (req.name or "").strip()[:80] or "TV / Kiosk"
    # SELECT + INSERT muszą być odporne na równoległe claimy tego samego
    # client_id oraz na kolizję wygenerowanego kodu (oba mają unikalny indeks).
    for _ in range(5):
        dev = cursor.execute("SELECT * FROM devices WHERE client_id = ?", (req.client_id,)).fetchone()
        if dev:
            return {
                "device_id": dev["id"],
                "name": dev["name"],
                "device_type": dev["device_type"],
                "pair_code": dev["pair_code_hint"],
            }
        pair_code = new_pair_code(cursor)
        device_id = str(uuid.uuid4())
        try:
            cursor.execute("""
                INSERT INTO devices (id, name, token_hash, room_id, is_active, last_seen_at, created_at, updated_at,
                                     device_type, pair_code_hash, pair_code_hint, client_id)
                VALUES (?, ?, ?, NULL, 1, NULL, ?, ?, ?, ?, ?, ?)
            """, (
                device_id, name, hash_token(secrets.token_hex(20)), now, now,
                device_type, hash_token(pair_code), pair_code, req.client_id,
            ))
            db.commit()
        except sqlite3.IntegrityError:
            db.rollback()
            continue
        log_audit(db, "device", req.client_id, "device_claimed", "device", device_id, {"device_type": device_type})
        return {"device_id": device_id, "name": name, "device_type": device_type, "pair_code": pair_code}
    raise DomainException(409, "CONFLICT", "Nie udało się zarejestrować urządzenia — spróbuj ponownie.")

@router.get("/api/v1/public/devices/{client_id}/code", tags=["Public"])
def get_device_code(client_id: str, db: sqlite3.Connection = Depends(get_db)):
    """Aktualny kod wyświetlacza — używany do odświeżenia po rotacji z panelu admina."""
    dev = db.execute("SELECT pair_code_hint FROM devices WHERE client_id = ?", (client_id,)).fetchone()
    if not dev:
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Urządzenie nie istnieje.")
    return {"pair_code": dev["pair_code_hint"]}

@router.get("/api/v1/public/rooms", tags=["Public"])
def get_public_rooms(floor: str | None = None, db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    query = """
        SELECT r.*, 
               s.id as s_id, s.started_at as s_started_at, s.alert_limit_seconds as s_limit, 
               s.alert_due_at as s_due_at, s.alert_triggered_at as s_triggered_at, s.occupant_name as s_occupant
        FROM rooms r
        LEFT JOIN occupancy_sessions s ON r.id = s.room_id AND s.ended_at IS NULL
    """
    params = []
    if floor and floor.lower() != "wszystkie":
        if floor.lower() == "parter":
            # Including Garage on Parter as required by building layout
            query += " WHERE (LOWER(r.floor) = 'parter' OR LOWER(r.floor) LIKE '%gara%')"
        else:
            query += " WHERE LOWER(r.floor) = ?"
            params.append(floor.lower())
    query += " ORDER BY r.sortOrder ASC, r.id ASC"
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    
    result = []
    for r in rows:
        session_data = None
        if r["s_id"]:
            session_data = format_active_session({
                "id": r["s_id"],
                "room_id": r["id"],
                "started_at": r["s_started_at"],
                "alert_limit_seconds": r["s_limit"],
                "alert_due_at": r["s_due_at"],
                "alert_triggered_at": r["s_triggered_at"],
                "occupant_name": r["s_occupant"]
            })
        
        result.append({
            "id": r["id"],
            "name": r["name"],
            "location": r["location"] or f"Poziom {r['floor']}",
            "floor": r["floor"],
            "status": r["status"],
            "category": r["category"],
            "description": r["description"],
            "capacity": r["capacity"],
            "customNote": r["customNote"],
            "posX": r["posX"],
            "posY": r["posY"],
            "layout_scale": r["layout_scale"],
            "layout_angle": r["layout_angle"],
            "custom_path": r["custom_path"],
            "svg_id": r["svg_id"],
            "is_break": bool(r["is_break"]),
            "lock_status": bool(r["lock_status"]),
            "lock_info": bool(r["lock_info"]),
            "lock_layout": bool(r["lock_layout"]),
            "default_alert_limit_seconds": r["default_alert_limit_seconds"],
            "active_session": session_data,
            "updated_at": r["updated_at"]
        })
    return result

@router.get("/api/v1/public/rooms/{room_id}", tags=["Public"])
def get_public_room(room_id: str, db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("""
        SELECT r.*, 
               s.id as s_id, s.started_at as s_started_at, s.alert_limit_seconds as s_limit, 
               s.alert_due_at as s_due_at, s.alert_triggered_at as s_triggered_at, s.occupant_name as s_occupant
        FROM rooms r
        LEFT JOIN occupancy_sessions s ON r.id = s.room_id AND s.ended_at IS NULL
        WHERE r.id = ?
    """, (room_id,))
    r = cursor.fetchone()
    if not r:
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Sala nie istnieje.")
    
    session_data = None
    if r["s_id"]:
        session_data = format_active_session({
            "id": r["s_id"],
            "room_id": r["id"],
            "started_at": r["s_started_at"],
            "alert_limit_seconds": r["s_limit"],
            "alert_due_at": r["s_due_at"],
            "alert_triggered_at": r["s_triggered_at"],
            "occupant_name": r["s_occupant"]
        })

    return {
        "id": r["id"],
        "name": r["name"],
        "location": r["location"],
        "floor": r["floor"],
        "status": r["status"],
        "category": r["category"],
        "description": r["description"],
        "capacity": r["capacity"],
        "customNote": r["customNote"],
        "posX": r["posX"],
        "posY": r["posY"],
        "layout_scale": r["layout_scale"],
        "layout_angle": r["layout_angle"],
        "custom_path": r["custom_path"],
        "svg_id": r["svg_id"],
        "is_break": bool(r["is_break"]),
        "lock_status": bool(r["lock_status"]),
        "lock_info": bool(r["lock_info"]),
        "lock_layout": bool(r["lock_layout"]),
        "default_alert_limit_seconds": r["default_alert_limit_seconds"],
        "active_session": session_data,
        "updated_at": r["updated_at"]
    }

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

