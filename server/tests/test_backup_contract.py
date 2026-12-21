"""Testy kontraktowe kopii zapasowej bazy (integralność i retencja)."""

import glob
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKUP_SCRIPT = ROOT / "server" / "backup_db.py"
RESTORE_SCRIPT = ROOT / "server" / "restore_backup.py"


class TestBackupContract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="backup_test_")
        self.db_path = os.path.join(self.tmp, "test.db")
        self.backup_dir = os.path.join(self.tmp, "backups")
        self._init_db()

    def tearDown(self):
        import shutil

        shutil.rmtree(self.tmp, ignore_errors=True)

    def _init_db(self):
        env = os.environ.copy()
        env["DB_PATH"] = self.db_path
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

    def _run_backup(self, keep=7):
        env = os.environ.copy()
        env["DB_PATH"] = self.db_path
        return subprocess.run(
            [sys.executable, str(BACKUP_SCRIPT), "--dir", self.backup_dir, "--keep", str(keep)],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )

    def test_01_backup_is_valid_sqlite_copy(self):
        result = self._run_backup()
        self.assertEqual(result.returncode, 0, result.stderr)
        files = glob.glob(os.path.join(self.backup_dir, "*.bak"))
        self.assertEqual(len(files), 1, result.stdout)

        source = sqlite3.connect(self.db_path)
        copy = sqlite3.connect(files[0])
        try:
            self.assertEqual(copy.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            expected = source.execute("SELECT COUNT(*) FROM rooms").fetchone()[0]
            actual = copy.execute("SELECT COUNT(*) FROM rooms").fetchone()[0]
            self.assertEqual(actual, expected)
        finally:
            copy.close()
            source.close()

    def test_02_retention_keeps_newest_backups(self):
        for _ in range(3):
            self.assertEqual(self._run_backup(keep=2).returncode, 0)
        files = sorted(glob.glob(os.path.join(self.backup_dir, "*.bak")))
        self.assertEqual(len(files), 2, files)

    def test_03_missing_database_returns_error(self):
        env = os.environ.copy()
        env["DB_PATH"] = os.path.join(self.tmp, "nie-ma.db")
        result = subprocess.run(
            [sys.executable, str(BACKUP_SCRIPT), "--dir", self.backup_dir],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("BŁĄD", result.stderr)


    def test_04_list_finds_backups_next_to_db(self):
        env = os.environ.copy()
        env["DB_PATH"] = self.db_path
        env.pop("BACKUP_DIR", None)
        result = subprocess.run(
            [sys.executable, str(BACKUP_SCRIPT), "--keep", "2"],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        files = glob.glob(os.path.join(self.tmp, "backups", "test.db.*.bak"))
        self.assertEqual(len(files), 1, result.stdout)

        listed = subprocess.run(
            [sys.executable, str(RESTORE_SCRIPT), "--list"],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
        self.assertEqual(listed.returncode, 0, listed.stderr)
        self.assertIn(os.path.basename(files[0]), listed.stdout)

        restored = subprocess.run(
            [sys.executable, str(RESTORE_SCRIPT), "--restore", os.path.basename(files[0]), "--yes"],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
        self.assertEqual(restored.returncode, 0, restored.stderr)
        self.assertIn("Odtworzono", restored.stdout)


if __name__ == "__main__":
    unittest.main()
