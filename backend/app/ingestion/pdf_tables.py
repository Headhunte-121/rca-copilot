"""Stream B: tables. Headers aligned to cells; a value never leaves its unit or its row."""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from app.ingestion.pharma_norm import normalize_text
from app.ingestion.text_normalizer import clean_text


def _cell(value: Optional[str]) -> str:
    return normalize_text(clean_text(value or "").replace("\n", " "))


def extract_tables(page) -> Tuple[List[Dict], List[Tuple[float, float, float, float]]]:
    """Return (tables, bboxes). Bboxes let Stream A exclude table words so nothing is emitted twice."""
    tables: List[Dict] = []
    boxes = []
    for found in page.find_tables():
        rows = [[_cell(c) for c in row] for row in (found.extract() or [])]
        rows = [r for r in rows if any(r)]
        if not rows or max(len(r) for r in rows) < 2:
            continue
        boxes.append(found.bbox)
        headers, body = rows[0], rows[1:]
        if len(headers) == 2 and not _looks_like_header(headers):
            headers, body = ["Field", "Value"], rows
        tables.append({"headers": headers, "rows": body, "text": to_text(headers, body), "top": found.bbox[1]})
    return tables, boxes


def _looks_like_header(cells: List[str]) -> bool:
    return not any(ch.isdigit() for ch in "".join(cells)) and not any(c.endswith(":") for c in cells)


def to_text(headers: List[str], rows: List[List[str]]) -> str:
    """Markdown plus key-value rows: both forms keep Spec and Observed explicitly attached to their test."""
    md = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    md += ["| " + " | ".join(r) + " |" for r in rows]
    kv = []
    if len(headers) > 2:
        for r in rows:
            kv.append("; ".join(f"{h}: {v}" for h, v in zip(headers, r) if v))
    return "\n".join(md + ([""] + kv if kv else []))
