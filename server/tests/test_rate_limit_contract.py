"""Testy kontraktowe limitera prób logowania i parowania urządzeń."""

import os
import sys
import tempfile
import unittest

_tmp_db = tempfile.NamedTemporaryFile(prefix="rate_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.core.rate_limit import limiter
from server.sync_server import app, get_db_direct, init_db


class TestRateLimitContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)
        res = cls.client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        assert res.status_code == 200, res.text
        cls.admin = {"Authorization": f"Bearer {res.json()['access_token']}"}

    @classmethod
    def tearDownClass(cls):
        conn = get_db_direct()
        conn.close()
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass

    def setUp(self):
        limiter.clear()

    def tearDown(self):
        limiter.clear()

    def _failed_login(self):
        return self.client.post("/api/v1/auth/login", json={"username": "admin", "password": "zle-haslo"})

    def test_01_login_is_blocked_after_limit(self):
        for _ in range(10):
            self.assertEqual(self._failed_login().status_code, 401)
        blocked = self._failed_login()
        self.assertEqual(blocked.status_code, 429, blocked.text)
        self.assertEqual(blocked.json()["error"]["code"], "RATE_LIMITED")

    def test_02_successful_login_resets_counter(self):
        for _ in range(9):
            self.assertEqual(self._failed_login().status_code, 401)
        ok = self.client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        self.assertEqual(ok.status_code, 200, ok.text)
        for _ in range(9):
            self.assertEqual(self._failed_login().status_code, 401)
        self.assertEqual(self._failed_login().status_code, 401)
        self.assertEqual(self._failed_login().status_code, 429)

    def test_03_claim_is_rate_limited(self):
        for index in range(30):
            res = self.client.post(
                "/api/v1/public/devices/claim",
                json={"client_id": f"rate-test-{index}", "device_type": "kiosk"},
            )
            self.assertEqual(res.status_code, 200, res.text)
        blocked = self.client.post(
            "/api/v1/public/devices/claim",
            json={"client_id": "rate-test-blocked", "device_type": "kiosk"},
        )
        self.assertEqual(blocked.status_code, 429, blocked.text)

    def test_05_login_payload_is_length_limited(self):
        long_password = self.client.post(
            "/api/v1/auth/login", json={"username": "admin", "password": "x" * 500}
        )
        self.assertEqual(long_password.status_code, 422, long_password.text)
        long_username = self.client.post(
            "/api/v1/auth/login", json={"username": "u" * 100, "password": "x"}
        )
        self.assertEqual(long_username.status_code, 422, long_username.text)

    def test_04_login_limit_does_not_block_other_actions(self):
        for _ in range(10):
            self._failed_login()
        self.assertEqual(self._failed_login().status_code, 429)
        res = self.client.get("/api/v1/public/rooms")
        self.assertEqual(res.status_code, 200, res.text)


if __name__ == "__main__":
    unittest.main()
