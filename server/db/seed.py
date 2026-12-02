"""Stałe i dane startowe bazy."""
from __future__ import annotations

import hashlib
import os
import re
import secrets
import sqlite3

try:
    from server.db.database import PROJECT_ROOT
except ImportError:
    from db.database import PROJECT_ROOT

DEVICE_TYPES = ("controller", "kiosk", "display")
PAIR_CODE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
PAIR_CODE_LENGTH = 6


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def normalize_pair_code(code: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (code or "").upper())


def is_valid_pair_code(code: str) -> bool:
    return len(code) == PAIR_CODE_LENGTH and all(char in PAIR_CODE_ALPHABET for char in code)


def new_pair_code(cursor: sqlite3.Cursor) -> str:
    """Generuje nieużywany, krótki kod identyfikacyjny urządzenia."""
    for _ in range(50):
        code = "".join(secrets.choice(PAIR_CODE_ALPHABET) for _ in range(PAIR_CODE_LENGTH))
        exists = cursor.execute(
            "SELECT 1 FROM devices WHERE pair_code_hash = ?",
            (hash_token(code),),
        ).fetchone()
        if not exists:
            return code
    raise RuntimeError("Nie udało się wygenerować unikalnego kodu urządzenia.")

INITIAL_ROOMS = [
    {"number": "104", "name": "Gwiezdne Wojny", "floor": "PiÄ™tro", "category": "EXTRAS", "description": "Pokazy tematyczne Star Wars i robotyki kosmicznej", "capacity": 25, "posX": 70.0, "posY": 60.0},
    {"number": "Aula 111", "name": "Aula 111", "floor": "PiÄ™tro", "category": "WykĹ‚adowa", "description": "Aula gĹ‚Ăłwna (I piÄ™tro)", "capacity": 150, "posX": 200.0, "posY": 60.0},
    {"number": "Aula 101_102", "name": "Aula 101_102", "floor": "PiÄ™tro", "category": "WykĹ‚adowa", "description": "Sale 101 i 102 (Ĺ‚Ä…czone)", "capacity": 100, "posX": 70.0, "posY": 60.0},
    {"number": "Aula 103_104", "name": "Aula 103_104", "floor": "PiÄ™tro", "category": "WykĹ‚adowa", "description": "Sale 103 i 104 (Ĺ‚Ä…czone)", "capacity": 100, "posX": 135.0, "posY": 60.0},
    {"number": "112", "name": "Druk 3D", "floor": "PiÄ™tro", "category": "Laboratorium", "description": "Warsztaty druku 3D", "capacity": 20, "posX": 70.0, "posY": 160.0},
    {"number": "113", "name": "Zabawa Ĺ›wiatĹ‚em", "floor": "PiÄ™tro", "category": "Laboratorium", "description": "Optyka i lasery", "capacity": 20, "posX": 200.0, "posY": 160.0},
    {"number": "115", "name": "Projektowanie CAD", "floor": "PiÄ™tro", "category": "Laboratorium", "description": "InĹĽynieria komputerowa", "capacity": 25, "posX": 70.0, "posY": 240.0},
    {"number": "116", "name": "Chemiczne czary", "floor": "PiÄ™tro", "category": "Laboratorium", "description": "Eksperymenty chemiczne", "capacity": 25, "posX": 200.0, "posY": 240.0},
    {"number": "117", "name": "Elektronika", "floor": "PiÄ™tro", "category": "Laboratorium", "description": "Lutowanie i ukĹ‚ady", "capacity": 20, "posX": 70.0, "posY": 320.0},
    {"number": "118", "name": "Gry internetowe", "floor": "PiÄ™tro", "category": "Laboratorium", "description": "Stanowiska sieciowe", "capacity": 25, "posX": 200.0, "posY": 320.0},
    {"number": "120", "name": "Robota czy roboty?", "floor": "PiÄ™tro", "category": "Laboratorium", "description": "Roboty przemysĹ‚owe", "capacity": 20, "posX": 70.0, "posY": 400.0},
    {"number": "122", "name": "LataÄ‡ kaĹĽdy moĹĽe", "floor": "PiÄ™tro", "category": "Laboratorium", "description": "Symulatory lotu", "capacity": 25, "posX": 200.0, "posY": 400.0},
    {"number": "9", "name": "BryĹ‚ki bez kleju", "floor": "Parter", "category": "EXTRAS", "description": "Warsztaty origami i bryĹ‚", "capacity": 30, "posX": 70.0, "posY": 100.0},
    {"number": "12", "name": "Zagraj w piĹ‚karzyki", "floor": "Parter", "category": "EXTRAS", "description": "Strefa rekreacyjna", "capacity": 20, "posX": 195.0, "posY": 250.0},
    {"number": "14", "name": "Wirtualny Ĺ›wiat", "floor": "Parter", "category": "Laboratorium", "description": "Gogle VR", "capacity": 15, "posX": 195.0, "posY": 195.0},
    {"number": "HOL", "name": "Piasek kinetyczny", "floor": "Parter", "category": "EXTRAS", "description": "Strefa wejĹ›ciowa", "capacity": 80, "posX": 70.0, "posY": 220.0},
    {"number": "GaraĹĽ", "name": "Wystawa pojazdĂłw zabytkowych", "floor": "GaraĹĽ podziemny", "category": "Wystawa", "description": "Ekspozycja zabytkowych aut", "capacity": 100, "posX": 65.0, "posY": 325.0}
]

