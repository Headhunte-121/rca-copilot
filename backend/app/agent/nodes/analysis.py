"""LLM stages N2-N6, N8, N9. Each returns proposals; only the writer touches the draft."""
from __future__ import annotations

import json
from typing import Any, Dict, List
from uuid import UUID

from sqlalchemy import or_, select

from app.agent import capa_policy, gap_rules
from app.agent.model_gateway import LLMError, get_llm
from app.agent.nodes.common import db_session, llm_node
from app.agent.output_schemas import CapaPlanOut, CausalOut, EditOut, EvidenceOut, ExplainOut, GapsOut, IntakeOut
from app.agent.prompting import budget, format_chunks, load_prompt, retrieve
from app.agent.validators.guardrails import has_causal_language, is_terminal_operator_error
from app.ingestion import envelope_builder
from app.models.tables import Document, Investigation
from app.schemas.enums import ItemStatus
from app.schemas.registry import REGISTRY

_HELD = {ItemStatus.EDITED.value, ItemStatus.CONFIRMED.value}
GAPS_CONTEXT_CHARS = 6000  # the rules already cover the main gaps; this call only adds to them
CAPA_CONTEXT_CHARS = 4000  # enough to see the actions a source asks for and the facts behind them


def _build_envelope(state: Dict[str, Any]) -> Dict[str, Any]:
    """Persist pasted text as D0 chunks and assemble the envelope for this run's sources."""
    session_id = UUID(state["thread_id"])
    with db_session() as db:
        new_ids: List[str] = []
        anchor, warnings = None, []
        msg = (state.get("user_message") or "").strip()
        retry = (state.get("intent_args") or {}).get("retry")
        if retry:
            new_ids = list(envelope_builder.evidence_index(db, session_id).keys())
        elif msg and len(msg) >= 40:
            chunks, anchor, warnings = envelope_builder.add_user_text(db, session_id, msg)
            new_ids += [c["chunk_id"] for c in chunks]
        ids = [UUID(a) for a in state.get("attachment_ids") or []]
        docs = list(db.execute(select(Document).where(Document.id.in_(ids), Document.session_id == session_id)
                               .order_by(Document.doc_index)).scalars()) if ids else []
        index = envelope_builder.evidence_index(db, session_id)
        for d in docs:
            new_ids += [cid for cid, c in index.items() if c["document_id"] == str(d.id)]
        return envelope_builder.build_envelope(db, session_id, list(dict.fromkeys(new_ids)), docs, anchor, warnings)


def _index(state: Dict[str, Any]) -> Dict[str, Dict]:
    with db_session() as db:
        return envelope_builder.evidence_index(db, UUID(state["thread_id"]))


@llm_node("intake")
def intake(state: Dict[str, Any]) -> Dict[str, Any]:
    envelope = _build_envelope(state)
    if not envelope["chunks"]:
        return {"envelope": envelope, "failed_stages": ["intake"], "warnings": ["No readable text was found in the source."]}
    chunks = budget(envelope["chunks"])
    text, version = load_prompt("intake")
    user = (f"Candidates detected by code (a hint, verify against the text): {json.dumps(envelope['candidates'])}\n"
            f"Identifiers not found by code: {envelope['not_provided']}\n"
            f"Document date: {envelope['metadata'].get('document_date')}\n\n" + format_chunks(chunks))
    llm = get_llm()
    ctx = {"chunks": chunks, "candidates": envelope["candidates"]}
    out: IntakeOut = llm.structured(node="intake", system=text, user=user, schema=IntakeOut, tier="primary", effort="low", context=ctx)
    if has_causal_language(out.incident_summary.value or ""):  # repair once (10.7)
        repair = user + "\n\nYour previous incident_summary contained causal language. Rewrite it as objective observation only."
        out = llm.structured(node="intake", system=text, user=repair, schema=IntakeOut, tier="primary", effort="low", context=ctx)
    return {"envelope": envelope, "proposed_ops": [{"kind": "intake", "output": out.model_dump()}], "prompt_versions": [version]}


