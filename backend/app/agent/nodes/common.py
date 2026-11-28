"""Node wrapper: progress events, cancellation, fail-soft. Shared DB helper."""
from __future__ import annotations

import functools
import json
import logging
import time
from contextlib import contextmanager
from typing import Any, Callable, Dict, Iterator

from sqlalchemy.orm import Session

from app.agent import state as run_state
from app.agent.model_gateway import LLMError, set_run_hooks
from app.agent.state import RunCancelled
from app.core.db import session_factory

log = logging.getLogger("app.agent")
MIN_WAIT_NOTICE_S = 2.0

LABELS = {
    "intake": "Extracted incident details",
    "causal": "Built 5 Whys and 6M view",
    "gaps": "Scanned evidence gaps",
    "capa": "Drafted CAPA plan",
    "editor": "Resolved your change",
    "evidence": "Matched new evidence to gaps",
    "explain": "Prepared an answer",
}
RUNNING_LABELS = {
    "intake": "Extracting incident details",
    "causal": "Building 5 Whys and 6M view",
    "gaps": "Scanning evidence gaps",
    "capa": "Drafting CAPA plan",
    "editor": "Resolving your change",
    "evidence": "Matching new evidence to gaps",
    "explain": "Preparing an answer",
}
FAILURE_LABELS = {"intake": "reading the incident", "causal": "building the 5 Whys", "gaps": "the evidence scan",
                  "capa": "drafting the CAPA plan", "editor": "resolving your change", "evidence": "matching evidence",
                  "explain": "preparing an answer"}


@contextmanager
def db_session() -> Iterator[Session]:
    db = session_factory()()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def llm_node(stage: str) -> Callable:
    """Wrap an LLM stage. On failure it records the stage; validated work already written stays."""
    def deco(fn: Callable[[Dict[str, Any]], Dict[str, Any]]):
        @functools.wraps(fn)
        def wrapper(state: Dict[str, Any]) -> Dict[str, Any]:
            ctx = run_state.context(state["run_id"])
            ctx.check()
            started = time.monotonic()
            ctx.emit("node.started", {"node": stage, "label": RUNNING_LABELS[stage]})

            def on_wait(seconds: float) -> None:
                if seconds >= MIN_WAIT_NOTICE_S:
                    ctx.emit("node.started", {"node": stage, "label": f"{RUNNING_LABELS[stage]} (waiting about {int(seconds)}s for the AI rate limit)"})

            set_run_hooks(check=ctx.check, on_wait=on_wait)
            try:
                result = fn(state)
            except RunCancelled:
                raise
            except Exception as e:
                log.warning(json.dumps({"event": "node_failed", "node": stage, "error": type(e).__name__}))
                retryable = e.retryable if isinstance(e, LLMError) else True
                ctx.emit("error", {"code": "STAGE_FAILED", "message": f"Could not complete {FAILURE_LABELS[stage]}.",
                                   "retryable": retryable, "node": stage})
                ctx.emit("node.completed", {"node": stage, "label": LABELS[stage], "ms": _ms(started), "failed": True})
                notice = e.user_message if isinstance(e, LLMError) else None
                return {"failed_stages": [stage], "warnings": [notice] if notice else []}
            finally:
                set_run_hooks()
            ctx.check()
            ctx.emit("node.completed", {"node": stage, "label": LABELS[stage], "ms": _ms(started)})
            result.setdefault("completed_stages", []).append(stage)
            return result
        return wrapper
    return deco


def _ms(started: float) -> int:
    return int((time.monotonic() - started) * 1000)
