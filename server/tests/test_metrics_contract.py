"""Testy kontraktowe metryk ruchu w /api/service-info."""

import os
import sys
import tempfile
import unittest

_tmp_db = tempfile.NamedTemporaryFile(prefix="metrics_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.core.metrics import TrafficMetrics
from server.sync_server import app, get_db_direct, init_db


class TestMetricsContract(unittest.TestCase):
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

    def _traffic(self):
        res = self.client.get("/api/service-info")
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()["traffic_metrics"]

    def test_01_request_counters_grow(self):
        before = self._traffic()["total_requests"]
        self.client.get("/api/v1/public/rooms")
        self.client.get("/api/v1/public/rooms")
        after = self._traffic()
        self.assertGreaterEqual(after["total_requests"], before + 2)
        self.assertGreater(after["requests_2xx"], 0)
        self.assertGreaterEqual(after["avg_response_ms"], 0)
        self.assertGreaterEqual(after["max_response_ms"], after["avg_response_ms"])
        self.assertIsInstance(after["active_websockets"], int)

    def test_02_client_errors_are_counted(self):
        before = self._traffic()["requests_4xx"]
        res = self.client.get("/api/v1/public/rooms/nieistniejaca-sala-999")
        self.assertEqual(res.status_code, 404)
        after = self._traffic()["requests_4xx"]
        self.assertGreaterEqual(after, before + 1)

    def test_03_service_info_hides_database_path(self):
        data = self.client.get("/api/service-info").json()
        self.assertNotIn("path", data["database"])
        self.assertIn("file", data["database"])

    def test_04_metrics_class_counts_downloads_and_statuses(self):
        local = TrafficMetrics()
        local.record_request(200, 10.0)
        local.record_request(404, 20.0)
        local.record_request(500, 30.0)
        local.record_download("apk")
        local.record_download("firmware")
        snapshot = local.snapshot()
        self.assertEqual(snapshot["total_requests"], 3)
        self.assertEqual(snapshot["requests_2xx"], 1)
        self.assertEqual(snapshot["requests_4xx"], 1)
        self.assertEqual(snapshot["requests_5xx"], 1)
        self.assertEqual(snapshot["file_downloads"], 2)
        self.assertEqual(snapshot["apk_downloads"], 1)
        self.assertEqual(snapshot["firmware_downloads"], 1)
        self.assertEqual(snapshot["avg_response_ms"], 20.0)
        self.assertEqual(snapshot["max_response_ms"], 30.0)


if __name__ == "__main__":
    unittest.main()
