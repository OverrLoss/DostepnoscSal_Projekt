"""Testy kontraktowe endpointów firmware (wersje i pobieranie plików)."""

import os
import sys
import tempfile
import unittest
from unittest.mock import patch

_tmp_db = tempfile.NamedTemporaryFile(prefix="firmware_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.core.metrics import metrics
from server.sync_server import app, init_db


class TestFirmwareContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass

    def test_01_esp32_version_payload(self):
        res = self.client.get("/api/v1/firmware/version", params={"chip": "esp32"})
        self.assertEqual(res.status_code, 200, res.text)
        data = res.json()
        self.assertEqual(data["chip"], "esp32")
        self.assertEqual(data["version"], "1.3.9")
        self.assertIsInstance(data["has_update"], bool)
        self.assertIn("chip=esp32", data["firmware_url"])
        self.assertIn("v=139", data["firmware_url"])
        self.assertTrue(data["release_notes"])
        self.assertEqual(res.headers.get("cache-control"), "no-cache, no-store, must-revalidate")

    def test_02_esp8266_alias_names(self):
        by_alias = self.client.get("/api/v1/firmware/version", params={"chip": "wemos"})
        self.assertEqual(by_alias.status_code, 200, by_alias.text)
        self.assertEqual(by_alias.json()["chip"], "esp8266")
        self.assertEqual(by_alias.json()["version"], "1.3.11")
        self.assertIn("v=1311", by_alias.json()["firmware_url"])

        dedicated = self.client.get("/api/v1/esp8266-version")
        self.assertEqual(dedicated.status_code, 200, dedicated.text)
        self.assertEqual(dedicated.json()["chip"], "esp8266")

    def test_03_cyd_version_matches_esp32(self):
        version = self.client.get("/api/v1/firmware/version", params={"chip": "esp32"}).json()
        cyd = self.client.get("/api/v1/cyd-version")
        self.assertEqual(cyd.status_code, 200, cyd.text)
        self.assertEqual(cyd.json()["version"], version["version"])

    def test_04_download_missing_file_returns_404(self):
        with patch("server.routes.system._get_firmware_file", return_value="/tmp/nie-ma-takiego-firmware.bin"):
            res = self.client.get("/api/v1/firmware/download", params={"chip": "esp32"})
        self.assertEqual(res.status_code, 404, res.text)

    def test_05_download_existing_file_and_count_metrics(self):
        with tempfile.NamedTemporaryFile(prefix="fw_", suffix=".bin", delete=False) as fw:
            fw.write(b"\x01\x02\x03firmware")
            fw_path = fw.name
        try:
            before = metrics.snapshot()["firmware_downloads"]
            with patch("server.routes.system._get_firmware_file", return_value=fw_path) as get_file:
                res = self.client.get("/api/v1/cyd-firmware.bin")
            get_file.assert_called_once_with("esp32")
            self.assertEqual(res.status_code, 200, res.text)
            self.assertEqual(res.headers.get("content-type"), "application/octet-stream")
            self.assertEqual(res.content, b"\x01\x02\x03firmware")
            after = metrics.snapshot()["firmware_downloads"]
            self.assertEqual(after, before + 1)
        finally:
            os.unlink(fw_path)

    def test_06_esp8266_alias_defaults_to_esp8266(self):
        with tempfile.NamedTemporaryFile(prefix="fw8266_", suffix=".bin", delete=False) as fw:
            fw.write(b"esp8266")
            fw_path = fw.name
        try:
            with patch("server.routes.system._get_firmware_file", return_value=fw_path) as get_file:
                res = self.client.get("/api/v1/esp8266-firmware.bin")
                self.assertEqual(res.status_code, 200, res.text)
                get_file.assert_called_once_with("esp8266")
                get_file.reset_mock()
                res = self.client.get("/api/v1/esp8266-firmware.bin", params={"chip": "esp32"})
                self.assertEqual(res.status_code, 200, res.text)
                get_file.assert_called_once_with("esp32")
        finally:
            os.unlink(fw_path)


if __name__ == "__main__":
    unittest.main()
