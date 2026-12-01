"""Konfiguracja bazy i połączenia DB."""
from __future__ import annotations

import json
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
WEB_DIR = os.path.join(PROJECT_ROOT, "build", "web")
DB_PATH = os.environ.get("DB_PATH") or os.path.join(BASE_DIR, "rooms_backend.db")
APP_VERSION_FILE = os.path.join(BASE_DIR, "app_version.json")


def _load_app_version() -> dict:
    """Load app version metadata from app_version.json."""
    for enc in ("utf-8-sig", "utf-8"):
        try:
            if os.path.exists(APP_VERSION_FILE):
                with open(APP_VERSION_FILE, encoding=enc) as f:
                    data = json.load(f)
                if "versionCode" in data and "versionName" in data:
                    return data
        except Exception:  # noqa: BLE001, S112
            continue
    return {
        "versionCode": 35,
        "versionName": "1.3.30",
        "releaseNotes": "Nowa wersja jest dostępna.",
        "apkUrl": None,
        "apkSize": None,
    }


def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=10.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
    finally:
        conn.close()


def get_db_direct():
    conn = sqlite3.connect(DB_PATH, timeout=10.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn
