"""Testy kontraktu przydziału sal dla oprowadzających (issue #4)."""

import os
import sys
import tempfile
import unittest

_tmp = tempfile.NamedTemporaryFile(prefix="guide_test_", suffix=".db", delete=False)
_tmp.close()
os.environ["DB_PATH"] = _tmp.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient  # noqa: E402
from sync_server import app, init_db, get_db_direct  # noqa: E402


class TestGuideContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)
        res = cls.client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        assert res.status_code == 200, res.text
        cls.admin_headers = {"Authorization": f"Bearer {res.json()['access_token']}"}

        cls.guides = []
        for name in ("guide_a", "guide_b"):
            res = cls.client.post(
                "/api/v1/admin/users",
                json={
                    "username": name,
                    "password": "guide123",
                    "display_name": name,
                    "role": "guide",
                    "room_id": None,
                },
                headers=cls.admin_headers,
            )
            assert res.status_code == 200, res.text
            cls.guides.append(res.json()["id"])

        cls.guide_headers = []
        for name in ("guide_a", "guide_b"):
            res = cls.client.post(
                "/api/v1/auth/login", json={"username": name, "password": "guide123"}
            )
            assert res.status_code == 200, res.text
            cls.guide_headers.append({"Authorization": f"Bearer {res.json()['access_token']}"})

    @classmethod
    def tearDownClass(cls):
        conn = get_db_direct()
        conn.close()
        try:
            os.unlink(_tmp.name)
        except OSError:
            pass

    def _set_feature(self, enabled: bool):
        res = self.client.patch(
            "/api/v1/admin/settings",
            json={"guide_assignments_enabled": enabled},
            headers=self.admin_headers,
        )
        self.assertEqual(res.status_code, 200)

    def test_01_feature_can_be_disabled_by_admin(self):
        self._set_feature(False)
        res = self.client.get("/api/v1/guide/me", headers=self.guide_headers[0])
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json()["error"]["code"], "FEATURE_DISABLED")
        self._set_feature(True)

    def test_02_assign_is_idempotent(self):
        self.client.post("/api/v1/guide/release", headers=self.guide_headers[0])
        first = self.client.post("/api/v1/guide/assign", headers=self.guide_headers[0])
        self.assertEqual(first.status_code, 200)
        self.assertTrue(first.json()["created"])
        room_id = first.json()["assignment"]["room"]["id"]

        second = self.client.post("/api/v1/guide/assign", headers=self.guide_headers[0])
        self.assertEqual(second.status_code, 200)
        self.assertFalse(second.json()["created"])
        self.assertEqual(second.json()["assignment"]["room"]["id"], room_id)
        self.assertEqual(second.json()["assignment"]["session"]["guide_id"], self.guides[0])

    def test_03_two_guides_never_get_same_room(self):
        self.client.post("/api/v1/guide/release", headers=self.guide_headers[0])
        self.client.post("/api/v1/guide/release", headers=self.guide_headers[1])
        a = self.client.post("/api/v1/guide/assign", headers=self.guide_headers[0]).json()
        b = self.client.post("/api/v1/guide/assign", headers=self.guide_headers[1]).json()
        self.assertNotEqual(a["assignment"]["room"]["id"], b["assignment"]["room"]["id"])

    def test_04_next_changes_room(self):
        before = self.client.get("/api/v1/guide/me", headers=self.guide_headers[0]).json()
        old_room = before["assignment"]["room"]["id"]
        res = self.client.post("/api/v1/guide/next", headers=self.guide_headers[0])
        self.assertEqual(res.status_code, 200)
        self.assertNotEqual(res.json()["assignment"]["room"]["id"], old_room)

    def test_05_guest_cannot_release_guide_session(self):
        assigned = self.client.get("/api/v1/guide/me", headers=self.guide_headers[0]).json()
        room_id = assigned["assignment"]["room"]["id"]
        res = self.client.patch(
            f"/api/v1/rooms/{room_id}/status",
            json={"status": "free"},
            headers={},
        )
        self.assertEqual(res.status_code, 403)

    def test_06_admin_can_release_and_guides_list_works(self):
        guides = self.client.get("/api/v1/admin/guides", headers=self.admin_headers)
        self.assertEqual(guides.status_code, 200)
        self.assertEqual(len(guides.json()), 2)

        before = self.client.get("/api/v1/guide/me", headers=self.guide_headers[0]).json()
        if before["assignment"]:
            res = self.client.post(
                f"/api/v1/admin/guides/{self.guides[0]}/release",
                headers=self.admin_headers,
            )
            self.assertEqual(res.status_code, 200)
        after = self.client.get("/api/v1/guide/me", headers=self.guide_headers[0]).json()
        self.assertIsNone(after["assignment"])

    def test_07_release_frees_room(self):
        res = self.client.post("/api/v1/guide/release", headers=self.guide_headers[1])
        self.assertEqual(res.status_code, 200)
        after = self.client.get("/api/v1/guide/me", headers=self.guide_headers[1]).json()
        self.assertIsNone(after["assignment"])

    def test_08_tabbed_login_mode_and_role_login(self):
        config = self.client.get("/api/v1/public/login-config").json()
        self.assertEqual(config["login_mode"], "classic")

        res = self.client.patch(
            "/api/v1/admin/settings",
            json={"login_mode": "tabbed"},
            headers=self.admin_headers,
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.client.get("/api/v1/public/login-config").json()["login_mode"], "tabbed")

        bad = self.client.post(
            "/api/v1/auth/role-login",
            json={"mode": "guide", "password": "wrong"},
        )
        self.assertEqual(bad.status_code, 401)

        first = self.client.post(
            "/api/v1/auth/role-login",
            json={"mode": "guide", "password": "guide123"},
        )
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["user"]["role"], "guide")
        self.assertTrue(first.json()["user"]["display_name"].startswith("Oprowadzający "))

        reused = self.client.post(
            "/api/v1/auth/role-login",
            json={"mode": "guide", "password": "guide123", "user_id": first.json()["user"]["id"]},
        )
        self.assertEqual(reused.status_code, 200)
        self.assertEqual(reused.json()["user"]["id"], first.json()["user"]["id"])

        room_id = self.client.get("/api/v1/public/rooms").json()[0]["id"]
        operator = self.client.post(
            "/api/v1/auth/role-login",
            json={"mode": "operator", "password": "operator123", "room_id": room_id},
        )
        self.assertEqual(operator.status_code, 200)
        self.assertEqual(operator.json()["user"]["role"], "operator")
        self.assertEqual(operator.json()["user"]["room_id"], room_id)

        self.client.patch(
            "/api/v1/admin/settings",
            json={"login_mode": "classic"},
            headers=self.admin_headers,
        )


if __name__ == "__main__":
    unittest.main()
