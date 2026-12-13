"""Liczniki ruchu HTTP, błędów i pobrań plików (bez zewnętrznych zależności)."""

from __future__ import annotations

import threading
import time


class TrafficMetrics:
    """Proste, thread-safe liczniki procesu serwera."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._started_at = time.monotonic()
        self._total_requests = 0
        self._requests_2xx = 0
        self._requests_3xx = 0
        self._requests_4xx = 0
        self._requests_5xx = 0
        self._total_response_ms = 0.0
        self._max_response_ms = 0.0
        self._apk_downloads = 0
        self._firmware_downloads = 0

    def reset(self) -> None:
        with self._lock:
            self._started_at = time.monotonic()
            self._total_requests = 0
            self._requests_2xx = 0
            self._requests_3xx = 0
            self._requests_4xx = 0
            self._requests_5xx = 0
            self._total_response_ms = 0.0
            self._max_response_ms = 0.0
            self._apk_downloads = 0
            self._firmware_downloads = 0

    def record_request(self, status_code: int, elapsed_ms: float) -> None:
        with self._lock:
            self._total_requests += 1
            if 200 <= status_code < 300:
                self._requests_2xx += 1
            elif 300 <= status_code < 400:
                self._requests_3xx += 1
            elif 400 <= status_code < 500:
                self._requests_4xx += 1
            elif status_code >= 500:
                self._requests_5xx += 1
            self._total_response_ms += elapsed_ms
            self._max_response_ms = max(self._max_response_ms, elapsed_ms)

    def record_download(self, kind: str) -> None:
        with self._lock:
            if kind == "apk":
                self._apk_downloads += 1
            elif kind == "firmware":
                self._firmware_downloads += 1

    def snapshot(self) -> dict[str, int | float]:
        with self._lock:
            average = self._total_response_ms / self._total_requests if self._total_requests else 0.0
            return {
                "total_requests": self._total_requests,
                "requests_2xx": self._requests_2xx,
                "requests_3xx": self._requests_3xx,
                "requests_4xx": self._requests_4xx,
                "requests_5xx": self._requests_5xx,
                "avg_response_ms": round(average, 1),
                "max_response_ms": round(self._max_response_ms, 1),
                "file_downloads": self._apk_downloads + self._firmware_downloads,
                "apk_downloads": self._apk_downloads,
                "firmware_downloads": self._firmware_downloads,
                "uptime_seconds": int(time.monotonic() - self._started_at),
            }


metrics = TrafficMetrics()
