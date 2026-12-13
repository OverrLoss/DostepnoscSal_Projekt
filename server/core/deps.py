"""Wspólne zależności, auth i helpery."""
from __future__ import annotations

import json
import os
import secrets
import socket
import sqlite3
import time
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import Depends, Header, HTTPException, Request
from fastapi.responses import JSONResponse

try:
    from server.core.metrics import metrics
    from server.core.utils import parse_iso, utc_now
    from server.db.database import get_db
except ImportError:
    from db.database import get_db

    from core.metrics import metrics
    from core.utils import parse_iso, utc_now

try:
    from server.db.database import hash_token
except ImportError:
    from db.database import hash_token

SECRET_KEY = os.environ.get("SERVER_SECRET_KEY") or secrets.token_hex(32)


def room_exists(db: sqlite3.Connection, room_id: str | None) -> bool:
    if not room_id:
        return False
    return db.execute("SELECT 1 FROM rooms WHERE id = ?", (room_id,)).fetchone() is not None

def get_primary_lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:  # noqa: BLE001
        return "127.0.0.1"


class DomainException(HTTPException):
    def __init__(self, status_code: int, code: str, message: str, details: dict[str, Any] | None = None):
        super().__init__(status_code=status_code, detail={"code": code, "message": message, "details": details or {}})



async def domain_exception_handler(request: Request, exc: DomainException):
    req_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.detail.get("code", "ERROR"),
                "message": exc.detail.get("message", ""),
                "details": exc.detail.get("details", {}),
                "request_id": req_id,
            }
        },
    )

async def add_request_id(request: Request, call_next):
    request.state.request_id = str(uuid.uuid4())
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        metrics.record_request(500, (time.perf_counter() - started) * 1000)
        raise
    metrics.record_request(response.status_code, (time.perf_counter() - started) * 1000)
    response.headers["X-Request-ID"] = request.state.request_id
    return response


def extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    token = parts[1].strip()
    return token or None

def get_current_user_optional(authorization: str | None = Header(None), db: sqlite3.Connection = Depends(get_db)):
    token = extract_bearer_token(authorization)
    if not token:
        return None
    cursor = db.cursor()
    cursor.execute("""
        SELECT u.* FROM auth_tokens t
        JOIN users u ON t.user_id = u.id
        WHERE t.token = ? AND t.expires_at > ? AND u.is_active = 1
    """, (hash_token(token), utc_now()))
    user = cursor.fetchone()
    return user

def require_current_user(user: sqlite3.Row | None = Depends(get_current_user_optional)):
    if not user:
        raise DomainException(401, "UNAUTHENTICATED", "Wymagane uwierzytelnienie.")
    return user

def require_admin(user: sqlite3.Row = Depends(require_current_user)):
    if user["role"] != "admin":
        raise DomainException(403, "FORBIDDEN", "Brak uprawnień administratora.")
    return user

def guide_feature_enabled(db: sqlite3.Connection) -> bool:
    row = db.execute("SELECT value FROM system_settings WHERE key = 'guide_assignments_enabled'").fetchone()
    return bool(row and row["value"] in ("1", "true", "True"))

