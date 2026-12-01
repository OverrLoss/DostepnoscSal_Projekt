"""Wszystkie endpointy API."""
from __future__ import annotations

import sqlite3
import uuid
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends

try:
    from server.core.deps import (
        DomainException,
        format_active_session,
        log_audit,
        require_admin,
        require_guide,
    )
    from server.core.realtime import ws_manager
    from server.core.schemas import (
        GuideAssignRequest,
        GuideEventCreateRequest,
    )
    from server.core.utils import parse_iso, utc_now
    from server.db.database import (
        get_db,
    )
except ImportError:
    from core.deps import (
        DomainException,
        format_active_session,
        log_audit,
        require_admin,
        require_guide,
    )
    from core.realtime import ws_manager
    from core.schemas import (
        GuideAssignRequest,
        GuideEventCreateRequest,
    )
    from core.utils import parse_iso, utc_now
    from db.database import (
        get_db,
    )

router = APIRouter()

def _guide_active_session(db: sqlite3.Connection, guide_id: str):
    return db.execute(
        "SELECT * FROM occupancy_sessions WHERE guide_id = ? AND ended_at IS NULL",
        (guide_id,),
    ).fetchone()

def _guide_assignment_payload(db: sqlite3.Connection, session_row):
    if not session_row:
        return None
    room = db.execute("SELECT * FROM rooms WHERE id = ?", (session_row["room_id"],)).fetchone()
    return {
        "session": format_active_session(session_row),
        "room": {
            "id": room["id"],
            "name": room["name"],
            "floor": room["floor"],
            "location": room["location"],
        } if room else None,
    }

def _active_guide_event(db: sqlite3.Connection):
    now_iso = utc_now()
    return db.execute("""
        SELECT * FROM guide_events
        WHERE starts_at <= ? AND ends_at >= ?
        ORDER BY starts_at DESC LIMIT 1
    """, (now_iso, now_iso)).fetchone()

def _guide_assign_room(
    db: sqlite3.Connection,
    guide_id: str,
    display_name: str,
    group_size: int = 1,
    exclude_room_id: str | None = None,
):
    """Przydziela salę w jednej transakcji. Liczba osób grupy nie uwzględnia oprowadzającego."""
    existing = _guide_active_session(db, guide_id)
    if existing:
        return existing, False

    now_iso = utc_now()
    now_dt = parse_iso(now_iso)
    event = _active_guide_event(db)
    warsaw_midnight = datetime.now(ZoneInfo("Europe/Warsaw")).replace(hour=0, minute=0, second=0, microsecond=0)
    today_iso = warsaw_midnight.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    if event:
        candidates = db.execute("""
            SELECT r.* FROM rooms r
            WHERE r.id = ? AND COALESCE(r.is_break, 0) = 0
              AND NOT EXISTS (
                SELECT 1 FROM occupancy_sessions s
                WHERE s.room_id = r.id AND s.ended_at IS NULL AND s.guide_id IS NULL
              )
              AND COALESCE(r.capacity, 0) - COALESCE((
                SELECT SUM(s.group_size) FROM occupancy_sessions s
                WHERE s.room_id = r.id AND s.ended_at IS NULL AND s.guide_id IS NOT NULL
              ), 0) >= ?
        """, (event["room_id"], group_size)).fetchall()
        full_error = "EVENT_ROOM_FULL"
    else:
        candidates = db.execute("""
            SELECT r.* FROM rooms r
            WHERE COALESCE(r.is_break, 0) = 0
              AND NOT EXISTS (
                SELECT 1 FROM occupancy_sessions s
                WHERE s.room_id = r.id AND s.ended_at IS NULL AND s.guide_id IS NULL
              )
              AND COALESCE(r.capacity, 0) - COALESCE((
                SELECT SUM(s.group_size) FROM occupancy_sessions s
                WHERE s.room_id = r.id AND s.ended_at IS NULL AND s.guide_id IS NOT NULL
              ), 0) >= ?
              AND (? IS NULL OR r.id != ?)
            ORDER BY
              CASE WHEN EXISTS (
                SELECT 1 FROM occupancy_sessions h
                WHERE h.guide_id = ? AND h.room_id = r.id AND h.started_at >= ?
              ) THEN 1 ELSE 0 END,
              r.sortOrder, r.id
        """, (group_size, exclude_room_id, exclude_room_id, guide_id, today_iso)).fetchall()
        full_error = "NO_FREE_ROOM"

    actor_str = f"user:{guide_id}"
    occupant = " ".join((display_name or "").split())[:40] or None

    db.execute("BEGIN IMMEDIATE")
    try:
        existing = _guide_active_session(db, guide_id)
        if existing:
            db.rollback()
            return existing, False
        for room in candidates:
            limit_val = room["default_alert_limit_seconds"]
            if not limit_val:
                setting = db.execute("SELECT value FROM system_settings WHERE key = 'default_alert_limit_seconds'").fetchone()
                limit_val = int(setting["value"]) if setting else 900
            due_iso = (now_dt + timedelta(seconds=limit_val)).strftime("%Y-%m-%dT%H:%M:%SZ")
            session_id = str(uuid.uuid4())
            try:
                db.execute("""
                    INSERT INTO occupancy_sessions
                        (id, room_id, started_at, ended_at, alert_limit_seconds, alert_due_at,
                         alert_triggered_at, started_by, ended_by, occupant_name, guide_id, group_size)
                    VALUES (?, ?, ?, NULL, ?, ?, NULL, ?, NULL, ?, ?, ?)
                """, (session_id, room["id"], now_iso, limit_val, due_iso, actor_str, occupant, guide_id, group_size))
                db.execute(
                    "UPDATE rooms SET status = 'occupied', is_break = 0, updated_at = ? WHERE id = ?",
                    (now_iso, room["id"]),
                )
                db.commit()
            except sqlite3.IntegrityError:
                db.rollback()
                db.execute("BEGIN IMMEDIATE")
                continue
            session = db.execute("SELECT * FROM occupancy_sessions WHERE id = ?", (session_id,)).fetchone()
            log_audit(db, "user", guide_id, "guide_assigned", "room", room["id"], {
                "session_id": session_id, "group_size": group_size, "event": event["title"] if event else None,
            })
            return session, True
        db.rollback()
    except Exception:
        if db.in_transaction:
            db.rollback()
        raise
    if event:
        raise DomainException(409, full_error, "Sala wydarzenia nie ma już miejsca dla tej grupy.")
    raise DomainException(409, full_error, "Brak wolnej sali dla tej grupy.")

