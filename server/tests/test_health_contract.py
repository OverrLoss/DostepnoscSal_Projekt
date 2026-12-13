"""Testy kontraktowe health: endpoint musi sprawdzać bazę danych."""

import os
import sqlite3
import sys
import tempfile
import unittest

_tmp_db = tempfile.NamedTemporaryFile(prefix="health_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.db.database import get_db
from server.sync_server import app, get_db_direct, init_db


class TestHealthContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        conn = get_db_direct()
        conn.close()
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass

    def tearDown(self):
        app.dependency_overrides.pop(get_db, None)

    def test_01_health_reports_database_ok(self):
        res = self.client.get("/api/v1/health")
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertEqual(body["status"], "ok")
        self.assertTrue(body["database"]["ok"])

    def test_02_health_returns_503_when_database_is_broken(self):
        def broken_db():
            conn = sqlite3.connect(":memory:")
            conn.close()
            yield conn

        app.dependency_overrides[get_db] = broken_db
        res = self.client.get("/api/v1/health")
        self.assertEqual(res.status_code, 503, res.text)
        body = res.json()
        self.assertEqual(body["status"], "degraded")
        self.assertFalse(body["database"]["ok"])


if __name__ == "__main__":
    unittest.main()
