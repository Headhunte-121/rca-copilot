"""N7 validate_and_write: the only node that touches the draft. Then applies via the patch engine."""
from __future__ import annotations

import copy
import re
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from pydantic import ValidationError

from app.agent import capa_policy
from app.agent import state as run_state
from app.agent.model_gateway import model_id
from app.agent.nodes.common import db_session
from app.agent.validators import guardrails, patch_whitelist
from app.agent.validators.grounding import Corpus, ground_claim, ground_scalar, ground_tags
from app.core.errors import ProblemError
from app.ingestion import envelope_builder
from app.ingestion.pharma_norm import INSTRUMENT_RE
from app.schemas.enums import ItemStatus, MCategory, PatchSource, RecordStatus
from app.schemas.form_state import CapaItem, normalize_state
from app.schemas.registry import get_value, item_path
from app.services import draft_store, patch_engine
from app.services.patch_engine import AI_ACTOR, PatchRejected

_HELD = {ItemStatus.EDITED.value, ItemStatus.CONFIRMED.value}
_MS = [m.value for m in MCategory]
MIN_WHYS = 3
_RULE_RECORDS = {  # the kind of record each rule already asks for
    "R-GAP-01": re.compile(r"(?i)\b(?:teardown|inspection|corrosion|failure analysis)\b"),
    "R-GAP-02": re.compile(r"(?i)\bcalibrat"),
    "R-GAP-03": re.compile(r"(?i)\b(?:chromatogram|lab(?:oratory)? notebook|phase[- ]?(?:i|1)\b)"),
    "R-GAP-04": re.compile(r"(?i)\b(?:CoA|certificate of analysis|retest)\b"),
    "R-GAP-05": re.compile(r"(?i)\b(?:training|SOP version)\b"),
    "R-GAP-07": re.compile(r"(?i)\b(?:PM|preventive maintenance|maintenance (?:log|record|history)|work order|CMMS)\b"),
    "R-GAP-08": re.compile(r"(?i)\b(?:similar deviation|deviation history|recurrence)"),
    "R-GAP-09": re.compile(r"(?i)\b(?:other batches|impact assessment|shared equipment)\b"),
}
_SIMPLE_S1 = ["deviation_ref", "incident_source", "occurrence_date", "detection_date", "api_name", "pharmacopoeial_grade",
              "batch_number", "manufacturing_stage"]


def _next_id(existing: List[Dict[str, Any]], prefix: str, taken: Optional[set] = None) -> str:
    used = [int(m.group(1)) for x in existing for m in [re.match(rf"{prefix}_(\d+)$", x["id"])] if m]
    n = max(used, default=0) + 1
    while taken and f"{prefix}_{n}" in taken:
        n += 1
    return f"{prefix}_{n}"


def _held(state: Dict[str, Any], path: str) -> bool:
    return (state["meta"].get(path) or {}).get("status") in _HELD


def _set(state, path: str, value: Any, basis: Optional[str], provenance: Optional[List[Dict]] = None) -> Dict[str, Any]:
    return {"op": "set", "path": path, "value": value, "old_value": get_value(state, path), "basis": basis, "provenance": provenance or []}


