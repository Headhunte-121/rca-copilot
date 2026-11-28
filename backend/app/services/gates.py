"""Commit gates G1-G6 evaluated server-side from the draft. G7-G9 live in commit_service."""
from __future__ import annotations

from typing import Any, Dict, List

from app.schemas.enums import Basis, ItemStatus, RootCauseCertainty
from app.schemas.registry import label_for

_G1_FIELDS = [
    "s1.deviation_ref", "s1.occurrence_date", "s1.api_name", "s1.batch_number", "s1.manufacturing_stage",
    "s1.equipment_ids", "s2.deviation_category", "s2.severity", "s2.incident_summary", "s2.immediate_containment",
    "s4.primary_root_cause",
]


def _value(state: Dict[str, Any], path: str) -> Any:
    section, name = path.split(".")
    return state[section].get(name)


def _fail(gate: str, message: str, path: str = "") -> Dict[str, Any]:
    return {"gate": gate, "message": message, "path": path}


def open_high_gaps(state: Dict[str, Any]) -> List[str]:
    """A warning, not a gate: the QP may sign with these open, and the audit trail records that they did."""
    return [g["id"] for g in state["s4"]["evidence_gaps"] if g["status"] == "OPEN" and g["criticality"] == "HIGH"]


def evaluate(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    failures: List[Dict[str, Any]] = []
    meta = state["meta"]

    for path in _G1_FIELDS:
        value = _value(state, path)
        missing = value in (None, "", []) or (meta.get(path) or {}).get("basis") == Basis.NOT_PROVIDED.value
        if missing:
            failures.append(_fail("G1", f"{label_for(path)} is missing.", path))
    whys = state["s3"]["five_whys"]
    if len(whys) < 3:
        failures.append(_fail("G1", "At least 3 Why steps are required.", "s3.five_whys"))

    rc_status = (meta.get("s4.primary_root_cause") or {}).get("status")
    if rc_status != ItemStatus.CONFIRMED.value:
        failures.append(_fail("G2", "Root cause not verified.", "s4.primary_root_cause"))
    rc = state["s4"].get("primary_root_cause") or {}
    if rc.get("certainty") == RootCauseCertainty.MOST_LIKELY.value and not rc.get("certainty_rationale"):
        failures.append(_fail("G2", "A most likely root cause needs a written basis.", "s4.primary_root_cause"))

    capa = state["s5"]["capa"]
    if not any(c["type"] == "CA" for c in capa):
        failures.append(_fail("G3", "No corrective action defined.", "s5.capa"))
    if not any(c["type"] == "PA" for c in capa):
        failures.append(_fail("G3", "No preventive action defined.", "s5.capa"))
    for c in capa:
        if not (c.get("owner_dept") and c.get("rationale") and c.get("due_offset_days") is not None):
            failures.append(_fail("G3", "A CAPA action lacks an owner, target or rationale.", f"s5.capa[{c['id']}]"))
    # capa_policy sets no effectiveness window for Minor deviations, so the check is required above that level.
    if (state["s2"].get("severity") or {}).get("level") != "MINOR":
        for c in capa:
            check = c.get("effectiveness_check") or {}
            if c["type"] != "CORRECTION" and not (check.get("method") and check.get("expected_change")):
                failures.append(_fail("G3", "A corrective or preventive action lacks an effectiveness check.", f"s5.capa[{c['id']}]"))

    unverified = [c for c in capa if (meta.get(f"s5.capa[{c['id']}]") or {}).get("status")
                  not in (ItemStatus.CONFIRMED.value, ItemStatus.EDITED.value)]
    if unverified:
        failures.append(_fail("G4", f"{len(unverified)} of {len(capa)} CAPA actions unverified.",
                              f"s5.capa[{unverified[0]['id']}]"))

    gaps = state["s4"]["evidence_gaps"]
    deferrals = state["review"]["gap_deferrals"]
    for g in gaps:
        if g["status"] == "DEFERRED" and not (deferrals.get(g["id"]) or {}).get("justification"):
            failures.append(_fail("G5", "A deferred gap has no QP justification.", f"s4.evidence_gaps[{g['id']}]"))

    if state["stale"]:
        first = state["stale"][0]
        failures.append(_fail("G6", f"{len(state['stale'])} item{'s' if len(state['stale']) > 1 else ''} need re-evaluation.", first))
    return failures
