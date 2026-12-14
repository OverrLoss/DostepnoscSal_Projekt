"""Testy kontraktowe tokenów sesji: hashowanie w bazie i migracja jawnych tokenów."""

import os
import sys
import tempfile
import unittest
from datetime import UTC, datetime, timedelta

_tmp_db = tempfile.NamedTemporaryFile(prefix="tokens_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.db.database import hash_token
from server.sync_server import app, get_db_direct, init_db


class TestAuthTokensContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        conn = get_db_direct()
        conn.close()
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass

    def _login(self):
        res = self.client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()["access_token"]

    def _me(self, token):
        return self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})

    def _token_rows(self, raw_token):
        conn = get_db_direct()
        try:
            raw = conn.execute("SELECT COUNT(*) FROM auth_tokens WHERE token = ?", (raw_token,)).fetchone()[0]
            hashed = conn.execute(
                "SELECT COUNT(*) FROM auth_tokens WHERE token = ?", (hash_token(raw_token),)
            ).fetchone()[0]
        finally:
            conn.close()
        return raw, hashed

    def test_01_login_stores_hash_not_raw_token(self):
        token = self._login()
        raw, hashed = self._token_rows(token)
        self.assertEqual(raw, 0, "surowy token nie może być w bazie")
        self.assertEqual(hashed, 1, "w bazie musi być hash tokenu")
        self.assertEqual(self._me(token).status_code, 200)

    def test_02_logout_removes_token_by_hash(self):
        token = self._login()
        self.assertEqual(self._me(token).status_code, 200)
        logout = self.client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(logout.status_code, 200)
        self.assertEqual(self._me(token).status_code, 401)

    def test_03_refresh_rotates_hashed_token(self):
        token = self._login()
        refreshed = self.client.post("/api/v1/auth/refresh", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(refreshed.status_code, 200, refreshed.text)
        new_token = refreshed.json()["access_token"]
        self.assertNotEqual(new_token, token)
        self.assertEqual(self._me(token).status_code, 401)
        self.assertEqual(self._me(new_token).status_code, 200)

    def test_04_legacy_raw_tokens_are_migrated_without_logout(self):
        raw = "legacy-raw-token-do-migracji"
        expiry = (datetime.now(UTC) + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        conn = get_db_direct()
        try:
            user_id = conn.execute("SELECT id FROM users WHERE username = 'admin'").fetchone()[0]
            conn.execute(
                "INSERT INTO auth_tokens (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
                (raw, user_id, datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), expiry),
            )
            conn.commit()
        finally:
            conn.close()

        init_db()

        raw_rows, hashed_rows = self._token_rows(raw)
        self.assertEqual(raw_rows, 0)
        self.assertEqual(hashed_rows, 1)
        self.assertEqual(self._me(raw).status_code, 200)


    def test_05_expired_tokens_are_purged_on_startup(self):
        raw = "wygasly-token-do-usuniecia"
        expired = (datetime.now(UTC) - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        conn = get_db_direct()
        try:
            user_id = conn.execute("SELECT id FROM users WHERE username = 'admin'").fetchone()[0]
            conn.execute(
                "INSERT INTO auth_tokens (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
                (raw, user_id, datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), expired),
            )
            conn.commit()
        finally:
            conn.close()

        init_db()

        conn = get_db_direct()
        try:
            count = conn.execute(
                "SELECT COUNT(*) FROM auth_tokens WHERE token IN (?, ?)", (raw, hash_token(raw))
            ).fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