def _intake_ops(state, out: Dict[str, Any], corpus: Corpus) -> Tuple[List[Dict], List[str], List[Dict]]:
    ops, warnings, cites = [], [], []
    for name in _SIMPLE_S1:
        f = out[name]
        path = f"s1.{name}"
        value, basis, prov, warn = ground_scalar(path, f["value"], f["basis"], f["chunk_ids"], corpus)
        warnings += warn
        ops.append(_set(state, path, value, basis, prov))
        if name in ("batch_number", "manufacturing_stage", "deviation_ref"):
            cites += prov
    eq = out["equipment_ids"]
    tags, basis, prov, warn = ground_tags(eq["value"], eq["chunk_ids"], corpus)
    warnings += warn
    cites += prov
    ops.append(_set(state, "s1.equipment_ids", tags, basis, prov))
    q = out["affected_quantity"]
    if q.get("value") is not None and q.get("unit"):
        value = {"value": q["value"], "unit": q["unit"]}
        _, basis, prov, _ = ground_scalar("s1.affected_quantity", value, q["basis"], q["chunk_ids"], corpus)
        ops.append(_set(state, "s1.affected_quantity", value, basis, prov))
    ops.append(_set(state, "s2.deviation_category", out["deviation_category"], "INFERRED"))
    sev = out["severity"]
    ops.append(_set(state, "s2.severity", {"level": sev["level"], "rationale": sev["rationale"]},
                    "EXTRACTED" if sev["chunk_ids"] else "INFERRED", _links(sev["chunk_ids"], corpus)))
    summary = out["incident_summary"]
    text = summary["value"]
    if text and guardrails.has_causal_language(text):
        text, removed = guardrails.strip_causal_sentences(text)
        if removed:
            warnings.append("Removed causal language from the incident summary; causes belong in Section 3.")
    value, basis, prov, warn = ground_scalar("s2.incident_summary", text or None, summary["basis"], summary["chunk_ids"], corpus)
    warnings += warn
    ops.append(_set(state, "s2.incident_summary", value, basis, prov))
    cont = out["immediate_containment"]
    value, basis, prov, warn = ground_scalar("s2.immediate_containment", cont["value"], cont["basis"], cont["chunk_ids"], corpus)
    warnings += warn
    if basis == "INFERRED":  # containment is a fact or absent; an inferred one must not satisfy G1
        warnings.append("Containment could not be traced to a source, so it was left empty.")
        value, basis, prov = None, "NOT_PROVIDED", []
    ops.append(_set(state, "s2.immediate_containment", value, basis, prov))
    for k, v in (out.get("impact_assessment") or {}).items():
        if v:
            ops.append(_set(state, f"s2.impact_assessment.{k}", v, "INFERRED"))
    if out.get("proposed_disposition"):
        ops.append(_set(state, "s2.proposed_disposition", out["proposed_disposition"], "INFERRED"))
    return ops, warnings, cites


def _links(chunk_ids, corpus: Corpus) -> List[Dict]:
    from app.ingestion.provenance import links
    return links(chunk_ids, corpus.index)


def _without_guessed_tail(whys: List[Dict], held_levels: set, corpus: Corpus) -> List[Dict]:
    """A chain ends where the evidence does: one inferred step may follow it as a hypothesis, not a run of guesses."""
    def guessed(level: int) -> bool:
        w = whys[level - 1]
        return level not in held_levels and ground_claim(w["finding"], w["basis"], w["evidence_chunk_ids"], corpus)[0] == "INFERRED"

    end = len(whys)
    while end > MIN_WHYS and guessed(end) and guessed(end - 1):
        end -= 1
    return whys[:end]


