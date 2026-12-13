#!/usr/bin/env python3
"""Smoke test API: uruchamia wszystkie testy kontraktowe tak samo jak CI.

Użycie:
  python server/e2e_smoke.py            # wszystkie testy w server/tests
  python server/e2e_smoke.py -v         # przekazuje argumenty do unittest
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    args = list(argv if argv is not None else sys.argv[1:])
    tmp = tempfile.NamedTemporaryFile(prefix="e2e_smoke_", suffix=".db", delete=False)  # noqa: SIM115
    tmp.close()
    env = os.environ.copy()
    env["DB_PATH"] = tmp.name
    command = [sys.executable, "-m", "unittest", "discover", "-s", "server/tests", "-p", "test_*.py", *args]
    try:
        return subprocess.run(command, cwd=str(ROOT), env=env, check=False).returncode
    finally:
        for suffix in ("", "-wal", "-shm"):
            try:
                os.unlink(tmp.name + suffix)
            except OSError:
                pass


if __name__ == "__main__":
    sys.exit(main())
