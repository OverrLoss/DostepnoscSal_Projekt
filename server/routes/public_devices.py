"""Publiczne endpointy rejestracji wyświetlaczy (TV / kiosk)."""
from __future__ import annotations

import secrets
import sqlite3
import uuid

from fastapi import APIRouter, Depends, Request

try:
    from server.core.deps import DomainException, log_audit
    from server.core.rate_limit import (
        CLAIM_LIMIT,
        CLAIM_WINDOW_SECONDS,
        enforce_rate_limit,
    )
    from server.core.schemas import DeviceClaimRequest
    from server.core.utils import utc_now
    from server.db.database import (
        DEVICE_TYPES,
        get_db,
        hash_token,
        new_pair_code,
    )
except ImportError:
    from core.deps import DomainException, log_audit
    from core.rate_limit import (
        CLAIM_LIMIT,
        CLAIM_WINDOW_SECONDS,
        enforce_rate_limit,
    )
    from core.schemas import DeviceClaimRequest
    from core.utils import utc_now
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
