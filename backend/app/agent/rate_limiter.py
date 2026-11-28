"""Client-side limit for one model: calls run as soon as the budget allows, instead of bursting into a 429.

The token budget refills continuously, so a call waits only for its own shortfall, never for a whole minute.
Requests are counted over a 60-second window. Daily limits refuse the call, since waiting hours is not an option.
"""
from __future__ import annotations

import threading
import time
from typing import Callable, List, Optional

WINDOW_S = 60.0
DAY_S = 86_400.0
HEADROOM = 0.9  # token counts here are estimates until a call returns, so stay under the real limit
_POLL_S = 0.5
# A shortfall of a few tokens can leave a wait so small that adding it to the clock changes nothing,
# and the loop would then never finish. Waits below this count as done.
_CLOSE_ENOUGH_S = 0.001


class DailyLimitExceeded(Exception):
    pass


class Reservation:
    def __init__(self, at: float, tokens: int):
        self.at, self.tokens = at, tokens


class SlidingWindowLimiter:
    """Thread-safe: N4 and N5 run in parallel, together when the budget covers both."""

    def __init__(self, tpm: int, rpm: int, tpd: int = 0, rpd: int = 0, clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], None] = time.sleep):
        self.tpm = int(tpm * HEADROOM)
        self.rpm, self.tpd, self.rpd = rpm, tpd, rpd
        self._clock, self._sleep = clock, sleep
        self._lock = threading.Lock()
        self._entries: List[Reservation] = []
        self._day: List[Reservation] = []
        self._available = float(self.tpm)  # negative when real usage ran past the budget
        self._refilled_at = clock()

    def _refill(self, now: float) -> None:
        self._available = min(self.tpm, self._available + (now - self._refilled_at) * self.tpm / WINDOW_S)
        self._refilled_at = now

    def _purge(self, now: float) -> None:
        self._entries = [e for e in self._entries if now - e.at < WINDOW_S]
        self._day = [e for e in self._day if now - e.at < DAY_S]

    def _check_daily(self, tokens: int) -> None:
        if self.rpd > 0 and len(self._day) >= self.rpd:
            raise DailyLimitExceeded(f"{self.rpd} requests")
        if self.tpd > 0 and sum(e.tokens for e in self._day) + tokens > self.tpd:
            raise DailyLimitExceeded(f"{self.tpd} tokens")

    def _wait_needed(self, now: float, tokens: int) -> float:
        """Seconds until this call may start. A call larger than the whole limit waits for a full budget."""
        wait = 0.0
        if self.rpm > 0 and len(self._entries) >= self.rpm:
            wait = self._entries[-self.rpm].at + WINDOW_S - now
        if self.tpm > 0:
            wait = max(wait, (min(tokens, self.tpm) - self._available) * WINDOW_S / self.tpm)
        return max(0.0, wait)

    def acquire(self, tokens: int, on_wait: Optional[Callable[[float], None]] = None,
                check: Optional[Callable[[], None]] = None) -> Reservation:
        """Block until the budget covers the call, then reserve it. `check` may raise to abandon the wait (run cancelled)."""
        announced = False
        while True:
            with self._lock:
                now = self._clock()
                self._refill(now)
                self._purge(now)
                self._check_daily(tokens)
                wait = self._wait_needed(now, tokens)
                if wait <= _CLOSE_ENOUGH_S:
                    entry = Reservation(now, tokens)
                    self._entries.append(entry)
                    self._day.append(entry)
                    if self.tpm > 0:
                        self._available -= tokens
                    return entry
            if on_wait and not announced:
                on_wait(wait)
                announced = True
            if check:
                check()
            self._sleep(min(wait, _POLL_S))

    def settle(self, entry: Reservation, actual_tokens: Optional[int]) -> None:
        """Replace the estimate with the real count, so the budget reflects what the call actually used."""
        if actual_tokens is None:
            return
        with self._lock:
            self._refill(self._clock())
            if self.tpm > 0:
                self._available = min(self.tpm, self._available + entry.tokens - actual_tokens)
            entry.tokens = actual_tokens

    def release(self, entry: Reservation) -> None:
        """A failed call gives its reservation back."""
        with self._lock:
            self._refill(self._clock())
            if self.tpm > 0:
                self._available = min(self.tpm, self._available + entry.tokens)
            if entry in self._entries:
                self._entries.remove(entry)
            if entry in self._day:
                self._day.remove(entry)
