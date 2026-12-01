"""
Dostępność Sal - FastAPI Backend Server (Kontrakt v0.1)
Politechnika Rzeszowska
"""
from __future__ import annotations

import asyncio
import json
import os
import secrets
import socket
import sys
import threading
from datetime import UTC, datetime

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

try:
    from server.core.deps import DomainException, add_request_id, domain_exception_handler, get_primary_lan_ip
    from server.core.realtime import alert_monitor_loop, clock_tick_loop
    from server.db.database import DB_PATH, get_db_direct, init_db  # noqa: F401
    from server.routes.admin import router as admin_router
    from server.routes.devices_admin import router as devices_admin_router
    from server.routes.devices_runtime import router as devices_runtime_router
    from server.routes.guide import router as guide_router
    from server.routes.public_auth import router as public_auth_router
    from server.routes.rooms import router as rooms_router
    from server.routes.system import router as system_router
except ImportError:
    from core.deps import DomainException, add_request_id, domain_exception_handler, get_primary_lan_ip
    from core.realtime import alert_monitor_loop, clock_tick_loop
    from db.database import DB_PATH, init_db
    from routes.admin import router as admin_router
    from routes.devices_admin import router as devices_admin_router
    from routes.devices_runtime import router as devices_runtime_router
    from routes.guide import router as guide_router
    from routes.public_auth import router as public_auth_router
    from routes.rooms import router as rooms_router
    from routes.system import router as system_router

PORT = int(os.environ.get("PORT", "8081"))
SECRET_KEY = os.environ.get("SERVER_SECRET_KEY") or secrets.token_hex(32)
SERVER_START_TIME = datetime.now(UTC)

app = FastAPI(
    title="Dostępność Sal API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/api/v1/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_exception_handler(DomainException, domain_exception_handler)
app.middleware("http")(add_request_id)


@app.on_event("startup")
async def startup_event():
    init_db()
    asyncio.create_task(alert_monitor_loop())
    asyncio.create_task(clock_tick_loop())


app.include_router(public_auth_router)
app.include_router(rooms_router)
app.include_router(guide_router)
app.include_router(admin_router)
app.include_router(devices_admin_router)
app.include_router(devices_runtime_router)
app.include_router(system_router)


def start_udp_beacon():
    def worker():
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(("", 8082))
            while True:
                data, addr = sock.recvfrom(1024)
                msg = data.decode("utf-8", errors="ignore").strip()
                if "DISCOVER" in msg or "ROOM_SERVER" in msg:
                    lan_ip = get_primary_lan_ip()
                    reply = json.dumps({
                        "type": "ROOM_SERVER_ANNOUNCEMENT",
                        "lanIp": lan_ip,
                        "port": PORT,
                        "lanUrl": f"http://{lan_ip}:{PORT}",
                    })
                    sock.sendto(reply.encode("utf-8"), addr)
        except Exception as e:  # noqa: BLE001
            sys.stderr.write(f"[UDP Beacon] Error: {e}\n")

    t = threading.Thread(target=worker, daemon=True)
    t.start()


if __name__ == "__main__":
    init_db()
    start_udp_beacon()
    print("==================================================================")
    print(" Dostępność Sal - FastAPI Backend Server (Kontrakt v0.1)")
    print(f" Port: {PORT}")
    print(f" Baza SQLite: {DB_PATH}")
    print(f" Swagger UI: http://localhost:{PORT}/docs")
    print(f" OpenAPI JSON: http://localhost:{PORT}/api/v1/openapi.json")
    print(f" Adres lokalny: http://localhost:{PORT}")
    print("==================================================================")
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="info")
