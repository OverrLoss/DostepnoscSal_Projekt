"""Testy kontraktowe limitów czasu: domyślny nie może przekraczać maksymalnego."""

import os
import sys
import tempfile
import unittest

_tmp_db = tempfile.NamedTemporaryFile(prefix="limits_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.sync_server import app, get_db_direct, init_db

ROOM_ID = "112"


class TestAlertLimitsContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)
        res = cls.client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        assert res.status_code == 200, res.text
        cls.admin = {"Authorization": f"Bearer {res.json()['access_token']}"}

    @classmethod
    def tearDownClass(cls):
        # Przywróć stan współdzielonej bazy testowej (kolejne moduły liczą na domyślne limity).
        conn = get_db_direct()
        try:
            conn.execute("UPDATE rooms SET default_alert_limit_seconds = NULL")
            conn.execute("UPDATE rooms SET status = 'free', is_break = 0")
            conn.execute("UPDATE system_settings SET value = '7200' WHERE key = 'max_alert_limit_seconds'")
            conn.execute("UPDATE system_settings SET value = '900' WHERE key = 'default_alert_limit_seconds'")
            conn.execute("UPDATE occupancy_sessions SET ended_at = '2026-01-01T00:00:00Z' WHERE ended_at IS NULL")
            conn.commit()
        finally:
            conn.close()
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass

    def _settings(self):
        res = self.client.get("/api/v1/admin/settings", headers=self.admin)
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()

    def _patch_settings(self, payload):
        return self.client.patch("/api/v1/admin/settings", json=payload, headers=self.admin)

    def _set_setting(self, key, value):
        conn = get_db_direct()
        try:
            conn.execute("UPDATE system_settings SET value = ? WHERE key = ?", (str(value), key))
            conn.commit()
        finally:
            conn.close()

    def test_01_default_limit_cannot_exceed_maximum(self):
        self._set_setting("max_alert_limit_seconds", 100)
        self._set_setting("default_alert_limit_seconds", 60)
        res = self._patch_settings({"default_alert_limit_seconds": 9000})
        self.assertEqual(res.status_code, 400, res.text)
        self.assertEqual(res.json()["error"]["code"], "ALERT_LIMIT_ABOVE_MAXIMUM")
        self.assertEqual(int(self._settings()["default_alert_limit_seconds"]), 60)

    def test_02_maximum_cannot_drop_below_room_limits(self):
        self._set_setting("max_alert_limit_seconds", 1000)
        conn = get_db_direct()
        try:
            conn.execute("UPDATE rooms SET default_alert_limit_seconds = 800 WHERE id = ?", (ROOM_ID,))
            conn.commit()
        finally:
            conn.close()
        res = self._patch_settings({"max_alert_limit_seconds": 300})
        self.assertEqual(res.status_code, 400, res.text)
        self.assertEqual(res.json()["error"]["code"], "ROOM_LIMIT_EXCEEDS_MAXIMUM")
        self.assertEqual(int(self._settings()["max_alert_limit_seconds"]), 1000)

    def test_03_valid_settings_are_saved(self):
        self._set_setting("max_alert_limit_seconds", 1000)
        conn = get_db_direct()
        try:
            conn.execute("UPDATE rooms SET default_alert_limit_seconds = NULL WHERE id = ?", (ROOM_ID,))
            conn.commit()
        finally:
            conn.close()
        res = self._patch_settings({"default_alert_limit_seconds": 500, "max_alert_limit_seconds": 1200})
        self.assertEqual(res.status_code, 200, res.text)
        settings = self._settings()
        self.assertEqual(int(settings["default_alert_limit_seconds"]), 500)
        self.assertEqual(int(settings["max_alert_limit_seconds"]), 1200)

    def test_04_room_create_rejects_limit_above_maximum(self):
        res = self.client.post(
            "/api/v1/admin/rooms",
            json={"id": "TEST-1", "name": "Test", "floor": "Parter", "default_alert_limit_seconds": 999999},
            headers=self.admin,
        )
        self.assertEqual(res.status_code, 400, res.text)
        self.assertEqual(res.json()["error"]["code"], "ALERT_LIMIT_EXCEEDS_MAXIMUM")

    def test_05_room_update_rejects_limit_above_maximum(self):
        res = self.client.patch(
            f"/api/v1/admin/rooms/{ROOM_ID}",
            json={"default_alert_limit_seconds": 999999},
            headers=self.admin,
        )
        self.assertEqual(res.status_code, 400, res.text)
        self.assertEqual(res.json()["error"]["code"], "ALERT_LIMIT_EXCEEDS_MAXIMUM")

    def test_06_session_limit_is_clamped_to_maximum(self):
        self._set_setting("max_alert_limit_seconds", 1000)
        conn = get_db_direct()
        try:
            conn.execute("UPDATE rooms SET status = 'free', is_break = 0, default_alert_limit_seconds = 99999 WHERE id = ?", (ROOM_ID,))
            conn.execute("UPDATE occupancy_sessions SET ended_at = ? WHERE room_id = ? AND ended_at IS NULL", ("2026-01-01T00:00:00Z", ROOM_ID))
            conn.commit()
        finally:
            conn.close()
        res = self.client.post(
            f"/api/v1/rooms/{ROOM_ID}/status",
            json={"status": "occupied"},
            headers=self.admin,
        )
        self.assertEqual(res.status_code, 200, res.text)
        session = res.json()["data"]["active_session"]
        self.assertLessEqual(session["alert_limit_seconds"], 1000)


if __name__ == "__main__":
    unittest.main()
