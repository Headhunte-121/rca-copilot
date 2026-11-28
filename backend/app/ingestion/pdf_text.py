"""Stream A: narrative text in reading order. Columns by x-clustering, header/footer suppression."""
from __future__ import annotations

import re
from collections import Counter
from typing import Dict, List, Optional, Sequence, Tuple

Bbox = Tuple[float, float, float, float]
_MARGIN_BAND = 0.09  # top and bottom share of the page where running headers and footers live


def _in_bbox(word: Dict, boxes: Sequence[Bbox]) -> bool:
    cx, cy = (word["x0"] + word["x1"]) / 2, (word["top"] + word["bottom"]) / 2
    return any(x0 <= cx <= x1 and t <= cy <= b for x0, t, x1, b in boxes)


def _column_gutter(words: List[Dict], width: float) -> Optional[float]:
    """Find an empty vertical band near the page centre that most lines respect. None = single column."""
    if len(words) < 40:
        return None
    best, best_x = 10 ** 9, None
    for x in range(int(width * 0.35), int(width * 0.65), 4):
        crossing = sum(1 for w in words if w["x0"] < x < w["x1"])
        if crossing < best:
            best, best_x = crossing, float(x)
    if best_x is None or best > len(words) * 0.01:
        return None
    left = sum(1 for w in words if w["x1"] <= best_x)
    right = sum(1 for w in words if w["x0"] >= best_x)
    return best_x if min(left, right) > len(words) * 0.25 else None


def _lines(words: List[Dict]) -> List[Tuple[float, float, str]]:
    """Group words to lines: (top, bottom, text)."""
    words = sorted(words, key=lambda w: (round(w["top"] / 3), w["x0"]))
    rows: List[List[Dict]] = []
    for w in words:
        if rows and abs(rows[-1][-1]["top"] - w["top"]) <= 3:
            rows[-1].append(w)
        else:
            rows.append([w])
    return [(min(x["top"] for x in r), max(x["bottom"] for x in r),
             " ".join(x["text"] for x in sorted(r, key=lambda z: z["x0"]))) for r in rows]


def page_lines(page, table_boxes: Sequence[Bbox]) -> List[Tuple[float, float, str]]:
    words = [w for w in page.extract_words(use_text_flow=False, keep_blank_chars=False) if not _in_bbox(w, table_boxes)]
    gutter = _column_gutter(words, page.width)
    if gutter is None:
        return _lines(words)
    left = _lines([w for w in words if w["x1"] <= gutter])
    right = _lines([w for w in words if w["x1"] > gutter])
    return left + right


def _fingerprint(line: str) -> str:
    return re.sub(r"\d+", "#", line.strip().lower())


def repeated_margin_lines(pages_lines: List[List[Tuple[float, float, str]]], heights: List[float]) -> set:
    """Lines repeated in the page margins of multiple pages are running headers or footers."""
    if len(pages_lines) < 2:
        return set()
    seen: Counter = Counter()
    for lines, h in zip(pages_lines, heights):
        marks = {_fingerprint(t) for top, bottom, t in lines if top < h * _MARGIN_BAND or bottom > h * (1 - _MARGIN_BAND)}
        seen.update(marks)
    needed = max(2, int(len(pages_lines) * 0.6))
    return {f for f, n in seen.items() if n >= needed}


def blocks_from_lines(lines: List[Tuple[float, float, str]], suppress: set) -> List[str]:
    """Split on vertical gaps larger than the usual line pitch. A page's lines become paragraph blocks."""
    kept = [l for l in lines if _fingerprint(l[2]) not in suppress]
    if not kept:
        return []
    pitches = sorted(b[0] - a[0] for a, b in zip(kept, kept[1:]) if 0 < b[0] - a[0] < 60)
    pitch = pitches[len(pitches) // 2] if pitches else 12.0
    blocks: List[List[str]] = [[kept[0][2]]]
    for prev, cur in zip(kept, kept[1:]):
        if cur[0] - prev[0] > pitch * 1.45 or cur[0] < prev[0]:
            blocks.append([cur[2]])
        else:
            blocks[-1].append(cur[2])
    return ["\n".join(b) for b in blocks]
