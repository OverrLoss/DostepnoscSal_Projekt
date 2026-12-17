"""Testy kontraktowe zarządzania salami przez administratora."""

import os
import sys
import tempfile
import unittest

_tmp_db = tempfile.NamedTemporaryFile(prefix="rooms_admin_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.sync_server import app, get_db_direct, init_db

TEST_ROOM = "TEST-ROOM-1"
LOCKED_ROOM = "112"


class TestAdminRoomsContract(unittest.TestCase):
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
        cls._snapshot = cls._db_snapshot()

    @classmethod
    def _db_snapshot(cls):
        conn = get_db_direct()
        try:
            rows = conn.execute(
                "SELECT id, posX, posY, layout_scale, layout_angle, custom_path, sortOrder FROM rooms"
            ).fetchall()
        finally:
            conn.close()
        return {row["id"]: dict(row) for row in rows}

    @classmethod
    def tearDownClass(cls):
        conn = get_db_direct()
        try:
            for room_id, values in cls._snapshot.items():
                conn.execute(
                    """UPDATE rooms SET posX = ?, posY = ?, layout_scale = ?, layout_angle = ?,
                       custom_path = ?, sortOrder = ? WHERE id = ?""",
                    (values["posX"], values["posY"], values["layout_scale"], values["layout_angle"],
                     values["custom_path"], values["sortOrder"], room_id),
                )
            conn.execute("UPDATE rooms SET lock_status = 0, lock_info = 0, lock_layout = 0")
            conn.execute("DELETE FROM rooms WHERE id LIKE ?", ("TEST-ROOM-%",))
            conn.commit()
        finally:
            conn.close()
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass

    def _public_room(self, room_id):
        return self.client.get(f"/api/v1/public/rooms/{room_id}")

    def test_01_create_room_and_reject_duplicate(self):
        payload = {"id": TEST_ROOM, "name": "Sala testowa", "floor": "Parter", "category": "Inne", "capacity": 12}
        created = self.client.post("/api/v1/admin/rooms", json=payload, headers=self.admin)
        self.assertEqual(created.status_code, 200, created.text)
        fetched = self._public_room(TEST_ROOM)
        self.assertEqual(fetched.status_code, 200, fetched.text)
        self.assertEqual(fetched.json()["name"], "Sala testowa")
        duplicate = self.client.post("/api/v1/admin/rooms", json=payload, headers=self.admin)
        self.assertEqual(duplicate.status_code, 409, duplicate.text)

    def test_02_update_room_fields(self):
        updated = self.client.patch(
            f"/api/v1/admin/rooms/{TEST_ROOM}",
            json={"name": "Sala po zmianie", "capacity": 20, "description": "Opis"},
            headers=self.admin,
        )
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(self._public_room(TEST_ROOM).json()["name"], "Sala po zmianie")

    def test_03_lock_status_blocks_operator(self):
        locked = self.client.patch(
            f"/api/v1/admin/rooms/{LOCKED_ROOM}/locks",
            json={"lock_status": True},
            headers=self.admin,
        )
        self.assertEqual(locked.status_code, 200, locked.text)
        denied = self.client.post(
            f"/api/v1/rooms/{LOCKED_ROOM}/status",
            json={"status": "occupied"},
            headers=self.operator,
        )
        self.assertEqual(denied.status_code, 403, denied.text)
        unlocked = self.client.patch(
            f"/api/v1/admin/rooms/{LOCKED_ROOM}/locks",
            json={"lock_status": False},
            headers=self.admin,
        )
        self.assertEqual(unlocked.status_code, 200, unlocked.text)

    def test_04_position_layout_and_path(self):
        position = self.client.post(
            f"/api/v1/admin/rooms/{TEST_ROOM}/position",
            json={"posX": 12.5, "posY": 34.5},
            headers=self.admin,
        )
        self.assertEqual(position.status_code, 200, position.text)
        self.assertAlmostEqual(position.json()["room"]["posX"], 12.5)

        layout = self.client.post(
            f"/api/v1/admin/rooms/{TEST_ROOM}/layout",
            json={"scale": 2.5, "angle": 270},
            headers=self.admin,
        )
        self.assertEqual(layout.status_code, 200, layout.text)
        self.assertEqual(layout.json()["room"]["layout_scale"], 2.5)
        self.assertEqual(layout.json()["room"]["layout_angle"], -90.0)
        too_big = self.client.post(
            f"/api/v1/admin/rooms/{TEST_ROOM}/layout",
            json={"scale": 99, "angle": 0},
            headers=self.admin,
        )
        self.assertEqual(too_big.status_code, 422, too_big.text)

        invalid_path = self.client.post(
            f"/api/v1/admin/rooms/{TEST_ROOM}/path",
            json={"path": "to nie jest sciezka"},
            headers=self.admin,
        )
        self.assertEqual(invalid_path.status_code, 400, invalid_path.text)

        valid_path = self.client.post(
            f"/api/v1/admin/rooms/{TEST_ROOM}/path",
            json={"path": "M0 0L10 10Z"},
            headers=self.admin,
        )
        self.assertEqual(valid_path.status_code, 200, valid_path.text)
        self.assertEqual(valid_path.json()["room"]["custom_path"], "M0 0L10 10Z")

    def test_05_reorder_and_reset_positions(self):
        initial = self.client.get("/api/v1/rooms", headers=self.admin).json()
        ids = [room["id"] for room in initial]
        reversed_ids = list(reversed(ids))

        reordered = self.client.post(
            "/api/v1/admin/rooms/reorder", json={"roomIds": reversed_ids}, headers=self.admin
        )
        self.assertEqual(reordered.status_code, 200, reordered.text)
        new_order = [room["id"] for room in reordered.json()["rooms"]]
        self.assertEqual(new_order, reversed_ids)

        reset = self.client.post(
            "/api/v1/admin/rooms/reset-positions", json={"floor": "Parter"}, headers=self.admin
        )
        self.assertEqual(reset.status_code, 200, reset.text)
        reset_parter = [room for room in reset.json()["rooms"] if room["floor"] == "Parter"]
        self.assertTrue(all(room["posX"] is None for room in reset_parter))

    def test_06_non_admin_cannot_manage_rooms(self):
        for method, path, payload in (
            ("post", "/api/v1/admin/rooms", {"id": "TEST-ROOM-OP", "name": "X", "floor": "Parter"}),
            ("delete", f"/api/v1/admin/rooms/{TEST_ROOM}", None),
            ("post", "/api/v1/admin/rooms/reorder", {"roomIds": [TEST_ROOM]}),
            ("post", "/api/v1/admin/rooms/reset-defaults", None),
        ):
            response = getattr(self.client, method)(path, json=payload, headers=self.operator) if payload \
                else getattr(self.client, method)(path, headers=self.operator)
            self.assertEqual(response.status_code, 403, f"{method} {path}: {response.text}")

    def test_07_delete_room_and_404_on_repeat(self):
        deleted = self.client.delete(f"/api/v1/admin/rooms/{TEST_ROOM}", headers=self.admin)
        self.assertEqual(deleted.status_code, 200, deleted.text)
        self.assertEqual(self._public_room(TEST_ROOM).status_code, 404)
        repeated = self.client.delete(f"/api/v1/admin/rooms/{TEST_ROOM}", headers=self.admin)
        self.assertEqual(repeated.status_code, 404, repeated.text)


    def test_08_reset_defaults_restores_metadata_and_frees_rooms(self):
        changed = self.client.patch(
            "/api/v1/admin/rooms/113",
            json={"name": "Zmieniona", "category": "Inne", "description": "Inny opis", "capacity": 99, "customNote": "test"},
            headers=self.admin,
        )
        self.assertEqual(changed.status_code, 200, changed.text)
        occupied = self.client.post(
            "/api/v1/rooms/113/status", json={"status": "occupied"}, headers=self.admin
        )
        self.assertEqual(occupied.status_code, 200, occupied.text)
        reset = self.client.post("/api/v1/admin/rooms/reset-defaults", headers=self.admin)
        self.assertEqual(reset.status_code, 200, reset.text)
        room = self.client.get("/api/v1/rooms/113", headers=self.admin).json()
        self.assertEqual(room["name"], "Mikroświat w powiększeniu")
        self.assertEqual(room["category"], "Laboratorium")
        self.assertEqual(room["description"], "Mikroskopy elektronowe i optyczne dużej rozdzielczości")
        self.assertEqual(room["capacity"], 15)
        self.assertEqual(room["customNote"], "")
        self.assertEqual(room["status"], "free")
        self.assertFalse(room["is_break"])
        self.assertIsNone(room["active_session"])
        locked7 = self.client.get("/api/v1/rooms/7", headers=self.admin).json()
        self.assertEqual(locked7["name"], "7")
        self.assertEqual(locked7["capacity"], 0)
        self.assertEqual(locked7["description"], "")
        self.assertTrue(locked7["lock_status"])
        self.assertTrue(locked7["lock_info"])
        self.assertTrue(locked7["lock_layout"])


if __name__ == "__main__":
    unittest.main()
