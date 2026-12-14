"""Testy kontraktowe zarządzania użytkownikami przez administratora."""

import os
import sys
import tempfile
import unittest

_tmp_db = tempfile.NamedTemporaryFile(prefix="users_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.sync_server import app, get_db_direct, init_db

TEST_USER = "test_contract_user"
TEST_PASSWORD = "haslo-testowe-1"


class TestAdminUsersContract(unittest.TestCase):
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

    @classmethod
    def tearDownClass(cls):
        conn = get_db_direct()
        try:
            conn.execute(
                "DELETE FROM auth_tokens WHERE user_id IN (SELECT id FROM users WHERE username LIKE 'test_contract%')"
            )
            conn.execute("DELETE FROM users WHERE username LIKE 'test_contract%'")
            conn.commit()
        finally:
            conn.close()
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass

    def _create(self, **overrides):
        payload = {
            "username": TEST_USER,
            "password": TEST_PASSWORD,
            "display_name": "Test Contract",
            "role": "guide",
        }
        payload.update(overrides)
        return self.client.post("/api/v1/admin/users", json=payload, headers=self.admin)

    def test_01_list_users_hides_password_hashes(self):
        res = self.client.get("/api/v1/admin/users", headers=self.admin)
        self.assertEqual(res.status_code, 200, res.text)
        users = res.json()
        self.assertTrue(users)
        self.assertNotIn("password_hash", users[0])

    def test_02_non_admin_cannot_manage_users(self):
        self.assertEqual(self.client.get("/api/v1/admin/users", headers=self.operator).status_code, 403)
        res = self.client.post(
            "/api/v1/admin/users",
            json={"username": "x_test", "password": "haslo-testowe", "display_name": "X", "role": "guide"},
            headers=self.operator,
        )
        self.assertEqual(res.status_code, 403, res.text)

    def test_03_create_user_and_login(self):
        res = self._create()
        self.assertEqual(res.status_code, 200, res.text)
        user_id = res.json()["id"]

        login = self.client.post("/api/v1/auth/login", json={"username": TEST_USER, "password": TEST_PASSWORD})
        self.assertEqual(login.status_code, 200, login.text)

        listed = self.client.get("/api/v1/admin/users", headers=self.admin).json()
        self.assertIn(user_id, [user["id"] for user in listed])

    def test_04_validation_rejects_bad_payloads(self):
        short_password = self._create(username="test_contract_short", password="1234567")
        self.assertEqual(short_password.status_code, 422, short_password.text)
        bad_role = self._create(username="test_contract_role", role="hacker")
        self.assertEqual(bad_role.status_code, 422, bad_role.text)
        bad_username = self._create(username="zła nazwa!")
        self.assertEqual(bad_username.status_code, 422, bad_username.text)
        duplicate = self._create(username="admin")
        self.assertEqual(duplicate.status_code, 409, duplicate.text)

    def test_05_update_display_name_and_role(self):
        created = self._create(username=f"{TEST_USER}_update")
        self.assertEqual(created.status_code, 200, created.text)
        user_id = created.json()["id"]

        updated = self.client.patch(
            f"/api/v1/admin/users/{user_id}",
            json={"display_name": "Nowa Nazwa", "role": "operator", "room_id": "112"},
            headers=self.admin,
        )
        self.assertEqual(updated.status_code, 200, updated.text)

        users = self.client.get("/api/v1/admin/users", headers=self.admin).json()
        row = next(user for user in users if user["id"] == user_id)
        self.assertEqual(row["display_name"], "Nowa Nazwa")
        self.assertEqual(row["role"], "operator")
        self.assertEqual(row["room_id"], "112")

    def test_06_password_reset(self):
        created = self._create(username=f"{TEST_USER}_reset")
        self.assertEqual(created.status_code, 200, created.text)
        user_id = created.json()["id"]

        short = self.client.post(
            f"/api/v1/admin/users/{user_id}/password-reset",
            json={"new_password": "krotkie"},
            headers=self.admin,
        )
        self.assertEqual(short.status_code, 400, short.text)

        reset = self.client.post(
            f"/api/v1/admin/users/{user_id}/password-reset",
            json={"new_password": "nowe-haslo-123"},
            headers=self.admin,
        )
        self.assertEqual(reset.status_code, 200, reset.text)

        old_login = self.client.post(
            "/api/v1/auth/login", json={"username": f"{TEST_USER}_reset", "password": TEST_PASSWORD}
        )
        self.assertEqual(old_login.status_code, 401, old_login.text)
        new_login = self.client.post(
            "/api/v1/auth/login", json={"username": f"{TEST_USER}_reset", "password": "nowe-haslo-123"}
        )
        self.assertEqual(new_login.status_code, 200, new_login.text)

    def test_07_update_missing_user_returns_404(self):
        res = self.client.patch(
            "/api/v1/admin/users/nie-ma-takiego",
            json={"display_name": "X"},
            headers=self.admin,
        )
        self.assertEqual(res.status_code, 404, res.text)


if __name__ == "__main__":
    unittest.main()
