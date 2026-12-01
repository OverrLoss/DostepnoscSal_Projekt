"""Endpointy urządzeń - runtime."""
from __future__ import annotations

import os
import sqlite3
import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, Header

try:
    from server.core.deps import (
        DomainException,
        end_all_active_sessions,
        ensure_room_unlocked,
        format_active_session,
        get_current_device_optional,
        get_current_user_optional,
        log_audit,
        require_device,
    )
    from server.core.realtime import ws_manager
    from server.core.schemas import DeviceAlertLimitRequest, StatusChangeRequest
    from server.core.utils import parse_iso, utc_now
    from server.db.database import BASE_DIR, get_db
except ImportError:
    from core.deps import (
        DomainException,
        end_all_active_sessions,
        ensure_room_unlocked,
        format_active_session,
        get_current_device_optional,
        get_current_user_optional,
        log_audit,
        require_device,
    )
    from core.realtime import ws_manager
    from core.schemas import DeviceAlertLimitRequest, StatusChangeRequest
    from core.utils import parse_iso, utc_now
    from db.database import BASE_DIR, get_db

router = APIRouter()
@router.get("/api/v1/device/state", tags=["Devices"])
def get_device_assigned_room_state(
    device: sqlite3.Row = Depends(require_device),
    x_firmware_version: str | None = Header(None),
    x_chip_type: str | None = Header(None),
    db: sqlite3.Connection = Depends(get_db)
):
    room_id = device["room_id"]
    if not room_id:
        raise DomainException(400, "ROOM_NOT_ASSIGNED", "Urządzenie nie ma przypisanej sali.")
    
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
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Przypisana sala nie istnieje.")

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

    # Update device last_seen_at and metadata
    dev_name = device["name"].lower()
    chip = (x_chip_type or ("esp32" if ("cyd" in dev_name or "32" in dev_name) else "esp8266")).lower()

    update_fields = ["last_seen_at = ?", "chip_type = ?"]
    update_params = [utc_now(), chip]
    if x_firmware_version:
        update_fields.append("firmware_version = ?")
        update_params.append(x_firmware_version)
    update_params.append(device["id"])

    cursor.execute(f"UPDATE devices SET {', '.join(update_fields)} WHERE id = ?", update_params)
    db.commit()

    is_esp8266 = "8266" in chip or "wemos" in chip
    fw_ver = "1.3.11" if is_esp8266 else "1.3.9"
    bin_name = "esp8266_firmware.bin" if is_esp8266 else "cyd_firmware.bin"
    bin_path = os.path.join(BASE_DIR, bin_name)
    has_update = os.path.exists(bin_path)
    chip_tag = "esp8266" if is_esp8266 else "esp32"
    fw_url = f"https://sale.pwojtaszek.5g.in/api/v1/firmware/download?chip={chip_tag}&v={fw_ver.replace('.', '')}"

    return {
        "device_id": device["id"],
        "room_id": r["id"],
        "room_name": r["name"],
        "status": r["status"],
        "server_time": utc_now(),
        "active_session": session_data,
        "pair_code": device["pair_code_hint"],
        "firmware": {
            "chip": chip,
            "version": fw_ver,
            "has_update": has_update,
            "url": fw_url
        }
    }

@router.post("/api/v1/device/status", tags=["Devices"])
async def set_device_room_status(
    req: StatusChangeRequest,
    device: sqlite3.Row = Depends(require_device),
    db: sqlite3.Connection = Depends(get_db)
):
    room_id = device["room_id"]
    if not room_id:
        raise DomainException(400, "ROOM_NOT_ASSIGNED", "Urządzenie nie ma przypisanej sali.")
    if device["device_type"] != "controller":
        raise DomainException(403, "FORBIDDEN", "Urządzenie wyświetlające nie może zmieniać statusu sali.")
    ensure_room_unlocked(db, room_id, "lock_status")

    cursor = db.cursor()
    cursor.execute("SELECT * FROM rooms WHERE id = ?", (room_id,))
    room = cursor.fetchone()
    if not room:
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Przypisana sala nie istnieje.")

    target_status = req.status
    current_status = room["status"]
    target_break = req.is_break
    current_break = bool(room["is_break"]) if "is_break" in room.keys() else False  # noqa: SIM118
    now_iso = utc_now()
    now_dt = parse_iso(now_iso)
    changed = False

    cursor.execute("SELECT * FROM occupancy_sessions WHERE room_id = ? AND ended_at IS NULL", (room_id,))
    active_session = cursor.fetchone()

    actor_str = f"device:{device['id']}"

    starting_session = (
        target_status == "occupied"
        and not target_break
        and (current_status == "free" or (current_status == "occupied" and current_break))
    )

    if starting_session:
        effective_limit = room["default_alert_limit_seconds"]
        if not effective_limit:
            cursor.execute("SELECT value FROM system_settings WHERE key = 'default_alert_limit_seconds'")
            row = cursor.fetchone()
            effective_limit = int(row["value"]) if row else 900
        
        due_dt = now_dt + timedelta(seconds=effective_limit)
        due_iso = due_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        session_id = str(uuid.uuid4())

        try:
            cursor.execute("""
                INSERT INTO occupancy_sessions (id, room_id, started_at, ended_at, alert_limit_seconds, alert_due_at, alert_triggered_at, started_by, ended_by)
                VALUES (?, ?, ?, NULL, ?, ?, NULL, ?, NULL)
            """, (session_id, room_id, now_iso, effective_limit, due_iso, actor_str))
            cursor.execute("UPDATE rooms SET status = 'occupied', is_break = 0, updated_at = ? WHERE id = ?", (now_iso, room_id))
            db.commit()
        except sqlite3.IntegrityError:
            db.rollback()
            raise DomainException(409, "ROOM_ALREADY_OCCUPIED", "Sala została zajęta przez kogoś innego.")
        changed = True

        cursor.execute("SELECT * FROM occupancy_sessions WHERE id = ?", (session_id,))
        active_session = cursor.fetchone()
        log_audit(db, "device", device["id"], "session_started", "room", room_id, {"session_id": session_id})

    elif target_status == "occupied" and target_break and (current_status != "occupied" or not current_break):
        ended = end_all_active_sessions(db, room_id, actor_str, now_iso)
        cursor.execute("UPDATE rooms SET status = 'occupied', is_break = 1, updated_at = ? WHERE id = ?", (now_iso, room_id))
        changed = True
        active_session = None
        log_audit(db, "device", device["id"], "break_started", "room", room_id)

    elif target_status == "free" and (current_status == "occupied" or current_break):
        ended = end_all_active_sessions(db, room_id, actor_str, now_iso)
        cursor.execute("UPDATE rooms SET status = 'free', is_break = 0, updated_at = ? WHERE id = ?", (now_iso, room_id))
        changed = True
        log_audit(db, "device", device["id"], "session_ended", "room", room_id, {"session_ids": [r["id"] for r in ended]})
        active_session = None

    cursor.execute("UPDATE devices SET last_seen_at = ? WHERE id = ?", (now_iso, device["id"]))
    db.commit()

    formatted_session = format_active_session(active_session)
    if changed:
        await ws_manager.broadcast("room.updated", {
            "room_id": room_id,
            "status": target_status,
            "is_break": target_break,
            "active_session": formatted_session
        })

    return {
        "room_id": room_id,
        "status": target_status,
        "is_break": target_break,
        "changed": changed,
        "active_session": formatted_session
    }