def require_guide(
    user: sqlite3.Row = Depends(require_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    if user["role"] != "guide":
        raise DomainException(403, "FORBIDDEN", "Brak uprawnień oprowadzającego.")
    if not guide_feature_enabled(db):
        raise DomainException(403, "FEATURE_DISABLED", "Przydział sal dla oprowadzających jest wyłączony.")
    return user

def get_current_device_optional(
    authorization: str | None = Header(None),
    x_device_token: str | None = Header(None),
    db: sqlite3.Connection = Depends(get_db)
):
    token = None
    if x_device_token:
        token = x_device_token
    else:
        token = extract_bearer_token(authorization)
    
    if not token:
        return None
    
    token_h = hash_token(token)
    cursor = db.cursor()
    cursor.execute("SELECT * FROM devices WHERE token_hash = ? AND is_active = 1", (token_h,))
    return cursor.fetchone()

def require_device(device: sqlite3.Row | None = Depends(get_current_device_optional)):
    if not device:
        raise DomainException(401, "UNAUTHENTICATED", "Niepoprawny lub nieaktywny token urządzenia ESP.")
    return device

def _active_session_guide_id(db: sqlite3.Connection, room_id: str):
    row = db.execute(
        "SELECT guide_id FROM occupancy_sessions WHERE room_id = ? AND ended_at IS NULL",
        (room_id,),
    ).fetchone()
    return row["guide_id"] if row else None


def ensure_room_control(db: sqlite3.Connection, room_id: str, user=None, device=None, mode: str = "status"):
    """Sprawdza, czy aktor może zmieniać daną salę.

    admin — każda sala; operator — własna sala; urządzenie — własna sala;
    guide — tylko sala bez aktywnej sesji albo własna sesja, bez zmiany limitów.
    """
    if user and user["role"] == "admin":
        return
    if device is not None:
        if device["room_id"] != room_id:
            raise DomainException(403, "FORBIDDEN", "Urządzenie może zarządzać wyłącznie własną salą.")
        return
    if not user:
        raise DomainException(403, "FORBIDDEN", "Gość może tylko oglądać dostępność sal.")
    if user["role"] == "operator":
        if user["room_id"] != room_id:
            raise DomainException(403, "FORBIDDEN", "Operator może zarządzać wyłącznie swoją przypisaną salą.")
        return
    if user["role"] == "guide":
        if mode == "limit":
            raise DomainException(403, "FORBIDDEN", "Oprowadzający nie może zmieniać limitu czasu sali.")
        session_guide_id = _active_session_guide_id(db, room_id)
        if session_guide_id is not None and session_guide_id != user["id"]:
            raise DomainException(403, "FORBIDDEN", "Sala jest zajęta przez innego oprowadzającego.")
        return
    raise DomainException(403, "FORBIDDEN", "Brak uprawnień do zarządzania tą salą.")


def ensure_room_unlocked(db: sqlite3.Connection, room_id: str, field: str, user=None):
    """Admin zawsze może; pozostali są blokowani przez flagi sali."""
    if user and user["role"] == "admin":
        return
    row = db.execute(f"SELECT {field} FROM rooms WHERE id = ?", (room_id,)).fetchone()
    if row and bool(row[field]):
        raise DomainException(403, "ROOM_LOCKED", "Ta czynność jest zablokowana dla tej sali.")

# Audit Logging Helper
def log_audit(db: sqlite3.Connection, actor_type: str, actor_id: str, action: str, res_type: str, res_id: str, details: dict | None = None):
    cursor = db.cursor()
    cursor.execute("""
        INSERT INTO audit_logs (id, created_at, actor_type, actor_id, action, resource_type, resource_id, details)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        str(uuid.uuid4()), utc_now(), actor_type, actor_id, action, res_type, res_id,
        json.dumps(details or {}, ensure_ascii=False)
    ))
    db.commit()

# Active Session Formatter
def format_active_session(session_row: sqlite3.Row | None) -> dict[str, Any] | None:
    if not session_row:
        return None
    
    started_at = session_row["started_at"]
    alert_due_at = session_row["alert_due_at"]
    now_dt = datetime.now(UTC)
    started_dt = parse_iso(started_at)
    due_dt = parse_iso(alert_due_at)
    
    duration_sec = max(0, int((now_dt - started_dt).total_seconds()))
    is_alert_due = now_dt >= due_dt

    return {
        "id": session_row["id"],
        "room_id": session_row["room_id"],
        "started_at": started_at,
        "duration_seconds": duration_sec,
        "alert_limit_seconds": session_row["alert_limit_seconds"],
        "alert_due_at": alert_due_at,
        "alert_triggered_at": session_row["alert_triggered_at"],
        "alert_due": is_alert_due,
        "occupant_name": _session_occupant(session_row),
        "guide_id": session_row["guide_id"] if "guide_id" in session_row.keys() else None,  # noqa: SIM118
        "group_size": session_row["group_size"] if "group_size" in session_row.keys() else None,  # noqa: SIM118
    }


def end_all_active_sessions(db: sqlite3.Connection, room_id: str, actor_str: str, now_iso: str):
    """Kończy wszystkie aktywne sesje w sali (także kilka grup oprowadzających)."""
    rows = db.execute(
        "SELECT id FROM occupancy_sessions WHERE room_id = ? AND ended_at IS NULL",
        (room_id,),
    ).fetchall()
    for row in rows:
        db.execute(
            "UPDATE occupancy_sessions SET ended_at = ?, ended_by = ? WHERE id = ?",
            (now_iso, actor_str, row["id"]),
        )
    return rows

def build_room_representation(r: sqlite3.Row, db: sqlite3.Connection) -> dict[str, Any]:
    """Pełne dane sali w tym samym formacie co /api/v1/public/rooms.
    (Wcześniej ta funkcja była wywoływana, ale nie istniała — zapis położenia
    sali kończył się błędem 500.)"""
    keys = r.keys()
    cursor = db.cursor()
    cursor.execute("SELECT * FROM occupancy_sessions WHERE room_id = ? AND ended_at IS NULL", (r["id"],))
    session = cursor.fetchone()
    return {
        "id": r["id"],
        "number": r["id"],
        "name": r["name"],
        "location": (r["location"] if "location" in keys else None) or f"Poziom {r['floor']}",
        "floor": r["floor"],
        "status": r["status"],
        "category": r["category"],
        "description": r["description"],
        "capacity": r["capacity"],
        "customNote": r["customNote"] if "customNote" in keys else None,
        "posX": r["posX"],
        "posY": r["posY"],
        "layout_scale": r["layout_scale"] if "layout_scale" in keys else None,
        "layout_angle": r["layout_angle"] if "layout_angle" in keys else None,
        "custom_path": r["custom_path"] if "custom_path" in keys else None,
        "svg_id": r["svg_id"] if "svg_id" in keys else None,
        "is_break": bool(r["is_break"]) if "is_break" in keys else False,
        "lock_status": bool(r["lock_status"]) if "lock_status" in keys else False,
        "lock_info": bool(r["lock_info"]) if "lock_info" in keys else False,
        "lock_layout": bool(r["lock_layout"]) if "lock_layout" in keys else False,
        "sortOrder": r["sortOrder"] if "sortOrder" in keys else 0,
        "default_alert_limit_seconds": r["default_alert_limit_seconds"],
        "active_session": format_active_session(session),
        "updated_at": r["updated_at"],
    }



def _session_occupant(session_row) -> str | None:
    """Nick osoby zajmującej salę (wiersz z bazy albo słownik z zapytania JOIN)."""
    try:
        if isinstance(session_row, dict):
            return session_row.get("occupant_name")
        if "occupant_name" in session_row.keys():  # noqa: SIM118
            return session_row["occupant_name"]
    except Exception:  # noqa: BLE001, S110
        pass
    return None


def _get_setting_value(db: sqlite3.Connection, key: str, default: str | None = None) -> str | None:
    row = db.execute("SELECT value FROM system_settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


MAX_ALERT_LIMIT_FALLBACK = 7200
DEFAULT_ALERT_LIMIT_FALLBACK = 900


def get_max_alert_limit_seconds(db: sqlite3.Connection) -> int:
    value = _get_setting_value(db, "max_alert_limit_seconds")
    try:
        return int(value) if value else MAX_ALERT_LIMIT_FALLBACK
    except (TypeError, ValueError):
        return MAX_ALERT_LIMIT_FALLBACK


def get_default_alert_limit_seconds(db: sqlite3.Connection) -> int:
    value = _get_setting_value(db, "default_alert_limit_seconds")
    try:
        return int(value) if value else DEFAULT_ALERT_LIMIT_FALLBACK
    except (TypeError, ValueError):
        return DEFAULT_ALERT_LIMIT_FALLBACK


def validate_alert_limits(
    db: sqlite3.Connection,
    max_limit: int | None = None,
    default_limit: int | None = None,
) -> tuple[int, int]:
    """Waliduje parę limitów globalnych; zwraca (maksymalny, domyślny)."""
    new_max = get_max_alert_limit_seconds(db) if max_limit is None else max_limit
    new_default = get_default_alert_limit_seconds(db) if default_limit is None else default_limit
    if new_max <= 0 or new_default <= 0:
        raise DomainException(400, "VALIDATION_ERROR", "Limity muszą być dodatnie.")
    if new_default > new_max:
        raise DomainException(
            400,
            "ALERT_LIMIT_ABOVE_MAXIMUM",
            "Domyślny limit nie może przekraczać maksymalnego.",
            {"default_seconds": new_default, "maximum_seconds": new_max},
        )
    return new_max, new_default


def ensure_room_limit_within_max(db: sqlite3.Connection, limit: int | None) -> None:
    """Limit domyślny sali musi mieścić się w globalnym maksimum."""
    if limit is None:
        return
    max_limit = get_max_alert_limit_seconds(db)
    if limit <= 0 or limit > max_limit:
        raise DomainException(
            400,
            "ALERT_LIMIT_EXCEEDS_MAXIMUM",
            f"Limit sali musi być dodatni i nie większy niż {max_limit} s.",
            {"maximum_seconds": max_limit},
        )


def effective_alert_limit_seconds(db: sqlite3.Connection, room_limit: int | None) -> int:
    """Limit sesji: limit sali (albo globalny domyślny) przycięty do maksimum."""
    limit = room_limit or get_default_alert_limit_seconds(db)
    return max(1, min(int(limit), get_max_alert_limit_seconds(db)))


def _issue_token_response(db: sqlite3.Connection, user: sqlite3.Row) -> dict[str, Any]:
    token = secrets.token_urlsafe(32)
    expires_dt = datetime.now(UTC) + timedelta(days=7)
    db.execute(
        "INSERT INTO auth_tokens (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
        (hash_token(token), user["id"], utc_now(), expires_dt.strftime("%Y-%m-%dT%H:%M:%SZ")),
    )
    db.commit()
    log_audit(db, "user", user["id"], "user_logged_in", "user", user["id"], {"mode": "role"})
    return {
        "access_token": token,
        "token": token,
        "token_type": "Bearer",
        "user": {
            "id": user["id"],
            "username": user["username"],
            "display_name": user["display_name"],
            "role": user["role"],
            "room_id": user["room_id"],
        },
    }
