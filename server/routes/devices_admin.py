"""Wszystkie endpointy API."""
from __future__ import annotations

import json
import secrets
import sqlite3
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends

try:
    from server.core.deps import (
        DomainException,
        log_audit,
        require_admin,
        room_exists,
    )
    from server.core.realtime import broadcast_ws_event
    from server.core.schemas import (
        DeviceDisplayRequest,
        DeviceResolveRequest,
        RegisterDeviceRequest,
        UpdateDeviceRequest,
    )
    from server.core.utils import utc_now
    from server.db.database import (
        DEVICE_TYPES,
        get_db,
        hash_token,
        is_valid_pair_code,
        new_pair_code,
        normalize_pair_code,
    )
except ImportError:
    from core.deps import (
        DomainException,
        log_audit,
        require_admin,
        room_exists,
    )
    from core.realtime import broadcast_ws_event
    from core.schemas import (
        DeviceDisplayRequest,
        DeviceResolveRequest,
        RegisterDeviceRequest,
        UpdateDeviceRequest,
    )
    from core.utils import utc_now
    from db.database import (
        DEVICE_TYPES,
        get_db,
        hash_token,
        is_valid_pair_code,
        new_pair_code,
        normalize_pair_code,
    )

try:
    from server.core.device_helpers import _device_display_payload, device_payload
except ImportError:
    from core.device_helpers import _device_display_payload, device_payload

router = APIRouter()

