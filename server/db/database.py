"""Konfiguracja bazy i połączenia DB."""
from __future__ import annotations

import json
import os
import sqlite3

SERVER_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_ROOT = os.path.dirname(SERVER_DIR)
# Nazwa BASE_DIR zachowana dla kompatybilności: wskazuje katalog server/.
BASE_DIR = SERVER_DIR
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
        "versionCode": 43,
        "versionName": "1.3.38",
        "releaseNotes": "Nowa wersja jest dostępna.",
        "apkUrl": None,
        "apkSize": None,
    }


def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=10.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    try:
        yield conn
    finally:
        conn.close()


def get_db_direct():
    conn = sqlite3.connect(DB_PATH, timeout=10.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    return conn



DEVICE_TYPES = ("controller", "kiosk", "display")
PAIR_CODE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
PAIR_CODE_LENGTH = 6

def init_db():
    try:
        from server.db.init import init_db as _init_db
    except ImportError:
        from db.init import init_db as _init_db
    _init_db()


_DB_INIT_NAMES = {
    "DEVICE_TYPES", "PAIR_CODE_ALPHABET", "PAIR_CODE_LENGTH",
    "hash_token", "normalize_pair_code", "is_valid_pair_code", "new_pair_code",
    "INITIAL_ROOMS", "SVG_ASSIGNED", "SVG_REMOVED", "SVG_SPECIAL",
    "svg_polygon_ids", "db_setting_exists", "operator_login",
}

def __getattr__(name):
    if name in _DB_INIT_NAMES:
        for mod_name in ("server.db.init", "server.db.seed", "db.init", "db.seed"):
            try:
                mod = __import__(mod_name, fromlist=[name])
                return getattr(mod, name)
            except Exception:  # noqa: BLE001, S110
                pass
    raise AttributeError(name)
