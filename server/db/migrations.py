"""Migracje i seed danych."""
from __future__ import annotations

import os
import sqlite3
import uuid

try:
    from server.core.utils import hash_password, utc_now
    from server.db.seed import (
        INITIAL_ROOMS,
        SVG_ASSIGNED,
        SVG_REMOVED,
        SVG_SPECIAL,
        db_setting_exists,
        hash_token,
        operator_login,
        svg_polygon_ids,
    )
except ImportError:
    from core.utils import hash_password, utc_now

    from db.seed import (
        INITIAL_ROOMS,
        SVG_ASSIGNED,
        SVG_REMOVED,
        SVG_SPECIAL,
        db_setting_exists,
        hash_token,
        operator_login,
        svg_polygon_ids,
    )

def _init_seed_migrations(cursor, conn):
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
                None, None, idx, now, now  # pozycje domyślne z projektu planu w aplikacji
            ))
        conn.commit()
        print(f"[DB] Seeded {len(INITIAL_ROOMS)} initial rooms.")

    # Migracja: dawne startowe współrzędne z INITIAL_ROOMS nie pasowały do planu
    # budynku (np. sala 9 na górze, HOL na wejściu). Sale, których nikt nie
    # przesunął ręcznie, wracają na swoje domyślne miejsca (posX/posY = NULL).
    for r in INITIAL_ROOMS:
        if r.get("posX") is not None:
            cursor.execute(
                "UPDATE rooms SET posX = NULL, posY = NULL WHERE id = ? AND posX = ? AND posY = ?",
                (r["number"], r["posX"], r["posY"]),
            )
    conn.commit()

    # Migracja: dawna jedna AULA -> trzy odrębne sale (numery z rozkładów WMT).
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
                    VALUES (?, ?, ?, ?, 'free', 'Wykładowa', '', 0, ?, 99, ?, ?)
                """, (num, name, f"Poziom {old['floor']}", old["floor"], svg, now, now))
        conn.commit()
        print("[DB] Podzielono AULĘ na Aula 111 / Aula 101_102 / Aula 103_104.")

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
    cursor.execute("UPDATE users SET username = 'operator_garaz' WHERE username = 'operator_garaż'")
    conn.commit()

    # Aula 101_102 i Aula 103_104 zamieniły się poligonami na rzucie.
    cursor.execute("UPDATE rooms SET svg_id = 'room-1-20' WHERE id = 'Aula 101_102'")
    cursor.execute("UPDATE rooms SET svg_id = 'room-1-24' WHERE id = 'Aula 103_104'")
    conn.commit()

    # Pokoje włączone do łazienek oraz pokoje między aulami przestają istnieć.
    for rid in sorted(SVG_REMOVED):
        try:
            cursor.execute("DELETE FROM rooms WHERE id = ?", (rid,))
        except sqlite3.IntegrityError:
            pass
    conn.commit()

    # Usuń stare placeholdery o ID równym przypisanemu poligonowi — powodowały nakładanie się etykiet.
    assigned_pids = {pid for mapping in SVG_ASSIGNED.values() for pid in mapping.values()}
    for pid in sorted(assigned_pids):
        try:
            cursor.execute("DELETE FROM rooms WHERE id = ?", (pid,))
        except sqlite3.IntegrityError:
            pass
    conn.commit()

    # Sala 104 nie istnieje (jest częścią Auli 103_104); 118 i 120 zostały połączone.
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

    # Renumeracja parteru: stare sale przechodzą na nowe numery wraz z historią,
    # a zwolnione numery (9, 12) dostają nowe poligony poniżej.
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

    # Przesunięcie numerów parteru o jeden w dół — od końca, żeby nie nadpisać
    # numerów, które dopiero zostaną zwolnione.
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

    # Przesunięcie numerów od Kafeterii o jeden w dół (po podziale dawnej sali 17).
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

    # Piętro: ciąg 112, 113, 114 wzdłuż skosu (przesunięcie numerów razem z powiązaniami).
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

    # Powrót do numerów z rzutu: 12, 13_14, 15_16 (salę 17 zostawiamy podzieloną).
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

    # Sala 5 (wąski pasek 0-09) znika; jej historia przechodzi do sali 4,
    # a nowa sala 5 powstaje z górnej połówki dawnej sali 4 (0-10).
    r5 = cursor.execute("SELECT svg_id FROM rooms WHERE id = '5'").fetchone()
    if r5 and r5[0] == "room-0-09":
        conn.execute("PRAGMA foreign_keys = OFF")
        for table in ("users", "devices", "occupancy_sessions", "alerts"):
            cursor.execute(f"UPDATE {table} SET room_id = '4' WHERE room_id = '5'")
        cursor.execute("DELETE FROM rooms WHERE id = '5'")
        conn.commit()
        conn.execute("PRAGMA foreign_keys = ON")
    conn.commit()

    # Sale z rzutu SVG — nowe numery i przemapowania.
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

    # Jednorazowa blokada sal, których nie powinien zmieniać nikt poza administratorem.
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
        env_admin_password = os.environ.get("SERVER_ADMIN_PASSWORD")
        admin_pass = hash_password(env_admin_password or "admin123")
        cursor.execute("""
            INSERT INTO users (id, username, password_hash, display_name, role, room_id, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
        """, (str(uuid.uuid4()), "admin", admin_pass, "Główny Administrator", "admin", None, now, now))

        # Seed Sample Operators for testing
        op_pass = hash_password("operator123")
        for room_no in ["Aula 103_104", "Aula 111", "Garaż"]:
            login_name = "operator_104" if room_no == "Aula 103_104" else operator_login(room_no)
            op_id = str(uuid.uuid4())
            cursor.execute("""
                INSERT INTO users (id, username, password_hash, display_name, role, room_id, is_active, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
            """, (op_id, login_name, op_pass, f"Operator Sali {room_no}", "operator", room_no, now, now))
            cursor.execute("UPDATE rooms SET operator_id = ? WHERE id = ?", (op_id, room_no))
        conn.commit()
        if env_admin_password:
            print("[DB] Seeded default administrator (admin, hasło z SERVER_ADMIN_PASSWORD) and sample operators.")
        else:
            print("[DB] Seeded default administrator (admin / admin123) — zmień hasło przed wdrożeniem produkcyjnym.")

    # Puste pomieszczenia z rzutów SVG dostają edytowalne sale bez informacji.
    for floor in ("Piętro", "Parter"):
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
            print(f"[DB] Dodano {created} pustych pomieszczeń z rzutu {floor}.")

    # Przypisanie istniejących sal do poligonów rzutu (bez zmiany numerów).
    for floor, mapping in SVG_ASSIGNED.items():
        for number, pid in mapping.items():
            cursor.execute("UPDATE rooms SET svg_id = ? WHERE id = ? AND svg_id IS NULL", (pid, number))
    conn.commit()

    # Naprawa tekstów uszkodzonych przez podwójne kodowanie (starsze wersje seeda).
    repair_mojibake_text(cursor, conn)

    # Tokeny sesji były kiedyś zapisywane jawnie — zamień je na hash (bez wylogowania).
    migrate_auth_tokens_to_hashes(cursor, conn)


_MOJIBAKE_MARKERS = ("Ä", "Ĺ", "Ă", "\x98")
_REPAIR_TEXT_COLUMNS = (
    ("rooms", "name"),
    ("rooms", "location"),
    ("rooms", "floor"),
    ("rooms", "category"),
    ("rooms", "description"),
    ("rooms", "customNote"),
    ("devices", "name"),
    ("users", "display_name"),
)


def repair_mojibake_value(value: str | None) -> str | None:
    """Zwraca naprawiony tekst albo None, jeśli wartość nie wymaga/nie da się naprawić."""
    if not value or not any(marker in value for marker in _MOJIBAKE_MARKERS):
        return None
    for encoding in ("cp1250", "latin-1"):
        try:
            candidate = value.encode(encoding).decode("utf-8")
        except UnicodeError:
            continue
        if candidate and candidate != value and not any(m in candidate for m in _MOJIBAKE_MARKERS):
            return candidate
    return None


def repair_mojibake_text(cursor: sqlite3.Cursor, conn: sqlite3.Connection) -> int:
    """Naprawia teksty zapisane podwójnym kodowaniem (np. 'PiÄ™tro' → 'Piętro')."""
    fixed = 0
    for table, column in _REPAIR_TEXT_COLUMNS:
        rows = cursor.execute(f"SELECT id, {column} FROM {table} WHERE {column} IS NOT NULL").fetchall()
        for row in rows:
            repaired = repair_mojibake_value(row[column])
            if repaired is None:
                continue
            cursor.execute(f"UPDATE {table} SET {column} = ? WHERE id = ?", (repaired, row["id"]))
            fixed += 1
    if fixed:
        conn.commit()
        print(f"[DB] Naprawiono {fixed} tekstów z podwójnym kodowaniem.")
    return fixed






_HEX_DIGITS = set("0123456789abcdef")


def _looks_hashed(value: str) -> bool:
    return len(value) == 64 and all(char in _HEX_DIGITS for char in value)


def migrate_auth_tokens_to_hashes(cursor: sqlite3.Cursor, conn: sqlite3.Connection) -> int:
    """Zamienia jawne tokeny sesji na SHA-256 i usuwa wygasłe wpisy."""
    expired = cursor.execute("DELETE FROM auth_tokens WHERE expires_at <= ?", (utc_now(),)).rowcount
    rows = cursor.execute("SELECT token FROM auth_tokens").fetchall()
    updated = 0
    for row in rows:
        value = row["token"]
        if _looks_hashed(value):
            continue
        cursor.execute("UPDATE auth_tokens SET token = ? WHERE token = ?", (hash_token(value), value))
        updated += 1
    if updated or expired:
        conn.commit()
        if updated:
            print(f"[DB] Zahashowano {updated} tokenów sesji.")
        if expired:
            print(f"[DB] Usunięto {expired} wygasłych tokenów sesji.")
    return updated
