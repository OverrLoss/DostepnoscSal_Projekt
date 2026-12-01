"""Szybki smoke test API na tymczasowej bazie SQLite (nie dotyka rooms_backend.db)."""

import os
import sys
import tempfile
import unittest

_tmp = tempfile.NamedTemporaryFile(prefix="e2e_smoke_", suffix=".db", delete=False)  # noqa: SIM115
_tmp.close()
os.environ["DB_PATH"] = _tmp.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

suites = []
for module_name in ("test_contract", "test_guide_contract", "test_device_display_contract", "test_app_refresh_contract"):
    try:
        module = __import__(module_name)
        suites.append(unittest.defaultTestLoader.loadTestsFromModule(module))
    except Exception as exc:  # noqa: BLE001
        print(f"Nie można załadować {module_name}: {exc}")
        raise SystemExit(1)

runner = unittest.TextTestRunner(verbosity=2)
result = runner.run(unittest.TestSuite(suites))

try:
    os.unlink(_tmp.name)
except OSError:
    pass

raise SystemExit(0 if result.wasSuccessful() else 1)
