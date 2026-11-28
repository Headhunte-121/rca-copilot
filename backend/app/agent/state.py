"""LangGraph state. Form values come from the draft store, never from this checkpoint."""
from __future__ import annotations

import operator
import threading
from dataclasses import dataclass, field
from typing import Annotated, Any, Callable, Dict, List, Optional, TypedDict
from uuid import UUID

from app.services.patch_engine import Actor


def accumulate(old: Optional[list], new: Optional[list]) -> list:
    """Append reducer that is safe under parallel branches; None clears it at the start of a run."""
    if new is None:
        return []
    return (old or []) + new


class InvestigationGraphState(TypedDict, total=False):
    thread_id: str
    run_id: str
    messages: Annotated[List[Dict[str, str]], operator.add]  # conversational memory only
    user_message: str
    message_id: str
    attachment_ids: List[str]
    ingest_mode: Optional[str]
    retry_stages: List[str]
    intent: str
    intent_args: Dict[str, Any]
    draft_snapshot: Dict[str, Any]
    envelope: Optional[Dict[str, Any]]
    stages: List[str]
    proposed_ops: Annotated[List[Dict[str, Any]], accumulate]
    applied: Annotated[List[Dict[str, Any]], accumulate]
    warnings: Annotated[List[str], accumulate]
    citations: Annotated[List[Dict[str, Any]], accumulate]
    failed_stages: Annotated[List[str], accumulate]
    completed_stages: Annotated[List[str], accumulate]
    reply_text: Optional[str]
    reply_actions: List[Dict[str, Any]]
    prompt_versions: Annotated[List[str], accumulate]


class RunCancelled(Exception):
    pass


@dataclass
class RunContext:
    """Live objects for one run. Kept out of graph state because it is checkpointed."""
    run_id: UUID
    session_id: UUID
    actor: Actor
    emit: Callable[[str, Dict[str, Any]], None]
    request_id: Optional[str] = None
    cancel: threading.Event = field(default_factory=threading.Event)
    model_tier_used: Optional[str] = None

    def check(self) -> None:
        if self.cancel.is_set():
            raise RunCancelled()


_RUNS: Dict[str, RunContext] = {}


def register(ctx: RunContext) -> None:
    _RUNS[str(ctx.run_id)] = ctx


def unregister(run_id: UUID) -> None:
    _RUNS.pop(str(run_id), None)


def context(run_id: Any) -> RunContext:
    return _RUNS[str(run_id)]


def find(run_id: Any) -> Optional[RunContext]:
    return _RUNS.get(str(run_id))
