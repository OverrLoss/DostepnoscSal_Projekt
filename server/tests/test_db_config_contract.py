"""Testy konfiguracji bazy: WAL, busy_timeout i idempotencja migracji."""

import os
import sys
import tempfile
import unittest

_tmp_db = tempfile.NamedTemporaryFile(prefix="dbconfig_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from server.sync_server import get_db_direct, init_db


class TestDatabaseConfig(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()

    @classmethod
    def tearDownClass(cls):
        for suffix in ("", "-wal", "-shm"):
            try:
                os.unlink(_tmp_db.name + suffix)
            except OSError:
                pass

    def test_01_wal_and_busy_timeout_are_enabled(self):
        conn = get_db_direct()
        try:
            self.assertEqual(conn.execute("PRAGMA journal_mode").fetchone()[0].lower(), "wal")
            self.assertEqual(conn.execute("PRAGMA busy_timeout").fetchone()[0], 5000)
            self.assertEqual(conn.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        finally:
            conn.close()

    def test_02_init_db_is_idempotent(self):
        conn = get_db_direct()
        try:
            rooms_before = conn.execute("SELECT COUNT(*) FROM rooms").fetchone()[0]
        finally:
            conn.close()
        init_db()
        init_db()
        conn = get_db_direct()
        try:
            rooms_after = conn.execute("SELECT COUNT(*) FROM rooms").fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(rooms_after, rooms_before)


if __name__ == "__main__":
    unittest.main()
