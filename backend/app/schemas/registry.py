"""Field registry and path grammar (6.1). The whitelist the patch engine enforces."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from app.schemas.enums import M_CATEGORIES


@dataclass(frozen=True)
class FieldDef:
    pattern: str  # normalized path, list ids replaced with [*]
    label: str
    ai_writable: bool = True
    user_writable: bool = True
    required: bool = False


_MS = M_CATEGORIES
_defs: List[FieldDef] = [
    FieldDef("s1.deviation_ref", "Deviation Ref #", required=True),
    FieldDef("s1.incident_source", "Incident source"),
    FieldDef("s1.occurrence_date", "Date of occurrence", required=True),
    FieldDef("s1.detection_date", "Date of detection"),
    FieldDef("s1.api_name", "API molecule", required=True),
    FieldDef("s1.pharmacopoeial_grade", "Pharmacopoeial grade"),
    FieldDef("s1.batch_number", "Batch / lot number", required=True),
    FieldDef("s1.manufacturing_stage", "Stage / unit operation", required=True),
    FieldDef("s1.equipment_ids", "Equipment tags", required=True),
    FieldDef("s1.affected_quantity", "Affected quantity"),
    FieldDef("s2.deviation_category", "Deviation category", required=True),
    FieldDef("s2.severity", "Severity", required=True),
    FieldDef("s2.incident_summary", "Technical incident summary", required=True),
    FieldDef("s2.immediate_containment", "Immediate containment", required=True),
    FieldDef("s2.impact_assessment.other_batches", "Impact: other batches"),
    FieldDef("s2.impact_assessment.shared_equipment", "Impact: shared equipment"),
    FieldDef("s2.impact_assessment.product_quality", "Impact: product quality"),
    FieldDef("s2.impact_assessment.regulatory", "Impact: regulatory"),
    FieldDef("s2.proposed_disposition", "Proposed batch disposition"),
    FieldDef("s3.view_pref", "Methodology view", ai_writable=False),
    FieldDef("s3.five_whys", "5-Whys steps"),
    FieldDef("s3.five_whys[*]", "5-Whys step"),
    FieldDef("s3.five_whys[*].question", "Why question"),
    FieldDef("s3.five_whys[*].finding", "Why finding"),
    FieldDef("s3.five_whys[*].m_category", "Why 6M category"),
    FieldDef("s3.five_whys[*].evidence", "Why evidence"),
    FieldDef("s4.primary_root_cause", "Primary root cause", required=True),
    FieldDef("s4.mechanistic_rationale", "Mechanistic rationale"),
    FieldDef("s4.contributing_factors", "Contributing factors"),
    FieldDef("s4.contributing_factors[*]", "Contributing factor"),
    FieldDef("s4.contributing_factors[*].text", "Contributing factor"),
    FieldDef("s4.contributing_factors[*].m_category", "Contributing factor category"),
    FieldDef("s4.evidence_gaps", "Evidence gaps"),
    FieldDef("s4.evidence_gaps[*]", "Evidence gap"),
    FieldDef("s4.evidence_gaps[*].description", "Gap description"),
    FieldDef("s4.evidence_gaps[*].required_evidence", "Gap required evidence"),
    FieldDef("s4.evidence_gaps[*].criticality", "Gap criticality"),
    FieldDef("s4.evidence_gaps[*].linked_paths", "Gap links"),
    FieldDef("s4.evidence_gaps[*].status", "Gap status", ai_writable=False),  # human-only transitions
    FieldDef("s4.evidence_gaps[*].resolution_note", "Gap resolution note", ai_writable=False),
    FieldDef("s5.capa", "CAPA actions"),
    FieldDef("s5.capa[*]", "CAPA action"),
    FieldDef("s5.capa[*].type", "CAPA type"),
    FieldDef("s5.capa[*].action", "CAPA action text"),
    FieldDef("s5.capa[*].owner_dept", "CAPA owner department"),
    FieldDef("s5.capa[*].due_offset_days", "CAPA target"),
    FieldDef("s5.capa[*].rationale", "CAPA rationale"),
    FieldDef("s5.capa[*].addresses", "CAPA addresses"),
    FieldDef("s5.capa[*].effectiveness_check", "CAPA effectiveness check"),
    FieldDef("review.gap_deferrals.*", "Gap deferral", ai_writable=False, user_writable=False),
]
for m in _MS:
    title = m.title()
    _defs += [
        FieldDef(f"s3.fishbone.{m}", f"{title} branch"),
        FieldDef(f"s3.fishbone.{m}.state", f"{title} branch state"),
        FieldDef(f"s3.fishbone.{m}.ruled_out_justification", f"{title} ruled-out justification"),
        FieldDef(f"s3.fishbone.{m}.factors", f"{title} factors"),
        FieldDef(f"s3.fishbone.{m}.factors[*]", f"{title} factor"),
        FieldDef(f"s3.fishbone.{m}.factors[*].text", f"{title} factor"),
        FieldDef(f"s3.fishbone.{m}.factors[*].is_primary", f"{title} factor primary flag"),
    ]

REGISTRY: Dict[str, FieldDef] = {d.pattern: d for d in _defs}
REQUIRED_SIMPLE = [d for d in _defs if d.required]

_TOKEN = re.compile(r"^([A-Za-z0-9_]+)(?:\[([A-Za-z0-9_]+)\])?$")
_LIST_ITEM = re.compile(r"\[[A-Za-z0-9_]+\]")


def parse_path(path: str) -> List[Tuple[str, Optional[str]]]:
    """'s5.capa[capa_1].action' -> [('s5',None),('capa','capa_1'),('action',None)]. Rejects wildcards."""
    tokens: List[Tuple[str, Optional[str]]] = []
    for part in path.split("."):
        m = _TOKEN.match(part)
        if not m:
            raise ValueError(f"Bad path segment: {part!r}")
        tokens.append((m.group(1), m.group(2)))
    return tokens


def normalize(path: str) -> str:
    return _LIST_ITEM.sub("[*]", path)


def lookup(path: str) -> Optional[FieldDef]:
    parse_path(path)
    norm = normalize(path)
    if norm.startswith("review.gap_deferrals."):
        return REGISTRY["review.gap_deferrals.*"]
    return REGISTRY.get(norm)


def label_for(path: str) -> str:
    try:
        d = lookup(path)
    except ValueError:
        d = None
    return d.label if d else path


def item_path(path: str) -> str:
    """Meta key for a path: the enclosing list item when there is one, else the field itself."""
    idx = path.rfind("]")
    return path[: idx + 1] if idx != -1 else path


def get_value(state: Dict[str, Any], path: str) -> Any:
    cur: Any = state
    for name, item_id in parse_path(path):
        if not isinstance(cur, dict) or name not in cur:
            return None
        cur = cur[name]
        if item_id is not None:
            cur = next((x for x in (cur or []) if isinstance(x, dict) and x.get("id") == item_id), None)
            if cur is None:
                return None
    return cur


def parent_of(state: Dict[str, Any], path: str) -> Tuple[Any, Tuple[str, Optional[str]]]:
    """Return (container holding the last token, last token). Raises KeyError if the parent is missing."""
    tokens = parse_path(path)
    cur: Any = state
    for name, item_id in tokens[:-1]:
        if not isinstance(cur, dict) or name not in cur:
            raise KeyError(path)
        cur = cur[name]
        if item_id is not None:
            cur = next((x for x in (cur or []) if isinstance(x, dict) and x.get("id") == item_id), None)
            if cur is None:
                raise KeyError(path)
    return cur, tokens[-1]
