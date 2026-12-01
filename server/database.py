"""Konfiguracja bazy i połączenia DB."""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import sqlite3
import uuid

try:
    from server.utils import hash_password, utc_now
except ImportError:
    from utils import hash_password, utc_now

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



DEVICE_TYPES = ("controller", "kiosk", "display")
PAIR_CODE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
PAIR_CODE_LENGTH = 6


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def normalize_pair_code(code: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (code or "").upper())


def is_valid_pair_code(code: str) -> bool:
    return len(code) == PAIR_CODE_LENGTH and all(char in PAIR_CODE_ALPHABET for char in code)


def new_pair_code(cursor: sqlite3.Cursor) -> str:
    """Generuje nieużywany, krótki kod identyfikacyjny urządzenia."""
    for _ in range(50):
        code = "".join(secrets.choice(PAIR_CODE_ALPHABET) for _ in range(PAIR_CODE_LENGTH))
        exists = cursor.execute(
            "SELECT 1 FROM devices WHERE pair_code_hash = ?",
            (hash_token(code),),
        ).fetchone()
        if not exists:
            return code
    raise RuntimeError("Nie udało się wygenerować unikalnego kodu urządzenia.")

INITIAL_ROOMS = [
    {"number": "104", "name": "Gwiezdne Wojny", "floor": "PiÄ™tro", "category": "EXTRAS", "description": "Pokazy tematyczne Star Wars i robotyki kosmicznej", "capacity": 25, "posX": 70.0, "posY": 60.0},
    {"number": "Aula 111", "name": "Aula 111", "floor": "PiÄ™tro", "category": "WykĹ‚adowa", "description": "Aula gĹ‚Ăłwna (I piÄ™tro)", "capacity": 150, "posX": 200.0, "posY": 60.0},
    {"number": "Aula 101_102", "name": "Aula 101_102", "floor": "PiÄ™tro", "category": "WykĹ‚adowa", "description": "Sale 101 i 102 (Ĺ‚Ä…czone)", "capacity": 100, "posX": 70.0, "posY": 60.0},
    {"number": "Aula 103_104", "name": "Aula 103_104", "floor": "PiÄ™tro", "category": "WykĹ‚adowa", "description": "Sale 103 i 104 (Ĺ‚Ä…czone)", "capacity": 100, "posX": 135.0, "posY": 60.0},
    {"number": "112", "name": "Druk 3D", "floor": "PiÄ™tro", "category": "Laboratorium", "description": "Warsztaty druku 3D", "capacity": 20, "posX": 70.0, "posY": 160.0},
    {"number": "113", "name": "Zabawa Ĺ›wiatĹ‚em", "floor": "PiÄ™tro", "category": "Laboratorium", "description": "Optyka i lasery", "capacity": 20, "posX": 200.0, "posY": 160.0},
    {"number": "115", "name": "Projektowanie CAD", "floor": "PiÄ™tro", "category": "Laboratorium", "description": "InĹĽynieria komputerowa", "capacity": 25, "posX": 70.0, "posY": 240.0},
    {"number": "116", "name": "Chemiczne czary", "floor": "PiÄ™tro", "category": "Laboratorium", "description": "Eksperymenty chemiczne", "capacity": 25, "posX": 200.0, "posY": 240.0},
    {"number": "117", "name": "Elektronika", "floor": "PiÄ™tro", "category": "Laboratorium", "description": "Lutowanie i ukĹ‚ady", "capacity": 20, "posX": 70.0, "posY": 320.0},
    {"number": "118", "name": "Gry internetowe", "floor": "PiÄ™tro", "category": "Laboratorium", "description": "Stanowiska sieciowe", "capacity": 25, "posX": 200.0, "posY": 320.0},
    {"number": "120", "name": "Robota czy roboty?", "floor": "PiÄ™tro", "category": "Laboratorium", "description": "Roboty przemysĹ‚owe", "capacity": 20, "posX": 70.0, "posY": 400.0},
    {"number": "122", "name": "LataÄ‡ kaĹĽdy moĹĽe", "floor": "PiÄ™tro", "category": "Laboratorium", "description": "Symulatory lotu", "capacity": 25, "posX": 200.0, "posY": 400.0},
    {"number": "9", "name": "BryĹ‚ki bez kleju", "floor": "Parter", "category": "EXTRAS", "description": "Warsztaty origami i bryĹ‚", "capacity": 30, "posX": 70.0, "posY": 100.0},
    {"number": "12", "name": "Zagraj w piĹ‚karzyki", "floor": "Parter", "category": "EXTRAS", "description": "Strefa rekreacyjna", "capacity": 20, "posX": 195.0, "posY": 250.0},
    {"number": "14", "name": "Wirtualny Ĺ›wiat", "floor": "Parter", "category": "Laboratorium", "description": "Gogle VR", "capacity": 15, "posX": 195.0, "posY": 195.0},
    {"number": "HOL", "name": "Piasek kinetyczny", "floor": "Parter", "category": "EXTRAS", "description": "Strefa wejĹ›ciowa", "capacity": 80, "posX": 70.0, "posY": 220.0},
    {"number": "GaraĹĽ", "name": "Wystawa pojazdĂłw zabytkowych", "floor": "GaraĹĽ podziemny", "category": "Wystawa", "description": "Ekspozycja zabytkowych aut", "capacity": 100, "posX": 65.0, "posY": 325.0}
]

