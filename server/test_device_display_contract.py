"""Testy przejęcia ekranu TV/kiosk przez panel administratora."""

import os
import sys
import tempfile
import unittest

_tmp = tempfile.NamedTemporaryFile(prefix="display_test_", suffix=".db", delete=False)
_tmp.close()
os.environ["DB_PATH"] = _tmp.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient  # noqa: E402
from sync_server import app, init_db, get_db_direct  # noqa: E402


class TestDeviceDisplayContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)
        res = cls.client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        assert res.status_code == 200, res.text
        cls.admin_headers = {"Authorization": f"Bearer {res.json()['access_token']}"}

        cls.client_id = "test_kiosk_0001"
        claimed = cls.client.post(
            "/api/v1/public/devices/claim",
            json={"client_id": cls.client_id, "name": "TV test", "device_type": "kiosk"},
        )
        assert claimed.status_code == 200, claimed.text
        cls.pair_code = claimed.json()["pair_code"]
        devices = cls.client.get("/api/v1/admin/devices", headers=cls.admin_headers).json()
        cls.device_id = next(d["id"] for d in devices if d.get("pair_code_hint") == cls.pair_code)

    @classmethod
    def tearDownClass(cls):
        conn = get_db_direct()
        conn.close()
        try:
            os.unlink(_tmp.name)
        except OSError:
            pass

    def _release(self):
        self.client.delete(f"/api/v1/admin/devices/{self.device_id}/display", headers=self.admin_headers)

    def test_01_non_admin_cannot_take_screen(self):
        res = self.client.post(
            f"/api/v1/admin/devices/{self.device_id}/display",
            json={"mode": "code", "duration_seconds": 60},
        )
        self.assertEqual(res.status_code, 401)

    def test_02_take_screen_with_code(self):
        self._release()
        res = self.client.post(
            f"/api/v1/admin/devices/{self.device_id}/display",
            json={"mode": "code", "duration_seconds": 120},
            headers=self.admin_headers,
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["display"]["mode"], "code")
        public = self.client.get(f"/api/v1/public/devices/{self.client_id}/display").json()
        self.assertEqual(public["mode"], "code")
        self.assertEqual(public["code"], self.pair_code)

    def test_03_take_screen_with_message_and_release(self):
        res = self.client.post(
            f"/api/v1/admin/devices/{self.device_id}/display",
            json={"mode": "message", "message": "  Powitanie  ", "duration_seconds": 60},
            headers=self.admin_headers,
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["display"]["message"], "Powitanie")
        public = self.client.get(f"/api/v1/public/devices/{self.client_id}/display").json()
        self.assertEqual(public["message"], "Powitanie")

        res = self.client.delete(f"/api/v1/admin/devices/{self.device_id}/display", headers=self.admin_headers)
        self.assertEqual(res.status_code, 200)
        public = self.client.get(f"/api/v1/public/devices/{self.client_id}/display").json()
        self.assertEqual(public["mode"], "normal")

    def test_04_expired_override_is_ignored(self):
        self._release()
        self.client.post(
            f"/api/v1/admin/devices/{self.device_id}/display",
            json={"mode": "message", "message": "TEST", "duration_seconds": 5},
            headers=self.admin_headers,
        )
        conn = get_db_direct()
        conn.execute("UPDATE devices SET display_until = '2020-01-01T00:00:00Z' WHERE id = ?", (self.device_id,))
        conn.commit()
        conn.close()
        public = self.client.get(f"/api/v1/public/devices/{self.client_id}/display").json()
        self.assertEqual(public["mode"], "normal")
        self._release()

    def test_05_audit_contains_display_actions(self):
        audit = self.client.get(f"/api/v1/admin/devices/{self.device_id}/audit", headers=self.admin_headers)
        self.assertEqual(audit.status_code, 200)
        actions = [x["action"] for x in audit.json() if isinstance(x, dict)]
        self.assertIn("display_taken", actions)
        self.assertIn("display_released", actions)


if __name__ == "__main__":
    unittest.main()
