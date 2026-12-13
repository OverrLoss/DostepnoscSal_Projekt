"""Testy kontraktowe autoryzacji do sal: operator, guide i urządzenia."""

import os
import sys
import tempfile
import unittest

_tmp_db = tempfile.NamedTemporaryFile(prefix="authz_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.sync_server import app, get_db_direct, init_db

DEVICE_ROOM = "Aula 103_104"
FOREIGN_ROOM = "112"
FREE_ROOM = "113"


class TestRoomAuthorizationContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)
        res = cls.client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        assert res.status_code == 200, res.text
        cls.admin = {"Authorization": f"Bearer {res.json()['access_token']}"}
        cls.client.patch(
            "/api/v1/admin/settings",
            json={"guide_assignments_enabled": True},
            headers=cls.admin,
        )
        cls.guides = []
        cls.guide_headers = []
        for name in ("authz_guide_a", "authz_guide_b"):
            res = cls.client.post(
                "/api/v1/admin/users",
                json={"username": name, "password": "guide123", "display_name": name, "role": "guide"},
                headers=cls.admin,
            )
            assert res.status_code == 200, res.text
            cls.guides.append(res.json()["id"])
            login = cls.client.post("/api/v1/auth/login", json={"username": name, "password": "guide123"})
            assert login.status_code == 200, login.text
            cls.guide_headers.append({"Authorization": f"Bearer {login.json()['access_token']}"})
        device = cls.client.post(
            "/api/v1/admin/devices",
            json={"name": "Authz test controller", "room_id": DEVICE_ROOM, "device_type": "controller"},
            headers=cls.admin,
        )
        assert device.status_code == 200, device.text
        cls.device_id = device.json()["device_id"]
        cls.device_token = device.json()["token"]

    @classmethod
    def tearDownClass(cls):
        # Testy dzielą jedną bazę w procesie — posprzątaj konta i sesje guide'ów.
        for headers in cls.guide_headers:
            cls.client.post("/api/v1/guide/release", headers=headers)
        cls.client.post(f"/api/v1/rooms/{FREE_ROOM}/status", json={"status": "free"}, headers=cls.admin)
        cls.client.delete(f"/api/v1/admin/devices/{cls.device_id}", headers=cls.admin)
        conn = get_db_direct()
        try:
            marks = ",".join("?" for _ in cls.guides)
            conn.execute(f"DELETE FROM auth_tokens WHERE user_id IN ({marks})", cls.guides)
            conn.execute(f"DELETE FROM occupancy_sessions WHERE guide_id IN ({marks})", cls.guides)
            conn.execute(f"DELETE FROM users WHERE id IN ({marks})", cls.guides)
            conn.commit()
        finally:
            conn.close()
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass

    def setUp(self):
        for headers in self.guide_headers:
            self.client.post("/api/v1/guide/release", headers=headers)

    def test_01_guide_cannot_change_room_limit(self):
        res = self.client.patch(
            f"/api/v1/rooms/{FOREIGN_ROOM}/alert-limit",
            json={"alert_limit_seconds": 600},
            headers=self.guide_headers[0],
        )
        self.assertEqual(res.status_code, 403, res.text)

    def test_02_device_can_change_only_own_room_limit(self):
        headers = {"X-Device-Token": self.device_token}
        foreign = self.client.patch(
            f"/api/v1/rooms/{FOREIGN_ROOM}/alert-limit",
            json={"alert_limit_seconds": 600},
            headers=headers,
        )
        self.assertEqual(foreign.status_code, 403, foreign.text)
        own = self.client.patch(
            f"/api/v1/rooms/{DEVICE_ROOM}/alert-limit",
            json={"alert_limit_seconds": 600},
            headers=headers,
        )
        self.assertEqual(own.status_code, 200, own.text)

    def test_03_guide_cannot_touch_room_of_another_guide(self):
        assigned = self.client.post(
            "/api/v1/guide/assign", json={"group_size": 5}, headers=self.guide_headers[0]
        )
        self.assertEqual(assigned.status_code, 200, assigned.text)
        room_id = assigned.json()["assignment"]["room"]["id"]

        status_res = self.client.post(
            f"/api/v1/rooms/{room_id}/status", json={"status": "free"}, headers=self.guide_headers[1]
        )
        self.assertEqual(status_res.status_code, 403, status_res.text)

        occupant_res = self.client.patch(
            f"/api/v1/rooms/{room_id}/occupant",
            json={"occupant_name": "Obcy"},
            headers=self.guide_headers[1],
        )
        self.assertEqual(occupant_res.status_code, 403, occupant_res.text)

    def test_04_guide_can_occupy_free_room(self):
        res = self.client.post(
            f"/api/v1/rooms/{FREE_ROOM}/status",
            json={"status": "occupied"},
            headers=self.guide_headers[0],
        )
        self.assertEqual(res.status_code, 200, res.text)


if __name__ == "__main__":
    unittest.main()
