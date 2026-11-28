"""Server-authoritative draft: session + draft lifecycle, document list, run lock."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ProblemError
from app.models.tables import ChatMessage, Document, DocumentChunk, RcaDraft, RcaSession, User
from app.schemas.enums import AuditAction, RecordStatus
from app.schemas.form_state import empty_state
from app.services import audit_service
from app.services.patch_engine import Actor, lock_draft


def create_session(db: Session, user: User) -> RcaSession:
    sid = uuid.uuid4()
    session = RcaSession(id=sid, created_by=user.id)
    db.add(session)
    db.flush()
    db.add(RcaDraft(session_id=sid, version=0, state=empty_state(str(sid))))
    db.flush()
    return session


def get_session(db: Session, session_id: UUID, user: Optional[User] = None) -> RcaSession:
    session = db.get(RcaSession, session_id)
    if session is None:
        raise ProblemError(404, "SESSION_NOT_FOUND", "Investigation not found")
    if user is not None and session.created_by != user.id and user.role != "QP_APPROVER":
        raise ProblemError(403, "FORBIDDEN", "Not your investigation")
    return session


def get_state(db: Session, session_id: UUID) -> Dict[str, Any]:
    draft = db.get(RcaDraft, session_id)
    if draft is None:
        raise ProblemError(404, "SESSION_NOT_FOUND", "Investigation not found")
    db.refresh(draft)
    return draft.state


def list_messages(db: Session, session_id: UUID) -> List[Dict[str, Any]]:
    rows = db.execute(select(ChatMessage).where(ChatMessage.session_id == session_id)
                      .order_by(ChatMessage.created_at, ChatMessage.id)).scalars().all()
    return [message_dict(m) for m in rows]


def message_dict(m: ChatMessage) -> Dict[str, Any]:
    return {"id": str(m.id), "role": m.role, "content": m.content, "citations": m.citations, "warnings": m.warnings,
            "actions": m.actions, "attachments": m.attachments, "patch_to_version": m.patch_to_version,
            "run_id": str(m.run_id) if m.run_id else None, "created_at": m.created_at.isoformat()}


def document_card(d: Document) -> Dict[str, Any]:
    return {"id": str(d.id), "name": d.file_name, "size": d.size_bytes, "pages": d.pages, "sha256": d.sha256,
            "status": d.parse_status, "mime": d.mime, "warnings": d.warnings, "error_code": d.error_code,
            "source_type": d.source_type, "extraction_methods": d.extraction_methods}


def list_documents(db: Session, session_id: UUID) -> List[Dict[str, Any]]:
    rows = db.execute(select(Document).where(Document.session_id == session_id).order_by(Document.doc_index)).scalars().all()
    return [document_card(d) for d in rows]


def add_document_ref(db: Session, session_id: UUID, doc: Document) -> None:
    """The document list is a service-written projection, outside the patch whitelist and with no version bump."""
    draft = lock_draft(db, session_id)
    state = dict(draft.state)
    docs = list(state.get("documents") or [])
    if not any(x["id"] == str(doc.id) for x in docs):
        docs.append({"id": str(doc.id), "name": doc.file_name, "sha256": doc.sha256, "pages": doc.pages,
                     "source_type": doc.source_type})
    state["documents"] = docs
    draft.state = state
    db.flush()


def reset_session(db: Session, session_id: UUID, actor: Actor, request_id: Optional[str] = None) -> None:
    """Discard an uncommitted draft and its working data. Audit rows stay; committed records are refused."""
    session = get_session(db, session_id)
    draft = lock_draft(db, session_id)
    if draft.state["record"]["status"] == RecordStatus.COMMITTED.value or session.committed_investigation_id:
        raise ProblemError(409, "RECORD_COMMITTED", "Committed records cannot be deleted")
    audit_service.append(db, session_id, actor.type, actor.id, AuditAction.SESSION_RESET.value, request_id=request_id)
    db.execute(delete(RcaSession).where(RcaSession.id == session_id))
    db.flush()


# ------------------------------------------------------------------ one active run per thread
def acquire_run(db: Session, session_id: UUID, run_id: UUID) -> None:
    s = get_settings()
    now = datetime.now(timezone.utc)
    session = db.execute(select(RcaSession).where(RcaSession.id == session_id).with_for_update()).scalar_one_or_none()
    if session is None:
        raise ProblemError(404, "SESSION_NOT_FOUND", "Investigation not found")
    if session.active_run_id and session.run_heartbeat_at and \
            session.run_heartbeat_at > now - timedelta(seconds=s.run_lock_ttl_s):
        raise ProblemError(409, "RUN_IN_PROGRESS", "A run is already active", "Wait for the current run or cancel it.",
                           {"run_id": str(session.active_run_id)})
    session.active_run_id, session.run_heartbeat_at = run_id, now
    db.flush()


def heartbeat_run(db: Session, session_id: UUID, run_id: UUID) -> None:
    db.execute(update(RcaSession).where(RcaSession.id == session_id, RcaSession.active_run_id == run_id)
               .values(run_heartbeat_at=datetime.now(timezone.utc)))


def release_run(db: Session, session_id: UUID, run_id: UUID) -> None:
    db.execute(update(RcaSession).where(RcaSession.id == session_id, RcaSession.active_run_id == run_id)
               .values(active_run_id=None, run_heartbeat_at=None))


def clear_abandoned_runs(db: Session) -> int:
    """Run threads die with the server process, so any lock found at startup belongs to a run that can never finish."""
    sessions = db.execute(select(RcaSession).where(RcaSession.active_run_id.is_not(None))).scalars().all()
    for session in sessions:
        db.add(ChatMessage(id=uuid.uuid4(), session_id=session.id, role="assistant",
                           content="The server restarted during this run, so it stopped. Changes already applied remain in the record.",
                           actions=[{"type": "retry", "label": "Re-run analysis", "stages": ["intake"]}],
                           citations=[], warnings=[], run_id=session.active_run_id))
        session.active_run_id, session.run_heartbeat_at = None, None
    return len(sessions)


def chunks_for(db: Session, session_id: UUID) -> List[DocumentChunk]:
    return list(db.execute(select(DocumentChunk).where(DocumentChunk.session_id == session_id)
                           .order_by(DocumentChunk.chunk_id)).scalars().all())
