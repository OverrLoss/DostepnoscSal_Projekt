"""Wszystkie endpointy API."""
from __future__ import annotations

import json
import os
import platform
import sqlite3
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse

try:
    from server.core.deps import (
        get_primary_lan_ip,
    )
    from server.core.firmware import firmware_filename, firmware_version
    from server.core.metrics import metrics
    from server.core.realtime import ws_manager
    from server.core.utils import utc_now
    from server.db.database import (
        BASE_DIR,
        DB_PATH,
        PROJECT_ROOT,
        WEB_DIR,
        _load_app_version,
        get_db,
    )
except ImportError:
    from core.deps import (
        get_primary_lan_ip,
    )
    from core.firmware import firmware_filename, firmware_version
    from core.metrics import metrics
    from core.realtime import ws_manager
    from core.utils import utc_now
    from db.database import (
        BASE_DIR,
        DB_PATH,
        PROJECT_ROOT,
        WEB_DIR,
        _load_app_version,
        get_db,
    )

router = APIRouter()
PORT = int(os.environ.get("PORT", "8081"))
SERVER_START_TIME = datetime.now(UTC)

# ==============================================================================
# 6.7 WebSocket na żywo (/api/v1/ws)
# ==============================================================================
@router.websocket("/api/v1/ws")
async def websocket_endpoint(websocket: WebSocket):
    if not await ws_manager.connect(websocket):
        return
    try:
        while True:
            # Keep connection alive, listen for ping/pong or client messages
            data = await websocket.receive_text()
            try:
                msg = json.loads(data)
                if msg.get("type") == "ping":
                    await websocket.send_text(json.dumps({"type": "pong", "time": utc_now()}))
            except Exception:  # noqa: BLE001, S110
                pass
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception:  # noqa: BLE001
        ws_manager.disconnect(websocket)

# ==============================================================================
# System, Health & OTA App Updates
# ==============================================================================
@router.get("/api/v1/health", tags=["System"])
@router.get("/api/health", tags=["System"])
@router.get("/api/server-info", tags=["System"])
def health(db: sqlite3.Connection = Depends(get_db)):
    lan_ip = get_primary_lan_ip()
    database_ok = True
    try:
        db.execute("SELECT 1").fetchone()
    except Exception:  # noqa: BLE001
        database_ok = False
    payload = {
        "status": "ok" if database_ok else "degraded",
        "service": "DostepnoscSal-FastAPI",
        "contract_version": "0.1",
        "time": utc_now(),
        "lanIp": lan_ip,
        "lanUrl": f"http://{lan_ip}:{PORT}",
        "database": {"ok": database_ok},
    }
    if not database_ok:
        return JSONResponse(payload, status_code=503)
    return payload

