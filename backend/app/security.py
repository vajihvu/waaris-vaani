"""
Security helpers: per-IP sliding-window rate limiter and PII-free JSON logging (SECURITY.md §5).
"""

from __future__ import annotations

import json
import logging
import time
from collections import defaultdict, deque
from threading import Lock

_logger = logging.getLogger("waaris.access")
if not _logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(message)s"))
    _logger.addHandler(_handler)
    _logger.setLevel(logging.INFO)
    _logger.propagate = False


class RateLimiter:
    """Thread-safe in-memory sliding-window rate limiter keyed by (ip, bucket)."""

    def __init__(self, window_s: int = 60) -> None:
        self.window_s = window_s
        self._hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def allow(self, ip: str, bucket: str, limit: int) -> tuple[bool, int]:
        """
        Check whether (ip, bucket) is under `limit` requests in the last `window_s`.
        Returns (allowed, retry_after_seconds).
        """
        now = time.monotonic()
        cutoff = now - self.window_s
        key = (ip, bucket)
        with self._lock:
            q = self._hits[key]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= limit:
                retry_after = max(1, int(self.window_s - (now - q[0])))
                return False, retry_after
            q.append(now)
            return True, 0


rate_limiter = RateLimiter(window_s=60)


def log_request(
    *,
    request_id: str,
    method: str,
    route: str,
    status_code: int,
    latency_ms: int,
) -> None:
    """
    Emit a single-line JSON access log.
    NEVER logs request bodies, family names, or transcripts (NFR-X4, SECURITY.md §5).
    """
    payload = {
        "request_id": request_id,
        "method": method,
        "route": route,
        "status": status_code,
        "latency_ms": latency_ms,
    }
    _logger.info(json.dumps(payload))
