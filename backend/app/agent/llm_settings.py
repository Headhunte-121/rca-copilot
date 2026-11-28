"""Which Groq plan the app runs on, changeable at runtime from the AI settings screen.

Free paces calls to Groq's free-plan limits with the server's key. Paid sends calls straight away with the
paid key. A key entered on screen is held in memory only: it is never written to disk, logged or returned.
"""
from __future__ import annotations

import threading
from typing import Optional

from app.core.config import get_settings

FREE, PAID = "free", "paid"

_lock = threading.Lock()
_plan: Optional[str] = None  # None means "use the GROQ_PLAN setting"
_paid_key: Optional[str] = None


def plan() -> str:
    with _lock:
        if _plan:
            return _plan
    return PAID if get_settings().groq_plan.strip().lower() == PAID else FREE


def _stored_paid_key() -> str:
    with _lock:
        return _paid_key or get_settings().groq_paid_api_key


def has_paid_key() -> bool:
    return bool(_stored_paid_key())


def key_hint() -> Optional[str]:
    """The last four characters, so a person can tell which key is in use without seeing it."""
    key = _stored_paid_key()
    return key[-4:] if key else None


def api_key() -> str:
    return _stored_paid_key() if plan() == PAID else get_settings().groq_api_key


def configure(new_plan: str, paid_key: Optional[str] = None, clear_key: bool = False) -> None:
    global _plan, _paid_key
    with _lock:
        if clear_key:
            _paid_key = None
        if paid_key:
            _paid_key = paid_key
        _plan = new_plan


def reset() -> None:
    """Back to the configured defaults (tests)."""
    global _plan, _paid_key
    with _lock:
        _plan, _paid_key = None, None
