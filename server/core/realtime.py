"""WebSocket manager i pętle realtime."""
from __future__ import annotations

import asyncio
import json
import sqlite3
import sys
import uuid
from typing import Any

from fastapi import WebSocket

try:
    from server.core.utils import parse_iso, utc_now
    from server.db.database import get_db_direct
except ImportError:
    from db.database import get_db_direct

    from core.utils import parse_iso, utc_now


MAX_WEBSOCKET_CONNECTIONS = 200


class ConnectionManager:
    def __init__(self, max_connections: int = MAX_WEBSOCKET_CONNECTIONS):
        self.active_connections: list[WebSocket] = []
        self.max_connections = max_connections

    async def connect(self, websocket: WebSocket) -> bool:
        if len(self.active_connections) >= self.max_connections:
            await websocket.close(code=1013)
            return False
        await websocket.accept()
        self.active_connections.append(websocket)
        return True

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, event_type: str, data: Any):
        payload = json.dumps({
            "type": event_type,
            "occurred_at": utc_now(),
            "data": data,
        })
        connections = list(self.active_connections)
        if not connections:
            return
        results = await asyncio.gather(
            *(connection.send_text(payload) for connection in connections),
            return_exceptions=True,
        )
        for connection, result in zip(connections, results, strict=False):
            if isinstance(result, Exception):
                self.disconnect(connection)


ws_manager = ConnectionManager()


async def broadcast_ws_event(event_type: str, data: Any):
    """Wysyła zdarzenie do wszystkich klientów WebSocket."""
    await ws_manager.broadcast(event_type, data)


async def alert_monitor_loop():
    try:
        from server.core.deps import format_active_session, log_audit
    except ImportError:
        from core.deps import format_active_session, log_audit
    while True:
        try:
            await asyncio.sleep(2)
            conn = get_db_direct()
            cursor = conn.cursor()
            now_iso = utc_now()
            now_dt = parse_iso(now_iso)

            cursor.execute("""
                SELECT s.*, r.name as room_name FROM occupancy_sessions s
                JOIN rooms r ON s.room_id = r.id
                WHERE s.ended_at IS NULL AND s.alert_triggered_at IS NULL
            """)
            active_sessions = cursor.fetchall()

            for sess in active_sessions:
                due_dt = parse_iso(sess["alert_due_at"])
                if now_dt >= due_dt:
                    alert_id = str(uuid.uuid4())
                    try:
                        cursor.execute("""
                            INSERT INTO alerts (id, room_id, session_id, triggered_at, type)
                            VALUES (?, ?, ?, ?, 'occupancy_limit_exceeded')
                        """, (alert_id, sess["room_id"], sess["id"], now_iso))

                        cursor.execute("""
                            UPDATE occupancy_sessions SET alert_triggered_at = ? WHERE id = ?
                        """, (now_iso, sess["id"]))
                        conn.commit()

                        log_audit(conn, "system", "alert_engine", "alert_triggered", "alert", alert_id, {
                            "room_id": sess["room_id"],
                            "session_id": sess["id"],
                            "alert_limit_seconds": sess["alert_limit_seconds"],
                        })

                        await ws_manager.broadcast("alert.created", {
                            "id": alert_id,
                            "room_id": sess["room_id"],
                            "session_id": sess["id"],
                            "triggered_at": now_iso,
                            "type": "occupancy_limit_exceeded",
                        })

                        cursor.execute("SELECT * FROM occupancy_sessions WHERE id = ?", (sess["id"],))
                        upd_sess = cursor.fetchone()
                        await ws_manager.broadcast("room.updated", {
                            "room_id": sess["room_id"],
                            "status": "occupied",
                            "active_session": format_active_session(upd_sess),
                        })
                    except sqlite3.IntegrityError:
                        pass
            conn.close()
        except Exception as e:  # noqa: BLE001
            sys.stderr.write(f"[Alert Monitor] Error: {e}\n")


async def clock_tick_loop():
    """High-frequency WS ticks keep web clocks alive in throttled background tabs."""
    while True:
        await asyncio.sleep(1)
        if ws_manager.active_connections:
            await ws_manager.broadcast("clock.tick", {"time": utc_now()})
