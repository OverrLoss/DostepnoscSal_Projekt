#!/usr/bin/env python3
"""Kopia zapasowa bazy SQLite z weryfikacją integralności i prostą retencją.

Użycie:
  python server/backup_db.py                 # kopia do katalogu obok bazy (BACKUP_DIR)
  python server/backup_db.py --dir /backup --keep 7
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from datetime import UTC, datetime

try:
    from server.db.database import DB_PATH
except ImportError:
    from db.database import DB_PATH

DEFAULT_KEEP = 7


def default_backup_dir() -> str:
    return os.environ.get("BACKUP_DIR") or os.path.join(os.path.dirname(DB_PATH), "backups")


def _prune(backup_dir: str, prefix: str, keep: int) -> int:
    if keep <= 0:
        return 0
    files = sorted(
        (name for name in os.listdir(backup_dir) if name.startswith(prefix + ".") and name.endswith(".bak")),
        reverse=True,
    )
    removed = 0
    for name in files[keep:]:
        try:
            os.remove(os.path.join(backup_dir, name))
            removed += 1
        except OSError:
            pass
    return removed


def create_backup(db_path: str = DB_PATH, backup_dir: str | None = None, keep: int = DEFAULT_KEEP) -> str:
    """Tworzy spójną kopię bazy przez sqlite3.backup i sprawdza integralność."""
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"Brak bazy danych: {db_path}")
    backup_dir = backup_dir or default_backup_dir()
    os.makedirs(backup_dir, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S.%fZ")
    destination = os.path.join(backup_dir, f"{os.path.basename(db_path)}.{stamp}.bak")

    source = sqlite3.connect(db_path)
    target = sqlite3.connect(destination)
    try:
        source.backup(target)
        integrity = target.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"Kopia nie przeszła integrity_check: {integrity}")
        rooms = target.execute("SELECT COUNT(*) FROM rooms").fetchone()[0]
    finally:
        target.close()
        source.close()

    _prune(backup_dir, os.path.basename(db_path), keep)
    print(f"[backup] Zapisano {destination} (sale: {rooms}, integrity_check: ok)")
    return destination


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kopia zapasowa bazy Dostępność Sal.")
    parser.add_argument("--dir", default=None, help="katalog docelowy (domyślnie BACKUP_DIR/backups)")
    parser.add_argument("--keep", type=int, default=DEFAULT_KEEP, help="ile kopii zostawić (domyślnie 7)")
    args = parser.parse_args(argv)
    try:
        create_backup(backup_dir=args.dir, keep=args.keep)
    except Exception as exc:  # noqa: BLE001
        print(f"[backup] BŁĄD: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
