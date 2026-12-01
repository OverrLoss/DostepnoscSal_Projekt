"""Helpery dla urządzeń."""
from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from typing import Any

try:
    from server.core.utils import parse_iso
except ImportError:
    from core.utils import parse_iso


def _device_display_payload(dev: sqlite3.Row) -> dict[str, Any]:
    mode = dev["display_mode"] if "display_mode" in dev.keys() else "normal"  # noqa: SIM118
    until = dev["display_until"] if "display_until" in dev.keys() else None  # noqa: SIM118
    active = mode in ("code", "message") and bool(until) and parse_iso(until) > datetime.now(UTC)
    return {
        "mode": mode if active else "normal",
        "message": dev["display_message"] if active and "display_message" in dev.keys() else None,  # noqa: SIM118
        "until": until if active else None,
    }


def device_payload(db: sqlite3.Connection, dev: sqlite3.Row) -> dict[str, Any]:
    """Reprezentacja urządzenia używana przez panel administratora."""
    room = None
    operator = None
    if dev["room_id"]:
        room_row = db.execute(
            "SELECT id, name, floor, status, is_break, operator_id FROM rooms WHERE id = ?",
            (dev["room_id"],)
        ).fetchone()
        if room_row:
            room = {
                "id": room_row["id"],
                "name": room_row["name"],
                "floor": room_row["floor"],
                "status": room_row["status"],
                "is_break": bool(room_row["is_break"]),
            }
            user = db.execute(
                "SELECT id, username, display_name FROM users "
                "WHERE (id = ? OR (room_id = ? AND role = 'operator')) AND is_active = 1",
                (room_row["operator_id"], room_row["id"])
            ).fetchone()
            if user:
                operator = dict(user)
    device_type = dev["device_type"]
    return {
        "id": dev["id"],
        "name": dev["name"],
        "device_type": device_type,
        "room_id": dev["room_id"],
        "room": room,
        "operator": operator,
        "is_active": bool(dev["is_active"]),
        "last_seen_at": dev["last_seen_at"],
        "created_at": dev["created_at"],
        "updated_at": dev["updated_at"],
        "firmware_version": dev["firmware_version"],
        "chip_type": dev["chip_type"],
        "pair_code_hint": dev["pair_code_hint"],
        "display": _device_display_payload(dev),
        "capabilities": {
            "can_set_status": device_type == "controller",
            "can_show_only": device_type in ("kiosk", "display"),
        },
    }