@router.get("/api/service-info", tags=["System"])
def get_service_info(db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT COUNT(*) FROM rooms")
    total_rooms = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM rooms WHERE status = 'free'")
    free_rooms = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM rooms WHERE status = 'occupied'")
    occupied_rooms = cursor.fetchone()[0]

    db_size = os.path.getsize(DB_PATH) if os.path.exists(DB_PATH) else 0
    db_size_formatted = f"{db_size / 1024:.1f} KB" if db_size < 1048576 else f"{db_size / 1048576:.2f} MB"

    uptime_sec = int((datetime.now(UTC) - SERVER_START_TIME).total_seconds())
    mins, sec = divmod(uptime_sec, 60)
    hours, mins = divmod(mins, 60)
    uptime_human = f"{hours}h {mins}m {sec}s" if hours > 0 else f"{mins}m {sec}s"

    return {
        "status": "ok",
        "service": "DostepnoscSal-FastAPI",
        "contract_version": "0.1",
        "uptime_human": uptime_human,
        "uptime_seconds": uptime_sec,
        "server_os": platform.platform(),
        "python_version": platform.python_version(),
        "sqlite_version": sqlite3.sqlite_version,
        "database": {
            "file": os.path.basename(DB_PATH),
            "size_formatted": db_size_formatted,
            "total_rooms": total_rooms,
            "free_rooms": free_rooms,
            "occupied_rooms": occupied_rooms,
        },
        "traffic_metrics": {**metrics.snapshot(), "active_websockets": len(ws_manager.active_connections)},
    }

def _find_apk_file() -> str:
    """Find the latest (newest + largest) APK file from all candidate locations."""
    candidates = [
        os.path.join(BASE_DIR,       "DostepnoscSal.apk"),         # server/ — always updated by deploy_apk.py
        os.path.join(PROJECT_ROOT,   "DostepnoscSal.apk"),
        os.path.join(PROJECT_ROOT,   "build", "app", "outputs", "flutter-apk", "app-release.apk"),
        os.path.join(PROJECT_ROOT,   "build", "web", "DostepnoscSal.apk"),
    ]
    best = None
    best_mtime = 0
    for p in candidates:
        try:
            if os.path.exists(p) and os.path.getsize(p) > 10_000_000:
                mtime = os.path.getmtime(p)
                if mtime > best_mtime:
                    best_mtime = mtime
                    best = p
        except OSError:
            pass
    return best or os.path.join(BASE_DIR, "DostepnoscSal.apk")

@router.get("/api/app-version", tags=["System"])
@router.get("/api/v1/app-version", tags=["System"])
def get_app_version():
    apk_path = _find_apk_file()
    apk_size_actual = os.path.getsize(apk_path) if os.path.exists(apk_path) else 0

    # Load version metadata from file (written by deploy_apk.py after each build)
    ver = _load_app_version()
    version_code = ver.get("versionCode", 7)
    version_name = ver.get("versionName", "1.0.0")
    release_notes = ver.get("releaseNotes", "Nowa wersja jest dostępna.")
    # Prefer stored apkSize (exact), fallback to measured file size
    apk_size = ver.get("apkSize") or apk_size_actual
    # Prefer stored URL (has cache-buster param), otherwise build it
    apk_url = ver.get("apkUrl") or f"https://sale.pwojtaszek.5g.in/DostepnoscSal.apk?v={version_code}"

    return JSONResponse(
        content={
            "versionCode": version_code,
            "versionName": version_name,
            "apkUrl": apk_url,
            "apkSize": apk_size,
            "releaseNotes": release_notes,
        },
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
    )

@router.get("/DostepnoscSal.apk", tags=["System"])
@router.get("/dostepnoscsal.apk", tags=["System"])
def download_apk():
    """Download the latest APK (always newest build, bypasses cache via ?v=N query param)."""
    apk_path = _find_apk_file()
    if os.path.exists(apk_path):
        metrics.record_download("apk")
        return FileResponse(
            apk_path,
            filename="DostepnoscSal.apk",
            media_type="application/vnd.android.package-archive",
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
        )
    raise HTTPException(status_code=404, detail="Plik APK nie został jeszcze zbudowany.")

@router.get("/DostepnoscSal_v{version}.apk", tags=["System"])
def download_apk_versioned(version: str):
    """Download versioned APK — always redirects to the latest build."""
    apk_path = _find_apk_file()
    if os.path.exists(apk_path):
        metrics.record_download("apk")
        return FileResponse(
            apk_path,
            filename=f"DostepnoscSal_v{version}.apk",
            media_type="application/vnd.android.package-archive",
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
        )
    raise HTTPException(status_code=404, detail="Plik APK nie został jeszcze zbudowany.")

def _get_firmware_file(chip: str) -> str:
    return os.path.join(BASE_DIR, firmware_filename(chip))

@router.get("/api/v1/firmware/version", tags=["Firmware"])
def get_firmware_version(chip: str = "esp32"):
    fw_path = _get_firmware_file(chip)
    fw_size = os.path.getsize(fw_path) if os.path.exists(fw_path) else 0
    chip_lower = chip.lower()
    norm_chip = "esp8266" if ("8266" in chip_lower or "wemos" in chip_lower) else "esp32"
    version = firmware_version(chip)
    version_tag = version.replace(".", "")
    return JSONResponse(
        content={
            "chip": norm_chip,
            "version": version,
            "has_update": os.path.exists(fw_path),
            "firmware_url": f"https://sale.pwojtaszek.5g.in/api/v1/firmware/download?chip={norm_chip}&v={version_tag}",
            "firmware_size": fw_size,
            "release_notes": f"Wersja {version}: kód parowania na ekranie CYD i w panelu ESP8266, zegar z serwera i odświeżanie wolnych sal co 5 s."
        },
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
    )

@router.get("/api/v1/cyd-version", tags=["Firmware"])
def get_cyd_version():
    return get_firmware_version("esp32")

@router.get("/api/v1/esp8266-version", tags=["Firmware"])
def get_esp8266_version():
    return get_firmware_version("esp8266")

def _firmware_download_response(chip: str):
    fw_path = _get_firmware_file(chip)
    filename = os.path.basename(fw_path)
    if os.path.exists(fw_path):
        metrics.record_download("firmware")
        return FileResponse(
            fw_path,
            filename=filename,
            media_type="application/octet-stream",
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
        )
    raise HTTPException(status_code=404, detail="Brak pliku oprogramowania firmware dla tego układu.")

@router.get("/api/v1/firmware/download", tags=["Firmware"])
def download_firmware(chip: str = "esp32"):
    return _firmware_download_response(chip)

@router.get("/api/v1/cyd-firmware.bin", tags=["Firmware"])
def download_cyd_firmware(chip: str = "esp32"):
    return _firmware_download_response(chip)

@router.get("/api/v1/esp8266-firmware.bin", tags=["Firmware"])
def download_esp8266_firmware(chip: str | None = None):
    return _firmware_download_response(chip or "esp8266")

# Static Web SPA serving (fallback for frontend build)
@router.get("/{full_path:path}", include_in_schema=False)
def serve_web_spa(full_path: str, request: Request):
    versioned = bool(request.query_params.get("v"))
    return _spa_file_response(full_path, versioned)


def _spa_file_response(full_path: str, versioned: bool = False):
    no_cache_headers = {
        "Cache-Control": "no-cache, no-store, must-revalidate",
        "Pragma": "no-cache",
        "Expires": "0"
    }
    # Nieistniejące ścieżki API mają zwracać JSON 404, a nie index.html SPA.
    if full_path == "api" or full_path.startswith("api/"):
        return JSONResponse({"detail": "Not Found"}, status_code=404, headers=no_cache_headers)
    # Fallback SPA nie może serwować plików spoza katalogu build/web (path traversal).
    web_root = os.path.realpath(WEB_DIR)
    target = os.path.realpath(os.path.join(web_root, full_path))
    try:
        inside_web = os.path.commonpath([web_root, target]) == web_root
    except ValueError:
        inside_web = False
    if inside_web and os.path.isfile(target):
        headers = no_cache_headers
        # Pliki wynikowe Fluttera są wersjonowane przez ?v=<versionCode>,
        # więc mogą być cache'owane długo; index.html i reszta pozostają no-store.
        if versioned and target.endswith((".js", ".wasm")):
            headers = {"Cache-Control": "public, max-age=31536000, immutable"}
        return FileResponse(target, headers=headers)
    index_path = os.path.join(web_root, "index.html")
    if os.path.isfile(index_path):
        return FileResponse(index_path, headers=no_cache_headers)
    return JSONResponse(
        {"message": "DostępnośćSal API działa. Otwórz /docs aby zobaczyć dokumentację Swagger."},
        headers=no_cache_headers,
    )

