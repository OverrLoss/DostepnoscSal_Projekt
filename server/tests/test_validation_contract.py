"""Testy walidacji danych wejściowych (limity długości i zakresów w schematach)."""

import os
import sys
import tempfile
import unittest

_tmp_db = tempfile.NamedTemporaryFile(prefix="validation_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.sync_server import app, get_db_direct, init_db

GUIDE_USER = "test_validation_guide"
GUIDE_PASSWORD = "haslo-walidacja-1"
ROOM_ID = "TEST-VALIDACJA"


class TestValidationContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)
        res = cls.client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        assert res.status_code == 200, res.text
        cls.admin = {"Authorization": f"Bearer {res.json()['access_token']}"}

        created = cls.client.post(
            "/api/v1/admin/users",
            json={
                "username": GUIDE_USER,
                "password": GUIDE_PASSWORD,
                "display_name": "Walidacja Guide",
                "role": "guide",
            },
            headers=cls.admin,
        )
        assert created.status_code == 200, created.text
        guide_login = cls.client.post(
            "/api/v1/auth/login", json={"username": GUIDE_USER, "password": GUIDE_PASSWORD}
        )
        assert guide_login.status_code == 200, guide_login.text
        cls.guide = {"Authorization": f"Bearer {guide_login.json()['access_token']}"}

    @classmethod
    def tearDownClass(cls):
        conn = get_db_direct()
        try:
            conn.execute("DELETE FROM auth_tokens WHERE user_id IN (SELECT id FROM users WHERE username LIKE 'test_validation%')")
            conn.execute("DELETE FROM users WHERE username LIKE 'test_validation%'")
            conn.execute("DELETE FROM rooms WHERE id LIKE 'TEST-VALIDACJA%'")
            conn.commit()
        finally:
            conn.close()
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass

    def _post_room(self, **overrides):
        payload = {"id": ROOM_ID, "name": "Sala walidacji"}
        payload.update(overrides)
        return self.client.post("/api/v1/admin/rooms", json=payload, headers=self.admin)

    def test_01_room_create_validation(self):
        self.assertEqual(self._post_room(capacity=-1).status_code, 422)
        self.assertEqual(self._post_room(name="").status_code, 422)
        self.assertEqual(self._post_room(name="A" * 200).status_code, 422)
        self.assertEqual(self._post_room(posX=1_000_000).status_code, 422)
        self.assertEqual(self._post_room(floor="").status_code, 422)

        valid = self._post_room()
        self.assertEqual(valid.status_code, 200, valid.text)
        self.client.delete(f"/api/v1/admin/rooms/{ROOM_ID}", headers=self.admin)

    def test_02_room_update_validation(self):
        created = self._post_room()
        self.assertEqual(created.status_code, 200, created.text)
        try:
            self.assertEqual(
                self.client.patch(f"/api/v1/admin/rooms/{ROOM_ID}", json={"capacity": 5000}, headers=self.admin).status_code,
                422,
            )
            self.assertEqual(
                self.client.patch(f"/api/v1/admin/rooms/{ROOM_ID}", json={"description": "D" * 600}, headers=self.admin).status_code,
                422,
            )
            self.assertEqual(
                self.client.patch(f"/api/v1/admin/rooms/{ROOM_ID}", json={"name": ""}, headers=self.admin).status_code,
                422,
            )
        finally:
            self.client.delete(f"/api/v1/admin/rooms/{ROOM_ID}", headers=self.admin)

    def test_03_device_validation(self):
        self.assertEqual(
            self.client.post("/api/v1/admin/devices", json={"name": "D" * 200}, headers=self.admin).status_code, 422
        )
        self.assertEqual(
            self.client.post("/api/v1/admin/devices", json={"name": ""}, headers=self.admin).status_code, 422
        )
        created = self.client.post(
            "/api/v1/admin/devices", json={"name": "TEST-VALIDACJA-ESP"}, headers=self.admin
        )
        self.assertEqual(created.status_code, 200, created.text)
        device_id = created.json()["device_id"]
        try:
            self.assertEqual(
                self.client.post(
                    f"/api/v1/admin/devices/{device_id}/display",
                    json={"mode": "message", "message": "M" * 300, "duration_seconds": 60},
                    headers=self.admin,
                ).status_code,
                422,
            )
            self.assertEqual(
                self.client.post(
                    f"/api/v1/admin/devices/{device_id}/display",
                    json={"mode": "zly", "duration_seconds": 60},
                    headers=self.admin,
                ).status_code,
                422,
            )
            self.assertEqual(
                self.client.patch(
                    f"/api/v1/admin/devices/{device_id}", json={"name": "N" * 200}, headers=self.admin
                ).status_code,
                422,
            )
        finally:
            self.client.delete(f"/api/v1/admin/devices/{device_id}", headers=self.admin)

    def test_04_event_validation(self):
        bad_title = self.client.post(
            "/api/v1/admin/events",
            json={"room_id": "112", "title": "", "starts_at": "2030-01-01T10:00:00Z", "duration_minutes": 15},
            headers=self.admin,
        )
        self.assertEqual(bad_title.status_code, 422, bad_title.text)
        bad_duration = self.client.post(
            "/api/v1/admin/events",
            json={"room_id": "112", "title": "Walidacja", "starts_at": "2030-01-01T10:00:00Z", "duration_minutes": 0},
            headers=self.admin,
        )
        self.assertEqual(bad_duration.status_code, 422, bad_duration.text)
        long_room = self.client.post(
            "/api/v1/admin/events",
            json={"room_id": "R" * 100, "title": "Walidacja", "starts_at": "2030-01-01T10:00:00Z"},
            headers=self.admin,
        )
        self.assertEqual(long_room.status_code, 422, long_room.text)

    def test_05_guide_group_size_validation(self):
        for group_size in (0, 101):
            res = self.client.post(
                "/api/v1/guide/assign", json={"group_size": group_size}, headers=self.guide
            )
            self.assertEqual(res.status_code, 422, f"group_size={group_size}: {res.text}")

    def test_06_reorder_validation(self):
        res = self.client.post(
            "/api/v1/admin/rooms/reorder", json={"roomIds": [f"R{i}" for i in range(501)]}, headers=self.admin
        )
        self.assertEqual(res.status_code, 422, res.text)

    def test_07_settings_password_validation(self):
        res = self.client.patch(
            "/api/v1/admin/settings", json={"guide_password": "P" * 200}, headers=self.admin
        )
        self.assertEqual(res.status_code, 422, res.text)


if __name__ == "__main__":
    unittest.main()
