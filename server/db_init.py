"""Inicjalizacja bazy - orchestrator."""
from __future__ import annotations

import os

try:
    from server.database import DB_PATH, get_db_direct
    from server.db_migrations import _init_seed_migrations
    from server.db_schema import _init_schema
except ImportError:
    from database import DB_PATH, get_db_direct
    from db_migrations import _init_seed_migrations
    from db_schema import _init_schema


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_db_direct()
    cursor = conn.cursor()
    _init_schema(cursor, conn)
    _init_seed_migrations(cursor, conn)
    conn.close()