def _guide_release_room(db: sqlite3.Connection, guide_id: str, actor_id: str, actor_type: str = "user"):
    session = _guide_active_session(db, guide_id)
    if not session:
        return None, None
    now_iso = utc_now()
    db.execute("BEGIN IMMEDIATE")
    try:
        db.execute(
            "UPDATE occupancy_sessions SET ended_at = ?, ended_by = ? WHERE id = ? AND ended_at IS NULL",
            (now_iso, f"{actor_type}:{actor_id}", session["id"]),
        )
        db.execute(
            "UPDATE rooms SET status = 'free', is_break = 0, updated_at = ? WHERE id = ?",
            (now_iso, session["room_id"]),
        )
        db.commit()
    except Exception:
        if db.in_transaction:
            db.rollback()
        raise
    log_audit(db, actor_type, actor_id, "guide_released", "room", session["room_id"], {"session_id": session["id"]})
    return session["room_id"], session["id"]

@router.get("/api/v1/guide/me", tags=["Guide"])
def guide_me(guide: sqlite3.Row = Depends(require_guide), db: sqlite3.Connection = Depends(get_db)):
    session = _guide_active_session(db, guide["id"])
    return {"assignment": _guide_assignment_payload(db, session), "feature_enabled": True}

@router.post("/api/v1/guide/assign", tags=["Guide"])
async def guide_assign(
    req: GuideAssignRequest,
    guide: sqlite3.Row = Depends(require_guide),
    db: sqlite3.Connection = Depends(get_db),
):
    session, created = _guide_assign_room(db, guide["id"], guide["display_name"], group_size=req.group_size)
    if created:
        await ws_manager.broadcast("room.updated", {
            "room_id": session["room_id"],
            "status": "occupied",
            "active_session": format_active_session(session),
        })
    return {"assignment": _guide_assignment_payload(db, session), "created": created}

@router.post("/api/v1/guide/next", tags=["Guide"])
async def guide_next(
    req: GuideAssignRequest,
    guide: sqlite3.Row = Depends(require_guide),
    db: sqlite3.Connection = Depends(get_db),
):
    current = _guide_active_session(db, guide["id"])
    previous_room_id = current["room_id"] if current else None
    if current:
        _guide_release_room(db, guide["id"], guide["id"])
        await ws_manager.broadcast("room.updated", {
            "room_id": previous_room_id,
            "status": "free",
            "active_session": None,
        })
    session, created = _guide_assign_room(
        db, guide["id"], guide["display_name"],
        group_size=req.group_size, exclude_room_id=previous_room_id,
    )
    if created:
        await ws_manager.broadcast("room.updated", {
            "room_id": session["room_id"],
            "status": "occupied",
            "active_session": format_active_session(session),
        })
    return {"assignment": _guide_assignment_payload(db, session), "created": created}