def _causal_ops(state, out: Dict[str, Any], corpus: Corpus) -> Tuple[List[Dict], List[str], List[Dict]]:
    ops: List[Dict] = []
    warnings: List[str] = []
    cites: List[Dict] = []
    existing = {w["id"]: w for w in state["s3"]["five_whys"]}
    held_levels = {w["level"] for w in state["s3"]["five_whys"] if _held(state, f"s3.five_whys[{w['id']}]")}
    wanted_ids = set()
    derived: Dict[str, List[Tuple[str, List[Dict]]]] = {m: [] for m in _MS}  # causes already categorized elsewhere
    proposed = out["five_whys"][:7]
    whys = _without_guessed_tail(proposed, held_levels, corpus)
    if len(whys) < len(proposed):
        warnings.append(f"Removed {len(proposed) - len(whys)} Why step{'s' if len(proposed) - len(whys) > 1 else ''} with no support in the source. The evidence gaps list what would be needed to go further.")
    summary = state["s2"].get("incident_summary") or ""

    def is_cause(level: int, finding: str) -> bool:  # the first step may only restate the observed problem
        return level > 1 or not _same_cause(finding, summary)

    for i, w in enumerate(whys, start=1):
        wid = f"why_{i}"
        path = f"s3.five_whys[{wid}]"
        wanted_ids.add(wid)
        if i in held_levels:
            held = next(x for x in state["s3"]["five_whys"] if x["level"] == i)
            if is_cause(i, held["finding"]) and held.get("m_category"):
                derived[held["m_category"]].append((held["finding"], held.get("evidence") or []))
            continue
        basis, prov, warn = ground_claim(w["finding"], w["basis"], w["evidence_chunk_ids"], corpus)
        warnings += warn
        cites += prov[:1]
        if is_cause(i, w["finding"]):
            derived[w["m_category"]].append((w["finding"], prov))
        item = {"id": wid, "level": i, "question": w["question"], "finding": w["finding"], "m_category": w["m_category"], "evidence": prov}
        if wid in existing:
            ops.append({"op": "set", "path": path, "value": item, "old_value": existing[wid], "basis": basis, "provenance": prov})
        else:
            ops.append({"op": "add", "path": "s3.five_whys", "value": item, "basis": basis, "provenance": prov})
    for wid, w in existing.items():
        if wid not in wanted_ids and w["level"] not in held_levels:
            ops.append({"op": "remove", "path": f"s3.five_whys[{wid}]", "old_value": w})

    rc = out["primary_root_cause"]
    rc_path = "s4.primary_root_cause"
    if guardrails.is_terminal_operator_error(rc["statement"]):
        warnings.append("Rejected a root cause that stopped at operator error without justification. Process, procedural and system causes still need to be addressed.")
        if not _held(state, rc_path) and state["s4"].get("primary_root_cause"):
            ops.append(_set(state, rc_path, None, "NOT_PROVIDED"))
    else:
        basis, prov, warn = ground_claim(rc["statement"], rc["basis"], rc["chunk_ids"], corpus)
        warnings += warn
        # A suggestion is never "actual": only a person can decide that, in the review step.
        ops.append(_set(state, rc_path, {"statement": rc["statement"], "m_category": rc["m_category"], "certainty": "MOST_LIKELY",
                                         "certainty_rationale": rc.get("certainty_rationale")}, basis, prov))
    if out.get("mechanistic_rationale"):
        ops.append(_set(state, "s4.mechanistic_rationale", out["mechanistic_rationale"], "INFERRED"))

    for c in out.get("contributing_factors") or []:
        if c.get("m_category"):
            derived[c["m_category"]].append((c["text"], []))

    primary_m = rc["m_category"]
    counter = 0
    for m in _MS:
        branch = out["fishbone"][m]
        factors = []
        for f in branch["factors"]:
            counter += 1
            prov = _links(f["chunk_ids"], corpus)
            factors.append({"id": f"fb_{counter}", "text": f["text"], "is_primary": bool(f["is_primary"]) and m == primary_m, "evidence": prov})
        # Both views describe one investigation: a cause tagged to a category must show on that branch.
        for text, prov in derived[m]:
            same = next((f for f in factors if _same_cause(f["text"], text)), None)
            if same:
                same["evidence"] = same["evidence"] or prov  # keep the citation the Why already has
            else:
                counter += 1
                factors.append({"id": f"fb_{counter}", "text": text, "is_primary": False, "evidence": prov})
        if m == primary_m and factors and not any(f["is_primary"] for f in factors):
            factors[0]["is_primary"] = True
        just = branch.get("ruled_out_justification")
        records = _links(branch.get("ruled_out_chunk_ids") or [], corpus)
        if factors:
            st = "FACTORS_IDENTIFIED" if any(f["evidence"] for f in factors) else "SUSPECTED"
        elif branch["state"] == "RULED_OUT" and just and records:  # absence of evidence is not a rule-out
            st = "RULED_OUT"
        else:
            st = "NOT_EVALUATED"
        ruled_out = st == "RULED_OUT"
        value = {"state": st, "ruled_out_justification": just if ruled_out else None,
                 "ruled_out_evidence": records if ruled_out else [], "factors": factors}
        ops.append(_set(state, f"s3.fishbone.{m}", value, "INFERRED"))

    current_cf = {c["id"]: c for c in state["s4"]["contributing_factors"]}
    wanted = set()
    for i, c in enumerate(out.get("contributing_factors") or [], start=1):
        cid = f"cf_{i}"
        wanted.add(cid)
        if _held(state, f"s4.contributing_factors[{cid}]"):
            continue
        item = {"id": cid, "text": c["text"], "m_category": c.get("m_category")}
        if cid in current_cf:
            ops.append({"op": "set", "path": f"s4.contributing_factors[{cid}]", "value": item, "old_value": current_cf[cid], "basis": "INFERRED"})
        else:
            ops.append({"op": "add", "path": "s4.contributing_factors", "value": item, "basis": "INFERRED"})
    for cid, c in current_cf.items():
        if cid not in wanted and not _held(state, f"s4.contributing_factors[{cid}]"):
            ops.append({"op": "remove", "path": f"s4.contributing_factors[{cid}]", "old_value": c})
    return ops, warnings, cites