# Przypisanie sal do wielokÄ…tĂłw rzutĂłw SVG. Numery 1xx/0xx potwierdzone
# w rozkĹ‚adach zajÄ™Ä‡ WMT Stalowa Wola; pozostaĹ‚e zachowane z poprzedniej wersji.
def operator_login(room_no: str) -> str:
    """Login operatora bez spacji i polskich znakĂłw (szybkie profile testowe)."""
    slug = room_no.lower().replace(" ", "")
    for pl, ascii_ in (("ĹĽ", "z"), ("Ĺş", "z"), ("Ăł", "o"), ("Ĺ‚", "l"), ("Ä™", "e"),
                       ("Ä…", "a"), ("Ĺ›", "s"), ("Ä‡", "c"), ("Ĺ„", "n")):
        slug = slug.replace(pl, ascii_)
    return "operator_" + slug


SVG_ASSIGNED = {
    "PiÄ™tro": {
        "Aula 111": "room-1-38", "Aula 101_102": "room-1-20", "Aula 103_104": "room-1-24",
        "105": "room-1-25", "106": "room-1-28", "107": "room-1-29", "108": "room-1-32",
        "109": "room-1-33",
        "112": "room-1-39", "113": "room-1-42", "114": "room-1-43", "115": "room-1-44",
        "116": "room-1-45", "117": "room-1-46",
        "118_119": "room-1-47", "120_121": "room-1-49", "122": "room-1-51",
        "123": "room-1-07", "124": "room-1-09", "125": "room-1-10",
    },
    "Parter": {
        "1": "room-0-06", "2": "room-0-07", "3": "room-0-08",
        "4": "room-0-10b", "5": "room-0-10", "6": "room-0-11", "7": "room-0-12",
        "8": "room-0-28", "9": "room-0-29", "10": "room-0-30",
        "11": "room-0-31", "12": "room-0-32", "13_14": "room-0-33",
        "15_16": "room-0-35", "17": "room-0-36b", "18": "room-0-44",
        "19": "room-0-45", "20": "room-0-46", "24": "room-0-60",
        "25": "room-0-61", "26": "room-0-62", "27": "room-0-63", "28": "room-0-64",
        "29": "room-0-65", "30": "room-0-66", "31": "room-0-67", "32": "room-0-68",
        "Portiernia": "room-0-57", "Kafeteria": "room-0-27",
    },
}
SVG_REMOVED = {"room-1-11", "room-1-15", "room-1-21", "room-1-22", "room-1-23",
               "room-1-26", "room-1-27", "room-1-30", "room-1-31", "room-0-47", "room-0-51",
               "room-1-06", "room-1-08", "room-1-16", "room-1-18", "room-1-34", "room-1-35",
               "room-1-36", "room-1-37", "room-1-41", "room-1-48", "room-1-50",
               "room-1-52", "room-1-53", "room-1-54",
               "room-0-37", "room-0-38", "room-0-40", "room-0-41", "room-0-43",
               "room-0-45b", "room-0-52", "room-0-54", "room-0-55",
                "room-0-58", "room-0-59",
                "room-0-14", "room-0-16", "room-0-04", "room-0-05",
                "room-0-26", "room-0-25", "room-0-23", "room-0-22", "room-0-21", "room-0-20",
                "room-0-09", "room-0-34", "room-0-36"}
SVG_SPECIAL = {
    "PiÄ™tro": {"room-1-05", "room-1-19", "room-1-12", "room-1-17", "room-1-14", "room-1-13",
               "room-1-01", "room-1-02", "room-1-04", "room-1-39", "room-1-40"} | SVG_REMOVED,
    "Parter": {"room-0-15", "room-0-48", "room-0-49", "room-0-50", "room-0-53",
               "room-0-03", "room-0-42", "room-0-56", "room-0-01", "room-0-02", "room-0-17"} | SVG_REMOVED,
}


def svg_polygon_ids(floor: str) -> list[str]:
    """Wczytuje ID wielokÄ…tĂłw z plikĂłw planu (jedyne ĹşrĂłdĹ‚o geometrii)."""
    name = "floor1_plan.dart" if floor == "PiÄ™tro" else "floor0_plan.dart"
    path = os.path.join(PROJECT_ROOT, "lib", "widgets", name)
    try:
        with open(path, encoding="utf-8") as f:
            return re.findall(r"'(room-[^']+)':\s*'M", f.read())
    except Exception:  # noqa: BLE001
        return []


def db_setting_exists(cursor: sqlite3.Cursor, key: str) -> bool:
    return cursor.execute("SELECT 1 FROM system_settings WHERE key = ?", (key,)).fetchone() is not None

