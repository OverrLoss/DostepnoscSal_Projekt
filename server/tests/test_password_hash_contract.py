"""Testy hashowania haseł: nowy format, zgodność ze starym i migracja przy logowaniu."""

import hashlib
import os
import sys
import tempfile
import unittest
import uuid

_tmp_db = tempfile.NamedTemporaryFile(prefix="passhash_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.core.utils import (
    LEGACY_PBKDF2_ITERATIONS,
    PBKDF2_ALGORITHM,
    PBKDF2_ITERATIONS,
    hash_password,
    password_needs_rehash,
    verify_password,
)
from server.sync_server import app, get_db_direct, init_db

LEGACY_USER = "legacy_hash_user"
LEGACY_PASSWORD = "stare-haslo-123"


def legacy_hash(password: str, salt: str = "abc123") -> str:
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), LEGACY_PBKDF2_ITERATIONS
    ).hex()
    return f"{salt}:{digest}"


class TestPasswordHashContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        conn = get_db_direct()
        try:
            conn.execute("DELETE FROM auth_tokens WHERE user_id IN (SELECT id FROM users WHERE username = ?)", (LEGACY_USER,))
            conn.execute("DELETE FROM users WHERE username = ?", (LEGACY_USER,))
            conn.commit()
        finally:
            conn.close()
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass

    def _admin_hash(self):
        conn = get_db_direct()
        try:
            return conn.execute("SELECT password_hash FROM users WHERE username = 'admin'").fetchone()[0]
        finally:
            conn.close()

    def test_01_new_hash_format_and_verification(self):
        stored = hash_password("tajne-haslo")
        self.assertTrue(stored.startswith(f"{PBKDF2_ALGORITHM}${PBKDF2_ITERATIONS}$"))
        self.assertTrue(verify_password("tajne-haslo", stored))
        self.assertFalse(verify_password("inne-haslo", stored))
        self.assertFalse(password_needs_rehash(stored))

    def test_02_legacy_hash_is_accepted_and_flagged_for_rehash(self):
        stored = legacy_hash("stare-haslo")
        self.assertIn(":", stored)
        self.assertTrue(verify_password("stare-haslo", stored))
        self.assertTrue(password_needs_rehash(stored))

    def test_03_invalid_hashes_are_rejected(self):
        for stored in ("", "brak-separatora", "pbkdf2_sha256$nie-liczba$a$b", "a:b:c"):
            self.assertFalse(verify_password("cokolwiek", stored), stored)
        self.assertFalse(password_needs_rehash(""))

    def test_04_admin_hash_uses_current_iterations(self):
        stored = self._admin_hash()
        self.assertTrue(stored.startswith(f"{PBKDF2_ALGORITHM}${PBKDF2_ITERATIONS}$"))
        self.assertTrue(verify_password("admin123", stored))

    def test_05_login_upgrades_legacy_hash(self):
        user_id = str(uuid.uuid4())
        conn = get_db_direct()
        try:
            conn.execute(
                """INSERT INTO users (id, username, password_hash, display_name, role, room_id, is_active, created_at, updated_at)
                   VALUES (?, ?, ?, ?, 'guide', NULL, 1, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')""",
                (user_id, LEGACY_USER, legacy_hash(LEGACY_PASSWORD), "Legacy"),
            )
            conn.commit()
        finally:
            conn.close()

        login = self.client.post(
            "/api/v1/auth/login", json={"username": LEGACY_USER, "password": LEGACY_PASSWORD}
        )
        self.assertEqual(login.status_code, 200, login.text)

        conn = get_db_direct()
        try:
            stored = conn.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()[0]
        finally:
            conn.close()
        self.assertTrue(stored.startswith(f"{PBKDF2_ALGORITHM}$"), "hash powinien zostać zmigrowany")
        self.assertTrue(verify_password(LEGACY_PASSWORD, stored))

    def test_06_login_rejects_wrong_password_for_legacy_hash(self):
        conn = get_db_direct()
        try:
            conn.execute(
                """INSERT OR REPLACE INTO users (id, username, password_hash, display_name, role, room_id, is_active, created_at, updated_at)
                   VALUES (?, ?, ?, ?, 'guide', NULL, 1, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')""",
                (str(uuid.uuid4()), LEGACY_USER, legacy_hash(LEGACY_PASSWORD), "Legacy"),
            )
            conn.commit()
        finally:
            conn.close()
        login = self.client.post(
            "/api/v1/auth/login", json={"username": LEGACY_USER, "password": "zle-haslo"}
        )
        self.assertEqual(login.status_code, 401, login.text)


if __name__ == "__main__":
    unittest.main()
