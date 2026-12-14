"""Testy kontraktowe publicznego widoku sal (lista, filtry pięter, szczegóły)."""

import os
import sys
import tempfile
import unittest

_tmp_db = tempfile.NamedTemporaryFile(prefix="public_rooms_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.sync_server import app, get_db_direct, init_db

ROOM = "112"


class TestPublicRoomsContract(unittest.TestCase):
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
        conn = get_db_direct()
        try:
            cls.total_rooms = conn.execute("SELECT COUNT(*) FROM rooms").fetchone()[0]
        finally:
            conn.close()

    @classmethod
    def tearDownClass(cls):
        cls.client.post(f"/api/v1/rooms/{ROOM}/status", json={"status": "free"}, headers=cls.admin)
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass

    def test_01_public_list_hides_internal_fields(self):
        res = self.client.get("/api/v1/public/rooms")
        self.assertEqual(res.status_code, 200, res.text)
        rooms = res.json()
        self.assertEqual(len(rooms), self.total_rooms)
        sample = rooms[0]
        self.assertIn("status", sample)
        self.assertIn("floor", sample)
        self.assertNotIn("operator_id", sample)
        self.assertNotIn("device_id", sample)
        self.assertNotIn("token_hash", sample)

    def test_02_floor_filters(self):
        parter = self.client.get("/api/v1/public/rooms", params={"floor": "Parter"}).json()
        self.assertTrue(parter)
        self.assertTrue(all(room["floor"] in ("Parter", "Garaż podziemny") for room in parter))

        pietro = self.client.get("/api/v1/public/rooms", params={"floor": "Piętro"}).json()
        self.assertTrue(pietro)
        self.assertTrue(all(room["floor"] == "Piętro" for room in pietro))

        all_floors = self.client.get("/api/v1/public/rooms", params={"floor": "Wszystkie"}).json()
        self.assertEqual(len(all_floors), self.total_rooms)

        unknown = self.client.get("/api/v1/public/rooms", params={"floor": "Nie ma takiego"}).json()
        self.assertEqual(unknown, [])

    def test_03_room_details_and_404(self):
        res = self.client.get(f"/api/v1/public/rooms/{ROOM}")
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["id"], ROOM)
        self.assertEqual(self.client.get("/api/v1/public/rooms/nie-ma-takiej").status_code, 404)

    def test_04_public_room_exposes_active_session(self):
        start = self.client.post(
            f"/api/v1/rooms/{ROOM}/status",
            json={"status": "occupied", "occupant_name": "Publiczny podgląd"},
            headers=self.admin,
        )
        self.assertEqual(start.status_code, 200, start.text)
        try:
            public = self.client.get(f"/api/v1/public/rooms/{ROOM}").json()
            self.assertEqual(public["status"], "occupied")
            self.assertIsNotNone(public["active_session"])
            self.assertEqual(public["active_session"]["occupant_name"], "Publiczny podgląd")
        finally:
            self.client.post(f"/api/v1/rooms/{ROOM}/status", json={"status": "free"}, headers=self.admin)

    def test_05_authenticated_view_roles(self):
        guest = self.client.get("/api/v1/rooms")
        self.assertEqual(guest.status_code, 401, guest.text)

        operator_view = self.client.get("/api/v1/rooms", headers=self.operator)
        self.assertEqual(operator_view.status_code, 200, operator_view.text)
        self.assertEqual(len(operator_view.json()), self.total_rooms)
        self.assertIsNone(operator_view.json()[0]["device_id"])

        admin_view = self.client.get("/api/v1/rooms", headers=self.admin)
        self.assertEqual(admin_view.status_code, 200, admin_view.text)
        self.assertIn("device_id", admin_view.json()[0])


if __name__ == "__main__":
    unittest.main()
