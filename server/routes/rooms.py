"""Wszystkie endpointy API."""
from __future__ import annotations

import sqlite3
import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends

try:
    from server.core.deps import (
        DomainException,
        effective_alert_limit_seconds,
        end_all_active_sessions,
        ensure_room_control,
        ensure_room_unlocked,
        format_active_session,
        get_current_user_optional,
        log_audit,
        require_current_user,
    )
    from server.core.realtime import ws_manager
    from server.core.schemas import (
        OccupantChangeRequest,
        StatusChangeRequest,
    )
    from server.core.utils import parse_iso, utc_now
    from server.db.database import (
        get_db,
    )
except ImportError:
    from core.deps import (
        DomainException,
        effective_alert_limit_seconds,
        end_all_active_sessions,
        ensure_room_control,
        ensure_room_unlocked,
        format_active_session,
        get_current_user_optional,
        log_audit,
        require_current_user,
    )
    from core.realtime import ws_manager
    from core.schemas import (
        OccupantChangeRequest,
        StatusChangeRequest,
    )
    from core.utils import parse_iso, utc_now
    from db.database import (
        get_db,
    )

router = APIRouter()


# ==============================================================================
# 6.3 Sale i Status (Zalogowani / Operator / Admin)
# ==============================================================================
@router.get("/api/v1/rooms", tags=["Rooms"])
def get_rooms_detailed(user: sqlite3.Row = Depends(require_current_user), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    query = """
        SELECT r.*, 
               s.id as s_id, s.started_at as s_started_at, s.alert_limit_seconds as s_limit, 
               s.alert_due_at as s_due_at, s.alert_triggered_at as s_triggered_at, s.occupant_name as s_occupant
        FROM rooms r
        LEFT JOIN occupancy_sessions s ON r.id = s.room_id AND s.ended_at IS NULL
    """
    params = []
    # Operator widzi wszystkie sale (odczyt); zmiany nadal tylko w przypisanej sali.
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
            "location": r["location"],
            "floor": r["floor"],
            "operator_id": r["operator_id"],
            "device_id": r["device_id"] if user["role"] == "admin" else None,
            "default_alert_limit_seconds": r["default_alert_limit_seconds"],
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
            "active_session": session_data,
            "created_at": r["created_at"],
            "updated_at": r["updated_at"]
        })
    return result

@router.get("/api/v1/rooms/{room_id}", tags=["Rooms"])
def get_room_detailed(room_id: str, user: sqlite3.Row = Depends(require_current_user), db: sqlite3.Connection = Depends(get_db)):
    # Operator ma podgląd wszystkich sal; zmiany nadal ograniczone do przypisanej sali.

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
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Sala nie została znaleziona.")
    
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
        "operator_id": r["operator_id"],
        "device_id": r["device_id"] if user["role"] == "admin" else None,
        "default_alert_limit_seconds": r["default_alert_limit_seconds"],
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
        "active_session": session_data,
        "created_at": r["created_at"],
        "updated_at": r["updated_at"]
    }

@router.patch("/api/v1/rooms/{room_id}/occupant", tags=["Rooms"])
async def change_room_occupant(
    room_id: str,
    req: OccupantChangeRequest,
    user: sqlite3.Row | None = Depends(get_current_user_optional),
    db: sqlite3.Connection = Depends(get_db)
):
    """Zmienia nazwę osoby przy aktywnej sesji (np. gdy ktoś zmienił swoją nazwę)."""
    ensure_room_control(db, room_id, user=user, mode="occupant")
    ensure_room_unlocked(db, room_id, "lock_info", user)

    cursor = db.cursor()
    cursor.execute("SELECT * FROM occupancy_sessions WHERE room_id = ? AND ended_at IS NULL", (room_id,))
    session = cursor.fetchone()
    if not session:
        raise DomainException(409, "ROOM_NOT_OCCUPIED", "Sala nie jest zajęta.")
    if session["guide_id"] and user["role"] != "admin" and not (user["role"] == "guide" and user["id"] == session["guide_id"]):
        raise DomainException(403, "FORBIDDEN", "Nie możesz zmieniać nazwy osoby przypisanej do sali.")

    occupant = " ".join((req.occupant_name or "").split())[:40] or None
    cursor.execute("UPDATE occupancy_sessions SET occupant_name = ? WHERE id = ?", (occupant, session["id"]))
    db.commit()

    cursor.execute("SELECT * FROM occupancy_sessions WHERE id = ?", (session["id"],))
    formatted_session = format_active_session(cursor.fetchone())
    await ws_manager.broadcast("room.updated", {
        "room_id": room_id,
        "status": "occupied",
        "active_session": formatted_session
    })
    return {"data": {"room_id": room_id, "active_session": formatted_session}}