def _tokens(text: str) -> set:
    return set(re.findall(r"[a-z0-9-]{4,}", (text or "").lower()))


def _similar(a: str, b: str) -> bool:
    ta, tb = _tokens(a), _tokens(b)
    return bool(ta and tb) and len(ta & tb) / max(1, len(ta | tb)) >= 0.55


def _same_cause(a: str, b: str) -> bool:
    """One branch, one cause: a short factor and a full Why finding share most of the shorter one's words."""
    ta, tb = _tokens(a), _tokens(b)
    return bool(ta and tb) and len(ta & tb) / min(len(ta), len(tb)) >= 0.55


def _repeats_rule(ai_gap: Dict, rule_gap: Dict) -> bool:
    """The same kind of record for the same tags. A request naming another instrument is a different record."""
    topic = _RULE_RECORDS.get(rule_gap.get("rule_id"))
    wanted = ai_gap["required_evidence"]
    if not topic or not topic.search(wanted):
        return False
    return set(INSTRUMENT_RE.findall(wanted)) <= set(INSTRUMENT_RE.findall(rule_gap["required_evidence"]))


def _gap_ops(state, rule_gaps: List[Dict], llm_gaps: List[Dict]) -> List[Dict]:
    ops: List[Dict] = []
    current = list(state["s4"]["evidence_gaps"])
    by_key = {g.get("dedupe_key"): g for g in current if g.get("dedupe_key")}
    allowed_paths = {f"s3.five_whys[{w['id']}]" for w in state["s3"]["five_whys"]} | {"s4.primary_root_cause"}
    desired = list(rule_gaps)
    for g in llm_gaps:
        if any(_repeats_rule(g, r) or _similar(g["required_evidence"], r["required_evidence"]) or _similar(g["description"], r["description"]) for r in rule_gaps):
            continue
        linked = [p for p in g.get("linked_paths") or [] if p in allowed_paths]
        if not linked:  # an evidence request must test a specific claim
            continue
        # AI requests are advice: high priority is reserved for the deterministic rules.
        criticality = "MEDIUM" if g.get("criticality") == "HIGH" else g.get("criticality")
        desired.append({**g, "criticality": criticality, "rule_id": None, "status": "OPEN", "resolution_note": None, "linked_paths": linked,
                        "dedupe_key": "LLM:" + "-".join(sorted(_tokens(g["required_evidence"]))[:6])})
    taken: set = set()
    for g in desired:
        existing = by_key.get(g["dedupe_key"])
        if existing:
            if existing["status"] != "OPEN":
                continue  # human closed it; the AI cannot reopen or change it
            value = {**g, "id": existing["id"]}
            if value != existing or f"s4.evidence_gaps[{existing['id']}]" in state["stale"]:
                ops.append({"op": "set", "path": f"s4.evidence_gaps[{existing['id']}]", "value": value, "old_value": existing, "basis": "INFERRED"})
        else:
            gid = _next_id(current, "gap", taken)
            taken.add(gid)
            ops.append({"op": "add", "path": "s4.evidence_gaps", "value": {**g, "id": gid}, "basis": "INFERRED"})
    return ops


