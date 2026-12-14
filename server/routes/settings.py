"""Endpointy limitów czasu i ustawień systemowych."""
from __future__ import annotations

import sqlite3
from datetime import timedelta

from fastapi import APIRouter, Depends

try:
    from server.core.deps import (
        DomainException,
        ensure_room_control,
        ensure_room_unlocked,
        format_active_session,
        get_current_device_optional,
        get_current_user_optional,
        log_audit,
        require_admin,
        validate_alert_limits,
    )
    from server.core.realtime import ws_manager
    from server.core.schemas import AlertLimitChangeRequest, SystemSettingsUpdateRequest
    from server.core.utils import hash_password, parse_iso, utc_now
    from server.db.database import get_db
except ImportError:
    from core.deps import (
        DomainException,
        ensure_room_control,
        ensure_room_unlocked,
        format_active_session,
        get_current_device_optional,
        get_current_user_optional,
        log_audit,
        require_admin,
        validate_alert_limits,
    )
    from core.realtime import ws_manager
    from core.schemas import AlertLimitChangeRequest, SystemSettingsUpdateRequest
    from core.utils import hash_password, parse_iso, utc_now
    from db.database import get_db

router = APIRouter()

@router.patch("/api/v1/rooms/{room_id}/alert-limit", tags=["Limits"])
@router.post("/api/v1/rooms/{room_id}/alert-limit", tags=["Limits"])
async def update_room_default_limit(
    room_id: str,
    req: AlertLimitChangeRequest,
    user: sqlite3.Row | None = Depends(get_current_user_optional),
    device: sqlite3.Row | None = Depends(get_current_device_optional),
    db: sqlite3.Connection = Depends(get_db)
):
    if not user and not device:
        raise DomainException(401, "UNAUTHENTICATED", "Wymagane uwierzytelnienie użytkownika lub urządzenia.")
    ensure_room_control(db, room_id, user=user, device=device, mode="limit")
    ensure_room_unlocked(db, room_id, "lock_info", user)

    limit_val = req.alert_limit_seconds or req.limit_seconds
    if not limit_val or limit_val <= 0:
        raise DomainException(400, "VALIDATION_ERROR", "Niepoprawna wartość alert_limit_seconds.")

    cursor = db.cursor()
    cursor.execute("SELECT value FROM system_settings WHERE key = 'max_alert_limit_seconds'")
    max_limit = int(cursor.fetchone()["value"])

    if limit_val > max_limit:
        raise DomainException(400, "ALERT_LIMIT_EXCEEDS_MAXIMUM", f"Limit przekracza maksymalną wartość ({max_limit} s).", {"maximum_seconds": max_limit})

    now_iso = utc_now()
    cursor.execute("UPDATE rooms SET default_alert_limit_seconds = ?, updated_at = ? WHERE id = ?", (limit_val, now_iso, room_id))

    # Natychmiast zaktualizuj także trwającą sesję dla tej sali
    cursor.execute("SELECT * FROM occupancy_sessions WHERE room_id = ? AND ended_at IS NULL", (room_id,))
    active_session = cursor.fetchone()
    if active_session:
        started_dt = parse_iso(active_session["started_at"])
        due_dt = started_dt + timedelta(seconds=limit_val)
        due_iso = due_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        cursor.execute("UPDATE occupancy_sessions SET alert_limit_seconds = ?, alert_due_at = ? WHERE id = ?", (limit_val, due_iso, active_session["id"]))
        cursor.execute("SELECT * FROM occupancy_sessions WHERE id = ?", (active_session["id"],))
        active_session = cursor.fetchone()

    db.commit()
    actor_id = user["id"] if user else (device["id"] if device else "public_client")
    log_audit(db, "user" if user else "system", actor_id, "room_default_limit_changed", "room", room_id, {"new_limit": limit_val})

    formatted_session = format_active_session(active_session)
    await ws_manager.broadcast("room.updated", {
        "room_id": room_id,
        "default_alert_limit_seconds": limit_val,
        "active_session": formatted_session
    })

    return {
        "status": "success",
        "room_id": room_id,
        "default_alert_limit_seconds": limit_val,
        "active_session": formatted_session
    }

