"""Pacing and limit behaviour on a fake clock: no real waiting."""
from __future__ import annotations

import pytest

from app.agent.rate_limiter import HEADROOM, DailyLimitExceeded, SlidingWindowLimiter


class FakeTime:
    def __init__(self):
        self.now = 1000.0

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


def make(tpm=8000, rpm=30, tpd=0, rpd=0):
    t = FakeTime()
    return SlidingWindowLimiter(tpm, rpm, tpd, rpd, clock=t.clock, sleep=t.sleep), t


def test_first_call_does_not_wait():
    limiter, t = make()
    limiter.acquire(3000)
    assert t.now == 1000.0


def test_calls_within_the_budget_do_not_wait():
    limiter, t = make()
    limiter.acquire(3600)
    limiter.acquire(3600)
    assert t.now == 1000.0


def test_call_waits_only_for_its_shortfall():
    limiter, t = make()
    limiter.acquire(7000)  # 200 of 7200 left; the budget refills at 120 tokens a second
    limiter.acquire(1000)  # 800 short is about 7 seconds, not a full minute
    assert t.now == pytest.approx(1000 + 800 / 120, abs=0.6)


def test_requests_do_not_need_spacing_below_the_limit():
    limiter, t = make(tpm=0, rpm=30)
    limiter.acquire(1)
    limiter.acquire(1)
    assert t.now == 1000.0


def test_sustained_rate_stays_under_the_limit():
    limiter, t = make()
    for _ in range(12):
        limiter.acquire(3000)
    assert 12 * 3000 - 8000 * HEADROOM <= (t.now - 1000.0) * 8000 * HEADROOM / 60 + 120


def test_requests_in_any_minute_stay_under_the_limit():
    limiter, t = make(tpm=0, rpm=2)
    calls = [limiter.acquire(1).at for _ in range(5)]
    for start in calls:
        assert len([c for c in calls if start <= c < start + 60]) <= 2


def test_oversized_call_waits_for_a_full_budget():
    limiter, t = make()
    limiter.acquire(3600)
    limiter.acquire(50000)
    assert t.now == pytest.approx(1030.0, abs=0.6)


def test_settle_returns_unused_tokens_to_the_budget():
    limiter, t = make()
    entry = limiter.acquire(7000)
    limiter.settle(entry, 720)
    limiter.acquire(6000)
    assert t.now == 1000.0


def test_settle_charges_tokens_beyond_the_estimate():
    limiter, t = make()
    entry = limiter.acquire(1000)
    limiter.settle(entry, 7200)  # budget is now empty, so 1200 tokens need 10 seconds
    limiter.acquire(1200)
    assert t.now == pytest.approx(1010.0, abs=0.6)


def test_failed_call_gives_its_reservation_back():
    limiter, t = make()
    entry = limiter.acquire(7000)
    limiter.release(entry)
    limiter.acquire(7000)
    assert t.now == 1000.0


def test_wait_is_announced_once_and_can_be_cancelled():
    limiter, _ = make()
    limiter.acquire(7200)
    notices = []

    class Cancelled(Exception):
        pass

    def check():
        raise Cancelled()

    with pytest.raises(Cancelled):
        limiter.acquire(7000, on_wait=notices.append, check=check)
    assert len(notices) == 1 and notices[0] == pytest.approx(7000 / 120, abs=0.6)  # budget is empty, refills at 120/s


def test_daily_token_limit_refuses_instead_of_waiting():
    limiter, t = make(tpd=10000)
    limiter.acquire(6000)
    with pytest.raises(DailyLimitExceeded):
        limiter.acquire(6000)
    assert t.now == 1000.0


def test_daily_request_limit_refuses():
    limiter, _ = make(tpm=0, rpm=0, rpd=2)
    limiter.acquire(1)
    limiter.acquire(1)
    with pytest.raises(DailyLimitExceeded):
        limiter.acquire(1)


def test_daily_usage_counts_actual_tokens_and_expires():
    limiter, t = make(tpd=10000)
    limiter.settle(limiter.acquire(9000), 1000)
    limiter.acquire(8000)
    t.now += 86_401
    limiter.acquire(9000)


def test_disabled_limits_never_wait():
    limiter, t = make(tpm=0, rpm=0)
    for _ in range(100):
        limiter.acquire(100000)
    assert t.now == 1000.0
