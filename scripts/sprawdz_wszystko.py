#!/usr/bin/env python3
"""Uruchamia wszystkie lokalne walidacje projektu i raportuje wynik zbiorczy."""

from __future__ import annotations

import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def run_check(name: str, cmd: list[str], env: dict[str, str] | None = None) -> tuple[bool, str]:
    print(f"==> {name}")
    result = subprocess.run(
        cmd,
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    output = (result.stdout + result.stderr).strip()
    ok = result.returncode == 0
    if ok:
        print(f"OK   {name}")
    else:
        print(f"FAIL {name} (kod {result.returncode})")
        lines = output.splitlines()[-20:]
        for line in lines:
            print(f"     {line}")
    return ok, output


def flutter_cmd(args: list[str]) -> list[str] | None:
    path = shutil.which("flutter")
    if not path:
        return None
    if os.name == "nt" and path.lower().endswith((".bat", ".cmd")):
        return ["cmd", "/c", path, *args]
    return [path, *args]


def main() -> int:
    results: list[tuple[str, bool]] = []

    ruff = None
    if importlib.util.find_spec("ruff") is not None:
        ruff = [sys.executable, "-m", "ruff"]
    elif shutil.which("ruff"):
        ruff = [shutil.which("ruff")]
    if ruff:
        ok, _ = run_check("ruff", [*ruff, "check", "."])
    else:
        print("FAIL ruff: brak zainstalowanego ruff")
        ok = False
    results.append(("ruff", ok))

    ok, _ = run_check("compileall", [sys.executable, "-m", "compileall", "-q", "server", "build_and_deploy.py"])
    results.append(("compileall", ok))

    for label, script in (
        ("spójność wersji", "scripts/check_versions.py"),
        ("limity długości plików", "scripts/check_file_lengths.py"),
    ):
        ok, _ = run_check(label, [sys.executable, script])
        results.append((label, ok))

    with tempfile.TemporaryDirectory(prefix="dostepnosc_sprawdz_") as tmp:
        env = os.environ.copy()
        env["DB_PATH"] = os.path.join(tmp, "ci_rooms.db")
        env.pop("BACKUP_DIR", None)
        ok, output = run_check(
            "testy backendu (unittest)",
            [sys.executable, "-m", "unittest", "discover", "-s", "server/tests", "-p", "test_*.py"],
            env=env,
        )
        match = re.search(r"Ran (\d+) tests?", output)
        if ok and match:
            print(f"     {match.group(1)} testów OK")
        results.append(("testy backendu", ok))

    if os.name != "nt" and shutil.which("bash") and shutil.which("python3"):
        ok, _ = run_check("składnia deploy_from_github.sh", ["bash", "-n", "server/deploy_from_github.sh"])
        results.append(("bash -n deploy", ok))
        ok, _ = run_check("harness autodeployu", ["bash", "scripts/test_deploy_harness.sh"])
        results.append(("harness autodeployu", ok))
    else:
        print("POMINIĘTO: bash -n / harness autodeployu (brak bash/python3 na tej platformie)")

    analyze = flutter_cmd(["analyze"])
    if analyze:
        ok, _ = run_check("flutter analyze", analyze)
        results.append(("flutter analyze", ok))
        test_cmd = flutter_cmd(["test"])
        ok, _ = run_check("flutter test", test_cmd or [])
        results.append(("flutter test", ok))
    else:
        print("POMINIĘTO: flutter analyze/test (brak flutter w PATH)")

    failed = [name for name, ok in results if not ok]
    print("\n" + "=" * 60)
    if failed:
        print("BŁĘDY:", ", ".join(failed))
        return 1
    print(f"Wszystkie sprawdzenia OK ({len(results)} modułów).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
