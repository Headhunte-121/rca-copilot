"""Path whitelist, human-wins and invariance checks applied to AI proposals before the patch engine."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

from app.schemas.enums import ItemStatus
from app.schemas.registry import item_path, lookup

_HELD = {ItemStatus.EDITED.value, ItemStatus.CONFIRMED.value}

# Words a user would use to target each field. A chat edit may only touch what the message refers to.
_TARGET_WORDS = {
    "s1.deviation_ref": r"deviation|ref",
    "s1.incident_source": r"source|department|reported",
    "s1.occurrence_date": r"occur|date|happened",
    "s1.detection_date": r"detect|date",
    "s1.api_name": r"api|molecule|product|name",
    "s1.pharmacopoeial_grade": r"grade|usp|pharmacop",
    "s1.batch_number": r"batch|lot",
    "s1.manufacturing_stage": r"stage|step|unit op",
    "s1.equipment_ids": r"equipment|vessel|reactor|tag|glr|ssr",
    "s1.affected_quantity": r"quantity|qty|amount|kg\b|\bkg|drums",
    "s2.deviation_category": r"categor|type",
    "s2.severity": r"severity|critical|major|minor",
    "s2.incident_summary": r"summary|description",
    "s2.immediate_containment": r"containment|contain|hold|quarantine",
    "s2.impact_assessment": r"impact|other batch|shared",
    "s2.proposed_disposition": r"disposition|reject|rework|reprocess",
    "s3.five_whys": r"why",
    "s3.fishbone": r"fishbone|6m|machine|method|material|measurement|man\b|milieu|factor|branch",
    "s4.primary_root_cause": r"root cause|cause",
    "s4.mechanistic_rationale": r"rationale|mechanis",
    "s4.contributing_factors": r"contribut|factor",
    "s4.evidence_gaps": r"gap|evidence",
    "s5.capa": r"capa|action|corrective|preventive|\bca\b|\bpa\b|owner|assign|due|target",
}


def _field_key(path: str) -> str:
    base = re.sub(r"\[[^\]]+\]", "", path)
    parts = base.split(".")
    return ".".join(parts[:2])


def is_targeted(message: str, path: str, value: Any) -> bool:
    """True when the user's message refers to this field, or literally contains the new value."""
    pattern = _TARGET_WORDS.get(_field_key(path))
    if pattern and re.search(pattern, message, re.I):
        return True
    if isinstance(value, str) and len(value) >= 3 and value.lower() in message.lower():
        return True
    if isinstance(value, dict) and value.get("value") is not None and str(value["value"]).rstrip("0").rstrip(".") in message:
        return True
    return False


def filter_ai_ops(ops: List[Dict[str, Any]], state: Dict[str, Any], explicit: bool = False) -> Tuple[List[Dict[str, Any]], List[str]]:
    kept, warnings = [], []
    for op in ops:
        path = op["path"]
        try:
            field = lookup(path)
        except ValueError:
            field = None
        if field is None or not field.ai_writable:
            warnings.append(f"Ignored a change to {path}: not writable by the AI.")
            continue
        status = (state["meta"].get(item_path(path)) or {}).get("status")
        if not explicit and status in _HELD:
            warnings.append(f"Kept your reviewed value at {path}.")
            continue
        kept.append(op)
    return kept, warnings
