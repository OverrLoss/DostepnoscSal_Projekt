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
        first = self.client.post("/api/v1/guide/assign", json={"group_size": 10}, headers=self.guide_headers[0])
        self.assertEqual(first.status_code, 200)
        self.assertTrue(first.json()["created"])
        room_id = first.json()["assignment"]["room"]["id"]

        second = self.client.post("/api/v1/guide/assign", json={"group_size": 10}, headers=self.guide_headers[0])
        self.assertEqual(second.status_code, 200)
        self.assertFalse(second.json()["created"])
        self.assertEqual(second.json()["assignment"]["room"]["id"], room_id)
        self.assertEqual(second.json()["assignment"]["session"]["guide_id"], self.guides[0])

    def test_03_two_guides_never_get_same_room(self):
        self.client.post("/api/v1/guide/release", headers=self.guide_headers[0])
        self.client.post("/api/v1/guide/release", headers=self.guide_headers[1])
        a = self.client.post("/api/v1/guide/assign", json={"group_size": 10}, headers=self.guide_headers[0]).json()
        b = self.client.post("/api/v1/guide/assign", json={"group_size": 10}, headers=self.guide_headers[1]).json()
        self.assertNotEqual(a["assignment"]["room"]["id"], b["assignment"]["room"]["id"])

    def test_04_next_changes_room(self):
        before = self.client.get("/api/v1/guide/me", headers=self.guide_headers[0]).json()
        old_room = before["assignment"]["room"]["id"]
        res = self.client.post("/api/v1/guide/next", json={"group_size": 10}, headers=self.guide_headers[0])
        self.assertEqual(res.status_code, 200)
        self.assertNotEqual(res.json()["assignment"]["room"]["id"], old_room)

    def test_05_guest_cannot_release_guide_session(self):
        assigned = self.client.get("/api/v1/guide/me", headers=self.guide_headers[0]).json()
        room_id = assigned["assignment"]["room"]["id"]
        res = self.client.patch(
            "/api/v1/rooms/Aula%20111/status",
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

    def _release_all(self):
        for headers in self.guide_headers:
            self.client.post("/api/v1/guide/release", headers=headers)

    def test_09_group_size_is_recorded_and_capacity_shared(self):
        self._release_all()
        a = self.client.post(
            "/api/v1/guide/assign",
            json={"group_size": 10},
            headers=self.guide_headers[0],
        ).json()
        room_id = a["assignment"]["room"]["id"]
        self.assertEqual(a["assignment"]["session"]["group_size"], 10)

        res = self.client.patch(
            f"/api/v1/admin/rooms/{room_id}",
            json={"capacity": 40},
            headers=self.admin_headers,
        )
        self.assertEqual(res.status_code, 200)

        now = __import__("datetime").datetime.now(__import__("datetime").timezone.utc)
        start = (now - __import__("datetime").timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        event = self.client.post(
            "/api/v1/admin/events",
            json={"room_id": room_id, "title": "Wymuszenie testu", "starts_at": start, "duration_minutes": 30},
            headers=self.admin_headers,
        )
        self.assertEqual(event.status_code, 200)

        b = self.client.post(
            "/api/v1/guide/assign",
            json={"group_size": 20},
            headers=self.guide_headers[1],
        ).json()
        self.assertEqual(b["assignment"]["room"]["id"], room_id)
        self.assertEqual(b["assignment"]["session"]["group_size"], 20)

        rooms = self.client.get("/api/v1/public/rooms").json()
        self.assertEqual(next(r for r in rooms if r["id"] == room_id)["status"], "occupied")
        self.client.delete(f"/api/v1/admin/events/{event.json()['id']}", headers=self.admin_headers)
        self._release_all()

    def test_10_event_overrides_room_choice(self):
        self._release_all()
        now = __import__("datetime").datetime.now(__import__("datetime").timezone.utc)
        start = (now - __import__("datetime").timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        event = self.client.post(
            "/api/v1/admin/events",
            json={"room_id": "Aula 111", "title": "Powitanie", "starts_at": start, "duration_minutes": 30},
            headers=self.admin_headers,
        )
        self.assertEqual(event.status_code, 200)

        assignment = self.client.post(
            "/api/v1/guide/assign",
            json={"group_size": 10},
            headers=self.guide_headers[0],
        ).json()
        self.assertEqual(assignment["assignment"]["room"]["id"], "Aula 111")

        events = self.client.get("/api/v1/public/events").json()
        self.assertTrue(any(e["title"] == "Powitanie" for e in events))
        self.client.delete(f"/api/v1/admin/events/{event.json()['id']}", headers=self.admin_headers)
        self._release_all()

    def test_11_manual_occupancy_blocks_guides(self):
        self._release_all()
        room_id = "Aula 111"
        self.client.patch(
            "/api/v1/rooms/Aula%20111/status",
            json={"status": "occupied"},
            headers=self.admin_headers,
        )
        assignment = self.client.post(
            "/api/v1/guide/assign",
            json={"group_size": 5},
            headers=self.guide_headers[0],
        ).json()
        self.assertNotEqual(assignment["assignment"]["room"]["id"], room_id)
        self.client.patch(
            "/api/v1/rooms/Aula%20111/status",
            json={"status": "free"},
            headers=self.admin_headers,
        )
        self._release_all()


    def test_12_locked_rooms_are_seeded(self):
        conn = get_db_direct()
        ids = [str(i) for i in range(1, 8)] + ["Portiernia", "Kafeteria"] + \
              [str(i) for i in range(24, 33)] + [str(i) for i in range(18, 21)] + \
              ["123", "124", "125", "109", "107"]
        marks = ",".join("?" for _ in ids)
        rows = conn.execute(
            f"SELECT id, lock_status, lock_info, lock_layout FROM rooms WHERE id IN ({marks})", ids
        ).fetchall()
        conn.close()
        self.assertEqual(len(rows), len(ids))
        for row in rows:
            self.assertEqual(row[1], 1, row[0])
            self.assertEqual(row[2], 1, row[0])
            self.assertEqual(row[3], 1, row[0])


if __name__ == "__main__":
    unittest.main()
