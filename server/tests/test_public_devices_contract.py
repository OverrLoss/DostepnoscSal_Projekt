"""Testy kontraktowe publicznej rejestracji wyświetlaczy (claim/kod)."""

import os
import sys
import tempfile
import unittest

_tmp_db = tempfile.NamedTemporaryFile(prefix="public_devices_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.sync_server import app, get_db_direct, init_db

CLIENT_ID = "test-kiosk-claim-0001"


class TestPublicDevicesContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)
        res = cls.client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        assert res.status_code == 200, res.text
        cls.admin = {"Authorization": f"Bearer {res.json()['access_token']}"}

    @classmethod
    def tearDownClass(cls):
        conn = get_db_direct()
        try:
            conn.execute("DELETE FROM devices WHERE client_id LIKE 'test-kiosk%'")
            conn.commit()
        finally:
            conn.close()
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass

    def _claim(self, client_id: str = CLIENT_ID, **overrides):
        payload = {"client_id": client_id, "device_type": "kiosk"}
        payload.update(overrides)
        return self.client.post("/api/v1/public/devices/claim", json=payload)

    def test_01_claim_is_idempotent(self):
        first = self._claim()
        self.assertEqual(first.status_code, 200, first.text)
        second = self._claim(name="Nowa nazwa TV")
        self.assertEqual(second.status_code, 200, second.text)
        self.assertEqual(second.json()["device_id"], first.json()["device_id"])
        self.assertEqual(second.json()["pair_code"], first.json()["pair_code"])

        code = self.client.get(f"/api/v1/public/devices/{CLIENT_ID}/code")
        self.assertEqual(code.status_code, 200, code.text)
        self.assertEqual(code.json()["pair_code"], first.json()["pair_code"])

    def test_02_claim_validation(self):
        self.assertEqual(self._claim(client_id="krotki").status_code, 422)
        self.assertEqual(self._claim(client_id="zly identyfikator").status_code, 422)
        self.assertEqual(self._claim(client_id="test-kiosk-inny-02", device_type="toaster").status_code, 400)
        too_long_name = self._claim(client_id="test-kiosk-inny-03", name="N" * 200)
        self.assertEqual(too_long_name.status_code, 422, too_long_name.text)

    def test_03_code_for_unknown_client_is_404(self):
        res = self.client.get("/api/v1/public/devices/nie-ma-takiego-kioska/code")
        self.assertEqual(res.status_code, 404, res.text)

    def test_04_rotated_code_is_visible_publicly(self):
        claimed = self._claim()
        device_id = claimed.json()["device_id"]
        created = self.client.get(f"/api/v1/public/devices/{CLIENT_ID}/code").json()["pair_code"]

        rotated = self.client.post(f"/api/v1/admin/devices/{device_id}/rotate-pair-code", headers=self.admin)
        self.assertEqual(rotated.status_code, 200, rotated.text)
        refreshed = self.client.get(f"/api/v1/public/devices/{CLIENT_ID}/code")
        self.assertEqual(refreshed.status_code, 200, refreshed.text)
        self.assertNotEqual(refreshed.json()["pair_code"], created)

    def test_05_resolve_claimed_code(self):
        claimed = self._claim()
        resolved = self.client.post(
            "/api/v1/admin/devices/resolve",
            json={"code": claimed.json()["pair_code"]},
            headers=self.admin,
        )
        self.assertEqual(resolved.status_code, 200, resolved.text)
        self.assertEqual(resolved.json()["id"], claimed.json()["device_id"])

    def test_06_deleted_display_can_claim_again(self):
        claimed = self._claim()
        device_id = claimed.json()["device_id"]
        deleted = self.client.delete(f"/api/v1/admin/devices/{device_id}", headers=self.admin)
        self.assertEqual(deleted.status_code, 200, deleted.text)

        self.assertEqual(
            self.client.get(f"/api/v1/public/devices/{CLIENT_ID}/code").status_code, 404
        )
        reclaimed = self._claim()
        self.assertEqual(reclaimed.status_code, 200, reclaimed.text)
        self.assertNotEqual(reclaimed.json()["device_id"], device_id)


if __name__ == "__main__":
    unittest.main()
