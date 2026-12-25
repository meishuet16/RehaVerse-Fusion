"""Limits repeated wrong passwords. Owner: P1.

Kept in memory for the single local server process: a restart clears it, and several worker
processes would each count on their own. That is enough for this deployment; it is noted in
docs/api/API.md. Keys are never logged, and the login name only ever appears inside a hash.
"""

from __future__ import annotations

import hashlib
import threading
import time
from collections import deque
from collections.abc import Callable

#: One address may fail this many times as often across all logins as it may for a single login.
ADDRESS_FACTOR = 3


class LoginThrottle:
    def __init__(
        self,
        max_failures: int,
        lockout_seconds: int,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._max = max_failures
        self._window = lockout_seconds
        self._clock = clock
        self._failures: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _keys(address: str, login: str) -> tuple[tuple[str, int], tuple[str, int]]:
        digest = hashlib.sha256(login.strip().lower().encode()).hexdigest()[:16]
        return (f"login:{address}:{digest}", 1), (f"address:{address}", ADDRESS_FACTOR)

    def _recent(self, key: str, now: float) -> deque[float]:
        failures = self._failures.setdefault(key, deque())
        while failures and now - failures[0] >= self._window:
            failures.popleft()
        if not failures:
            del self._failures[key]
            return deque()
        return failures

    def retry_after(self, address: str, login: str) -> int:
        """Seconds until another attempt is allowed, or 0 if one is allowed now."""
        now = self._clock()
        wait = 0.0
        with self._lock:
            for key, factor in self._keys(address, login):
                failures = self._recent(key, now)
                if len(failures) >= self._max * factor:
                    wait = max(wait, failures[0] + self._window - now)
        return int(wait) + 1 if wait > 0 else 0

    def record_failure(self, address: str, login: str) -> None:
        now = self._clock()
        with self._lock:
            for key, _ in self._keys(address, login):
                self._failures.setdefault(key, deque()).append(now)

    def record_success(self, address: str, login: str) -> None:
        """A correct password clears the counter for that login only, not the address-wide one."""
        with self._lock:
            self._failures.pop(self._keys(address, login)[0][0], None)
