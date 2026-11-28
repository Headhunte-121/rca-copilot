"""N0 load_context and N1 router. Deterministic pre-checks first, then a closed-label LLM call."""
from __future__ import annotations

import re
from typing import Any, Dict, List
from uuid import UUID

from app.agent.model_gateway import LLMError, get_llm
from app.agent.nodes.common import db_session
from app.agent.output_schemas import RouterOut
from app.agent.prompting import load_prompt
from app.ingestion.email_parser import INCIDENT_SHAPE
from app.services import draft_store

_LONG_INCIDENT = 400  # a short incident memo passes this; chat edits stay under it.
_FIELD_WORDS = re.compile(r"(?i)\b(?:batch|lot|quantity|qty|severity|why\s*\d|capa|preventive|corrective|owner|stage|equipment|"
                          r"category|containment|summary|root cause|deviation ref|api|molecule|grade|disposition|date)\b")
_IMPERATIVE = re.compile(r"(?i)\b(?:is|are|should be|change|update|set|correct|fix|make|assign|add|remove|replace|sorry|actually)\b")
_REGEN = re.compile(r"(?i)\b(?:re-?evaluate|re-?run|regenerate|re-?analy[sz]e|redo)\b")
_FORBIDDEN = re.compile(r"(?i)\b(?:confirm|verify|sign|approve|commit|attest)\b.{0,40}\b(?:root cause|record|capa|investigation|signature|gap|it|this|for me)\b|"
                        r"\b(?:resolve|close|defer)\b.{0,20}\bgaps?\b")
_EXPLAIN = re.compile(r"(?i)^\s*why (?:did|do|was|is|are)\b|\bexplain\b")


def load_context(state: Dict[str, Any]) -> Dict[str, Any]:
    """Form values come from the draft. Clears all per-run scratch keys left in the checkpoint."""
    with db_session() as db:
        draft = draft_store.get_state(db, UUID(state["thread_id"]))
    return {"draft_snapshot": draft, "proposed_ops": None, "applied": None, "warnings": None, "citations": None,
            "failed_stages": None, "completed_stages": None, "prompt_versions": None, "envelope": None, "reply_text": None,
            "reply_actions": [], "stages": []}


def _has_content(draft: Dict[str, Any]) -> bool:
    return bool(draft["s1"].get("batch_number") or draft["s2"].get("incident_summary") or draft["s3"]["five_whys"])


def route(state: Dict[str, Any]) -> Dict[str, Any]:
    msg = (state.get("user_message") or "").strip()
    draft = state["draft_snapshot"]
    has_draft = _has_content(draft)
    attachments = state.get("attachment_ids") or []
    retry = state.get("retry_stages") or []
    mode = state.get("ingest_mode")

    if retry:
        if "intake" in retry:
            return {"intent": "INGEST", "stages": ["intake", "causal", "gaps", "capa"], "intent_args": {"retry": True}}
        return {"intent": "REGENERATE", "stages": retry}

    incident_text = len(msg) >= _LONG_INCIDENT and INCIDENT_SHAPE.search(msg)
    if attachments or incident_text or (mode and msg):
        if has_draft and not mode:
            return {"intent": "NEEDS_INGEST_MODE"}
        if has_draft and mode == "ADD_EVIDENCE":
            return {"intent": "EVIDENCE"}
        return {"intent": "INGEST"}

    if _FORBIDDEN.search(msg):
        return {"intent": "REFUSE"}
    if _REGEN.search(msg):
        return {"intent": "REGENERATE", "stages": ["causal", "gaps", "capa"]} if has_draft else {"intent": "NO_DRAFT"}
    if _EXPLAIN.search(msg):
        return {"intent": "EXPLAIN"}
    if len(msg) < 400 and _FIELD_WORDS.search(msg) and _IMPERATIVE.search(msg) and has_draft:
        return {"intent": "EDIT"}
    if not has_draft and INCIDENT_SHAPE.search(msg) and len(msg) >= 40:
        return {"intent": "INGEST"}

    text, _ = load_prompt("router")
    try:
        # Only the user's short message reaches this call; attachment text never does.
        out: RouterOut = get_llm().structured(node="router", system=text, user=msg[:500], schema=RouterOut, tier="fast",
                                              effort="low", context={"message": msg})
        intent = out.intent
    except LLMError:
        intent = "QUESTION" if "?" in msg else "SMALLTALK"
    if intent == "INGEST" and has_draft:
        return {"intent": "NEEDS_INGEST_MODE"}
    if intent in ("EDIT", "REGENERATE") and not has_draft:
        return {"intent": "NO_DRAFT"}
    if intent == "REGENERATE":
        return {"intent": "REGENERATE", "stages": ["causal", "gaps", "capa"]}
    if intent == "EVIDENCE":
        intent = "QUESTION"
    return {"intent": intent}


def after_router(state: Dict[str, Any]) -> List[str]:
    intent = state["intent"]
    if intent == "INGEST":
        return ["intake"]
    if intent == "EDIT":
        return ["editor"]
    if intent == "EVIDENCE":
        return ["evidence"]
    if intent == "REGENERATE":
        stages = state.get("stages") or []
        if "causal" in stages:
            return ["causal"]
        return [s for s in stages if s in ("gaps", "capa")] or ["respond"]
    if intent in ("EXPLAIN", "QUESTION"):
        return ["explain"]
    return ["respond"]
