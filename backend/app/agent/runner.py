"""Bridges a graph run to an SSE stream: worker thread, event queue, heartbeat, cancel, run lock."""
from __future__ import annotations

import json
import logging
import queue
import threading
import uuid
from typing import Any, Dict, Iterator, List, Optional
from uuid import UUID

from app.agent import state as run_state
from app.agent.graph import get_graph
from app.agent.state import RunCancelled, RunContext
from app.core.db import session_factory
from app.models.tables import ChatMessage
from app.services import draft_store
from app.services.patch_engine import Actor

log = logging.getLogger("app.agent")
HEARTBEAT_S = 15
_END = object()


def sse(event: str, data: Dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, default=str)}\n\n"


def _finish(session_id: UUID, run_id: UUID) -> Dict[str, Any]:
    db = session_factory()()
    try:
        draft_store.release_run(db, session_id, run_id)
        db.commit()
        state = draft_store.get_state(db, session_id)
        return {"run_id": str(run_id), "final_version": state["record"]["version"], "status": state["record"]["status"]}
    finally:
        db.close()


def _post_system_message(session_id: UUID, run_id: UUID, text: str, emit, actions: Optional[List[Dict]] = None) -> None:
    db = session_factory()()
    try:
        message_id = uuid.uuid4()
        db.add(ChatMessage(id=message_id, session_id=session_id, role="assistant", content=text, actions=actions or [],
                           citations=[], warnings=[], run_id=run_id))
        db.commit()
        emit("message.final", {"message_id": str(message_id), "text": text, "citations": [], "warnings": [],
                               "actions": actions or []})
    finally:
        db.close()


def run_stream(session_id: UUID, run_id: UUID, actor: Actor, inputs: Dict[str, Any], request_id: Optional[str] = None) -> Iterator[str]:
    """Generator for StreamingResponse. The run lock is already held; the worker always releases it."""
    events: "queue.Queue[Any]" = queue.Queue()

    def emit(event: str, data: Dict[str, Any]) -> None:
        events.put((event, data))

    ctx = RunContext(run_id=run_id, session_id=session_id, actor=actor, emit=emit, request_id=request_id)
    run_state.register(ctx)

    def worker() -> None:
        try:
            config = {"configurable": {"thread_id": str(session_id)}, "recursion_limit": 40}
            payload = {"thread_id": str(session_id), "run_id": str(run_id), **inputs,
                       "messages": [{"role": "user", "content": (inputs.get("user_message") or "")[:1000]}]}
            last_intent = None
            for update in get_graph().stream(payload, config, stream_mode="updates"):
                node = next(iter(update), None)
                if node == "router" and update[node]:
                    last_intent = update[node].get("intent")
                    emit("run.intent", {"run_id": str(run_id), "intent": last_intent})
                _beat(session_id, run_id)
        except RunCancelled:
            _post_system_message(session_id, run_id, "Run cancelled. Changes already applied remain in the record.", emit)
        except Exception as e:  # fail soft: the record stays at its last valid version
            log.exception("run_failed")
            emit("error", {"code": "RUN_FAILED", "message": "The AI service is busy. Record unchanged beyond what is shown. Retry?",
                           "retryable": True, "detail": type(e).__name__})
        finally:
            try:
                emit("run.completed", _finish(session_id, run_id))
            except Exception:
                log.exception("run_finish_failed")
                emit("run.completed", {"run_id": str(run_id)})
            run_state.unregister(run_id)
            events.put(_END)

    threading.Thread(target=worker, name=f"run-{run_id}", daemon=True).start()
    yield sse("run.started", {"run_id": str(run_id)})
    while True:
        try:
            item = events.get(timeout=HEARTBEAT_S)
        except queue.Empty:
            yield ": heartbeat\n\n"
            continue
        if item is _END:
            return
        event, data = item
        yield sse(event, data)


def _beat(session_id: UUID, run_id: UUID) -> None:
    db = session_factory()()
    try:
        draft_store.heartbeat_run(db, session_id, run_id)
        db.commit()
    finally:
        db.close()


def cancel(run_id: UUID) -> bool:
    ctx = run_state.find(run_id)
    if ctx is None:
        return False
    ctx.cancel.set()
    return True
