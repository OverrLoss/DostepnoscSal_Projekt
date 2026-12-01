"""Migracje i seed danych."""
from __future__ import annotations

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
        new_pair_code,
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
        new_pair_code,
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