def _capa_ops(state, out: Dict[str, Any], is_regen: bool) -> Tuple[List[Dict], List[str]]:
    ops: List[Dict] = []
    warnings: List[str] = []
    severity = (state["s2"].get("severity") or {}).get("level")
    current = state["s5"]["capa"]
    replaceable = [c for c in current if not _held(state, f"s5.capa[{c['id']}]")]
    valid_addresses = {f"s3.five_whys[{w['id']}]" for w in state["s3"]["five_whys"]} | {"s4.primary_root_cause"}
    pool = [c["id"] for c in replaceable]
    taken: set = {c["id"] for c in current}
    used: set = set()
    for action in out["actions"]:
        text = f"{action['action']} {action['rationale']}"
        if guardrails.names_a_person(text):
            warnings.append("Dropped a CAPA action that named a person; owners are departments only.")
            continue
        due = capa_policy.clamp_offset(severity, action["type"], action.get("due_offset_days"))
        eff = action.get("effectiveness_check") if action["type"] != "CORRECTION" else None
        if eff:
            review_at = capa_policy.clamp_effectiveness(severity, eff.get("due_offset_days"))
            eff = {"method": eff["method"], "expected_change": eff.get("expected_change"),
                   "due_offset_days": due if review_at is None else review_at}
        if pool:
            cid = pool.pop(0)
        else:
            cid = _next_id(current, "capa", taken)
            taken.add(cid)
        used.add(cid)
        item = {"id": cid, "type": action["type"], "action": action["action"], "owner_dept": action["owner_dept"],
                "due_offset_days": due,
                "due_date": None, "rationale": action["rationale"],
                "addresses": [a for a in action.get("addresses") or [] if a in valid_addresses], "status": "PLANNED",
                "effectiveness_check": eff}
        existing = next((c for c in current if c["id"] == cid), None)
        if existing:
            ops.append({"op": "set", "path": f"s5.capa[{cid}]", "value": item, "old_value": existing, "basis": "INFERRED"})
        else:
            ops.append({"op": "add", "path": "s5.capa", "value": item, "basis": "INFERRED"})
    for c in replaceable:
        if c["id"] not in used:
            ops.append({"op": "remove", "path": f"s5.capa[{c['id']}]", "old_value": c})
    types = {o["value"]["type"] for o in ops if o["op"] in ("set", "add")} | {c["type"] for c in current if _held(state, f"s5.capa[{c['id']}]")}
    if not {"CA", "PA"} <= types:
        warnings.append("The CAPA plan does not yet include both a corrective and a preventive action.")
    return ops, warnings


def _edit_ops(state, proposals: List[Dict], message: str, message_id: Optional[str], corpus: Corpus) -> Tuple[List[Dict], List[str]]:
    """Resolve chat edits: old values come from code, untargeted paths are rejected (invariance, AT-06)."""
    ops: List[Dict] = []
    warnings: List[str] = []
    provenance = [{"kind": "USER_STATEMENT", "message_id": message_id}]
    for p in proposals:
        path, value, kind = p["path"], p.get("value"), p.get("op", "set")
        if not patch_whitelist.is_targeted(message, path, value):
            warnings.append(f"Ignored a change to {path}: your message did not mention it.")
            continue
        if kind == "remove":
            current = get_value(state, path)
            if current is None:
                warnings.append(f"Nothing found at {path}.")
                continue
            ops.append({"op": "remove", "path": path, "old_value": current})
            continue
        if kind == "add":
            if path != "s5.capa" or not isinstance(value, dict):
                warnings.append(f"Only CAPA actions can be added from chat ({path}).")
                continue
            severity = (state["s2"].get("severity") or {}).get("level")
            item = {**value, "id": _next_id(state["s5"]["capa"], "capa"), "due_date": None, "status": "PLANNED",
                    "addresses": value.get("addresses") or [], "effectiveness_check": value.get("effectiveness_check")}
            item.setdefault("rationale", "Added at the user's request.")
            if item.get("due_offset_days") is None and item.get("type") in ("CORRECTION", "CA", "PA"):
                item["due_offset_days"] = capa_policy.window(severity, item["type"])[1]
            ops.append({"op": "add", "path": path, "value": item, "basis": "USER_ENTERED", "provenance": provenance})
            continue
        if path == "s2.severity" or path == "s2.severity.level":
            level = value.get("level") if isinstance(value, dict) else value
            rationale = value.get("rationale") if isinstance(value, dict) else None
            old = state["s2"].get("severity") or {}
            value = {"level": str(level).upper(), "rationale": rationale or f"Rationale pending your input (changed from {old.get('level') or 'unset'})."}
            path = "s2.severity"
        if path in ("s1.batch_number", "s1.deviation_ref") and isinstance(value, str) and not corpus.contains(value):
            warnings.append(f"{value} is not in any source document. Recorded as your statement, not as documentary evidence.")
        if path == "s1.equipment_ids" and isinstance(value, str):
            value = [value]
        ops.append({"op": "set", "path": path, "value": value, "old_value": get_value(state, path), "basis": "USER_ENTERED", "provenance": provenance})
    return ops, warnings


