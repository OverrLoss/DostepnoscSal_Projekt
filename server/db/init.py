"""Inicjalizacja bazy - orchestrator."""
from __future__ import annotations

import os

try:
    from server.db.database import DB_PATH, get_db_direct
    from server.db.migrations import _init_seed_migrations
    from server.db.schema import _init_schema
except ImportError:
    from db.database import DB_PATH, get_db_direct
    from db.migrations import _init_seed_migrations
    from db.schema import _init_schema


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_db_direct()
    cursor = conn.cursor()
    _init_schema(cursor, conn)
    _init_seed_migrations(cursor, conn)
    conn.close()
