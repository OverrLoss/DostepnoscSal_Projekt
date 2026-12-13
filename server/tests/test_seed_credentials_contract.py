"""Testy regresyjne domyślnych poświadczeń: brak demo-tokenów i hasło z env."""

import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = Path(__file__).resolve().parents[2]
from server.core.utils import hash_password, verify_password


class TestSeedCredentials(unittest.TestCase):
    def test_01_no_hardcoded_demo_tokens_in_sources(self):
        for relative in ("server/db/migrations.py", "esp32_cyd/esp32_cyd.ino", "esp8266_d1mini/esp8266_d1mini.ino"):
            text = (ROOT / relative).read_text(encoding="utf-8")
            self.assertNotIn("dev_token_", text, f"{relative} zawiera demo-token urządzenia")

    def _init_db_in_subprocess(self, env_password: str | None) -> str:
        tmp = tempfile.NamedTemporaryFile(prefix="creds_test_", suffix=".db", delete=False)  # noqa: SIM115
        tmp.close()
        env = os.environ.copy()
        env["DB_PATH"] = tmp.name
        env.pop("SERVER_ADMIN_PASSWORD", None)
        if env_password is not None:
            env["SERVER_ADMIN_PASSWORD"] = env_password
        result = subprocess.run(
            [sys.executable, "-c", "from server.sync_server import init_db; init_db()"],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return tmp.name

    def _admin_hash(self, db_path: str) -> str:
        conn = sqlite3.connect(db_path)
        try:
            row = conn.execute("SELECT password_hash FROM users WHERE username = 'admin'").fetchone()
        finally:
            conn.close()
        self.assertIsNotNone(row)
        return row[0]

    def test_02_admin_password_comes_from_environment(self):
        db_path = self._init_db_in_subprocess("Sekret-Prod-123!")
        try:
            self.assertTrue(verify_password("Sekret-Prod-123!", self._admin_hash(db_path)))
            self.assertFalse(verify_password("admin123", self._admin_hash(db_path)))
        finally:
            os.unlink(db_path)

    def test_03_admin_password_fallback_still_works_for_dev(self):
        db_path = self._init_db_in_subprocess(None)
        try:
            self.assertTrue(verify_password("admin123", self._admin_hash(db_path)))
        finally:
            os.unlink(db_path)

    def test_04_fresh_database_has_no_seeded_devices(self):
        db_path = self._init_db_in_subprocess(None)
        try:
            conn = sqlite3.connect(db_path)
            try:
                count = conn.execute("SELECT COUNT(*) FROM devices").fetchone()[0]
            finally:
                conn.close()
            self.assertEqual(count, 0)
        finally:
            os.unlink(db_path)

    def test_05_password_hash_helper_is_salted(self):
        self.assertNotEqual(hash_password("admin123"), hash_password("admin123"))


if __name__ == "__main__":
    unittest.main()
