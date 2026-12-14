"""Testy kontraktowe wydarzeń dla oprowadzających (admin + publiczne)."""

import os
import sys
import tempfile
import unittest
from datetime import UTC, datetime, timedelta

_tmp_db = tempfile.NamedTemporaryFile(prefix="events_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.sync_server import app, get_db_direct, init_db

EVENT_TITLE_PREFIX = "test-wydarzenie"


class TestGuideEventsContract(unittest.TestCase):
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
            conn.execute("DELETE FROM guide_events WHERE title LIKE ?", (EVENT_TITLE_PREFIX + "%",))
            conn.commit()
        finally:
            conn.close()
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass

    def _starts_at(self, minutes: int = 30) -> str:
        return (datetime.now(UTC) + timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")

    def _create(self, room_id: str = "112", minutes: int = 30, title: str = f"{EVENT_TITLE_PREFIX} 1"):
        return self.client.post(
            "/api/v1/admin/events",
            json={"room_id": room_id, "title": title, "starts_at": self._starts_at(minutes), "duration_minutes": 15},
            headers=self.admin,
        )

    def test_01_anonymous_cannot_manage_events(self):
        res = self.client.post(
            "/api/v1/admin/events",
            json={"room_id": "112", "title": "x", "starts_at": self._starts_at()},
        )
        self.assertEqual(res.status_code, 401, res.text)

    def test_02_operator_cannot_manage_events(self):
        res = self.client.post(
            "/api/v1/admin/events",
            json={"room_id": "112", "title": "x", "starts_at": self._starts_at()},
            headers=self.operator,
        )
        self.assertEqual(res.status_code, 403, res.text)

    def test_03_create_and_list_event(self):
        created = self._create(title=f"{EVENT_TITLE_PREFIX} lista 1")
        self.assertEqual(created.status_code, 200, created.text)
        event_id = created.json()["id"]

        admin_list = self.client.get("/api/v1/admin/events", headers=self.admin)
        self.assertEqual(admin_list.status_code, 200, admin_list.text)
        titles = [event["title"] for event in admin_list.json()]
        self.assertIn(f"{EVENT_TITLE_PREFIX} lista 1", titles)

        public = self.client.get("/api/v1/public/events")
        self.assertEqual(public.status_code, 200, public.text)
        public_ids = [event["id"] for event in public.json()]
        self.assertIn(event_id, public_ids)

    def test_04_unknown_room_is_rejected(self):
        res = self._create(room_id="nie-ma-takiej-sali")
        self.assertEqual(res.status_code, 404, res.text)

    def test_05_invalid_dates_are_rejected(self):
        bad = self.client.post(
            "/api/v1/admin/events",
            json={"room_id": "112", "title": "x", "starts_at": "nie-data"},
            headers=self.admin,
        )
        self.assertEqual(bad.status_code, 400, bad.text)
        naive = self.client.post(
            "/api/v1/admin/events",
            json={"room_id": "112", "title": "x", "starts_at": "2030-01-01T10:00:00"},
            headers=self.admin,
        )
        self.assertEqual(naive.status_code, 400, naive.text)

    def test_06_delete_event_and_404_on_repeat(self):
        created = self._create(title=f"{EVENT_TITLE_PREFIX} do usunięcia")
        self.assertEqual(created.status_code, 200, created.text)
        event_id = created.json()["id"]

        deleted = self.client.delete(f"/api/v1/admin/events/{event_id}", headers=self.admin)
        self.assertEqual(deleted.status_code, 200, deleted.text)
        repeated = self.client.delete(f"/api/v1/admin/events/{event_id}", headers=self.admin)
        self.assertEqual(repeated.status_code, 404, repeated.text)

    def test_07_past_events_are_not_public(self):
        past_start = (datetime.now(UTC) - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
        created = self.client.post(
            "/api/v1/admin/events",
            json={"room_id": "112", "title": f"{EVENT_TITLE_PREFIX} przeszłe", "starts_at": past_start, "duration_minutes": 15},
            headers=self.admin,
        )
        self.assertEqual(created.status_code, 200, created.text)
        event_id = created.json()["id"]
        public = self.client.get("/api/v1/public/events").json()
        self.assertNotIn(event_id, [event["id"] for event in public])


if __name__ == "__main__":
    unittest.main()