def _held_whys(draft: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [w for w in draft["s3"]["five_whys"] if (draft["meta"].get(f"s3.five_whys[{w['id']}]") or {}).get("status") in _HELD]


@llm_node("causal")
def causal(state: Dict[str, Any]) -> Dict[str, Any]:
    draft = state["draft_snapshot"]
    index = _index(state)
    query = " ".join(filter(None, [draft["s2"].get("incident_summary"), draft["s1"].get("manufacturing_stage")]))
    chunks = retrieve(sorted(index.values(), key=envelope_builder._chunk_sort_key), query + " root cause failure maintenance")
    text, version = load_prompt("causal")
    held = _held_whys(draft)
    held_text = "HELD steps written by a human (keep these): " + json.dumps(
        [{"level": w["level"], "question": w["question"], "finding": w["finding"]} for w in held]) + "\n\n" if held else ""
    user = (f"Intake summary: {draft['s2'].get('incident_summary')}\nCategory: {draft['s2'].get('deviation_category')}\n"
            f"Equipment: {draft['s1'].get('equipment_ids')}\n\n{held_text}" + format_chunks(chunks))
    llm = get_llm()
    ctx = {"chunks": chunks, "draft": draft}
    out: CausalOut = llm.structured(node="causal", system=text, user=user, schema=CausalOut, tier="primary", effort="medium", context=ctx)
    if is_terminal_operator_error(out.primary_root_cause.statement):  # repair once (10.7)
        repair = user + ("\n\nYour previous root cause stopped at operator error. State the underlying system cause, or say what "
                         "was reviewed to exclude process, procedural and system causes.")
        out = llm.structured(node="causal", system=text, user=repair, schema=CausalOut, tier="primary", effort="medium", context=ctx)
    return {"proposed_ops": [{"kind": "causal", "output": out.model_dump()}], "prompt_versions": [version]}


def _recurrence_hits(db, draft: Dict[str, Any]) -> int:
    s1, s2 = draft["s1"], draft["s2"]
    terms = []
    if s1.get("api_name"):
        terms.append(Investigation.api_name == s1["api_name"])
    if s1.get("equipment_ids"):
        terms.append(Investigation.equipment_ids.overlap(s1["equipment_ids"]))
    if not terms or not s2.get("deviation_category"):
        return 0
    return len(db.execute(select(Investigation.id).where(or_(*terms), Investigation.deviation_category == s2["deviation_category"])).all())


def _claims(draft: Dict[str, Any]) -> List[Dict[str, str]]:
    out = [{"path": f"s3.five_whys[{w['id']}]", "text": w["finding"]} for w in draft["s3"]["five_whys"]]
    rc = draft["s4"].get("primary_root_cause")
    if rc:
        out.append({"path": "s4.primary_root_cause", "text": rc["statement"]})
    return [{**c, "basis": (draft["meta"].get(c["path"]) or {}).get("basis")} for c in out]


@llm_node("gaps")
def gaps(state: Dict[str, Any]) -> Dict[str, Any]:
    draft = state["draft_snapshot"]
    index = _index(state)
    with db_session() as db:
        hits = _recurrence_hits(db, draft)
    rule_gaps = gap_rules.run_rules(draft, index.values(), hits)
    llm_gaps: List[Dict[str, Any]] = []
    versions: List[str] = []
    warnings: List[str] = []
    text, version = load_prompt("gaps")
    chunks = budget(retrieve(sorted(index.values(), key=envelope_builder._chunk_sort_key), json.dumps(_claims(draft))), GAPS_CONTEXT_CHARS)
    listed = [{"description": g["description"], "required_evidence": g["required_evidence"]} for g in rule_gaps]
    user = ("RULE_GAPS: " + json.dumps(listed) + "\nCLAIMS: " + json.dumps(_claims(draft))
            + "\n\n" + format_chunks(chunks))
    try:
        out: GapsOut = get_llm().structured(node="gaps", system=text, user=user, schema=GapsOut, tier="primary", effort="low",
                                            context={"chunks": chunks, "draft": draft})
        llm_gaps = [g.model_dump() for g in out.gaps]
        versions.append(version)
    except LLMError as e:  # rule gaps stand on their own: the scan is reported as partial, not failed
        warnings.append(e.user_message or "The AI part of the evidence scan was unavailable; rule-based gaps are still listed.")
    return {"proposed_ops": [{"kind": "gaps", "rule_gaps": rule_gaps, "llm_gaps": llm_gaps}], "prompt_versions": versions,
            "warnings": warnings}


@llm_node("capa")
def capa(state: Dict[str, Any]) -> Dict[str, Any]:
    draft = state["draft_snapshot"]
    severity = (draft["s2"].get("severity") or {}).get("level")
    windows = {t: capa_policy.window(severity, t) for t in ("CORRECTION", "CA", "PA")}
    text, version = load_prompt("capa")
    index = _index(state)
    chunks = budget(retrieve(sorted(index.values(), key=envelope_builder._chunk_sort_key), "required actions corrective preventive extent of condition validation"), CAPA_CONTEXT_CHARS)
    user = (f"Severity: {severity}\nWINDOWS (days after approval): {json.dumps(windows)}\n"
            f"Containment already done: {draft['s2'].get('immediate_containment')}\n"
            f"Root cause: {json.dumps(draft['s4'].get('primary_root_cause'))}\n"
            f"Rationale: {draft['s4'].get('mechanistic_rationale')}\nCLAIMS: {json.dumps(_claims(draft))}\n"
            f"Equipment: {draft['s1'].get('equipment_ids')}\nBatch: {draft['s1'].get('batch_number')}\n\n" + format_chunks(chunks))
    out: CapaPlanOut = get_llm().structured(node="capa", system=text, user=user, schema=CapaPlanOut, tier="primary", effort="medium",
                                            context={"draft": draft, "why_ids": [w["id"] for w in draft["s3"]["five_whys"]]})
    return {"proposed_ops": [{"kind": "capa", "output": out.model_dump()}], "prompt_versions": [version]}


def _field_listing(draft: Dict[str, Any]) -> str:
    rows: List[str] = []
    for section in ("s1", "s2"):
        for k, v in draft[section].items():
            if f"{section}.{k}" in REGISTRY:
                rows.append(f"{section}.{k} = {json.dumps(v)}")
    for w in draft["s3"]["five_whys"]:
        rows.append(f"s3.five_whys[{w['id']}].finding (Why {w['level']}) = {json.dumps(w['finding'])}")
    rows.append(f"s4.primary_root_cause = {json.dumps(draft['s4'].get('primary_root_cause'))}")
    rows.append(f"s4.mechanistic_rationale = {json.dumps(draft['s4'].get('mechanistic_rationale'))}")
    for c in draft["s5"]["capa"]:
        rows.append(f"s5.capa[{c['id']}] ({c['type']}) action={json.dumps(c['action'])} owner_dept={c['owner_dept']} "
                    f"due_offset_days={c['due_offset_days']}; settable: .action .owner_dept .due_offset_days .rationale")
    return "\n".join(rows)


@llm_node("editor")
def editor(state: Dict[str, Any]) -> Dict[str, Any]:
    draft = state["draft_snapshot"]
    text, version = load_prompt("editor")
    recent = (state.get("messages") or [])[-6:]
    history = "\n".join(f"{m['role']}: {m['content'][:300]}" for m in recent[:-1])
    user = f"FIELDS:\n{_field_listing(draft)}\n\nRecent conversation:\n{history}\n\nUser's change request: {state['user_message']}"
    out: EditOut = get_llm().structured(node="editor", system=text, user=user, schema=EditOut, tier="fast", effort="low",
                                        context={"message": state["user_message"], "draft": draft})
    if out.clarification_needed and not out.ops:
        return {"reply_text": out.clarification_needed, "prompt_versions": [version]}
    return {"proposed_ops": [{"kind": "edit", "ops": [o.model_dump() for o in out.ops]}], "prompt_versions": [version]}


@llm_node("evidence")
def evidence(state: Dict[str, Any]) -> Dict[str, Any]:
    envelope = _build_envelope(state)
    draft = state["draft_snapshot"]
    open_gaps = [g for g in draft["s4"]["evidence_gaps"] if g["status"] == "OPEN"]
    actions: List[Dict[str, Any]] = []
    versions: List[str] = []
    citations: List[Dict[str, Any]] = []
    if open_gaps and envelope["chunks"]:
        text, version = load_prompt("evidence")
        chunks = budget(envelope["chunks"])
        user = "OPEN_GAPS: " + json.dumps([{"id": g["id"], "required_evidence": g["required_evidence"]} for g in open_gaps]) \
               + "\n\n" + format_chunks(chunks)
        out: EvidenceOut = get_llm().structured(node="evidence", system=text, user=user, schema=EvidenceOut, tier="primary", effort="low",
                                                context={"chunks": chunks, "gaps": open_gaps})
        known = {c["chunk_id"]: c for c in chunks}
        ids = {g["id"] for g in open_gaps}
        versions.append(version)
        for m in out.matches:  # proposals only; a human confirms each resolution
            refs = [c for c in m.chunk_ids if c in known]
            if m.gap_id not in ids or not refs:
                continue
            actions.append({"type": "resolve_gap", "label": f"Resolve {m.gap_id} with {refs[0]}",
                            "path": f"s4.evidence_gaps[{m.gap_id}]",
                            "note": f"Evidence reviewed: {refs[0]}. {m.rationale}"})
    return {"envelope": envelope, "reply_actions": actions, "prompt_versions": versions, "citations": citations}


@llm_node("explain")
def explain(state: Dict[str, Any]) -> Dict[str, Any]:
    draft = state["draft_snapshot"]
    text, version = load_prompt("explain")
    view = {k: draft[k] for k in ("s1", "s2", "s3", "s4", "s5")}
    provenance = {k: [{"chunk": p.get("chunk_id"), "snippet": p.get("snippet")} for p in (m.get("provenance") or [])][:2]
                  for k, m in draft["meta"].items() if m.get("provenance")}
    basis = {k: m.get("basis") for k, m in draft["meta"].items()}
    user = (f"RECORD: {json.dumps(view)[:16000]}\nBASIS: {json.dumps(basis)[:3000]}\nPROVENANCE: {json.dumps(provenance)[:5000]}\n\n"
            f"Question: {state['user_message']}")
    out: ExplainOut = get_llm().structured(node="explain", system=text, user=user, schema=ExplainOut, tier="fast", effort="low",
                                           context={"message": state["user_message"], "draft": draft})
    return {"reply_text": out.text, "prompt_versions": [version]}
