"""Testy wymuszenia odświeżenia aplikacji bez zmiany wersji."""

import os
import sys
import tempfile
import unittest

_tmp = tempfile.NamedTemporaryFile(prefix="refresh_test_", suffix=".db", delete=False)
_tmp.close()
os.environ["DB_PATH"] = _tmp.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient  # noqa: E402
from sync_server import app, init_db, get_db_direct  # noqa: E402


class TestAppRefreshContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)
        res = cls.client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        assert res.status_code == 200, res.text
        cls.admin_headers = {"Authorization": f"Bearer {res.json()['access_token']}"}

    @classmethod
    def tearDownClass(cls):
        conn = get_db_direct()
        conn.close()
        try:
            os.unlink(_tmp.name)
        except OSError:
            pass

    def test_01_public_endpoint_starts_at_zero(self):
        data = self.client.get("/api/v1/public/app-refresh").json()
        self.assertEqual(data["token"], 0)

    def test_02_non_admin_cannot_force(self):
        res = self.client.post("/api/v1/admin/app/force-refresh", json={"message": "X"})
        self.assertEqual(res.status_code, 401)

    def test_03_admin_forces_refresh_and_token_increases(self):
        first = self.client.post(
            "/api/v1/admin/app/force-refresh",
            json={"message": "  Nowa wersja danych  "},
            headers=self.admin_headers,
        )
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["token"], 1)
        self.assertEqual(first.json()["message"], "Nowa wersja danych")

        public = self.client.get("/api/v1/public/app-refresh").json()
        self.assertEqual(public["token"], 1)
        self.assertEqual(public["message"], "Nowa wersja danych")

        second = self.client.post(
            "/api/v1/admin/app/force-refresh",
            json={},
            headers=self.admin_headers,
        )
        self.assertEqual(second.json()["token"], 2)
        self.assertTrue(second.json()["message"])


if __name__ == "__main__":
    unittest.main()