# Przypisanie sal do wielokÄ…tĂłw rzutĂłw SVG. Numery 1xx/0xx potwierdzone
# w rozkĹ‚adach zajÄ™Ä‡ WMT Stalowa Wola; pozostaĹ‚e zachowane z poprzedniej wersji.
def operator_login(room_no: str) -> str:
    """Login operatora bez spacji i polskich znakĂłw (szybkie profile testowe)."""
    slug = room_no.lower().replace(" ", "")
    for pl, ascii_ in (("ĹĽ", "z"), ("Ĺş", "z"), ("Ăł", "o"), ("Ĺ‚", "l"), ("Ä™", "e"),
                       ("Ä…", "a"), ("Ĺ›", "s"), ("Ä‡", "c"), ("Ĺ„", "n")):
        slug = slug.replace(pl, ascii_)
    return "operator_" + slug


SVG_ASSIGNED = {
    "PiÄ™tro": {
        "Aula 111": "room-1-38", "Aula 101_102": "room-1-20", "Aula 103_104": "room-1-24",
        "105": "room-1-25", "106": "room-1-28", "107": "room-1-29", "108": "room-1-32",
        "109": "room-1-33",
        "112": "room-1-39", "113": "room-1-42", "114": "room-1-43", "115": "room-1-44",
        "116": "room-1-45", "117": "room-1-46",
        "118_119": "room-1-47", "120_121": "room-1-49", "122": "room-1-51",
        "123": "room-1-07", "124": "room-1-09", "125": "room-1-10",
    },
    "Parter": {
        "1": "room-0-06", "2": "room-0-07", "3": "room-0-08",
        "4": "room-0-10b", "5": "room-0-10", "6": "room-0-11", "7": "room-0-12",
        "8": "room-0-28", "9": "room-0-29", "10": "room-0-30",
        "11": "room-0-31", "12": "room-0-32", "13_14": "room-0-33",
        "15_16": "room-0-35", "17": "room-0-36b", "18": "room-0-44",
        "19": "room-0-45", "20": "room-0-46", "24": "room-0-60",
        "25": "room-0-61", "26": "room-0-62", "27": "room-0-63", "28": "room-0-64",
        "29": "room-0-65", "30": "room-0-66", "31": "room-0-67", "32": "room-0-68",
        "Portiernia": "room-0-57", "Kafeteria": "room-0-27",
    },
}
SVG_REMOVED = {"room-1-11", "room-1-15", "room-1-21", "room-1-22", "room-1-23",
               "room-1-26", "room-1-27", "room-1-30", "room-0-47", "room-0-51",
               "room-1-06", "room-1-08", "room-1-16", "room-1-18", "room-1-34", "room-1-35",
               "room-1-36", "room-1-37", "room-1-41", "room-1-48", "room-1-50",
               "room-1-52", "room-1-53", "room-1-54",
               "room-0-37", "room-0-38", "room-0-40", "room-0-41", "room-0-43",
               "room-0-45b", "room-0-52", "room-0-54", "room-0-55",
                "room-0-58", "room-0-59",
                "room-0-14", "room-0-16", "room-0-04", "room-0-05",
                "room-0-26", "room-0-25", "room-0-23", "room-0-22", "room-0-21", "room-0-20",
                "room-0-09", "room-0-34", "room-0-36"}
SVG_SPECIAL = {
    "PiÄ™tro": {"room-1-05", "room-1-19", "room-1-12", "room-1-17", "room-1-14", "room-1-13",
               "room-1-01", "room-1-02", "room-1-04", "room-1-39", "room-1-40"} | SVG_REMOVED,
    "Parter": {"room-0-15", "room-0-48", "room-0-49", "room-0-50", "room-0-53",
               "room-0-03", "room-0-42", "room-0-56", "room-0-01", "room-0-02", "room-0-17"} | SVG_REMOVED,
}


def svg_polygon_ids(floor: str) -> list[str]:
    """Wczytuje ID wielokÄ…tĂłw z plikĂłw planu (jedyne ĹşrĂłdĹ‚o geometrii)."""
    name = "floor1_plan.dart" if floor == "PiÄ™tro" else "floor0_plan.dart"
    path = os.path.join(PROJECT_ROOT, "lib", "widgets", name)
    try:
        with open(path, encoding="utf-8") as f:
            return re.findall(r"'(room-[^']+)':\s*'M", f.read())
    except Exception:  # noqa: BLE001
        return []


