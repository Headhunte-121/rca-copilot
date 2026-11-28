"""Staleness dependency map. An edit flags dependents; it never rewrites them."""
from __future__ import annotations

from typing import Any, Dict, List

from app.schemas.registry import get_value, item_path, parse_path

ROOT = "s4.primary_root_cause"
RATIONALE = "s4.mechanistic_rationale"


def _capa_addressing(state: Dict[str, Any], targets: List[str]) -> List[str]:
    out = []
    for c in state["s5"]["capa"]:
        if any(a in targets for a in c.get("addresses") or []):
            out.append(f"s5.capa[{c['id']}]")
    return out


def _gaps_linked(state: Dict[str, Any], targets: List[str]) -> List[str]:
    out = []
    for g in state["s4"]["evidence_gaps"]:
        if g.get("status") == "OPEN" and any(p in targets for p in g.get("linked_paths") or []):
            out.append(f"s4.evidence_gaps[{g['id']}]")
    return out


def dependents(state: Dict[str, Any], path: str) -> List[str]:
    """Paths made stale by an edit of `path` (never includes the edited item itself)."""
    item = item_path(path)
    out: List[str] = []
    if item.startswith("s3.five_whys["):
        why_id = parse_path(item)[1][1]
        whys = state["s3"]["five_whys"]
        edited = next((w for w in whys if w["id"] == why_id), None)
        if edited is None:
            return []
        later = [f"s3.five_whys[{w['id']}]" for w in whys if w["level"] > edited["level"]]
        chain = [item] + later
        out += later + [ROOT, RATIONALE]
        rc = state["s4"].get("primary_root_cause") or {}
        if rc.get("m_category"):
            out.append(f"s3.fishbone.{rc['m_category']}")
        out += _gaps_linked(state, chain)
        out += _capa_addressing(state, chain)
    elif path.startswith(ROOT):
        out += [f"s5.capa[{c['id']}]" for c in state["s5"]["capa"]]
    seen, result = set(), []
    for p in out:
        if p not in seen and p != item and (get_value(state, p) is not None):
            seen.add(p)
            result.append(p)
    return result