@router.patch("/api/v1/rooms/{room_id}/status", tags=["Rooms"])
@router.post("/api/v1/rooms/{room_id}/status", tags=["Rooms"])
async def change_room_status(
    room_id: str,
    req: StatusChangeRequest,
    user: sqlite3.Row | None = Depends(get_current_user_optional),
    db: sqlite3.Connection = Depends(get_db)
):
    ensure_room_control(db, room_id, user=user, mode="status")
    ensure_room_unlocked(db, room_id, "lock_status", user)

    cursor = db.cursor()
    cursor.execute("SELECT * FROM rooms WHERE id = ?", (room_id,))
    room = cursor.fetchone()
    if not room:
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Sala nie istnieje.")

    target_status = req.status
    current_status = room["status"]
    target_break = req.is_break
    current_break = bool(room["is_break"]) if "is_break" in room.keys() else False  # noqa: SIM118
    now_iso = utc_now()
    now_dt = parse_iso(now_iso)
    changed = False

    cursor.execute("SELECT * FROM occupancy_sessions WHERE room_id = ? AND ended_at IS NULL", (room_id,))
    active_session = cursor.fetchone()
    if active_session and active_session["guide_id"] and target_status == "free":
        allowed = (
            user["role"] == "admin"
            or (user["role"] == "guide" and user["id"] == active_session["guide_id"])
            or (user["role"] == "operator" and user["room_id"] == room_id)
        )
        if not allowed:
            raise DomainException(403, "FORBIDDEN", "Sala jest przypisana do oprowadzającego.")

    actor_type = "user" if user else "guest"
    actor_id = user["id"] if user else "guest:web"
    actor_str = f"user:{user['id']}" if user else "guest:web"

    starting_session = (
        target_status == "occupied"
        and not target_break
        and (current_status == "free" or (current_status == "occupied" and current_break))
    )

    if starting_session:
        # Limit sesji: limit sali (albo globalny domyślny) przycięty do maksimum.
        effective_limit = effective_alert_limit_seconds(db, room["default_alert_limit_seconds"])
        
        due_dt = now_dt + timedelta(seconds=effective_limit)
        due_iso = due_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        session_id = str(uuid.uuid4())

        # Kto zajmuje salę: podany nick, a dla zalogowanych ich nazwa wyświetlana
        occupant = " ".join((req.occupant_name or "").split())[:40]
        if not occupant and user:
            occupant = user["display_name"]
        occupant = occupant or None

        try:
            cursor.execute("""
                INSERT INTO occupancy_sessions (id, room_id, started_at, ended_at, alert_limit_seconds, alert_due_at, alert_triggered_at, started_by, ended_by, occupant_name)
                VALUES (?, ?, ?, NULL, ?, ?, NULL, ?, NULL, ?)
            """, (session_id, room_id, now_iso, effective_limit, due_iso, actor_str, occupant))
            cursor.execute("UPDATE rooms SET status = 'occupied', is_break = 0, updated_at = ? WHERE id = ?", (now_iso, room_id))
            db.commit()
        except sqlite3.IntegrityError:
            db.rollback()
            raise DomainException(409, "ROOM_ALREADY_OCCUPIED", "Sala została zajęta przez kogoś innego.")
        changed = True

        cursor.execute("SELECT * FROM occupancy_sessions WHERE id = ?", (session_id,))
        active_session = cursor.fetchone()
        log_audit(db, actor_type, actor_id, "session_started", "room", room_id, {"session_id": session_id, "limit": effective_limit, "occupant": occupant})

    elif target_status == "occupied" and target_break and (current_status != "occupied" or not current_break):
        # Przerwa = sala niedostępna, ale bez sesji, więc bez timera i alertu.
        ended = end_all_active_sessions(db, room_id, actor_str, now_iso)
        cursor.execute("UPDATE rooms SET status = 'occupied', is_break = 1, updated_at = ? WHERE id = ?", (now_iso, room_id))
        db.commit()
        changed = True
        active_session = None
        log_audit(db, actor_type, actor_id, "break_started", "room", room_id)

    elif target_status == "free" and (current_status == "occupied" or current_break):
        ended = end_all_active_sessions(db, room_id, actor_str, now_iso)

        cursor.execute("UPDATE rooms SET status = 'free', is_break = 0, updated_at = ? WHERE id = ?", (now_iso, room_id))
        db.commit()
        changed = True
        log_audit(db, actor_type, actor_id, "session_ended", "room", room_id, {"session_ids": [r["id"] for r in ended]})
        active_session = None

    # Broadcast event if changed
    formatted_session = format_active_session(active_session)
    if changed:
        await ws_manager.broadcast("room.updated", {
            "room_id": room_id,
            "status": target_status,
            "is_break": target_break,
            "active_session": formatted_session
        })

    return {
        "data": {
            "room_id": room_id,
            "status": target_status,
            "is_break": target_break,
            "changed": changed,
            "active_session": formatted_session
        },
        "meta": {
            "server_time": now_iso
        }
    }

@router.get("/api/v1/rooms/{room_id}/sessions", tags=["Rooms"])
def get_room_sessions(room_id: str, user: sqlite3.Row = Depends(require_current_user), db: sqlite3.Connection = Depends(get_db)):

    cursor = db.cursor()
    cursor.execute("SELECT * FROM occupancy_sessions WHERE room_id = ? ORDER BY started_at DESC LIMIT 50", (room_id,))
    rows = cursor.fetchall()
    return [dict(r) for r in rows]

@router.get("/api/v1/rooms/{room_id}/alerts", tags=["Rooms"])
def get_room_alerts(room_id: str, user: sqlite3.Row = Depends(require_current_user), db: sqlite3.Connection = Depends(get_db)):

    cursor = db.cursor()
    cursor.execute("SELECT * FROM alerts WHERE room_id = ? ORDER BY triggered_at DESC LIMIT 50", (room_id,))
    rows = cursor.fetchall()
    return [dict(r) for r in rows]
