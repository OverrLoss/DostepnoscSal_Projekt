"""Wszystkie endpointy API."""
from __future__ import annotations

import re
import secrets
import sqlite3
import uuid

from fastapi import APIRouter, Depends

try:
    from server.core.deps import (
        DomainException,
        _get_setting_value,
        build_room_representation,
        end_all_active_sessions,
        ensure_room_limit_within_max,
        log_audit,
        require_admin,
    )
    from server.core.realtime import broadcast_ws_event
    from server.core.schemas import (
        CreateRoomRequest,
        CreateUserRequest,
        ForceRefreshRequest,
        PasswordResetRequest,
        ReorderRoomsRequest,
        ResetPositionsRequest,
        RoomLayoutRequest,
        RoomLocksRequest,
        RoomPathRequest,
        RoomPositionRequest,
        UpdateRoomRequest,
        UpdateUserRequest,
    )
    from server.core.utils import hash_password, utc_now
    from server.db.database import (
        get_db,
    )
    from server.db.seed import DEFAULT_ROOM_METADATA
except ImportError:
    from core.deps import (
        DomainException,
        _get_setting_value,
        build_room_representation,
        end_all_active_sessions,
        ensure_room_limit_within_max,
        log_audit,
        require_admin,
    )
    from core.realtime import broadcast_ws_event
    from core.schemas import (
        CreateRoomRequest,
        CreateUserRequest,
        ForceRefreshRequest,
        PasswordResetRequest,
        ReorderRoomsRequest,
        ResetPositionsRequest,
        RoomLayoutRequest,
        RoomLocksRequest,
        RoomPathRequest,
        RoomPositionRequest,
        UpdateRoomRequest,
        UpdateUserRequest,
    )
    from core.utils import hash_password, utc_now
    from db.database import (
        get_db,
    )
    from db.seed import DEFAULT_ROOM_METADATA

router = APIRouter()

# ==============================================================================
# 6.5 Administracja salami i kontami
# ==============================================================================
@router.get("/api/v1/public/app-refresh", tags=["System"])
def public_app_refresh(db: sqlite3.Connection = Depends(get_db)):
    token = int(_get_setting_value(db, "force_refresh_token", "0") or 0)
    message = _get_setting_value(db, "force_refresh_message", "") or ""
    return {"token": token, "message": message}

@router.post("/api/v1/admin/app/force-refresh", tags=["Admin"])
async def force_app_refresh(
    req: ForceRefreshRequest,
    admin: sqlite3.Row = Depends(require_admin),
    db: sqlite3.Connection = Depends(get_db),
):
    token = int(_get_setting_value(db, "force_refresh_token", "0") or 0) + 1
    message = " ".join((req.message or "").split())[:120] or "Wymuszone odświeżenie aplikacji."
    db.execute("UPDATE system_settings SET value = ? WHERE key = 'force_refresh_token'", (str(token),))
    db.execute("UPDATE system_settings SET value = ? WHERE key = 'force_refresh_message'", (message,))
    db.commit()
    log_audit(db, "user", admin["id"], "app_refresh_forced", "system", "app", {"token": token})
    await broadcast_ws_event("app.force_refresh", {"token": token, "message": message})
    return {"status": "success", "token": token, "message": message}