@router.post("/api/v1/admin/devices", tags=["Devices"])
def register_device(req: RegisterDeviceRequest, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    device_type = (req.device_type or "controller").lower()
    if device_type not in DEVICE_TYPES:
        raise DomainException(400, "INVALID_DEVICE_TYPE", "Nieprawidłowy typ urządzenia.")
    if req.room_id and not room_exists(db, req.room_id):
        raise DomainException(400, "VALIDATION_ERROR", "Sala nie istnieje.")

    raw_token = secrets.token_hex(20)
    token_h = hash_token(raw_token)
    device_id = str(uuid.uuid4())
    now = utc_now()

    cursor = db.cursor()
    pair_code = new_pair_code(cursor)
    cursor.execute("""
        INSERT INTO devices (id, name, token_hash, room_id, is_active, last_seen_at, created_at, updated_at,
                             device_type, pair_code_hash, pair_code_hint)
        VALUES (?, ?, ?, ?, 1, NULL, ?, ?, ?, ?, ?)
    """, (device_id, req.name, token_h, req.room_id, now, now, device_type, hash_token(pair_code), pair_code))

    if req.room_id:
        cursor.execute("UPDATE rooms SET device_id = ? WHERE id = ?", (device_id, req.room_id))

    db.commit()
    log_audit(db, "user", admin["id"], "device_registered", "device", device_id,
              {"name": req.name, "room_id": req.room_id, "device_type": device_type})

    return {
        "status": "success",
        "device_id": device_id,
        "name": req.name,
        "device_type": device_type,
        "pair_code": pair_code,
        "token": raw_token # Only returned once at registration
    }

@router.get("/api/v1/admin/devices", tags=["Devices"])
def list_devices(admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("""
        SELECT id, name, device_type, room_id, is_active, last_seen_at, created_at, updated_at,
               firmware_version, chip_type, pair_code_hint
        FROM devices
    """)
    return [dict(r) for r in cursor.fetchall()]

@router.post("/api/v1/admin/devices/resolve", tags=["Devices"])
def resolve_device(req: DeviceResolveRequest, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    code = normalize_pair_code(req.code)
    if not is_valid_pair_code(code):
        raise DomainException(400, "INVALID_DEVICE_CODE", "Nieprawidłowy kod urządzenia.")
    dev = db.execute("SELECT * FROM devices WHERE pair_code_hash = ?", (hash_token(code),)).fetchone()
    if not dev:
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Nie znaleziono urządzenia o podanym kodzie.")
    log_audit(db, "user", admin["id"], "device_resolved", "device", dev["id"], {"channel": "code"})
    return device_payload(db, dev)

@router.get("/api/v1/admin/devices/{device_id}", tags=["Devices"])
def get_device(device_id: str, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    dev = db.execute("SELECT * FROM devices WHERE id = ?", (device_id,)).fetchone()
    if not dev:
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Urządzenie nie istnieje.")
    return device_payload(db, dev)

@router.get("/api/v1/admin/devices/{device_id}/audit", tags=["Devices"])
def get_device_audit(device_id: str, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    dev = db.execute("SELECT 1 FROM devices WHERE id = ?", (device_id,)).fetchone()
    if not dev:
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Urządzenie nie istnieje.")
    rows = db.execute("""
        SELECT id, created_at, actor_type, actor_id, action, resource_type, resource_id, details
        FROM audit_logs
        WHERE (resource_type = 'device' AND resource_id = ?)
           OR (resource_type = 'room' AND resource_id IN (
               SELECT room_id FROM devices WHERE id = ? AND room_id IS NOT NULL
           ))
        ORDER BY created_at DESC, rowid DESC
        LIMIT 100
    """, (device_id, device_id)).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        try:
            item["details"] = json.loads(item["details"] or "{}")
        except (ValueError, TypeError):
            item["details"] = {}
        result.append(item)
    return result

@router.post("/api/v1/admin/devices/{device_id}/rotate-token", tags=["Devices"])
def rotate_device_token(device_id: str, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    dev = db.execute("SELECT 1 FROM devices WHERE id = ?", (device_id,)).fetchone()
    if not dev:
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Urządzenie nie istnieje.")
    raw_token = secrets.token_hex(20)
    db.execute(
        "UPDATE devices SET token_hash = ?, updated_at = ? WHERE id = ?",
        (hash_token(raw_token), utc_now(), device_id)
    )
    db.commit()
    log_audit(db, "user", admin["id"], "device_token_rotated", "device", device_id, {})
    return {"status": "success", "device_id": device_id, "token": raw_token}

@router.post("/api/v1/admin/devices/{device_id}/rotate-pair-code", tags=["Devices"])
async def rotate_device_pair_code(device_id: str, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    dev = cursor.execute("SELECT 1 FROM devices WHERE id = ?", (device_id,)).fetchone()
    if not dev:
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Urządzenie nie istnieje.")
    pair_code = new_pair_code(cursor)
    cursor.execute(
        "UPDATE devices SET pair_code_hash = ?, pair_code_hint = ?, updated_at = ? WHERE id = ?",
        (hash_token(pair_code), pair_code, utc_now(), device_id)
    )
    db.commit()
    log_audit(db, "user", admin["id"], "device_pair_code_rotated", "device", device_id, {})
    await broadcast_ws_event("device.updated", {"device_id": device_id, "reason": "pair_code_rotated"})
    return {"status": "success", "device_id": device_id, "pair_code": pair_code}

@router.post("/api/v1/admin/devices/{device_id}/display", tags=["Devices"])
async def set_device_display(
    device_id: str,
    req: DeviceDisplayRequest,
    admin: sqlite3.Row = Depends(require_admin),
    db: sqlite3.Connection = Depends(get_db),
):
    dev = db.execute("SELECT * FROM devices WHERE id = ?", (device_id,)).fetchone()
    if not dev:
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Urządzenie nie istnieje.")
    if req.mode == "message" and not (req.message or "").strip():
        raise DomainException(400, "VALIDATION_ERROR", "Podaj treść wiadomości.")

    if req.mode == "normal":
        db.execute(
            "UPDATE devices SET display_mode = 'normal', display_message = NULL, display_until = NULL, updated_at = ? WHERE id = ?",
            (utc_now(), device_id),
        )
        audit_action = "display_released"
    else:
        until = (datetime.now(UTC) + timedelta(seconds=req.duration_seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")
        message = None if req.mode == "code" else " ".join((req.message or "").split())[:32]
        db.execute(
            "UPDATE devices SET display_mode = ?, display_message = ?, display_until = ?, updated_at = ? WHERE id = ?",
            (req.mode, message, until, utc_now(), device_id),
        )
        audit_action = "display_taken"
    db.commit()
    updated = db.execute("SELECT * FROM devices WHERE id = ?", (device_id,)).fetchone()
    log_audit(db, "user", admin["id"], audit_action, "device", device_id, {"mode": req.mode})
    await broadcast_ws_event("device.updated", {"device_id": device_id, "reason": "display_override"})
    return {"status": "success", "display": _device_display_payload(updated)}

@router.delete("/api/v1/admin/devices/{device_id}/display", tags=["Devices"])
async def release_device_display(
    device_id: str,
    admin: sqlite3.Row = Depends(require_admin),
    db: sqlite3.Connection = Depends(get_db),
):
    if not db.execute("SELECT 1 FROM devices WHERE id = ?", (device_id,)).fetchone():
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Urządzenie nie istnieje.")
    db.execute(
        "UPDATE devices SET display_mode = 'normal', display_message = NULL, display_until = NULL, updated_at = ? WHERE id = ?",
        (utc_now(), device_id),
    )
    db.commit()
    log_audit(db, "user", admin["id"], "display_released", "device", device_id, {})
    await broadcast_ws_event("device.updated", {"device_id": device_id, "reason": "display_override"})
    return {"status": "success"}

@router.get("/api/v1/public/devices/{client_id}/display", tags=["Devices"])
def public_device_display(client_id: str, db: sqlite3.Connection = Depends(get_db)):
    dev = db.execute("SELECT * FROM devices WHERE client_id = ?", (client_id,)).fetchone()
    if not dev:
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Urządzenie nie istnieje.")
    payload = _device_display_payload(dev)
    if payload["mode"] == "code":
        payload["code"] = dev["pair_code_hint"]
    return payload

@router.patch("/api/v1/admin/devices/{device_id}", tags=["Devices"])
def update_device(device_id: str, req: UpdateDeviceRequest, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT * FROM devices WHERE id = ?", (device_id,))
    dev = cursor.fetchone()
    if not dev:
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Urządzenie nie istnieje.")
    
    fields = []
    params = []
    if req.name is not None:
        fields.append("name = ?")
        params.append(req.name)
    if req.room_id is not None:
        if req.room_id and not room_exists(db, req.room_id):
            raise DomainException(400, "VALIDATION_ERROR", "Sala nie istnieje.")
        fields.append("room_id = ?")
        params.append(req.room_id)
        cursor.execute("UPDATE rooms SET device_id = NULL WHERE device_id = ?", (device_id,))
        if req.room_id:
            cursor.execute("UPDATE rooms SET device_id = ? WHERE id = ?", (device_id, req.room_id))
    if req.is_active is not None:
        fields.append("is_active = ?")
        params.append(1 if req.is_active else 0)
    if req.device_type is not None:
        device_type = req.device_type.lower()
        if device_type not in DEVICE_TYPES:
            raise DomainException(400, "INVALID_DEVICE_TYPE", "Nieprawidłowy typ urządzenia.")
        fields.append("device_type = ?")
        params.append(device_type)
    
    if fields:
        fields.append("updated_at = ?")
        params.append(utc_now())
        params.append(device_id)
        cursor.execute(f"UPDATE devices SET {', '.join(fields)} WHERE id = ?", params)
        db.commit()
    
    log_audit(db, "user", admin["id"], "device_updated", "device", device_id, req.model_dump(exclude_unset=True))
    updated = db.execute("SELECT * FROM devices WHERE id = ?", (device_id,)).fetchone()
    return device_payload(db, updated)

@router.delete("/api/v1/admin/devices/{device_id}", tags=["Devices"])
async def delete_device(device_id: str, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT * FROM devices WHERE id = ?", (device_id,))
    dev = cursor.fetchone()
    if not dev:
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Urządzenie nie istnieje.")
    cursor.execute("UPDATE rooms SET device_id = NULL WHERE device_id = ?", (device_id,))
    cursor.execute("DELETE FROM devices WHERE id = ?", (device_id,))
    db.commit()
    log_audit(db, "user", admin["id"], "device_deleted", "device", device_id, {"name": dev["name"]})
    await broadcast_ws_event("device.updated", {"device_id": device_id, "reason": "deleted"})
    return {"status": "success", "message": "Urządzenie zostało usunięte."}

