"""Wspólna logika zarządzania statusem sali.

Wydzielona z `server/routes/rooms.py` i `server/routes/devices_runtime.py`,
które wcześniej duplikowały identyczną logikę startu/końca sesji i zmiany
statusu sali. Trasy odpowiadają wyłącznie za walidację uprawnień i blokad;
ta warstwa odpowiada za zmiany w bazie i broadcast WebSocket.
"""

from __future__ import annotations

import sqlite3
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import WebSocket

try:
    from server.core.deps import DomainException, end_all_active_sessions, format_active_session, log_audit
    from server.core.realtime import ws_manager
    from server.core.utils import parse_iso, utc_now
except ImportError:  # pragma: no cover - fallback przy uruchamianiu z innego katalogu
    from core.deps import DomainException, end_all_active_sessions, format_active_session, log_audit
    from core.realtime import ws_manager
    from core.utils import parse_iso, utc_now


def start_room_session(
    db: sqlite3.Connection,
    room_id: str,
    effective_limit: int,
    occupant: str | None,
    actor_str: str,
    actor_type: str,
    actor_id: str,
) -> dict[str, Any] | None:
    """Tworzy nową aktywną sesję w sali. Zwraca sformatowaną sesję lub None przy konflikcie."""
    now_iso = utc_now()
    now_dt = parse_iso(now_iso)
    due_dt = now_dt + timedelta(seconds=effective_limit)
    due_iso = due_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    session_id = str(uuid.uuid4())

    try:
        db.execute("""
            INSERT INTO occupancy_sessions (id, room_id, started_at, ended_at, alert_limit_seconds, alert_due_at, alert_triggered_at, started_by, ended_by, occupant_name)
            VALUES (?, ?, ?, NULL, ?, ?, NULL, ?, NULL, ?)
        """, (session_id, room_id, now_iso, effective_limit, due_iso, actor_str, occupant))
        db.execute("UPDATE rooms SET status = 'occupied', is_break = 0, updated_at = ? WHERE id = ?", (now_iso, room_id))
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        raise DomainException(409, "ROOM_ALREADY_OCCUPIED", "Sala została zajęta przez kogoś innego.")

    session = db.execute("SELECT * FROM occupancy_sessions WHERE id = ?", (session_id,)).fetchone()
    log_audit(db, actor_type, actor_id, "session_started", "room", room_id, {"session_id": session_id, "limit": effective_limit, "occupant": occupant})
    return format_active_session(session)


def end_room_sessions(
    db: sqlite3.Connection,
    room_id: str,
    actor_str: str,
    actor_type: str,
    actor_id: str,
) -> list[sqlite3.Row]:
    """Kończy wszystkie aktywne sesje w sali. Zwraca listę zakończonych sesji."""
    now_iso = utc_now()
    ended = end_all_active_sessions(db, room_id, actor_str, now_iso)
    log_audit(db, actor_type, actor_id, "session_ended", "room", room_id, {"session_ids": [r["id"] for r in ended]})
    return ended


def set_room_break(
    db: sqlite3.Connection,
    room_id: str,
    actor_str: str,
    actor_type: str,
    actor_id: str,
) -> None:
    """Ustawia salę w tryb przerwy (zajęta, bez sesji, bez timera i alertu)."""
    now_iso = utc_now()
    end_all_active_sessions(db, room_id, actor_str, now_iso)
    db.execute("UPDATE rooms SET status = 'occupied', is_break = 1, updated_at = ? WHERE id = ?", (now_iso, room_id))
    db.commit()
    log_audit(db, actor_type, actor_id, "break_started", "room", room_id)


def set_room_free(
    db: sqlite3.Connection,
    room_id: str,
    actor_str: str,
    actor_type: str,
    actor_id: str,
) -> None:
    """Ustawia salę jako wolną, kończąc wszystkie aktywne sesje."""
    now_iso = utc_now()
    end_all_active_sessions(db, room_id, actor_str, now_iso)
    db.execute("UPDATE rooms SET status = 'free', is_break = 0, updated_at = ? WHERE id = ?", (now_iso, room_id))
    db.commit()
    log_audit(db, actor_type, actor_id, "session_ended", "room", room_id)


async def broadcast_room_updated(
    room_id: str,
    status: str,
    is_break: bool,
    active_session: dict[str, Any] | None,
    extra: dict[str, Any] | None = None,
) -> None:
    """Broadcastuje zdarzenie `room.updated` przez WebSocket."""
    payload: dict[str, Any] = {
        "room_id": room_id,
        "status": status,
        "is_break": is_break,
        "active_session": active_session,
    }
    if extra:
        payload.update(extra)
    await ws_manager.broadcast("room.updated", payload)
