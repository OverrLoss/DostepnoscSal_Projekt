"""Testy spójności danych administracyjnych: przypisania operatorów i usuwanie sali."""

import os
import sys
import tempfile
import unittest

_tmp_db = tempfile.NamedTemporaryFile(prefix="admin_consistency_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.sync_server import app, get_db_direct, init_db

ROOM_X = "TEST-CONS-X"
ROOM_Y = "TEST-CONS-Y"
PASSWORD = "haslo-spojnosc-1"
USER_PREFIX = "test_cons_"


class TestAdminConsistencyContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)
        res = cls.client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        assert res.status_code == 200, res.text
        cls.admin = {"Authorization": f"Bearer {res.json()['access_token']}"}
        for room_id in (ROOM_X, ROOM_Y):
            created = cls.client.post(
                "/api/v1/admin/rooms",
                json={"id": room_id, "name": f"Sala {room_id}", "floor": "Parter"},
                headers=cls.admin,
            )
            assert created.status_code == 200, created.text

    @classmethod
    def tearDownClass(cls):
        for room_id in (ROOM_X, ROOM_Y):
            cls.client.post(f"/api/v1/rooms/{room_id}/status", json={"status": "free"}, headers=cls.admin)
            cls.client.delete(f"/api/v1/admin/rooms/{room_id}", headers=cls.admin)
        conn = get_db_direct()
        try:
            conn.execute("DELETE FROM auth_tokens WHERE user_id IN (SELECT id FROM users WHERE username LIKE 'test_cons%')")
            conn.execute("DELETE FROM users WHERE username LIKE 'test_cons%'")
            conn.execute("DELETE FROM devices WHERE name LIKE 'TEST-CONS%'")
            conn.commit()
        finally:
            conn.close()
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass

    def _create_user(self, suffix: str, room_id: str | None = None, role: str = "operator"):
        payload = {
            "username": f"{USER_PREFIX}{suffix}",
            "password": PASSWORD,
            "display_name": f"Test {suffix}",
            "role": role,
        }
        if room_id is not None:
            payload["room_id"] = room_id
        return self.client.post("/api/v1/admin/users", json=payload, headers=self.admin)

    def _user(self, user_id: str) -> dict:
        users = self.client.get("/api/v1/admin/users", headers=self.admin).json()
        return next(user for user in users if user["id"] == user_id)

    def _operator_headers(self, suffix: str) -> dict:
        login = self.client.post(
            "/api/v1/auth/login", json={"username": f"{USER_PREFIX}{suffix}", "password": PASSWORD}
        )
        self.assertEqual(login.status_code, 200, login.text)
        return {"Authorization": f"Bearer {login.json()['access_token']}"}

    def _room(self, room_id: str) -> dict:
        return self.client.get(f"/api/v1/rooms/{room_id}", headers=self.admin).json()

    def test_01_operator_with_missing_room_is_rejected(self):
        res = self._create_user("missing", room_id="nie-ma-takiej-sali")
        self.assertEqual(res.status_code, 400, res.text)
        self.assertEqual(res.json()["error"]["code"], "VALIDATION_ERROR")
        users = self.client.get("/api/v1/admin/users", headers=self.admin).json()
        self.assertNotIn(f"{USER_PREFIX}missing", [user["username"] for user in users])

    def test_02_creating_operator_detaches_previous(self):
        first = self._create_user("a", room_id=ROOM_X)
        self.assertEqual(first.status_code, 200, first.text)
        second = self._create_user("b", room_id=ROOM_X)
        self.assertEqual(second.status_code, 200, second.text)

        # ostatnio przypisany operator przejmuje salę, poprzedni traci przypisanie
        self.assertIsNone(self._user(first.json()["id"])["room_id"])
        self.assertEqual(self._user(second.json()["id"])["room_id"], ROOM_X)
        self.assertEqual(self._room(ROOM_X)["operator_id"], second.json()["id"])

        denied = self.client.post(
            f"/api/v1/rooms/{ROOM_X}/status", json={"status": "occupied"}, headers=self._operator_headers("a")
        )
        self.assertEqual(denied.status_code, 403, denied.text)
        allowed = self.client.post(
            f"/api/v1/rooms/{ROOM_X}/status", json={"status": "occupied"}, headers=self._operator_headers("b")
        )
        self.assertEqual(allowed.status_code, 200, allowed.text)

    def test_03_updating_user_moves_operator_assignment(self):
        created = self._create_user("c", room_id=ROOM_X)
        self.assertEqual(created.status_code, 200, created.text)
        user_id = created.json()["id"]

        moved = self.client.patch(
            f"/api/v1/admin/users/{user_id}", json={"room_id": ROOM_Y}, headers=self.admin
        )
        self.assertEqual(moved.status_code, 200, moved.text)
        self.assertEqual(self._user(user_id)["room_id"], ROOM_Y)
        self.assertIsNone(self._room(ROOM_X)["operator_id"] or None)
        self.assertEqual(self._room(ROOM_Y)["operator_id"], user_id)

    def test_04_delete_room_cleans_related_records(self):
        operator = self._create_user("d", room_id=ROOM_X)
        self.assertEqual(operator.status_code, 200, operator.text)
        user_id = operator.json()["id"]

        device = self.client.post(
            "/api/v1/admin/devices",
            json={"name": "TEST-CONS-ESP", "room_id": ROOM_X, "device_type": "controller"},
            headers=self.admin,
        )
        self.assertEqual(device.status_code, 200, device.text)
        device_id = device.json()["device_id"]

        started = self.client.post(
            f"/api/v1/rooms/{ROOM_X}/status",
            json={"status": "occupied", "occupant_name": "Do usunięcia"},
            headers=self.admin,
        )
        self.assertEqual(started.status_code, 200, started.text)

        deleted = self.client.delete(f"/api/v1/admin/rooms/{ROOM_X}", headers=self.admin)
        self.assertEqual(deleted.status_code, 200, deleted.text)
        self.assertEqual(self.client.get(f"/api/v1/rooms/{ROOM_X}", headers=self.admin).status_code, 404)
        self.assertEqual(self.client.get(f"/api/v1/public/rooms/{ROOM_X}").status_code, 404)

        self.assertIsNone(self._user(user_id)["room_id"])
        self.assertIsNone(self.client.get(f"/api/v1/admin/devices/{device_id}", headers=self.admin).json()["room_id"])

        conn = get_db_direct()
        try:
            active = conn.execute(
                "SELECT COUNT(*) FROM occupancy_sessions WHERE room_id = ? AND ended_at IS NULL", (ROOM_X,)
            ).fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(active, 0)

        self.client.delete(f"/api/v1/admin/devices/{device_id}", headers=self.admin)

    def test_05_deactivation_detaches_operator(self):
        created = self._create_user("e", room_id=ROOM_Y)
        self.assertEqual(created.status_code, 200, created.text)
        user_id = created.json()["id"]
        self.assertEqual(self._room(ROOM_Y)["operator_id"], user_id)

        deactivated = self.client.patch(
            f"/api/v1/admin/users/{user_id}", json={"is_active": False}, headers=self.admin
        )
        self.assertEqual(deactivated.status_code, 200, deactivated.text)
        user = self._user(user_id)
        self.assertEqual(user["is_active"], 0)
        self.assertIsNone(user["room_id"])
        self.assertIsNone(self._room(ROOM_Y)["operator_id"])

        login = self.client.post(
            "/api/v1/auth/login", json={"username": f"{USER_PREFIX}e", "password": PASSWORD}
        )
        self.assertEqual(login.status_code, 401, login.text)

        reactivated = self.client.patch(
            f"/api/v1/admin/users/{user_id}",
            json={"is_active": True, "room_id": ROOM_Y},
            headers=self.admin,
        )
        self.assertEqual(reactivated.status_code, 200, reactivated.text)
        self.assertEqual(self._user(user_id)["room_id"], ROOM_Y)
        headers_e = self._operator_headers("e")
        allowed = self.client.post(
            f"/api/v1/rooms/{ROOM_Y}/status", json={"status": "occupied"}, headers=headers_e
        )
        self.assertEqual(allowed.status_code, 200, allowed.text)
        self.client.post(f"/api/v1/rooms/{ROOM_Y}/status", json={"status": "free"}, headers=headers_e)

    def test_06_room_custom_note_is_saved_and_cleared(self):
        room_id = "TEST-CONS-NOTE"
        created = self.client.post(
            "/api/v1/admin/rooms",
            json={"id": room_id, "name": "Sala z uwagą", "floor": "Parter", "customNote": "pizza"},
            headers=self.admin,
        )
        self.assertEqual(created.status_code, 200, created.text)
        try:
            self.assertEqual(self._room(room_id)["customNote"], "pizza")
            res = self.client.patch(
                f"/api/v1/admin/rooms/{room_id}", json={"customNote": ""}, headers=self.admin
            )
            self.assertEqual(res.status_code, 200, res.text)
            self.assertEqual(self._room(room_id)["customNote"], "")
        finally:
            self.client.delete(f"/api/v1/admin/rooms/{room_id}", headers=self.admin)


if __name__ == "__main__":
    unittest.main()