@router.post("/api/v1/guide/release", tags=["Guide"])
async def guide_release(guide: sqlite3.Row = Depends(require_guide), db: sqlite3.Connection = Depends(get_db)):
    room_id, session_id = _guide_release_room(db, guide["id"], guide["id"])
    if room_id:
        await ws_manager.broadcast("room.updated", {"room_id": room_id, "status": "free", "active_session": None})
    return {"status": "success", "room_id": room_id, "session_id": session_id}

def _event_payload(row, db):
    room = db.execute("SELECT name FROM rooms WHERE id = ?", (row["room_id"],)).fetchone()
    return {
        "id": row["id"],
        "room_id": row["room_id"],
        "room_name": room["name"] if room else row["room_id"],
        "title": row["title"],
        "starts_at": row["starts_at"],
        "ends_at": row["ends_at"],
    }

@router.get("/api/v1/public/events", tags=["Guide"])
def public_events(db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute(
        "SELECT * FROM guide_events WHERE ends_at >= ? ORDER BY starts_at LIMIT 20",
        (utc_now(),),
    ).fetchall()
    return [_event_payload(r, db) for r in rows]

@router.get("/api/v1/admin/events", tags=["Admin"])
def admin_events(admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute("SELECT * FROM guide_events ORDER BY starts_at DESC LIMIT 50").fetchall()
    return [_event_payload(r, db) for r in rows]

@router.post("/api/v1/admin/events", tags=["Admin"])
def create_guide_event(
    req: GuideEventCreateRequest,
    admin: sqlite3.Row = Depends(require_admin),
    db: sqlite3.Connection = Depends(get_db),
):
    if not db.execute("SELECT 1 FROM rooms WHERE id = ?", (req.room_id,)).fetchone():
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Sala nie istnieje.")
    try:
        start_dt = datetime.fromisoformat(req.starts_at)
    except ValueError:
        raise DomainException(400, "VALIDATION_ERROR", "Nieprawidłowa data rozpoczęcia.")
    if start_dt.tzinfo is None:
        raise DomainException(400, "VALIDATION_ERROR", "Podaj datę ze strefą czasową.")
    start_utc = start_dt.astimezone(UTC)
    end_utc = start_utc + timedelta(minutes=req.duration_minutes)
    event_id = str(uuid.uuid4())
    db.execute("""
        INSERT INTO guide_events (id, room_id, title, starts_at, ends_at, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        event_id, req.room_id, req.title.strip(),
        start_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        end_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        utc_now(),
    ))
    db.commit()
    log_audit(db, "user", admin["id"], "guide_event_created", "room", req.room_id, {"event_id": event_id})
    return {"status": "success", "id": event_id}

@router.delete("/api/v1/admin/events/{event_id}", tags=["Admin"])
def delete_guide_event(
    event_id: str,
    admin: sqlite3.Row = Depends(require_admin),
    db: sqlite3.Connection = Depends(get_db),
):
    if not db.execute("SELECT 1 FROM guide_events WHERE id = ?", (event_id,)).fetchone():
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Wydarzenie nie istnieje.")
    db.execute("DELETE FROM guide_events WHERE id = ?", (event_id,))
    db.commit()
    log_audit(db, "user", admin["id"], "guide_event_deleted", "system", event_id, {})
    return {"status": "success"}

@router.get("/api/v1/admin/guides", tags=["Admin"])
def admin_list_guides(admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute(
        "SELECT id, username, display_name, is_active FROM users WHERE role = 'guide' ORDER BY display_name, username"
    ).fetchall()
    result = []
    for row in rows:
        session = _guide_active_session(db, row["id"])
        item = dict(row)
        item["assignment"] = _guide_assignment_payload(db, session)
        result.append(item)
    return result

@router.post("/api/v1/admin/guides/{guide_id}/release", tags=["Admin"])
async def admin_release_guide(guide_id: str, admin: sqlite3.Row = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)):
    user = db.execute("SELECT id FROM users WHERE id = ? AND role = 'guide'", (guide_id,)).fetchone()
    if not user:
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Oprowadzający nie istnieje.")
    room_id, session_id = _guide_release_room(db, guide_id, admin["id"], actor_type="user")
    if room_id:
        await ws_manager.broadcast("room.updated", {"room_id": room_id, "status": "free", "active_session": None})
    return {"status": "success", "room_id": room_id, "session_id": session_id}

