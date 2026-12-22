"""Publiczne endpointy odczytu sal i aktywnych sesji."""
from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends

try:
    from server.core.deps import DomainException, format_active_session
    from server.db.database import get_db
except ImportError:
    from core.deps import DomainException, format_active_session
    from db.database import get_db

router = APIRouter()


@router.get("/api/v1/public/rooms", tags=["Public"])
def get_public_rooms(floor: str | None = None, db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    query = """
        SELECT r.*, 
               s.id as s_id, s.started_at as s_started_at, s.alert_limit_seconds as s_limit, 
               s.alert_due_at as s_due_at, s.alert_triggered_at as s_triggered_at, s.occupant_name as s_occupant
        FROM rooms r
        LEFT JOIN occupancy_sessions s ON r.id = s.room_id AND s.ended_at IS NULL
    """
    params = []
    if floor and floor.lower() != "wszystkie":
        if floor.lower() == "parter":
            # Including Garage on Parter as required by building layout
            query += " WHERE (LOWER(r.floor) = 'parter' OR LOWER(r.floor) LIKE '%gara%')"
        else:
            query += " WHERE LOWER(r.floor) = ?"
            params.append(floor.lower())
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
            "location": r["location"] or f"Poziom {r['floor']}",
            "floor": r["floor"],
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
            "default_alert_limit_seconds": r["default_alert_limit_seconds"],
            "active_session": session_data,
            "updated_at": r["updated_at"]
        })
    return result


@router.get("/api/v1/public/rooms/{room_id}", tags=["Public"])
def get_public_room(room_id: str, db: sqlite3.Connection = Depends(get_db)):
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
        raise DomainException(404, "RESOURCE_NOT_FOUND", "Sala nie istnieje.")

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
        "default_alert_limit_seconds": r["default_alert_limit_seconds"],
        "active_session": session_data,
        "updated_at": r["updated_at"]
    }
