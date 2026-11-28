"""N11 respond and canned replies. Built from what was actually applied, so the reply cannot misreport a change."""
from __future__ import annotations

import json
import uuid
from typing import Any, Dict, List
from uuid import UUID

from app.agent import state as run_state
from app.agent.nodes.common import FAILURE_LABELS, LABELS, db_session
from app.models.tables import ChatMessage
from app.schemas.registry import get_value, label_for, parse_path

REFUSAL = ("I can't confirm or sign for you. Root cause verification, gap decisions and the signature must come from an "
           "authorized reviewer, using the controls in the form.")
GREETING = "Hello. Paste an incident report, drop a document, or ask for a change to the record."
NO_DRAFT = "There's no investigation to change yet. Paste an incident report or drop a document to start."
INGEST_MODE = "This investigation already has content. Replace the current investigation, or add this as new evidence?"
MAX_CITATIONS = 8


def _fmt(value: Any) -> str:
    if value is None:
        return "empty"
    if isinstance(value, dict):
        if "value" in value and "unit" in value:
            v = value["value"]
            return f"{int(v) if float(v).is_integer() else v} {value['unit']}"
        if "level" in value:
            return str(value["level"]).title()
        return "(updated)"
    if isinstance(value, list):
        return ", ".join(str(v) for v in value) or "empty"
    text = str(value)
    return text if len(text) <= 80 else text[:77] + "…"


def _stale_text(paths: List[str], draft: Dict[str, Any]) -> str:
    whys: List[int] = []
    others: List[str] = []
    for p in paths:
        if p.startswith("s3.five_whys["):
            step = get_value(draft, p)
            if step:
                whys.append(step["level"])
        elif p.startswith("s4.primary_root_cause"):
            others.append("the root cause")
        elif p.startswith("s5.capa["):
            if "linked CAPA actions" not in others:
                others.append("linked CAPA actions")
    parts: List[str] = []
    if whys:
        whys.sort()
        parts.append(f"Why {whys[0]}" if len(whys) == 1 else f"Why {whys[0]}-{whys[-1]}")
    parts += others
    if not parts:
        return ""
    joined = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
    return f"{joined} may no longer hold. Re-evaluate them?"


