"""Testy kontraktowe limitu aktywnej sesji i heartbeat urządzenia."""

import os
import sys
import tempfile
import unittest

_tmp_db = tempfile.NamedTemporaryFile(prefix="sessions_hb_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.sync_server import app, get_db_direct, init_db

ROOM = "112"
DEVICE_NAME = "TEST-SESJA-ESP"


class TestSessionAndHeartbeatContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)
        res = cls.client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        assert res.status_code == 200, res.text
        cls.admin = {"Authorization": f"Bearer {res.json()['access_token']}"}
        operator = cls.client.post(
            "/api/v1/auth/login", json={"username": "operator_104", "password": "operator123"}
        )
        assert operator.status_code == 200, operator.text
        cls.operator = {"Authorization": f"Bearer {operator.json()['access_token']}"}

        reg = cls.client.post(
            "/api/v1/admin/devices",
            json={"name": DEVICE_NAME, "room_id": ROOM, "device_type": "controller"},
            headers=cls.admin,
        )
        assert reg.status_code == 200, reg.text
        cls.device_id = reg.json()["device_id"]
        cls.device_token = reg.json()["token"]
        cls.device_headers = {"X-Device-Token": cls.device_token}

        cls.client.post(
            f"/api/v1/rooms/{ROOM}/status", json={"status": "free"}, headers=cls.admin
        )
        started = cls.client.post(
            f"/api/v1/rooms/{ROOM}/status",
            json={"status": "occupied", "occupant_name": "Sesja testowa"},
            headers=cls.admin,
        )
        assert started.status_code == 200, started.text

    @classmethod
    def tearDownClass(cls):
        cls.client.post(f"/api/v1/rooms/{ROOM}/status", json={"status": "free"}, headers=cls.admin)
        cls.client.delete(f"/api/v1/admin/devices/{cls.device_id}", headers=cls.admin)
        conn = get_db_direct()
        try:
            conn.execute("DELETE FROM devices WHERE name LIKE 'TEST-SESJA%'")
            conn.execute("UPDATE rooms SET device_id = NULL WHERE device_id NOT IN (SELECT id FROM devices)")
            conn.execute("UPDATE system_settings SET value = '7200' WHERE key = 'max_alert_limit_seconds'")
            conn.execute("UPDATE system_settings SET value = '900' WHERE key = 'default_alert_limit_seconds'")
            conn.commit()
        finally:
            conn.close()
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass

    def _session_id(self) -> str:
        room = self.client.get(f"/api/v1/rooms/{ROOM}", headers=self.admin).json()
        session = room.get("active_session")
        self.assertIsNotNone(session, "sala powinna mieć aktywną sesję")
        return session["id"]

    def test_01_session_limit_override_by_admin(self):
        session_id = self._session_id()
        res = self.client.patch(
            f"/api/v1/sessions/{session_id}/alert-limit",
            json={"alert_limit_seconds": 1200},
            headers=self.admin,
        )
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["alert_limit_seconds"], 1200)
        self.assertTrue(res.json()["alert_due_at"])

    def test_02_session_limit_validation_and_auth(self):
        session_id = self._session_id()
        too_big = self.client.patch(
            f"/api/v1/sessions/{session_id}/alert-limit",
            json={"alert_limit_seconds": 100000},
            headers=self.admin,
        )
        self.assertEqual(too_big.status_code, 400, too_big.text)
        self.assertEqual(too_big.json()["error"]["code"], "ALERT_LIMIT_EXCEEDS_MAXIMUM")

        zero = self.client.patch(
            f"/api/v1/sessions/{session_id}/alert-limit",
            json={"alert_limit_seconds": 0},
            headers=self.admin,
        )
        self.assertEqual(zero.status_code, 422, zero.text)

        forbidden = self.client.patch(
            f"/api/v1/sessions/{session_id}/alert-limit",
            json={"alert_limit_seconds": 1200},
            headers=self.operator,
        )
        self.assertEqual(forbidden.status_code, 403, forbidden.text)

        missing = self.client.patch(
            "/api/v1/sessions/nie-ma-takiej-sesji/alert-limit",
            json={"alert_limit_seconds": 1200},
            headers=self.admin,
        )
        self.assertEqual(missing.status_code, 400, missing.text)
        self.assertEqual(missing.json()["error"]["code"], "SESSION_NOT_ACTIVE")

    def test_03_device_heartbeat_updates_last_seen(self):
        before = self.client.get(f"/api/v1/admin/devices/{self.device_id}", headers=self.admin).json()
        hb = self.client.post("/api/v1/device/heartbeat", headers=self.device_headers)
        self.assertEqual(hb.status_code, 200, hb.text)
        self.assertEqual(hb.json()["status"], "ok")
        self.assertIn("server_time", hb.json())

        after = self.client.get(f"/api/v1/admin/devices/{self.device_id}", headers=self.admin).json()
        self.assertIsNotNone(after["last_seen_at"])
        if before.get("last_seen_at"):
            self.assertGreaterEqual(after["last_seen_at"], before["last_seen_at"])

    def test_04_heartbeat_requires_device_token(self):
        anonymous = self.client.post("/api/v1/device/heartbeat")
        self.assertEqual(anonymous.status_code, 401, anonymous.text)
        invalid = self.client.post("/api/v1/device/heartbeat", headers={"X-Device-Token": "zly-token"})
        self.assertEqual(invalid.status_code, 401, invalid.text)


if __name__ == "__main__":
    unittest.main()