def db_setting_exists(cursor: sqlite3.Cursor, key: str) -> bool:
    return cursor.execute("SELECT 1 FROM system_settings WHERE key = ?", (key,)).fetchone() is not None

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_db_direct()
    cursor = conn.cursor()

    # 1. System Settings
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS system_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)
    cursor.execute("INSERT OR IGNORE INTO system_settings (key, value) VALUES ('default_alert_limit_seconds', '900')")
    cursor.execute("INSERT OR IGNORE INTO system_settings (key, value) VALUES ('max_alert_limit_seconds', '7200')")
    cursor.execute("INSERT OR IGNORE INTO system_settings (key, value) VALUES ('guide_assignments_enabled', '1')")
    cursor.execute("INSERT OR IGNORE INTO system_settings (key, value) VALUES ('login_mode', 'classic')")
    cursor.execute("INSERT OR IGNORE INTO system_settings (key, value) VALUES ('force_refresh_token', '0')")
    cursor.execute("INSERT OR IGNORE INTO system_settings (key, value) VALUES ('force_refresh_message', '')")
    cursor.execute("INSERT OR IGNORE INTO system_settings (key, value) VALUES ('guide_shared_password_hash', ?)",
                   (hash_password("guide123"),))
    cursor.execute("INSERT OR IGNORE INTO system_settings (key, value) VALUES ('operator_shared_password_hash', ?)",
                   (hash_password("operator123"),))

    # 2. Check for migration from legacy rooms table
    cursor.execute("PRAGMA table_info(rooms)")
    cols = {row["name"]: row["type"] for row in cursor.fetchall()}
    if "isAvailable" in cols:
        print("[DB] Migrating legacy rooms table to contract v0.1 schema...")
        cursor.execute("SELECT * FROM rooms")
        old_rooms = cursor.fetchall()
        cursor.execute("DROP TABLE rooms")
        cursor.execute("""
            CREATE TABLE rooms (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                location TEXT,
                floor TEXT NOT NULL,
                operator_id TEXT,
                default_alert_limit_seconds INTEGER,
                status TEXT NOT NULL DEFAULT 'free' CHECK(status IN ('free', 'occupied')),
                device_id TEXT,
                category TEXT DEFAULT 'Laboratorium',
                description TEXT DEFAULT '',
                capacity INTEGER DEFAULT 30,
                customNote TEXT DEFAULT '',
                posX REAL,
                posY REAL,
                sortOrder INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        now = utc_now()
        for idx, r in enumerate(old_rooms):
            r_id = r["number"]
            st = "free" if r["isAvailable"] == 1 else "occupied"
            cursor.execute("""
                INSERT INTO rooms (id, name, location, floor, default_alert_limit_seconds, status, category, description, capacity, customNote, posX, posY, sortOrder, created_at, updated_at)
                VALUES (?, ?, ?, ?, NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                r_id, r["name"], f"Poziom {r['floor']}", r["floor"],
                st, r["category"], r["description"], r["capacity"],
                r["customNote"] or "", r["posX"], r["posY"], r["sortOrder"] or idx,
                r["updatedAt"] or now, r["updatedAt"] or now
            ))
        conn.commit()
        print("[DB] Rooms migrated successfully.")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS rooms (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            location TEXT,
            floor TEXT NOT NULL,
            operator_id TEXT,
            default_alert_limit_seconds INTEGER,
            status TEXT NOT NULL DEFAULT 'free' CHECK(status IN ('free', 'occupied')),
            device_id TEXT,
            category TEXT DEFAULT 'Laboratorium',
            description TEXT DEFAULT '',
            capacity INTEGER DEFAULT 30,
            customNote TEXT DEFAULT '',
            posX REAL,
            posY REAL,
            sortOrder INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    # 3. Users
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            display_name TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'operator')),
            room_id TEXT,
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE SET NULL
        )
    """)

    # Migracja rĂłl: CHECK w users trzeba przebudowaÄ‡, aby dodaÄ‡ rolÄ™ guide.
    cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='users'")
    users_sql_row = cursor.fetchone()
    users_sql = users_sql_row[0] if users_sql_row else ""
    if "'guide'" not in users_sql:
        print("[DB] Migrating users table to add 'guide' role...")
        conn.execute("PRAGMA foreign_keys = OFF")
        # Nie zmieniamy nazwy starej tabeli: ALTER TABLE ... RENAME przepisaĹ‚by
        # obce klucze w auth_tokens na users_old, ktĂłre potem znika.
        cursor.execute("""
            CREATE TABLE users_new (
                id TEXT PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                display_name TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('admin', 'operator', 'guide')),
                room_id TEXT,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE SET NULL
            )
        """)
        cursor.execute("""
            INSERT INTO users_new (id, username, password_hash, display_name, role, room_id, is_active, created_at, updated_at)
            SELECT id, username, password_hash, display_name, role, room_id, is_active, created_at, updated_at FROM users
        """)
        cursor.execute("DROP TABLE users")
        cursor.execute("ALTER TABLE users_new RENAME TO users")
        conn.commit()
        conn.execute("PRAGMA foreign_keys = ON")

    # 4. Devices (ESP8266)
    cursor.execute("PRAGMA table_info(devices)")
    dev_cols = {row["name"] for row in cursor.fetchall()}
    if dev_cols and "id" not in dev_cols:
        print("[DB] Migrating legacy devices table to contract schema...")
        cursor.execute("DROP TABLE devices")
        conn.commit()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS devices (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            token_hash TEXT NOT NULL,
            room_id TEXT,
            is_active INTEGER NOT NULL DEFAULT 1,
            last_seen_at TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE SET NULL
        )
    """)
    cursor.execute("PRAGMA table_info(devices)")
    dev_cols = {row["name"] for row in cursor.fetchall()}
    if "firmware_version" not in dev_cols:
        cursor.execute("ALTER TABLE devices ADD COLUMN firmware_version TEXT DEFAULT '1.0.0'")
    if "chip_type" not in dev_cols:
        cursor.execute("ALTER TABLE devices ADD COLUMN chip_type TEXT DEFAULT 'esp32'")
    dev_cols = {row["name"] for row in cursor.execute("PRAGMA table_info(devices)").fetchall()}
    if "device_type" not in dev_cols:
        cursor.execute("ALTER TABLE devices ADD COLUMN device_type TEXT NOT NULL DEFAULT 'controller'")
    if "pair_code_hash" not in dev_cols:
        cursor.execute("ALTER TABLE devices ADD COLUMN pair_code_hash TEXT")
    if "pair_code_hint" not in dev_cols:
        cursor.execute("ALTER TABLE devices ADD COLUMN pair_code_hint TEXT")
    if "client_id" not in dev_cols:
        cursor.execute("ALTER TABLE devices ADD COLUMN client_id TEXT")
    dev_cols = {row["name"] for row in cursor.execute("PRAGMA table_info(devices)").fetchall()}
    if "display_mode" not in dev_cols:
        cursor.execute("ALTER TABLE devices ADD COLUMN display_mode TEXT NOT NULL DEFAULT 'normal'")
    if "display_message" not in dev_cols:
        cursor.execute("ALTER TABLE devices ADD COLUMN display_message TEXT")
    if "display_until" not in dev_cols:
        cursor.execute("ALTER TABLE devices ADD COLUMN display_until TEXT")
    cursor.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_devices_pair_code_hash "
        "ON devices(pair_code_hash) WHERE pair_code_hash IS NOT NULL"
    )
    cursor.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_devices_client_id "
        "ON devices(client_id) WHERE client_id IS NOT NULL"
    )
    for row in cursor.execute("SELECT id, pair_code_hash FROM devices").fetchall():
        if not row["pair_code_hash"]:
            code = new_pair_code(cursor)
            cursor.execute(
                "UPDATE devices SET pair_code_hash = ?, pair_code_hint = ? WHERE id = ?",
                (hash_token(code), code, row["id"])
            )

    # 5. Occupancy Sessions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS occupancy_sessions (
            id TEXT PRIMARY KEY,
            room_id TEXT NOT NULL,
            started_at TEXT NOT NULL,
            ended_at TEXT,
            alert_limit_seconds INTEGER NOT NULL,
            alert_due_at TEXT NOT NULL,
            alert_triggered_at TEXT,
            started_by TEXT NOT NULL,
            ended_by TEXT,
            FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE
        )
    """)
    # Enforce only one active session per room:
    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_active_session_per_room
        ON occupancy_sessions(room_id) WHERE ended_at IS NULL
    """)
    # Migracja: kto zajmuje salÄ™ (nick / nazwa wyĹ›wietlana)
    try:
        cursor.execute("ALTER TABLE occupancy_sessions ADD COLUMN occupant_name TEXT")
    except sqlite3.OperationalError:
        pass  # kolumna juĹĽ istnieje
    # Migracja: przypisanie sali do oprowadzajÄ…cego (aktywna sesja)
    try:
        cursor.execute("ALTER TABLE occupancy_sessions ADD COLUMN guide_id TEXT")
    except sqlite3.OperationalError:
        pass
    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_active_session_per_guide
        ON occupancy_sessions(guide_id) WHERE ended_at IS NULL AND guide_id IS NOT NULL
    """)
    # Migracja: rozmiar grupy oprowadzajÄ…cego (oprowadzajÄ…cy nie jest liczony).
    try:
        cursor.execute("ALTER TABLE occupancy_sessions ADD COLUMN group_size INTEGER")
    except sqlite3.OperationalError:
        pass
    # Kilka grup moĹĽe wspĂłĹ‚dzieliÄ‡ salÄ™ w ramach jej pojemnoĹ›ci; sesje
    # rÄ™czne/ESP pozostajÄ… wyĹ‚Ä…czne.
    cursor.execute("DROP INDEX IF EXISTS idx_active_session_per_room")
    cursor.execute("""
        CREATE UNIQUE INDEX idx_active_session_per_room
        ON occupancy_sessions(room_id) WHERE ended_at IS NULL AND guide_id IS NULL
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS guide_events (
            id TEXT PRIMARY KEY,
            room_id TEXT NOT NULL,
            title TEXT NOT NULL,
            starts_at TEXT NOT NULL,
            ends_at TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE
        )
    """)
    # Migracja: rozmiar (skala) i obrĂłt sali na planie
    for column in ("layout_scale REAL", "layout_angle REAL", "svg_id TEXT", "custom_path TEXT", "is_break INTEGER NOT NULL DEFAULT 0",
                   "lock_status INTEGER NOT NULL DEFAULT 0", "lock_info INTEGER NOT NULL DEFAULT 0",
                   "lock_layout INTEGER NOT NULL DEFAULT 0"):
        try:
            cursor.execute(f"ALTER TABLE rooms ADD COLUMN {column}")
        except sqlite3.OperationalError:
            pass  # kolumna juĹĽ istnieje

    # 6. Alerts
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id TEXT PRIMARY KEY,
            room_id TEXT NOT NULL,
            session_id TEXT NOT NULL,
            triggered_at TEXT NOT NULL,
            type TEXT NOT NULL DEFAULT 'occupancy_limit_exceeded',
            FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE,
            FOREIGN KEY (session_id) REFERENCES occupancy_sessions(id) ON DELETE CASCADE,
            UNIQUE(session_id, type)
        )
    """)

    # 7. Audit Logs
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            actor_type TEXT NOT NULL,
            actor_id TEXT NOT NULL,
            action TEXT NOT NULL,
            resource_type TEXT NOT NULL,
            resource_id TEXT NOT NULL,
            details TEXT
        )
    """)

    # 8. User Auth Tokens
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS auth_tokens (
            token TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # Naprawa baz utworzonych przez wczeĹ›niejszÄ… migracjÄ™ rĂłl: auth_tokens
    # mogĹ‚o wskazywaÄ‡ na usuniÄ™tÄ… tabelÄ™ users_old, co dawaĹ‚o 500 przy logowaniu.
    if cursor.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND sql LIKE '%users_old%'"
    ).fetchone():
        print("[DB] Repairing auth_tokens foreign key to users...")
        conn.execute("PRAGMA foreign_keys = OFF")
        cursor.execute("""
            CREATE TABLE auth_tokens_new (
                token TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        cursor.execute("INSERT INTO auth_tokens_new SELECT token, user_id, created_at, expires_at FROM auth_tokens")
        cursor.execute("DROP TABLE auth_tokens")
        cursor.execute("ALTER TABLE auth_tokens_new RENAME TO auth_tokens")
        conn.commit()
        conn.execute("PRAGMA foreign_keys = ON")

    conn.commit()

    # Seed Initial Rooms if empty
    cursor.execute("SELECT COUNT(*) FROM rooms")
    if cursor.fetchone()[0] == 0:
        now = utc_now()
        for idx, r in enumerate(INITIAL_ROOMS):
            r_id = r["number"]
            cursor.execute("""
                INSERT INTO rooms (id, name, location, floor, default_alert_limit_seconds, status, category, description, capacity, posX, posY, sortOrder, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 'free', ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                r_id, r["name"], f"Poziom {r['floor']}", r["floor"],
                None, r["category"], r["description"], r["capacity"],
                None, None, idx, now, now  # pozycje domyĹ›lne z projektu planu w aplikacji
            ))
        conn.commit()
        print(f"[DB] Seeded {len(INITIAL_ROOMS)} initial rooms.")

    # Migracja: dawne startowe wspĂłĹ‚rzÄ™dne z INITIAL_ROOMS nie pasowaĹ‚y do planu
    # budynku (np. sala 9 na gĂłrze, HOL na wejĹ›ciu). Sale, ktĂłrych nikt nie
    # przesunÄ…Ĺ‚ rÄ™cznie, wracajÄ… na swoje domyĹ›lne miejsca (posX/posY = NULL).
    for r in INITIAL_ROOMS:
        if r.get("posX") is not None:
            cursor.execute(
                "UPDATE rooms SET posX = NULL, posY = NULL WHERE id = ? AND posX = ? AND posY = ?",
                (r["number"], r["posX"], r["posY"]),
            )
    conn.commit()

    # Migracja: dawna jedna AULA -> trzy odrÄ™bne sale (numery z rozkĹ‚adĂłw WMT).
    if cursor.execute("SELECT 1 FROM rooms WHERE id = 'AULA'").fetchone():
        old = cursor.execute("SELECT * FROM rooms WHERE id = 'AULA'").fetchone()
        now = utc_now()
        conn.execute("PRAGMA foreign_keys = OFF")
        cursor.execute("UPDATE rooms SET id = 'Aula 111', name = 'Aula 111' WHERE id = 'AULA'")
        for table in ("users", "devices", "occupancy_sessions", "alerts"):
            cursor.execute(f"UPDATE {table} SET room_id = 'Aula 111' WHERE room_id = 'AULA'")
        conn.commit()
        conn.execute("PRAGMA foreign_keys = ON")
        for num, name, svg in [("Aula 101_102", "Aula 101_102", "room-1-20"),
                               ("Aula 103_104", "Aula 103_104", "room-1-24")]:
            if not cursor.execute("SELECT 1 FROM rooms WHERE id = ?", (num,)).fetchone():
                cursor.execute("""
                    INSERT INTO rooms (id, name, location, floor, status, category, description,
                                       capacity, svg_id, sortOrder, created_at, updated_at)
                    VALUES (?, ?, ?, ?, 'free', 'WykĹ‚adowa', '', 0, ?, 99, ?, ?)
                """, (num, name, f"Poziom {old['floor']}", old["floor"], svg, now, now))
        conn.commit()
        print("[DB] Podzielono AULÄ na Aula 111 / Aula 101_102 / Aula 103_104.")

    # Migracja: nazwy sal Aula z wielkiej litery.
    renamed_any = False
    for old_id, new_id in (("aula 111", "Aula 111"),
                           ("aula 101_102", "Aula 101_102"),
                           ("aula 103_104", "Aula 103_104")):
        if (cursor.execute("SELECT 1 FROM rooms WHERE id = ?", (old_id,)).fetchone()
                and not cursor.execute("SELECT 1 FROM rooms WHERE id = ?", (new_id,)).fetchone()):
            conn.execute("PRAGMA foreign_keys = OFF")
            cursor.execute("UPDATE rooms SET id = ?, name = ? WHERE id = ?", (new_id, new_id, old_id))
            for table in ("users", "devices", "occupancy_sessions", "alerts"):
                cursor.execute(f"UPDATE {table} SET room_id = ? WHERE room_id = ?", (new_id, old_id))
            conn.commit()
            conn.execute("PRAGMA foreign_keys = ON")
            renamed_any = True
    if renamed_any:
        print("[DB] Zaktualizowano nazwy sal Aula (wielka litera).")

    # Login operatora Auli bez spacji (szybkie profile testowe).
    cursor.execute("UPDATE users SET username = 'operator_aula111' WHERE username = 'operator_aula 111'")
    cursor.execute("UPDATE users SET username = 'operator_aula111' WHERE username = 'operator_aula'")
    cursor.execute("UPDATE users SET username = 'operator_garaz' WHERE username = 'operator_garaĹĽ'")
    conn.commit()

    # Aula 101_102 i Aula 103_104 zamieniĹ‚y siÄ™ poligonami na rzucie.
    cursor.execute("UPDATE rooms SET svg_id = 'room-1-20' WHERE id = 'Aula 101_102'")
    cursor.execute("UPDATE rooms SET svg_id = 'room-1-24' WHERE id = 'Aula 103_104'")
    conn.commit()

    # Pokoje wĹ‚Ä…czone do Ĺ‚azienek oraz pokoje miÄ™dzy aulami przestajÄ… istnieÄ‡.
    for rid in sorted(SVG_REMOVED):
        try:
            cursor.execute("DELETE FROM rooms WHERE id = ?", (rid,))
        except sqlite3.IntegrityError:
            pass
    conn.commit()

    # UsuĹ„ stare placeholdery o ID rĂłwnym przypisanemu poligonowi â€” powodowaĹ‚y nakĹ‚adanie siÄ™ etykiet.
    assigned_pids = {pid for mapping in SVG_ASSIGNED.values() for pid in mapping.values()}
    for pid in sorted(assigned_pids):
        try:
            cursor.execute("DELETE FROM rooms WHERE id = ?", (pid,))
        except sqlite3.IntegrityError:
            pass
    conn.commit()

    # Sala 104 nie istnieje (jest czÄ™Ĺ›ciÄ… Auli 103_104); 118 i 120 zostaĹ‚y poĹ‚Ä…czone.
    if cursor.execute("SELECT 1 FROM rooms WHERE id = '104'").fetchone():
        for table in ("users", "devices", "occupancy_sessions", "alerts"):
            cursor.execute(f"UPDATE {table} SET room_id = 'Aula 103_104' WHERE room_id = '104'")
        cursor.execute("DELETE FROM rooms WHERE id = '104'")
    for old in ("118", "120"):
        try:
            cursor.execute("DELETE FROM rooms WHERE id = ?", (old,))
        except sqlite3.IntegrityError:
            pass
    conn.commit()

    # Renumeracja parteru: stare sale przechodzÄ… na nowe numery wraz z historiÄ…,
    # a zwolnione numery (9, 12) dostajÄ… nowe poligony poniĹĽej.
    for old_id, new_id in (("9", "5"), ("14", "7"), ("12", "7")):
        if not cursor.execute("SELECT 1 FROM rooms WHERE id = ?", (old_id,)).fetchone():
            continue
        conn.execute("PRAGMA foreign_keys = OFF")
        for table in ("users", "devices", "occupancy_sessions", "alerts"):
            cursor.execute(f"UPDATE {table} SET room_id = ? WHERE room_id = ?", (new_id, old_id))
        if cursor.execute("SELECT 1 FROM rooms WHERE id = ?", (new_id,)).fetchone():
            cursor.execute("DELETE FROM rooms WHERE id = ?", (old_id,))
        else:
            cursor.execute("UPDATE rooms SET id = ?, name = ? WHERE id = ?", (new_id, new_id, old_id))
        conn.commit()
        conn.execute("PRAGMA foreign_keys = ON")
    conn.commit()

    # PrzesuniÄ™cie numerĂłw parteru o jeden w dĂłĹ‚ â€” od koĹ„ca, ĹĽeby nie nadpisaÄ‡
    # numerĂłw, ktĂłre dopiero zostanÄ… zwolnione.
    for old_id, new_id in (("2", "1"), ("3", "2"), ("4", "3")):
        if cursor.execute("SELECT 1 FROM rooms WHERE id = ?", (old_id,)).fetchone() and not cursor.execute(
                "SELECT 1 FROM rooms WHERE id = ?", (new_id,)).fetchone():
            conn.execute("PRAGMA foreign_keys = OFF")
            cursor.execute("UPDATE rooms SET id = ?, name = ? WHERE id = ?", (new_id, new_id, old_id))
            for table in ("users", "devices", "occupancy_sessions", "alerts"):
                cursor.execute(f"UPDATE {table} SET room_id = ? WHERE room_id = ?", (new_id, old_id))
            conn.commit()
            conn.execute("PRAGMA foreign_keys = ON")
    conn.commit()

    # PrzesuniÄ™cie numerĂłw od Kafeterii o jeden w dĂłĹ‚ (po podziale dawnej sali 17).
    for old_id, new_id in (("9", "8"), ("10", "9"), ("11", "10"), ("12", "11"),
                           ("13_14", "12_13"), ("15_16", "14_15"), ("17", "16")):
        if cursor.execute("SELECT 1 FROM rooms WHERE id = ?", (old_id,)).fetchone() and not cursor.execute(
                "SELECT 1 FROM rooms WHERE id = ?", (new_id,)).fetchone():
            conn.execute("PRAGMA foreign_keys = OFF")
            cursor.execute("UPDATE rooms SET id = ?, name = ? WHERE id = ?", (new_id, new_id, old_id))
            for table in ("users", "devices", "occupancy_sessions", "alerts"):
                cursor.execute(f"UPDATE {table} SET room_id = ? WHERE room_id = ?", (new_id, old_id))
            conn.commit()
            conn.execute("PRAGMA foreign_keys = ON")
    conn.commit()

    # PiÄ™tro: ciÄ…g 112, 113, 114 wzdĹ‚uĹĽ skosu (przesuniÄ™cie numerĂłw razem z powiÄ…zaniami).
    r112 = cursor.execute("SELECT svg_id FROM rooms WHERE id = '112'").fetchone()
    r114 = cursor.execute("SELECT svg_id FROM rooms WHERE id = '114'").fetchone()
    if r112 and r112[0] == "room-1-42" and r114 and r114[0] == "room-1-39":
        conn.execute("PRAGMA foreign_keys = OFF")
        for old_id, new_id in (("114", "__renum_tmp"), ("113", "114"),
                               ("112", "113"), ("__renum_tmp", "112")):
            for table in ("users", "devices", "occupancy_sessions", "alerts"):
                cursor.execute(f"UPDATE {table} SET room_id = ? WHERE room_id = ?", (new_id, old_id))
            cursor.execute("UPDATE rooms SET id = ?, name = ? WHERE id = ?", (new_id, new_id, old_id))
        conn.commit()
        conn.execute("PRAGMA foreign_keys = ON")
    conn.commit()

    # PowrĂłt do numerĂłw z rzutu: 12, 13_14, 15_16 (salÄ™ 17 zostawiamy podzielonÄ…).
    for old_id, new_id in (("12_13", "12"), ("14_15", "13_14"), ("16", "15_16")):
        if cursor.execute("SELECT 1 FROM rooms WHERE id = ?", (old_id,)).fetchone() and not cursor.execute(
                "SELECT 1 FROM rooms WHERE id = ?", (new_id,)).fetchone():
            conn.execute("PRAGMA foreign_keys = OFF")
            cursor.execute("UPDATE rooms SET id = ?, name = ? WHERE id = ?", (new_id, new_id, old_id))
            for table in ("users", "devices", "occupancy_sessions", "alerts"):
                cursor.execute(f"UPDATE {table} SET room_id = ? WHERE room_id = ?", (new_id, old_id))
            conn.commit()
            conn.execute("PRAGMA foreign_keys = ON")
    conn.commit()

    # Sala 5 (wÄ…ski pasek 0-09) znika; jej historia przechodzi do sali 4,
    # a nowa sala 5 powstaje z gĂłrnej poĹ‚Ăłwki dawnej sali 4 (0-10).
    r5 = cursor.execute("SELECT svg_id FROM rooms WHERE id = '5'").fetchone()
    if r5 and r5[0] == "room-0-09":
        conn.execute("PRAGMA foreign_keys = OFF")
        for table in ("users", "devices", "occupancy_sessions", "alerts"):
            cursor.execute(f"UPDATE {table} SET room_id = '4' WHERE room_id = '5'")
        cursor.execute("DELETE FROM rooms WHERE id = '5'")
        conn.commit()
        conn.execute("PRAGMA foreign_keys = ON")
    conn.commit()

    # Sale z rzutu SVG â€” nowe numery i przemapowania.
    for floor, mapping in SVG_ASSIGNED.items():
        for num, pid in mapping.items():
            if num.startswith("Aula "):
                continue
            if cursor.execute("SELECT 1 FROM rooms WHERE id = ?", (num,)).fetchone():
                cursor.execute("UPDATE rooms SET svg_id = ? WHERE id = ?", (pid, num))
                continue
            now = utc_now()
            cursor.execute("""
                INSERT INTO rooms (id, name, location, floor, status, category, description,
                                   capacity, svg_id, sortOrder, created_at, updated_at)
                VALUES (?, ?, ?, ?, 'free', 'Laboratorium', '', 0, ?, 99, ?, ?)
            """, (num, num, f"Poziom {floor}", floor, pid, now, now))
    conn.commit()

    # Jednorazowa blokada sal, ktĂłrych nie powinien zmieniaÄ‡ nikt poza administratorem.
    if not db_setting_exists(cursor, "locked_rooms_initialized"):
        locked_rooms = (
            [str(i) for i in range(1, 8)]
            + ["Portiernia", "Kafeteria"]
            + [str(i) for i in range(24, 33)]
            + [str(i) for i in range(18, 21)]
            + ["123", "124", "125", "109", "107"]
        )
        now = utc_now()
        for room_id in locked_rooms:
            cursor.execute(
                "UPDATE rooms SET lock_status = 1, lock_info = 1, lock_layout = 1, updated_at = ? WHERE id = ?",
                (now, room_id),
            )
        cursor.execute(
            "INSERT OR IGNORE INTO system_settings (key, value) VALUES ('locked_rooms_initialized', '1')"
        )
        conn.commit()

    # Seed Default Administrator if no users
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        now = utc_now()
        admin_pass = hash_password("admin123")
        cursor.execute("""
            INSERT INTO users (id, username, password_hash, display_name, role, room_id, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
        """, (str(uuid.uuid4()), "admin", admin_pass, "GĹ‚Ăłwny Administrator", "admin", None, now, now))

        # Seed Sample Operators for testing
        op_pass = hash_password("operator123")
        for room_no in ["Aula 103_104", "Aula 111", "GaraĹĽ"]:
            login_name = "operator_104" if room_no == "Aula 103_104" else operator_login(room_no)
            op_id = str(uuid.uuid4())
            cursor.execute("""
                INSERT INTO users (id, username, password_hash, display_name, role, room_id, is_active, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
            """, (op_id, login_name, op_pass, f"Operator Sali {room_no}", "operator", room_no, now, now))
            cursor.execute("UPDATE rooms SET operator_id = ? WHERE id = ?", (op_id, room_no))
        conn.commit()
        print("[DB] Seeded default administrator (admin / admin123) and sample operators.")

    # Seed Default Hardware Devices if not present
    cursor.execute("SELECT COUNT(*) FROM devices WHERE token_hash = ?", (hash_token("dev_token_sala104"),))
    if cursor.fetchone()[0] == 0:
        now = utc_now()
        default_devices = [
            ("dev_token_sala104", "CYD_ESP32_Aula_103_104", "Aula 103_104"),
            ("dev_token_sala112", "ESP_Sala_112", "112"),
            ("dev_token_sala_aula", "ESP_Sala_AULA", "Aula 111"),
            ("dev_token_sala_garaz", "ESP_Sala_Garaz", "GaraĹĽ"),
        ]
        for token, name, r_id in default_devices:
            dev_id = str(uuid.uuid4())
            token_h = hash_token(token)
            pair_code = new_pair_code(cursor)
            cursor.execute("""
                INSERT INTO devices (id, name, token_hash, room_id, is_active, last_seen_at, created_at, updated_at,
                                     device_type, pair_code_hash, pair_code_hint)
                VALUES (?, ?, ?, ?, 1, ?, ?, ?, 'controller', ?, ?)
            """, (dev_id, name, token_h, r_id, now, now, now, hash_token(pair_code), pair_code))
            cursor.execute("UPDATE rooms SET device_id = ? WHERE id = ?", (dev_id, r_id))
        conn.commit()
        print("[DB] Seeded default hardware controller tokens.")

    # Puste pomieszczenia z rzutĂłw SVG dostajÄ… edytowalne sale bez informacji.
    for floor in ("PiÄ™tro", "Parter"):
        used = set(SVG_ASSIGNED[floor].values()) | SVG_SPECIAL[floor]
        used.update(r["svg_id"] for r in cursor.execute(
            "SELECT svg_id FROM rooms WHERE svg_id IS NOT NULL") if r["svg_id"])
        created = 0
        for pid in svg_polygon_ids(floor):
            if pid in used or cursor.execute("SELECT 1 FROM rooms WHERE id = ?", (pid,)).fetchone():
                continue
            now = utc_now()
            cursor.execute("""
                INSERT INTO rooms (id, name, location, floor, status, category, description,
                                   capacity, svg_id, sortOrder, created_at, updated_at)
                VALUES (?, ?, ?, ?, 'free', 'Inne', '', 0, ?, 99, ?, ?)
            """, (pid, pid, f"Poziom {floor}", floor, pid, now, now))
            created += 1
        conn.commit()
        if created:
            print(f"[DB] Dodano {created} pustych pomieszczeĹ„ z rzutu {floor}.")

    # Przypisanie istniejÄ…cych sal do poligonĂłw rzutu (bez zmiany numerĂłw).
    for floor, mapping in SVG_ASSIGNED.items():
        for number, pid in mapping.items():
            cursor.execute("UPDATE rooms SET svg_id = ? WHERE id = ? AND svg_id IS NULL", (pid, number))
    conn.commit()

    conn.close()
