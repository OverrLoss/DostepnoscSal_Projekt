"""Odtwarzanie bazy SQLite z kopii zapasowej utworzonej przez server/backup_db.py.

Użycie:
  python restore_backup.py --list
  python restore_backup.py --restore rooms_backend.db.bak-guide-20261201142701
  python restore_backup.py --restore /opt/dostepnosc-sal/server/rooms_backend.db.bak-guide-... --yes
"""

import argparse
import glob
import os
import shutil

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DB_PATH") or os.path.join(BASE_DIR, "rooms_backend.db")


def backup_dir():
    return os.environ.get("BACKUP_DIR") or os.path.join(os.path.dirname(os.path.abspath(DB_PATH)), "backups")


def list_backups():
    directory = backup_dir()
    pattern = os.path.join(directory, f"{os.path.basename(DB_PATH)}.*.bak")
    files = sorted(glob.glob(pattern), key=os.path.getmtime, reverse=True)
    if not files:
        print("Brak kopii zapasowych w", directory)
        return 0
    print("Dostępne kopie zapasowe:")
    for path in files:
        size = os.path.getsize(path) / (1024 * 1024)
        print(f"  {os.path.basename(path)}  ({size:.1f} MB)")
    print("Przed odtworzeniem zatrzymaj serwer: systemctl stop dostepnosc-sal")
    return 0


def restore(path: str, assume_yes: bool = False):
    if not os.path.isabs(path):
        for base in (backup_dir(), BASE_DIR):
            candidate = os.path.join(base, path)
            if os.path.exists(candidate):
                path = candidate
                break
        else:
            path = os.path.join(backup_dir(), path)
    if not os.path.exists(path):
        print(f"Nie znaleziono kopii: {path}")
        return 1
    if not assume_yes:
        answer = input(f"Odtworzyć {os.path.basename(path)} jako {os.path.basename(DB_PATH)}? [t/N] ").strip().lower()
        if answer not in ("t", "tak", "y", "yes"):
            print("Anulowano.")
            return 1
    backup_name = DB_PATH + ".before-restore-" + os.path.basename(path)
    if os.path.exists(DB_PATH):
        shutil.copy2(DB_PATH, backup_name)
        print(f"Zapisano aktualną bazę jako {os.path.basename(backup_name)}")
    shutil.copy2(path, DB_PATH)
    print(f"Odtworzono {DB_PATH} z {os.path.basename(path)}")
    print("Uruchom ponownie serwer: systemctl start dostepnosc-sal")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Odtwarzanie bazy z kopii zapasowej")
    parser.add_argument("--list", action="store_true", help="Wypisz dostępne kopie")
    parser.add_argument("--restore", metavar="PLIK", help="Odtwórz wybraną kopię")
    parser.add_argument("--yes", action="store_true", help="Bez potwierdzenia")
    args = parser.parse_args()

    if args.list:
        return list_backups()
    if args.restore:
        return restore(args.restore, args.yes)
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
