"""Pharma normalization: units, spec language, dates and tag recognition. No LLM."""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple

import dateparser

EQUIPMENT_RE = re.compile(r"\b(?:GLR|SSR|ANFD|RCVD|CF|FBD|R)-\d+[A-Z]?\b")
INSTRUMENT_RE = re.compile(r"\b(?:FT|TT|PT|LT|CV)-\d+[A-Z]?\b")
DEVIATION_RE = re.compile(r"\bDEV-\d{4}-\d{3,5}\b")
SOP_RE = re.compile(r"\bSOP-[A-Z]{2,5}-\d{2,4}\b")
WORK_ORDER_RE = re.compile(r"\b(?:MO|WO)-\d{3,}\b")
_BATCH_LABELLED = re.compile(r"(?i)\b(?:batch|lot)\s*(?:no\.?|number|#|id)?\s*[:=#]?\s*([A-Z0-9][A-Z0-9/-]*\d[A-Z0-9-]*)")
_BATCH_SHAPE = re.compile(r"\b[A-Z]{1,5}-\d{5,}\b")
_NOT_BATCH = re.compile(r"^(?:DEV|SOP|MO|WO|GLR|SSR|ANFD|RCVD|CF|FBD|R|FT|TT|PT|LT|CV|QMS)\b")
IDENTIFIER_RES = [EQUIPMENT_RE, INSTRUMENT_RE, DEVIATION_RE, SOP_RE, WORK_ORDER_RE]

_UNITS = r"(?:kg|mg|g|mL|ml|L|°C|bar|rpm|ppm|ppb|%|kPa|mbar|hrs?|min)"
_MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*"
_DATE_PATTERNS = [
    r"\b\d{4}-\d{2}-\d{2}\b",
    rf"\b\d{{1,2}}(?:st|nd|rd|th)?[ -]{_MONTH}[ -,]*\d{{2,4}}\b",
    rf"\b{_MONTH} \d{{1,2}}(?:st|nd|rd|th)?,? \d{{4}}\b",
    r"\b\d{1,2}[/.]\d{1,2}[/.]\d{2,4}\b",
]
_DATE_RE = re.compile("|".join(_DATE_PATTERNS), re.IGNORECASE)
_RELATIVE: List[Tuple[re.Pattern, int]] = [
    (re.compile(r"(?i)\b(?:the )?day before yesterday\b"), -2),
    (re.compile(r"(?i)\byesterday\b"), -1),
    (re.compile(r"(?i)\blast night\b"), -1),
    (re.compile(r"(?i)\b(?:earlier )?today\b|\bthis (?:morning|afternoon|evening)\b"), 0),
]


def normalize_units(text: str) -> str:
    text = re.sub(r"(\d)\s*°\s*C\b", r"\1 °C", text)
    text = re.sub(rf"(\d)\s*({_UNITS})(?![A-Za-z])", lambda m: f"{m.group(1)} {m.group(2)}", text)
    text = re.sub(r"%\s*w\s*/\s*w", "% w/w", text)
    return text


def normalize_spec_language(text: str) -> str:
    text = re.sub(r"(?<![A-Za-z])(?:≤|<=)\s*(?=\d)", "NMT ", text)
    text = re.sub(r"(?<![A-Za-z])(?:≥|>=)\s*(?=\d)", "NLT ", text)
    text = re.sub(r"(?i)\bnot more than\b", "NMT", text)
    text = re.sub(r"(?i)\bnot less than\b", "NLT", text)
    text = re.sub(r"(?i)\bout[- ]of[- ]specification\b", "OOS", text)
    text = re.sub(r"(?i)\bout[- ]of[- ]trend\b", "OOT", text)
    return text


def normalize_text(text: str) -> str:
    return normalize_spec_language(normalize_units(text))


def parse_date(raw: str) -> Optional[date]:
    cleaned = re.sub(r"(?<=\d)(st|nd|rd|th)\b", "", raw)
    settings = {"DATE_ORDER": "YMD" if re.match(r"^\d{4}-", cleaned) else "DMY", "STRICT_PARSING": True,
                "REQUIRE_PARTS": ["day", "month", "year"]}
    try:
        parsed = dateparser.parse(cleaned, languages=["en"], settings=settings)
    except Exception:  # dateparser raises assorted errors on odd input; an unparsed date is simply not a candidate
        return None
    return parsed.date() if parsed else None


def find_absolute_dates(text: str) -> List[str]:
    found: List[str] = []
    for m in _DATE_RE.finditer(text):
        parsed = parse_date(m.group(0))
        if parsed and 2000 <= parsed.year <= 2100:
            iso = parsed.isoformat()
            if iso not in found:
                found.append(iso)
    return found


def resolve_relative_dates(text: str, anchor: Optional[date]) -> Tuple[str, List[str], List[str]]:
    """Annotate relative phrases with their ISO date. No anchor: keep verbatim and flag; never assume today."""
    resolved: List[str] = []
    warnings: List[str] = []
    for pattern, delta in _RELATIVE:
        if not pattern.search(text):
            continue
        if anchor is None:
            if "AMBIGUOUS_DATE" not in warnings:
                warnings.append("AMBIGUOUS_DATE")
            continue
        iso = (anchor + timedelta(days=delta)).isoformat()
        if iso not in resolved:
            resolved.append(iso)
        text = pattern.sub(lambda m: f"{m.group(0)} [{iso}]", text)
    return text, resolved, warnings


def find_document_date(text: str) -> Optional[date]:
    m = re.search(r"(?im)^.*\b(?:report|document|issue|memo|initiat\w*)\s*date\b.*?:\s*(.+)$", text)
    if m:
        dates = find_absolute_dates(m.group(1))
        if dates:
            return date.fromisoformat(dates[0])
    m = re.search(r"(?im)^\s*date\s*:\s*(.+)$", text)
    if m:
        dates = find_absolute_dates(m.group(1))
        if dates:
            return date.fromisoformat(dates[0])
    return None


def _uniq(items) -> List[str]:
    out: List[str] = []
    for x in items:
        if x not in out:
            out.append(x)
    return out


def find_candidates(text: str) -> Dict[str, List[str]]:
    batches = [m.group(1).rstrip(".,;:") for m in _BATCH_LABELLED.finditer(text)]
    batches += _BATCH_SHAPE.findall(text)
    return {
        "batch_numbers": _uniq(b for b in batches if not _NOT_BATCH.match(b) and re.search(r"\d", b)),
        "equipment": _uniq(EQUIPMENT_RE.findall(text)),
        "instruments": _uniq(INSTRUMENT_RE.findall(text)),
        "dates": find_absolute_dates(text),
        "deviation_refs": _uniq(DEVIATION_RE.findall(text)),
        "sop_refs": _uniq(SOP_RE.findall(text)),
        "work_orders": _uniq(WORK_ORDER_RE.findall(text)),
    }


def identifiers_in(text: str) -> List[str]:
    """Hard identifiers that must be traceable to a source."""
    found: List[str] = []
    for r in IDENTIFIER_RES:
        found += r.findall(text or "")
    return _uniq(found)


def utc_today_iso() -> str:
    return datetime.utcnow().date().isoformat()
