#!/usr/bin/env python3
"""Pilnuje limitów długości plików z AGENTS.md (twardy limit 500 linii).

Nowe pliki ponad limitem są błędem. Pliki z istniejącym długiem (BASELINE) mogą
się kurczyć, ale nie rosnąć — baseline aktualizujemy tylko po realnym refaktorze.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HARD_LIMIT = 500
SOFT_LIMIT = 400
GROWTH_ALLOWANCE = 10

# Zamrożony dług techniczny na 2026-12-14; zmniejszaj przy refaktorach.
BASELINE = {
    "lib/screens/room_main_screen.dart": 2918,
    "lib/widgets/interactive_floor_map.dart": 1483,
    "lib/services/room_sync_service.dart": 1546,
    "lib/widgets/esp_devices_dialog.dart": 920,
    "lib/services/room_database_helper.dart": 904,
    "lib/screens/admin_device_dashboard_screen.dart": 737,
    "lib/screens/add_edit_room_screen.dart": 669,
    "lib/screens/tv_dashboard_screen.dart": 660,
    "lib/widgets/room_detail_sheet.dart": 658,
    "server/tests/test_contract.py": 501,
}

SKIP_DIRS = {".git", "build", ".dart_tool", "android", "ios", "windows", "macos", "linux", "web"}


def iter_sources():
    for directory in ("lib", "server", "test", "scripts"):
        base = ROOT / directory
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if path.suffix not in {".py", ".dart"} or not path.is_file():
                continue
            if any(part in SKIP_DIRS for part in path.parts):
                continue
            yield path


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []
    for path in sorted(iter_sources()):
        relative = path.relative_to(ROOT).as_posix()
        lines = sum(1 for _ in path.open(encoding="utf-8"))
        if lines > HARD_LIMIT:
            expected = BASELINE.get(relative)
            if expected is None:
                errors.append(f"{relative}: {lines} linii — nowy plik przekracza twardy limit {HARD_LIMIT}")
            elif lines > expected + GROWTH_ALLOWANCE:
                errors.append(
                    f"{relative}: urósł do {lines} linii (baseline {expected}); podziel plik zamiast dopisywać"
                )
            else:
                print(f"[dlug] {relative}: {lines} linii (baseline {expected}) — znany dług")
        elif lines > SOFT_LIMIT:
            warnings.append(f"{relative}: {lines} linii — powyżej miękkiego limitu {SOFT_LIMIT}")

    for warning in warnings:
        print(f"[uwaga] {warning}")
    for error in errors:
        print(f"[blad] {error}")
    if errors:
        print(f"\n{len(errors)} plik(ów) narusza limity długości.")
        return 1
    print(f"\nLimity długości OK (twardy limit {HARD_LIMIT} linii, baseline obejmuje {len(BASELINE)} plików).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
