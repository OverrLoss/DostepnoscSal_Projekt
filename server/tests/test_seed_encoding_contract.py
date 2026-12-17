"""Testy regresyjne kodowania: świeża baza musi mieć poprawne polskie znaki."""

import os
import sys
import tempfile
import unittest

_tmp_db = tempfile.NamedTemporaryFile(prefix="encoding_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from server.sync_server import get_db_direct, init_db

EXPECTED_FLOORS = {"Piętro", "Parter", "Garaż podziemny"}
MOJIBAKE_MARKERS = ("Ä", "Ĺ", "Ă", "\x98")


class TestFreshSeedEncoding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()

    @classmethod
    def tearDownClass(cls):
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass

    def test_01_floors_use_correct_polish_characters(self):
        conn = get_db_direct()
        try:
            floors = {row["floor"] for row in conn.execute("SELECT DISTINCT floor FROM rooms")}
        finally:
            conn.close()
        self.assertEqual(floors, EXPECTED_FLOORS)

    def test_02_room_text_has_no_mojibake(self):
        conn = get_db_direct()
        try:
            columns = ("id", "name", "floor", "category", "description")
            rows = conn.execute("SELECT id, name, floor, category, description FROM rooms").fetchall()
        finally:
            conn.close()
        self.assertTrue(rows)
        for row in rows:
            for column in columns:
                value = row[column] or ""
                for marker in MOJIBAKE_MARKERS:
                    self.assertNotIn(marker, value, f"{column} sali {row['id']} zawiera mojibake: {value!r}")

    def test_03_seed_keeps_polish_names(self):
        conn = get_db_direct()
        try:
            names = {row["name"] for row in conn.execute("SELECT name FROM rooms")}
            categories = {row["category"] for row in conn.execute("SELECT DISTINCT category FROM rooms")}
        finally:
            conn.close()
        self.assertIn("Mikroświat w powiększeniu", names)
        self.assertIn("Wykładowa", categories)
        self.assertIn("Garaż podziemny", EXPECTED_FLOORS)

    def test_04_operator_logins_are_ascii(self):
        conn = get_db_direct()
        try:
            usernames = [row["username"] for row in conn.execute("SELECT username FROM users")]
        finally:
            conn.close()
        self.assertIn("operator_garaz", usernames)
        for username in usernames:
            self.assertTrue(username.isascii(), f"login nie jest ASCII: {username!r}")

    def test_05_existing_mojibake_rows_are_repaired(self):
        conn = get_db_direct()
        try:
            conn.execute(
                "UPDATE rooms SET name = ?, description = ?, floor = ? WHERE id = ?",
                ("Zabawa Ĺ›wiatĹ‚em", "Optyka i lasery Ä™", "PiÄ™tro", "113"),
            )
            conn.commit()
        finally:
            conn.close()

        init_db()

        conn = get_db_direct()
        try:
            row = conn.execute("SELECT name, description, floor FROM rooms WHERE id = ?", ("113",)).fetchone()
        finally:
            conn.close()
        self.assertEqual(row["name"], "Zabawa światłem")
        self.assertEqual(row["description"], "Optyka i lasery ę")
        self.assertEqual(row["floor"], "Piętro")

    def test_06_repair_is_idempotent_and_keeps_ascii_text(self):
        from server.db.migrations import repair_mojibake_value

        self.assertIsNone(repair_mojibake_value("Zabawa światłem"))
        self.assertIsNone(repair_mojibake_value("Ärger im Büro"))
        self.assertIsNone(repair_mojibake_value(""))
        self.assertEqual(repair_mojibake_value("PiÄ™tro"), "Piętro")


if __name__ == "__main__":
    unittest.main()