@router.post("/api/v1/admin/rooms", tags=["Admin"])
def create_room(req: CreateRoomRequest, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT id FROM rooms WHERE id = ?", (req.id,))
    if cursor.fetchone():
        raise DomainException(409, "ROOM_ASSIGNMENT_CONFLICT", f"Sala o identyfikatorze '{req.id}' już istnieje.")
    ensure_room_limit_within_max(db, req.default_alert_limit_seconds)

    now = utc_now()
    cursor.execute("""
        INSERT INTO rooms (id, name, location, floor, category, description, capacity, customNote, posX, posY, svg_id, default_alert_limit_seconds, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'free', ?, ?)
    """, (req.id, req.name, req.location, req.floor, req.category, req.description, req.capacity, req.customNote or "", req.posX, req.posY, req.svg_id, req.default_alert_limit_seconds, now, now))
    db.commit()
    log_audit(db, "user", admin["id"], "room_created", "room", req.id)
    return {"status": "success", "id": req.id}

@router.patch("/api/v1/admin/rooms/{room_id}", tags=["Admin"])
def update_room_admin(room_id: str, req: UpdateRoomRequest, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT * FROM rooms WHERE id = ?", (room_id,))
    room = cursor.fetchone()
    if not room:
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Sala nie istnieje.")
    ensure_room_limit_within_max(db, req.default_alert_limit_seconds)

    fields = []
    values = []
    for k, v in req.model_dump(exclude_unset=True).items():
        fields.append(f"{k} = ?")
        values.append(v)
    
    if fields:
        fields.append("updated_at = ?")
        values.append(utc_now())
        values.append(room_id)
        cursor.execute(f"UPDATE rooms SET {', '.join(fields)} WHERE id = ?", values)
        db.commit()
        if "operator_id" in req.model_dump(exclude_unset=True):
            new_operator = req.operator_id
            if new_operator:
                operator = cursor.execute("SELECT role FROM users WHERE id = ?", (new_operator,)).fetchone()
                if not operator or operator["role"] != "operator":
                    raise DomainException(400, "VALIDATION_ERROR", "Wybrany operator nie istnieje lub nie ma roli operator.")
            cursor.execute("UPDATE users SET room_id = NULL WHERE room_id = ? AND role = 'operator'", (room_id,))
            if new_operator:
                cursor.execute("UPDATE users SET room_id = ? WHERE id = ?", (room_id, new_operator))
            db.commit()
        log_audit(db, "user", admin["id"], "room_updated", "room", room_id, req.model_dump(exclude_unset=True))
    
    return {"status": "success", "room_id": room_id}

@router.patch("/api/v1/admin/rooms/{room_id}/locks", tags=["Admin"])
def set_room_locks(room_id: str, req: RoomLocksRequest, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    if not cursor.execute("SELECT 1 FROM rooms WHERE id = ?", (room_id,)).fetchone():
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Sala nie istnieje.")
    values = {k: v for k, v in req.model_dump(exclude_unset=True).items() if v is not None}
    if values:
        sets = ", ".join(f"{k} = ?" for k in values)
        cursor.execute(f"UPDATE rooms SET {sets}, updated_at = ? WHERE id = ?",
                       list(values.values()) + [utc_now(), room_id])
        db.commit()
        log_audit(db, "user", admin["id"], "room_locks_changed", "room", room_id, values)
    row = cursor.execute("SELECT lock_status, lock_info, lock_layout FROM rooms WHERE id = ?", (room_id,)).fetchone()
    return {"status": "success", "room_id": room_id,
            "lock_status": bool(row["lock_status"]), "lock_info": bool(row["lock_info"]),
            "lock_layout": bool(row["lock_layout"])}

@router.delete("/api/v1/admin/rooms/{room_id}", tags=["Admin"])
def delete_room_admin(room_id: str, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT id FROM rooms WHERE id = ?", (room_id,))
    if not cursor.fetchone():
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Sala nie istnieje.")
    now = utc_now()
    end_all_active_sessions(db, room_id, f"user:{admin['id']}", now)
    cursor.execute("UPDATE users SET room_id = NULL WHERE room_id = ?", (room_id,))
    cursor.execute("UPDATE devices SET room_id = NULL WHERE room_id = ?", (room_id,))
    cursor.execute("DELETE FROM rooms WHERE id = ?", (room_id,))
    db.commit()
    log_audit(db, "user", admin["id"], "room_deleted", "room", room_id)
    return {"status": "success", "message": "Sala została usunięta."}

@router.post("/api/v1/admin/rooms/{room_id}/position", tags=["Admin"])
async def set_room_position(room_id: str, req: RoomPositionRequest, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT * FROM rooms WHERE id = ?", (room_id,))
    room = cursor.fetchone()
    if not room:
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Sala nie istnieje.")
    now = utc_now()
    cursor.execute("UPDATE rooms SET posX = ?, posY = ?, updated_at = ? WHERE id = ?", (req.posX, req.posY, now, room_id))
    db.commit()
    cursor.execute("SELECT * FROM rooms WHERE id = ?", (room_id,))
    updated = build_room_representation(cursor.fetchone(), db)
    await broadcast_ws_event("room.updated", updated)
    return {"status": "success", "room": updated}

@router.post("/api/v1/admin/rooms/{room_id}/layout", tags=["Admin"])
async def set_room_layout(room_id: str, req: RoomLayoutRequest, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    """Rozmiar (skala) i obrót sali na planie budynku."""
    cursor = db.cursor()
    cursor.execute("SELECT * FROM rooms WHERE id = ?", (room_id,))
    if not cursor.fetchone():
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Sala nie istnieje.")
    scale = round(max(0.4, min(3.0, float(req.scale))), 3)
    angle = float(req.angle) % 360.0
    if angle > 180:
        angle -= 360
    now = utc_now()
    cursor.execute(
        "UPDATE rooms SET layout_scale = ?, layout_angle = ?, updated_at = ? WHERE id = ?",
        (scale, round(angle, 2), now, room_id),
    )
    db.commit()
    cursor.execute("SELECT * FROM rooms WHERE id = ?", (room_id,))
    updated = build_room_representation(cursor.fetchone(), db)
    await broadcast_ws_event("room.updated", updated)
    return {"status": "success", "room": updated}

@router.post("/api/v1/admin/rooms/{room_id}/path", tags=["Admin"])
async def set_room_path(room_id: str, req: RoomPathRequest, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    """Własna ścieżka (linie) sali na planie; pusty string przywraca domyślną."""
    raw = req.path.strip()
    if raw and not re.fullmatch(r"[MLZ0-9.\s\-]+", raw):
        raise DomainException(400, "INVALID_PATH", "Nieprawidłowa ścieżka sali.")
    cursor = db.cursor()
    cursor.execute("SELECT 1 FROM rooms WHERE id = ?", (room_id,))
    if not cursor.fetchone():
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Sala nie istnieje.")
    now = utc_now()
    cursor.execute(
        "UPDATE rooms SET custom_path = ?, updated_at = ? WHERE id = ?",
        (raw or None, now, room_id),
    )
    db.commit()
    cursor.execute("SELECT * FROM rooms WHERE id = ?", (room_id,))
    updated = build_room_representation(cursor.fetchone(), db)
    await broadcast_ws_event("room.updated", updated)
    return {"status": "success", "room": updated}


@router.post("/api/v1/admin/rooms/reset-positions", tags=["Admin"])
def reset_room_positions(req: ResetPositionsRequest, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    now = utc_now()
    if req.floor and req.floor != "Wszystkie":
        cursor.execute("UPDATE rooms SET posX = NULL, posY = NULL, layout_scale = NULL, layout_angle = NULL, custom_path = NULL, updated_at = ? WHERE floor = ?", (now, req.floor))
    else:
        cursor.execute("UPDATE rooms SET posX = NULL, posY = NULL, layout_scale = NULL, layout_angle = NULL, custom_path = NULL, updated_at = ?", (now,))
    db.commit()
    cursor.execute("SELECT * FROM rooms ORDER BY sortOrder ASC, id ASC")
    rooms = [build_room_representation(r, db) for r in cursor.fetchall()]
    return {"status": "success", "rooms": rooms}

@router.post("/api/v1/admin/rooms/reset-defaults", tags=["Admin"])
async def reset_default_rooms(admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    """Przywraca domyślne metadane sal z plakatu i oznacza wszystkie sale jako wolne."""
    cursor = db.cursor()
    now = utc_now()
    actor = f"user:{admin['id']}"
    cursor.execute(
        "UPDATE occupancy_sessions SET ended_at = ?, ended_by = ? WHERE ended_at IS NULL",
        (now, actor),
    )
    for room_id, meta in DEFAULT_ROOM_METADATA.items():
        cursor.execute(
            "UPDATE rooms SET name = ?, category = ?, description = ?, capacity = ?, customNote = '', updated_at = ? WHERE id = ?",
            (meta["name"], meta["category"], meta["description"], meta["capacity"], now, room_id),
        )
    cursor.execute("UPDATE rooms SET status = 'free', is_break = 0, updated_at = ?", (now,))
    db.commit()
    log_audit(db, "user", admin["id"], "rooms_reset_defaults", "system", "rooms")
    cursor.execute("SELECT * FROM rooms ORDER BY sortOrder ASC, id ASC")
    rooms = [build_room_representation(r, db) for r in cursor.fetchall()]
    for room in rooms:
        await broadcast_ws_event("room.updated", room)
    return {"status": "success", "rooms": rooms}

@router.post("/api/v1/admin/rooms/reorder", tags=["Admin"])
def reorder_rooms(req: ReorderRoomsRequest, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    now = utc_now()
    for idx, r_id in enumerate(req.roomIds):
        cursor.execute("UPDATE rooms SET sortOrder = ?, updated_at = ? WHERE id = ?", (idx, now, r_id))
    db.commit()
    cursor.execute("SELECT * FROM rooms ORDER BY sortOrder ASC, id ASC")
    rooms = [build_room_representation(r, db) for r in cursor.fetchall()]
    return {"status": "success", "rooms": rooms}

@router.get("/api/v1/admin/users", tags=["Admin"])
def list_users(admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT id, username, display_name, role, room_id, is_active, created_at, updated_at FROM users ORDER BY created_at DESC")
    return [dict(r) for r in cursor.fetchall()]

@router.post("/api/v1/admin/users", tags=["Admin"])
def create_user(req: CreateUserRequest, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT id FROM users WHERE username = ?", (req.username.strip(),))
    if cursor.fetchone():
        raise DomainException(409, "VALIDATION_ERROR", "Użytkownik o takim loginie już istnieje.")

    if (
        req.role == "operator"
        and req.room_id
        and not cursor.execute("SELECT 1 FROM rooms WHERE id = ?", (req.room_id,)).fetchone()
    ):
        raise DomainException(400, "VALIDATION_ERROR", "Wybrana sala nie istnieje.")

    user_id = str(uuid.uuid4())
    now = utc_now()
    p_hash = hash_password(req.password)

    cursor.execute("""
        INSERT INTO users (id, username, password_hash, display_name, role, room_id, is_active, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
    """, (user_id, req.username.strip(), p_hash, req.display_name, req.role, req.room_id, now, now))

    if req.role == "operator" and req.room_id:
        cursor.execute(
            "UPDATE users SET room_id = NULL WHERE room_id = ? AND role = 'operator' AND id != ?",
            (req.room_id, user_id),
        )
        cursor.execute("UPDATE rooms SET operator_id = ? WHERE id = ?", (user_id, req.room_id))

    db.commit()
    log_audit(db, "user", admin["id"], "user_created", "user", user_id, {"username": req.username, "role": req.role})
    return {"status": "success", "id": user_id, "username": req.username}

@router.patch("/api/v1/admin/users/{user_id}", tags=["Admin"])
def update_user_admin(user_id: str, req: UpdateUserRequest, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    if not user:
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Użytkownik nie istnieje.")

    fields = []
    values = []
    if req.display_name is not None:
        fields.append("display_name = ?")
        values.append(req.display_name)
    if req.role is not None:
        if req.role not in ("admin", "operator", "guide"):
            raise DomainException(400, "VALIDATION_ERROR", "Nieprawidłowa rola użytkownika.")
        fields.append("role = ?")
        values.append(req.role)
    new_role = req.role if req.role is not None else user["role"]
    deactivated = req.is_active is False
    effective_room_id = None if deactivated else (req.room_id if req.room_id is not None else user["room_id"])
    if req.room_id is not None or deactivated:
        fields.append("room_id = ?")
        values.append(None if deactivated else req.room_id)
    if req.is_active is not None:
        fields.append("is_active = ?")
        values.append(1 if req.is_active else 0)
    if req.password is not None:
        fields.append("password_hash = ?")
        values.append(hash_password(req.password))

    if fields:
        fields.append("updated_at = ?")
        values.append(utc_now())
        values.append(user_id)
        cursor.execute(f"UPDATE users SET {', '.join(fields)} WHERE id = ?", values)
        db.commit()
        # Synchronizuj rooms.operator_id z users.room_id i rolą.
        cursor.execute("UPDATE rooms SET operator_id = NULL WHERE operator_id = ?", (user_id,))
        if new_role == "operator" and effective_room_id:
            cursor.execute(
                "UPDATE users SET room_id = NULL WHERE room_id = ? AND role = 'operator' AND id != ?",
                (effective_room_id, user_id),
            )
            cursor.execute("UPDATE rooms SET operator_id = ? WHERE id = ?", (user_id, effective_room_id))
        db.commit()
        log_audit(db, "user", admin["id"], "user_updated", "user", user_id)

    return {"status": "success", "user_id": user_id}

@router.post("/api/v1/admin/users/{user_id}/password-reset", tags=["Admin"])
def reset_user_password(user_id: str, req: PasswordResetRequest, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    if not user:
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Użytkownik nie istnieje.")
    
    provided = (req.new_password or "").strip()
    if provided and len(provided) < 8:
        raise DomainException(400, "VALIDATION_ERROR", "Nowe hasło musi mieć co najmniej 8 znaków.")
    new_pass = provided if provided else secrets.token_urlsafe(8)
    cursor.execute("UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?", (hash_password(new_pass), utc_now(), user_id))
    cursor.execute("DELETE FROM auth_tokens WHERE user_id = ?", (user_id,))
    db.commit()
    log_audit(db, "user", admin["id"], "password_reset", "user", user_id)
    return {"status": "success", "user_id": user_id, "new_password": new_pass}