def write(state: Dict[str, Any], stage: str) -> Dict[str, Any]:
    """Validate this stage's proposals and apply them as one atomic patch; emits the `patch` event."""
    ctx = run_state.context(state["run_id"])
    session_id = UUID(state["thread_id"])
    proposals = state.get("proposed_ops") or []
    intent = state.get("intent")
    source = {"INGEST": PatchSource.AI_INGEST.value, "EDIT": PatchSource.AI_EDIT.value}.get(intent, PatchSource.AI_REGEN.value)
    if intent == "EVIDENCE":
        source = PatchSource.AI_REGEN.value
    warnings: List[str] = []
    citations: List[Dict] = []
    updates: Dict[str, Any] = {"proposed_ops": None}

    with db_session() as db:
        current = copy.deepcopy(draft_store.get_state(db, session_id))
        corpus = Corpus(envelope_builder.evidence_index(db, session_id))
        ops: List[Dict] = []
        explicit = False
        for p in proposals:
            kind = p["kind"]
            if kind == "intake":
                o, w, c = _intake_ops(current, p["output"], corpus)
            elif kind == "causal":
                o, w, c = _causal_ops(current, p["output"], corpus)
            elif kind == "gaps":
                o, w, c = _gap_ops(current, p["rule_gaps"], p["llm_gaps"]), [], []
            elif kind == "capa":
                o, w = _capa_ops(current, p["output"], intent != "INGEST")
                c = []
            elif kind == "edit":
                o, w = _edit_ops(current, p["ops"], state.get("user_message") or "", state.get("message_id"), corpus)
                c = []
                explicit = True
            else:
                continue
            ops += o
            warnings += w
            citations += c
        ops = [op for op in ops if op.get("op") != "set" or op.get("path")]
        kept, filter_warnings = patch_whitelist.filter_ai_ops(ops, current, explicit)
        warnings += filter_warnings

        record_updates = None
        versions = list(dict.fromkeys(state.get("prompt_versions") or []))
        detail = {"prompt_version": versions, "model_id": model_id("fast" if source == PatchSource.AI_EDIT.value else "primary")}
        if stage == "final" and intent == "INGEST" and current["record"]["status"] == RecordStatus.PENDING_INVESTIGATION.value:
            if current["s3"]["five_whys"] and (current["s1"].get("batch_number") or current["s2"].get("incident_summary")):
                record_updates = {"status": RecordStatus.READY_FOR_REVIEW.value}

        try:
            patch = patch_engine.apply_patch(db, session_id, kept, source, AI_ACTOR, run_id=ctx.run_id, explicit=explicit,
                                             request_id=ctx.request_id, detail=detail, record_updates=record_updates)
        except (PatchRejected, ProblemError) as e:
            db.rollback()
            if explicit:
                return {**updates, "reply_text": f"I couldn't apply that: {e.detail} Nothing was changed.",
                        "warnings": warnings}
            return {**updates, "warnings": warnings + [f"A proposed update was rejected: {e.detail}"],
                    "failed_stages": [stage]}
        latest = copy.deepcopy(draft_store.get_state(db, session_id))

    updates["draft_snapshot"] = latest
    updates["warnings"] = warnings
    updates["citations"] = citations
    if patch:
        ctx.emit("patch", patch)
        updates["applied"] = [{"to_version": patch["to_version"], "ops": patch["ops"], "summary": patch["summary"],
                               "stale_added": patch.get("stale_added") or [], "source": source}]
    return updates


def write_intake(state: Dict[str, Any]) -> Dict[str, Any]:
    return write(state, "intake")


def write_causal(state: Dict[str, Any]) -> Dict[str, Any]:
    return write(state, "causal")


def write_final(state: Dict[str, Any]) -> Dict[str, Any]:
    return write(state, "final")
