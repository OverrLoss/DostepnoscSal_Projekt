"""Wspólne funkcje pomocnicze serwera."""
from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import UTC, datetime


def utc_now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(ts_str: str) -> datetime:
    if ts_str.endswith("Z"):
        ts_str = ts_str[:-1] + "+00:00"
    return datetime.fromisoformat(ts_str)


PBKDF2_ALGORITHM = "pbkdf2_sha256"
PBKDF2_ITERATIONS = 600_000
LEGACY_PBKDF2_ITERATIONS = 100_000


def hash_password(password: str, salt: str | None = None) -> str:
    """Aktualny format: pbkdf2_sha256$<iteracje>$<sól>$<hash>."""
    if not salt:
        salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), PBKDF2_ITERATIONS
    )
    return f"{PBKDF2_ALGORITHM}${PBKDF2_ITERATIONS}${salt}${hashed.hex()}"


def _parse_password_hash(stored_hash: str) -> tuple[int, str, str] | None:
    """Zwraca (iteracje, sól, hash); obsługuje też starszy format sól:hash (100 000)."""
    if not stored_hash:
        return None
    parts = stored_hash.split("$")
    if len(parts) == 4 and parts[0] == PBKDF2_ALGORITHM:
        try:
            return int(parts[1]), parts[2], parts[3]
        except ValueError:
            return None
    legacy = stored_hash.split(":")
    if len(legacy) == 2:
        return LEGACY_PBKDF2_ITERATIONS, legacy[0], legacy[1]
    return None


def verify_password(password: str, stored_hash: str) -> bool:
    parsed = _parse_password_hash(stored_hash)
    if not parsed:
        return False
    iterations, salt, expected_hex = parsed
    check_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations
    ).hex()
    return hmac.compare_digest(check_hash, expected_hex)


def password_needs_rehash(stored_hash: str) -> bool:
    parsed = _parse_password_hash(stored_hash)
    return parsed is not None and parsed[0] < PBKDF2_ITERATIONS
