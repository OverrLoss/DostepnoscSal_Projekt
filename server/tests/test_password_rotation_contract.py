"""Testy rotacji wspólnych haseł ról: stare hasło przestaje działać."""

import os
import sys
import tempfile
import unittest
import uuid

_tmp_db = tempfile.NamedTemporaryFile(prefix="rotation_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.sync_server import app, get_db_direct, init_db

GUIDE_USER = "rotation_guide"
OPERATOR_USER = "rotation_operator"
GUIDE_OLD = "stare-haslo-guide"
GUIDE_NEW = "nowe-haslo-guide"
OPERATOR_OLD = "stare-haslo-operator"
OPERATOR_NEW = "nowe-haslo-operator"


class TestSharedPasswordRotation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)
        res = cls.client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        assert res.status_code == 200, res.text
        cls.admin = {"Authorization": f"Bearer {res.json()['access_token']}"}
        # Testy dzielą jedną bazę — przywróć sensowne limity po wcześniejszych modułach.
        conn = get_db_direct()
        try:
            conn.execute("UPDATE rooms SET default_alert_limit_seconds = NULL")
            conn.execute("UPDATE system_settings SET value = '7200' WHERE key = 'max_alert_limit_seconds'")
            conn.execute("UPDATE system_settings SET value = '900' WHERE key = 'default_alert_limit_seconds'")
            conn.commit()
        finally:
            conn.close()

    @classmethod
    def tearDownClass(cls):
        conn = get_db_direct()
        try:
            marks = (GUIDE_USER, OPERATOR_USER)
            conn.execute(
                "DELETE FROM auth_tokens WHERE user_id IN (SELECT id FROM users WHERE username IN (?, ?))", marks
            )
            conn.execute("DELETE FROM users WHERE username IN (?, ?)", marks)
            conn.commit()
        finally:
            conn.close()
        for suffix in ("", "-wal", "-shm"):
            try:
                os.unlink(_tmp_db.name + suffix)
            except OSError:
                pass

    def _login(self, username, password):
        return self.client.post("/api/v1/auth/login", json={"username": username, "password": password})

    def _setting(self, key):
        conn = get_db_direct()
        try:
            row = conn.execute("SELECT value FROM system_settings WHERE key = ?", (key,)).fetchone()
        finally:
            conn.close()
        return row["value"] if row else None

    def _patch_settings(self, payload):
        res = self.client.patch("/api/v1/admin/settings", json=payload, headers=self.admin)
        self.assertEqual(res.status_code, 200, res.text)

    def _create_user_with_hash(self, username, password_hash, role, room_id=None):
        conn = get_db_direct()
        try:
            conn.execute(
                """INSERT OR REPLACE INTO users (id, username, password_hash, display_name, role, room_id, is_active, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, 1, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')""",
                (str(uuid.uuid4()), username, password_hash, username, role, room_id),
            )
            conn.commit()
        finally:
            conn.close()

    def test_01_guide_password_rotation_invalidates_old_password(self):
        self._patch_settings({"guide_password": GUIDE_OLD})
        shared_hash = self._setting("guide_shared_password_hash")
        self._create_user_with_hash(GUIDE_USER, shared_hash, "guide")
        self.assertEqual(self._login(GUIDE_USER, GUIDE_OLD).status_code, 200)

        self._patch_settings({"guide_password": GUIDE_NEW})
        self.assertEqual(self._login(GUIDE_USER, GUIDE_OLD).status_code, 401)
        self.assertEqual(self._login(GUIDE_USER, GUIDE_NEW).status_code, 200)

    def test_02_operator_password_rotation_invalidates_old_password(self):
        self._patch_settings({"operator_password": OPERATOR_OLD})
        shared_hash = self._setting("operator_shared_password_hash")
        self._create_user_with_hash(OPERATOR_USER, shared_hash, "operator", room_id="112")
        self.assertEqual(self._login(OPERATOR_USER, OPERATOR_OLD).status_code, 200)

        self._patch_settings({"operator_password": OPERATOR_NEW})
        self.assertEqual(self._login(OPERATOR_USER, OPERATOR_OLD).status_code, 401)
        self.assertEqual(self._login(OPERATOR_USER, OPERATOR_NEW).status_code, 200)

    def test_03_unrelated_users_keep_their_passwords(self):
        self._patch_settings({"guide_password": "kolejne-haslo"})
        self.assertEqual(self._login("admin", "admin123").status_code, 200)


if __name__ == "__main__":
    unittest.main()
