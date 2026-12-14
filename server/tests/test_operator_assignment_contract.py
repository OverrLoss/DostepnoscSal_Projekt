"""Testy spójności przypisania operatora sali (rooms.operator_id vs users.room_id)."""

import os
import sys
import tempfile
import unittest

_tmp_db = tempfile.NamedTemporaryFile(prefix="operator_sync_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.sync_server import app, get_db_direct, init_db

ROOM = "TEST-OPER-ROOM"
OPER_A = "test_oper_a"
OPER_B = "test_oper_b"
PASSWORD = "haslo-operator-1"


class TestOperatorAssignmentContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)
        res = cls.client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        assert res.status_code == 200, res.text
        cls.admin = {"Authorization": f"Bearer {res.json()['access_token']}"}

        created_room = cls.client.post(
            "/api/v1/admin/rooms",
            json={"id": ROOM, "name": "Sala operatora", "floor": "Parter"},
            headers=cls.admin,
        )
        assert created_room.status_code == 200, created_room.text

        cls.users = {}
        for username in (OPER_A, OPER_B):
            created = cls.client.post(
                "/api/v1/admin/users",
                json={
                    "username": username,
                    "password": PASSWORD,
                    "display_name": username,
                    "role": "operator",
                },
                headers=cls.admin,
            )
            assert created.status_code == 200, created.text
            cls.users[username] = created.json()["id"]

    @classmethod
    def tearDownClass(cls):
        cls.client.post(f"/api/v1/rooms/{ROOM}/status", json={"status": "free"}, headers=cls.admin)
        cls.client.delete(f"/api/v1/admin/rooms/{ROOM}", headers=cls.admin)
        conn = get_db_direct()
        try:
            conn.execute("DELETE FROM auth_tokens WHERE user_id IN (SELECT id FROM users WHERE username LIKE 'test_oper%')")
            conn.execute("DELETE FROM users WHERE username LIKE 'test_oper%'")
            conn.execute("DELETE FROM rooms WHERE id LIKE 'TEST-OPER-%'")
            conn.commit()
        finally:
            conn.close()
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass

    def _operator_headers(self, username: str) -> dict:
        login = self.client.post("/api/v1/auth/login", json={"username": username, "password": PASSWORD})
        self.assertEqual(login.status_code, 200, login.text)
        return {"Authorization": f"Bearer {login.json()['access_token']}"}

    def _user_room(self, user_id: str):
        users = self.client.get("/api/v1/admin/users", headers=self.admin).json()
        return next(user for user in users if user["id"] == user_id)["room_id"]

    def _set_operator(self, operator_id):
        return self.client.patch(
            f"/api/v1/admin/rooms/{ROOM}", json={"operator_id": operator_id}, headers=self.admin
        )

    def test_01_assign_operator_updates_both_sides(self):
        assigned = self._set_operator(self.users[OPER_A])
        self.assertEqual(assigned.status_code, 200, assigned.text)
        self.assertEqual(self._user_room(self.users[OPER_A]), ROOM)

        room = self.client.get(f"/api/v1/rooms/{ROOM}", headers=self.admin).json()
        self.assertEqual(room["operator_id"], self.users[OPER_A])

        oper_a = self._operator_headers(OPER_A)
        change = self.client.post(f"/api/v1/rooms/{ROOM}/status", json={"status": "occupied"}, headers=oper_a)
        self.assertEqual(change.status_code, 200, change.text)
        self.client.post(f"/api/v1/rooms/{ROOM}/status", json={"status": "free"}, headers=oper_a)

    def test_02_reassign_detaches_previous_operator(self):
        self._set_operator(self.users[OPER_A])
        reassigned = self._set_operator(self.users[OPER_B])
        self.assertEqual(reassigned.status_code, 200, reassigned.text)

        self.assertIsNone(self._user_room(self.users[OPER_A]))
        self.assertEqual(self._user_room(self.users[OPER_B]), ROOM)

        oper_a = self._operator_headers(OPER_A)
        oper_b = self._operator_headers(OPER_B)
        denied = self.client.post(f"/api/v1/rooms/{ROOM}/status", json={"status": "occupied"}, headers=oper_a)
        self.assertEqual(denied.status_code, 403, denied.text)
        allowed = self.client.post(f"/api/v1/rooms/{ROOM}/status", json={"status": "occupied"}, headers=oper_b)
        self.assertEqual(allowed.status_code, 200, allowed.text)
        self.client.post(f"/api/v1/rooms/{ROOM}/status", json={"status": "free"}, headers=oper_b)

    def test_03_clear_operator_detaches_user(self):
        self._set_operator(self.users[OPER_B])
        cleared = self._set_operator(None)
        self.assertEqual(cleared.status_code, 200, cleared.text)
        self.assertIsNone(self._user_room(self.users[OPER_B]))
        room = self.client.get(f"/api/v1/rooms/{ROOM}", headers=self.admin).json()
        self.assertIsNone(room["operator_id"])

    def test_04_invalid_operator_is_rejected(self):
        invalid = self._set_operator("nie-ma-takiego-operatora")
        self.assertEqual(invalid.status_code, 400, invalid.text)
        self.assertEqual(invalid.json()["error"]["code"], "VALIDATION_ERROR")

        admin_role = self.client.get("/api/v1/admin/users", headers=self.admin).json()
        admin_user_id = next(user["id"] for user in admin_role if user["role"] == "admin")
        wrong_role = self._set_operator(admin_user_id)
        self.assertEqual(wrong_role.status_code, 400, wrong_role.text)


if __name__ == "__main__":
    unittest.main()
