"""Testy nagłówków bezpieczeństwa, kompresji i CORS."""

import os
import sys
import tempfile
import unittest

_tmp_db = tempfile.NamedTemporaryFile(prefix="headers_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.sync_server import app, get_db_direct, init_db


class TestHttpHeadersContract(unittest.TestCase):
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

    def test_01_security_headers_are_present(self):
        res = self.client.get("/api/v1/health")
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.headers.get("x-content-type-options"), "nosniff")
        self.assertEqual(res.headers.get("x-frame-options"), "DENY")
        self.assertEqual(res.headers.get("referrer-policy"), "no-referrer")
        self.assertIn("geolocation=()", res.headers.get("permissions-policy", ""))

    def test_02_hsts_only_for_https(self):
        plain = self.client.get("/api/v1/health")
        self.assertNotIn("strict-transport-security", plain.headers)
        secure = self.client.get("/api/v1/health", headers={"X-Forwarded-Proto": "https"})
        self.assertIn("max-age=31536000", secure.headers.get("strict-transport-security", ""))

    def test_03_cors_only_allows_configured_origins(self):
        res = self.client.get("/api/v1/health", headers={"Origin": "https://przyklad.example"})
        self.assertIsNone(res.headers.get("access-control-allow-origin"))
        allowed = self.client.get("/api/v1/health", headers={"Origin": "https://sale.pwojtaszek.5g.in"})
        self.assertEqual(allowed.headers.get("access-control-allow-origin"), "https://sale.pwojtaszek.5g.in")
        self.assertNotIn("access-control-allow-credentials", allowed.headers)

    def test_04_large_responses_are_compressed(self):
        res = self.client.get("/api/v1/public/rooms", headers={"Accept-Encoding": "gzip"})
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.headers.get("content-encoding"), "gzip")


if __name__ == "__main__":
    unittest.main()
