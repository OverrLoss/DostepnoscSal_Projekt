"""Tworzenie schematu bazy."""
from __future__ import annotations

import sqlite3

try:
    from server.core.utils import hash_password, utc_now
    from server.db.seed import (
        hash_token,
        new_pair_code,
    )
except ImportError:
    from core.utils import hash_password, utc_now

    from db.seed import (
        hash_token,
        new_pair_code,
    )

def _init_schema(cursor, conn):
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