@router.post("/api/v1/device/heartbeat", tags=["Devices"])
def device_heartbeat(device: sqlite3.Row = Depends(require_device), db: sqlite3.Connection = Depends(get_db)):
    now = utc_now()
    cursor = db.cursor()
    cursor.execute("UPDATE devices SET last_seen_at = ? WHERE id = ?", (now, device["id"]))
    db.commit()
    return {"status": "ok", "server_time": now}

@router.post("/api/v1/device/alert-limit", tags=["Devices"])
@router.patch("/api/v1/device/alert-limit", tags=["Devices"])
async def device_set_alert_limit(
    req: DeviceAlertLimitRequest,
    room_id: str | None = None,
    device: sqlite3.Row | None = Depends(get_current_device_optional),
    user: sqlite3.Row | None = Depends(get_current_user_optional),
    db: sqlite3.Connection = Depends(get_db)
):
    target_room_id = room_id
    if device:
        target_room_id = device["room_id"]
    elif user:
        if not target_room_id:
            target_room_id = user["room_id"]
    else:
        raise DomainException(401, "UNAUTHENTICATED", "Wymagana autoryzacja urządzenia lub użytkownika.")

    if not target_room_id:
        raise DomainException(400, "ROOM_NOT_ASSIGNED", "Brak przypisanej sali.")
    if device and device["device_type"] != "controller":
        raise DomainException(403, "FORBIDDEN", "Urządzenie wyświetlające nie może zmieniać limitu sali.")
    if device and room_id and room_id != device["room_id"]:
        raise DomainException(403, "FORBIDDEN", "Urządzenie może zmieniać limit wyłącznie swojej sali.")
    if user and user["role"] == "operator" and user["room_id"] != target_room_id:
        raise DomainException(403, "FORBIDDEN", "Operator może zmieniać czas wyłącznie swojej sali.")
    ensure_room_unlocked(db, target_room_id, "lock_info", user)

    limit_val = req.limit_seconds or req.alert_limit_seconds
    if not limit_val or limit_val <= 0:
        raise DomainException(400, "VALIDATION_ERROR", "Niepoprawna wartość limit_seconds.")

    cursor = db.cursor()
    max_row = cursor.execute("SELECT value FROM system_settings WHERE key = 'max_alert_limit_seconds'").fetchone()
    max_limit = int(max_row["value"]) if max_row and max_row["value"] else 7200
    if limit_val > max_limit:
        raise DomainException(400, "ALERT_LIMIT_EXCEEDS_MAXIMUM", f"Maksymalny limit to {max_limit} s.")
    now_iso = utc_now()
    cursor.execute("UPDATE rooms SET default_alert_limit_seconds = ?, updated_at = ? WHERE id = ?", (limit_val, now_iso, target_room_id))

    cursor.execute("SELECT * FROM occupancy_sessions WHERE room_id = ? AND ended_at IS NULL", (target_room_id,))
    active_session = cursor.fetchone()
    if active_session:
        started_dt = parse_iso(active_session["started_at"])
        due_dt = started_dt + timedelta(seconds=limit_val)
        due_iso = due_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        cursor.execute("UPDATE occupancy_sessions SET alert_limit_seconds = ?, alert_due_at = ? WHERE id = ?", (limit_val, due_iso, active_session["id"]))
        cursor.execute("SELECT * FROM occupancy_sessions WHERE id = ?", (active_session["id"],))
        active_session = cursor.fetchone()

    db.commit()
    formatted = format_active_session(active_session)
    await ws_manager.broadcast("room.updated", {
        "room_id": target_room_id,
        "active_session": formatted
    })
    return {"status": "success", "room_id": target_room_id, "default_alert_limit_seconds": limit_val, "active_session": formatted}

