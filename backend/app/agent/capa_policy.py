"""CAPA due windows by severity. Defaults only: site SOP governs."""
from __future__ import annotations

from typing import Dict, Optional, Tuple

WINDOWS: Dict[str, Dict[str, Optional[Tuple[int, int]]]] = {
    "CRITICAL": {"CORRECTION": (1, 7), "CA": (30, 60), "PA": (30, 60), "EFF": (90, 180)},
    "MAJOR": {"CORRECTION": (7, 14), "CA": (45, 90), "PA": (45, 90), "EFF": (90, 180)},
    "MINOR": {"CORRECTION": (14, 30), "CA": (60, 120), "PA": (60, 120), "EFF": None},
}


def window(severity: Optional[str], capa_type: str) -> Tuple[int, int]:
    return WINDOWS.get(severity or "MAJOR", WINDOWS["MAJOR"])[capa_type]  # type: ignore[return-value]


def clamp_offset(severity: Optional[str], capa_type: str, offset: Optional[int]) -> int:
    low, high = window(severity, capa_type)
    return high if offset is None else max(low, min(high, int(offset)))


def clamp_effectiveness(severity: Optional[str], offset: Optional[int]) -> Optional[int]:
    span = WINDOWS.get(severity or "MAJOR", WINDOWS["MAJOR"])["EFF"]
    if span is None:
        return offset
    return span[0] if offset is None else max(span[0], min(span[1], int(offset)))
