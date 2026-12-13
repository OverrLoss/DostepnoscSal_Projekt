"""Prosty limiter żądań w pamięci (bez zależności) dla logowania i parowania urządzeń."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from fastapi import Request

try:
    from server.core.deps import DomainException
except ImportError:
    from core.deps import DomainException

LOGIN_LIMIT = 10
LOGIN_WINDOW_SECONDS = 300
ROLE_LOGIN_LIMIT = 20
ROLE_LOGIN_WINDOW_SECONDS = 300
CLAIM_LIMIT = 30
CLAIM_WINDOW_SECONDS = 300


class SlidingWindowLimiter:
    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def hit(self, key: str, limit: int, window_seconds: int) -> tuple[bool, int]:
        """Rejestruje próbę; zwraca (dozwolone, sekundy do ponowienia)."""
        now = time.monotonic()
        with self._lock:
            events = self._events[key]
            while events and now - events[0] > window_seconds:
                events.popleft()
            if len(events) >= limit:
                return False, max(1, int(window_seconds - (now - events[0])) + 1)
            events.append(now)
            if len(self._events) > 10_000:
                self._prune(now, window_seconds)
            return True, 0

    def reset(self, key: str) -> None:
        with self._lock:
            self._events.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._events.clear()

    def _prune(self, now: float, window_seconds: int) -> None:
        stale = [key for key, events in self._events.items() if not events or now - events[-1] > window_seconds]
        for key in stale:
            self._events.pop(key, None)


limiter = SlidingWindowLimiter()


def get_client_ip(request: Request) -> str:
    for header in ("cf-connecting-ip", "x-forwarded-for", "x-real-ip"):
        value = request.headers.get(header)
        if value:
            return value.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def enforce_rate_limit(request: Request, action: str, limit: int, window_seconds: int) -> str:
    """Sprawdza limit i zwraca klucz, żeby można go było wyzerować po sukcesie."""
    key = f"{action}:{get_client_ip(request)}"
    allowed, retry_after = limiter.hit(key, limit, window_seconds)
    if not allowed:
        raise DomainException(
            429,
            "RATE_LIMITED",
            "Zbyt wiele prób. Spróbuj ponownie później.",
            {"retry_after_seconds": retry_after},
        )
    return key
