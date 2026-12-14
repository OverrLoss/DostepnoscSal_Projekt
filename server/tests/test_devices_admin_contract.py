"""Testy kontraktowe zarządzania urządzeniami ESP przez administratora."""

import os
import sys
import tempfile
import unittest

_tmp_db = tempfile.NamedTemporaryFile(prefix="devices_admin_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

from server.sync_server import app, get_db_direct, init_db

DEVICE_NAME = "TEST-ESP-KONTRAKT"
PAIR_CODE_RE = r"^[2-9A-HJ-NP-Z]{6}$"


class TestAdminDevicesContract(unittest.TestCase):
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
                "DELETE FROM devices WHERE name LIKE ? OR name LIKE ?",
                (f"{DEVICE_NAME}%", "TEST-ESP-%"),
            )
            conn.execute(
                "UPDATE rooms SET device_id = NULL WHERE device_id IS NOT NULL AND device_id NOT IN (SELECT id FROM devices)"
            )
            conn.commit()
        finally:
            conn.close()
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass

    def _register(self, **overrides):
        payload = {"name": DEVICE_NAME, "room_id": "112", "device_type": "controller"}
        payload.update(overrides)
        return self.client.post("/api/v1/admin/devices", json=payload, headers=self.admin)

    def _create_device(self) -> dict:
        res = self._register()
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()

    def test_01_non_admin_cannot_manage_devices(self):
        res = self.client.post(
            "/api/v1/admin/devices",
            json={"name": "TEST-ESP-OP", "device_type": "controller"},
            headers=self.operator,
        )
        self.assertEqual(res.status_code, 403, res.text)
        self.assertEqual(self.client.get("/api/v1/admin/devices", headers=self.operator).status_code, 403)

    def test_02_register_list_and_resolve_device(self):
        created = self._create_device()
        self.assertRegex(created["pair_code"], PAIR_CODE_RE)
        self.assertEqual(len(created["token"]), 40)

        listed = self.client.get("/api/v1/admin/devices", headers=self.admin)
        self.assertEqual(listed.status_code, 200, listed.text)
        self.assertIn(created["device_id"], [dev["id"] for dev in listed.json()])

        fetched = self.client.get(f"/api/v1/admin/devices/{created['device_id']}", headers=self.admin)
        self.assertEqual(fetched.status_code, 200, fetched.text)
        self.assertEqual(fetched.json()["name"], DEVICE_NAME)
        self.assertEqual(fetched.json()["device_type"], "controller")

        resolved = self.client.post(
            "/api/v1/admin/devices/resolve",
            json={"code": created["pair_code"]},
            headers=self.admin,
        )
        self.assertEqual(resolved.status_code, 200, resolved.text)
        self.assertEqual(resolved.json()["id"], created["device_id"])

        audit = self.client.get(f"/api/v1/admin/devices/{created['device_id']}/audit", headers=self.admin)
        self.assertEqual(audit.status_code, 200, audit.text)
        self.assertIn("device_registered", [entry["action"] for entry in audit.json()])

    def test_03_validation_errors(self):
        bad_type = self._register(device_type="toaster")
        self.assertEqual(bad_type.status_code, 400, bad_type.text)
        bad_room = self._register(room_id="nie-ma-takiej-sali")
        self.assertEqual(bad_room.status_code, 400, bad_room.text)
        kiosk = self._register(name="TEST-ESP-KIOSK", room_id=None, device_type="kiosk")
        self.assertEqual(kiosk.status_code, 200, kiosk.text)
        bad_code = self.client.post(
            "/api/v1/admin/devices/resolve", json={"code": "ABCD"}, headers=self.admin
        )
        self.assertEqual(bad_code.status_code, 400, bad_code.text)
        unknown_code = self.client.post(
            "/api/v1/admin/devices/resolve", json={"code": "222222"}, headers=self.admin
        )
        self.assertEqual(unknown_code.status_code, 404, unknown_code.text)

    def test_04_rotate_token_and_pair_code(self):
        created = self._create_device()
        device_id = created["device_id"]

        token = self.client.post(f"/api/v1/admin/devices/{device_id}/rotate-token", headers=self.admin)
        self.assertEqual(token.status_code, 200, token.text)
        self.assertNotEqual(token.json()["token"], created["token"])
        self.assertEqual(len(token.json()["token"]), 40)

        code = self.client.post(f"/api/v1/admin/devices/{device_id}/rotate-pair-code", headers=self.admin)
        self.assertEqual(code.status_code, 200, code.text)
        self.assertRegex(code.json()["pair_code"], PAIR_CODE_RE)

        old_code_resolve = self.client.post(
            "/api/v1/admin/devices/resolve", json={"code": created["pair_code"]}, headers=self.admin
        )
        self.assertEqual(old_code_resolve.status_code, 404, old_code_resolve.text)

    def test_05_update_and_delete_device(self):
        created = self._create_device()
        device_id = created["device_id"]

        updated = self.client.patch(
            f"/api/v1/admin/devices/{device_id}",
            json={"name": f"{DEVICE_NAME}-Zmieniony", "room_id": None, "is_active": False},
            headers=self.admin,
        )
        self.assertEqual(updated.status_code, 200, updated.text)

        fetched = self.client.get(f"/api/v1/admin/devices/{device_id}", headers=self.admin).json()
        self.assertEqual(fetched["name"], f"{DEVICE_NAME}-Zmieniony")
        self.assertEqual(fetched["is_active"], 0)

        deleted = self.client.delete(f"/api/v1/admin/devices/{device_id}", headers=self.admin)
        self.assertEqual(deleted.status_code, 200, deleted.text)
        self.assertEqual(
            self.client.get(f"/api/v1/admin/devices/{device_id}", headers=self.admin).status_code, 404
        )
        repeated = self.client.delete(f"/api/v1/admin/devices/{device_id}", headers=self.admin)
        self.assertEqual(repeated.status_code, 404, repeated.text)

    def test_06_missing_device_returns_404(self):
        self.assertEqual(
            self.client.get("/api/v1/admin/devices/nie-ma-takiego", headers=self.admin).status_code, 404
        )
        self.assertEqual(
            self.client.post("/api/v1/admin/devices/nie-ma-takiego/rotate-token", headers=self.admin).status_code,
            404,
        )


if __name__ == "__main__":
    unittest.main()