@router.patch("/api/v1/sessions/{session_id}/alert-limit", tags=["Limits"])
async def update_active_session_limit(
    session_id: str,
    req: AlertLimitChangeRequest,
    admin: sqlite3.Row = Depends(require_admin),
    db: sqlite3.Connection = Depends(get_db)
):
    if req.alert_limit_seconds is None:
        raise DomainException(400, "VALIDATION_ERROR", "Wymagana wartość alert_limit_seconds.")

    cursor = db.cursor()
    cursor.execute("SELECT value FROM system_settings WHERE key = 'max_alert_limit_seconds'")
    max_limit = int(cursor.fetchone()["value"])
    if req.alert_limit_seconds > max_limit:
        raise DomainException(400, "ALERT_LIMIT_EXCEEDS_MAXIMUM", f"Limit przekracza maksimum ({max_limit} s).", {"maximum_seconds": max_limit})

    cursor.execute("SELECT * FROM occupancy_sessions WHERE id = ?", (session_id,))
    sess = cursor.fetchone()
    if not sess or sess["ended_at"] is not None:
        raise DomainException(400, "SESSION_NOT_ACTIVE", "Sesja nie istnieje lub została już zakończona.")

    started_dt = parse_iso(sess["started_at"])
    new_due_dt = started_dt + timedelta(seconds=req.alert_limit_seconds)
    new_due_iso = new_due_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    cursor.execute("UPDATE occupancy_sessions SET alert_limit_seconds = ?, alert_due_at = ? WHERE id = ?", (req.alert_limit_seconds, new_due_iso, session_id))
    db.commit()

    log_audit(db, "user", admin["id"], "session_limit_changed", "session", session_id, {"new_limit": req.alert_limit_seconds, "new_due_at": new_due_iso})

    # Broadcast update
    cursor.execute("SELECT * FROM occupancy_sessions WHERE id = ?", (session_id,))
    upd_sess = cursor.fetchone()
    await ws_manager.broadcast("room.updated", {
        "room_id": sess["room_id"],
        "status": "occupied",
        "active_session": format_active_session(upd_sess)
    })

    return {"status": "success", "session_id": session_id, "alert_limit_seconds": req.alert_limit_seconds, "alert_due_at": new_due_iso}

@router.get("/api/v1/admin/settings", tags=["Limits"])
def get_system_settings(admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT * FROM system_settings")
    rows = cursor.fetchall()
    hidden = {"guide_shared_password_hash", "operator_shared_password_hash"}
    result = {
        r["key"]: (int(r["value"]) if r["value"].isdigit() else r["value"])
        for r in rows if r["key"] not in hidden
    }
    if "guide_assignments_enabled" in result:
        result["guide_assignments_enabled"] = bool(result["guide_assignments_enabled"])
    result["guide_password_configured"] = any(r["key"] == "guide_shared_password_hash" for r in rows)
    result["operator_password_configured"] = any(r["key"] == "operator_shared_password_hash" for r in rows)
    return result

@router.patch("/api/v1/admin/settings", tags=["Limits"])
def update_system_settings(req: SystemSettingsUpdateRequest, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    new_max, _new_default = validate_alert_limits(
        db,
        max_limit=req.max_alert_limit_seconds,
        default_limit=req.default_alert_limit_seconds,
    )
    # Zmniejszenie maksimum nie może zostawić sal z limitem ponad nim.
    overflow = cursor.execute(
        "SELECT id FROM rooms WHERE default_alert_limit_seconds > ? ORDER BY id", (new_max,)
    ).fetchall()
    if overflow:
        raise DomainException(
            400,
            "ROOM_LIMIT_EXCEEDS_MAXIMUM",
            "Nie można ustawić maksimum poniżej limitów przypisanych do sal.",
            {"maximum_seconds": new_max, "rooms": [row["id"] for row in overflow]},
        )
    if req.max_alert_limit_seconds is not None:
        cursor.execute("UPDATE system_settings SET value = ? WHERE key = 'max_alert_limit_seconds'", (str(req.max_alert_limit_seconds),))
    if req.default_alert_limit_seconds is not None:
        cursor.execute("UPDATE system_settings SET value = ? WHERE key = 'default_alert_limit_seconds'", (str(req.default_alert_limit_seconds),))
    if req.guide_assignments_enabled is not None:
        cursor.execute(
            "UPDATE system_settings SET value = ? WHERE key = 'guide_assignments_enabled'",
            ("1" if req.guide_assignments_enabled else "0",),
        )
    if req.login_mode is not None:
        cursor.execute("UPDATE system_settings SET value = ? WHERE key = 'login_mode'", (req.login_mode,))
    if req.guide_password:
        _rotate_shared_password(cursor, "guide", "guide_shared_password_hash", req.guide_password)
    if req.operator_password:
        _rotate_shared_password(cursor, "operator", "operator_shared_password_hash", req.operator_password)
    db.commit()
    safe_details = req.model_dump(exclude_none=True, exclude={"guide_password", "operator_password"})
    log_audit(db, "user", admin["id"], "system_settings_updated", "system", "settings", safe_details)
    return {"status": "success", "settings": safe_details}



def _rotate_shared_password(cursor: sqlite3.Cursor, role: str, setting_key: str, new_password: str) -> None:
    """Zmienia wspólne hasło roli i unieważnia stare hasło w kontach utworzonych na jego podstawie."""
    old_row = cursor.execute("SELECT value FROM system_settings WHERE key = ?", (setting_key,)).fetchone()
    old_hash = old_row["value"] if old_row else None
    new_hash = hash_password(new_password)
    cursor.execute("UPDATE system_settings SET value = ? WHERE key = ?", (new_hash, setting_key))
    if old_hash:
        cursor.execute(
            "UPDATE users SET password_hash = ? WHERE role = ? AND password_hash = ?",
            (new_hash, role, old_hash),
        )