def _dedupe_citations(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen, out = set(), []
    for c in items:
        cid = c.get("chunk_id")
        if cid and cid not in seen:
            seen.add(cid)
            out.append(c)
    return out[:MAX_CITATIONS]


def _ingest_text(state: Dict[str, Any]) -> str:
    draft = state["draft_snapshot"]
    s1, s3, s4, s5 = draft["s1"], draft["s3"], draft["s4"], draft["s5"]
    envelope = state.get("envelope") or {}
    meta = envelope.get("metadata") or {}
    name = meta.get("file_name")
    head = f"Parsed **{name}** ({meta.get('total_pages')} page{'s' if meta.get('total_pages') != 1 else ''}). " if name else "Read your incident text. "
    filled = []
    if s1.get("batch_number"):
        filled.append(f"batch **{s1['batch_number']}**")
    if s1.get("manufacturing_stage"):
        filled.append(f"stage **{s1['manufacturing_stage']}**")
    if s1.get("equipment_ids"):
        filled.append(f"equipment **{', '.join(s1['equipment_ids'])}**")
    body = [head + ("Filled " + ", ".join(filled) + ". " if filled else "")]
    done = state.get("completed_stages") or []
    if "causal" in done:
        body.append(f"Built a 5-Whys chain ({len(s3['five_whys'])} steps) and a 6M view. ")
    if "gaps" in done:
        open_gaps = [g for g in s4["evidence_gaps"] if g["status"] == "OPEN"]
        high = sum(1 for g in open_gaps if g["criticality"] == "HIGH")
        if open_gaps:
            body.append(f"**{len(open_gaps)} evidence gap{'s' if len(open_gaps) != 1 else ''}** need attention ({high} high). ")
        else:
            body.append("No open evidence gaps identified by AI scan. ")
    if "capa" in done:
        fixes = sum(1 for c in s5["capa"] if c["type"] == "CORRECTION")
        ca = sum(1 for c in s5["capa"] if c["type"] == "CA")
        pa = sum(1 for c in s5["capa"] if c["type"] == "PA")
        body.append(f"Drafted {fixes + ca + pa} actions ({fixes} correction{'s' if fixes != 1 else ''}, {ca} CA, {pa} PA). ")
    body.append("All causes are suggestions until you confirm them.")
    return "".join(body)


def _edit_text(state: Dict[str, Any]) -> str:
    changes: List[str] = []
    for patch in state.get("applied") or []:
        for op in patch["ops"]:
            kind = op["op"]
            if kind == "set":
                changes.append(f"**{label_for(op['path'])}** {_fmt(op.get('old_value'))} → {_fmt(op.get('value'))}")
            elif kind == "add":
                changes.append(f"Added **{label_for(op['path'])}**: {_fmt(op['value'].get('action') or op['value'].get('text'))}")
            elif kind == "remove":
                changes.append(f"Removed **{label_for(op['path'])}**")
    if not changes:
        return "That didn't change anything: the record already holds those values."
    return "Updated " + " and ".join(changes) + ". Nothing else changed."


def _failure_text(failed: List[str], completed: List[str]) -> str:
    done = [LABELS[s] for s in completed if s in LABELS]
    what = ", ".join(FAILURE_LABELS.get(s, s) for s in failed)
    prefix = (done[-1] + ", but " if done else "")
    sentence = f"{prefix}{what} failed."
    return sentence[0].upper() + sentence[1:] + " The record is unchanged beyond what is shown. Retry?"


def respond(state: Dict[str, Any]) -> Dict[str, Any]:
    ctx = run_state.context(state["run_id"])
    session_id = UUID(state["thread_id"])
    intent = state.get("intent")
    draft = state.get("draft_snapshot") or {}
    actions: List[Dict[str, Any]] = list(state.get("reply_actions") or [])
    warnings = list(dict.fromkeys(state.get("warnings") or []))
    citations = _dedupe_citations(state.get("citations") or [])
    failed = list(dict.fromkeys(state.get("failed_stages") or []))
    completed = state.get("completed_stages") or []
    applied = state.get("applied") or []
    last_version = applied[-1]["to_version"] if applied else None
    text = state.get("reply_text")

    if intent == "REFUSE":
        text = REFUSAL
    elif intent == "NO_DRAFT":
        text = NO_DRAFT
    elif intent == "SMALLTALK":
        text = GREETING
    elif intent == "NEEDS_INGEST_MODE":
        text = INGEST_MODE
        actions = [{"type": "ingest_mode", "label": "Replace investigation", "mode": "REPLACE"},
                   {"type": "ingest_mode", "label": "Add as new evidence", "mode": "ADD_EVIDENCE"}]
    elif text:
        pass  # clarifying question, or an explain answer
    elif failed and not (intent == "EDIT" and applied):
        text = _failure_text(failed, completed)
        retry = failed if "intake" not in failed else ["intake"]
        actions.append({"type": "retry", "label": "Retry", "stages": retry})
    elif intent == "INGEST":
        text = _ingest_text(state)
    elif intent == "EDIT":
        text = _edit_text(state)
        if applied:
            actions.append({"type": "undo", "label": "Undo", "to_version": last_version})
            stale = applied[-1].get("stale_added") or []
            stale_text = _stale_text(stale, draft)
            if stale_text:
                text += " " + stale_text
                actions.append({"type": "regenerate", "label": "Re-evaluate", "stages": ["causal", "gaps", "capa"]})
    elif intent == "REGENERATE":
        text = "Re-evaluated " + ", ".join(LABELS[s].lower() for s in completed if s in LABELS) + ". Items you edited or confirmed were kept."
    elif intent == "EVIDENCE":
        matches = [a for a in actions if a["type"] == "resolve_gap"]
        text = (f"Added the document as evidence and re-scanned gaps. It appears to address {len(matches)} open gap"
                f"{'s' if len(matches) != 1 else ''}. Review each one below; nothing was closed automatically."
                if matches else "Added the document as evidence and re-scanned gaps. It didn't clearly close any open gap.")
    else:
        text = GREETING

    message_id = uuid.uuid4()
    with db_session() as db:
        db.add(ChatMessage(id=message_id, session_id=session_id, role="assistant", content=text, citations=citations,
                           warnings=warnings, actions=actions, patch_to_version=last_version, run_id=ctx.run_id))
    ctx.emit("message.final", {"message_id": str(message_id), "text": text, "citations": citations, "warnings": warnings,
                               "actions": actions, "patch_to_version": last_version})
    return {"messages": [{"role": "assistant", "content": text[:1000]}]}


def gate_causal(state: Dict[str, Any]) -> str:
    return "respond" if "intake" in (state.get("failed_stages") or []) else "causal"


def gate_fanout(state: Dict[str, Any]) -> List[str]:
    if "causal" in (state.get("failed_stages") or []):
        return ["respond"]
    if state.get("intent") == "REGENERATE":
        stages = [s for s in (state.get("stages") or []) if s in ("gaps", "capa")]
        return stages or ["respond"]
    return ["gaps", "capa"]
