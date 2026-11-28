"""M5 API gateway. Thin handlers: logic lives in services, ingestion and the agent."""
from __future__ import annotations

import logging
import time
import uuid
from collections import defaultdict, deque
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional
from uuid import UUID

import groq
from fastapi import APIRouter, Depends, File, Header, Query, Request, Response, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.agent import graph as agent_graph
from app.agent import llm_settings, runner
from app.core.config import get_settings
from app.core.db import get_db, session_factory
from app.core.errors import ProblemError
from app.core.security import actor_for, create_token, current_user, verify_credentials
from app.ingestion import envelope_builder, gate
from app.models.tables import ChatMessage, Document, Investigation, RcaSession, User
from app.schemas import api as schema
from app.schemas.enums import AuditAction, ParseStatus, PatchSource, RecordStatus
from app.schemas.form_state import RCAFormState
from app.services import audit_service, commit_service, draft_store, patch_engine, review_service

router = APIRouter(prefix="/api/v1")
log = logging.getLogger("app.api")
_BUCKETS: Dict[str, Deque[float]] = defaultdict(deque)
_SAMPLES_DIR = Path(__file__).resolve().parents[4] / "samples"
_SAMPLE_NAMES = {"memo": "Incident_Memo.txt", "pdf": "OOS_Report.pdf", "email": "Shift_Handover.eml"}


def _request_id(request: Request) -> Optional[str]:
    return getattr(request.state, "request_id", None)


def _rate_limit(user: User) -> None:
    limit = get_settings().rate_limit_messages_per_min
    bucket = _BUCKETS[str(user.id)]
    now = time.monotonic()
    while bucket and bucket[0] < now - 60:
        bucket.popleft()
    if len(bucket) >= limit:
        raise ProblemError(429, "RATE_LIMITED", "Too many messages", "Please wait a moment before sending again.")
    bucket.append(now)


def _profile(user: User) -> Dict[str, Any]:
    return {"id": str(user.id), "email": user.email, "display_name": user.display_name, "role": user.role,
            "license_id": user.license_id}


# ------------------------------------------------------------------ auth
@router.post("/auth/login", response_model=schema.LoginResponse, tags=["auth"])
def login(body: schema.LoginRequest, db: Session = Depends(get_db)):
    user = db.execute(select(User).where(User.email == body.email.strip().lower())).scalar_one_or_none()
    ok = verify_credentials(db, user, body.password)
    db.commit()
    if not ok:
        raise ProblemError(401, "BAD_CREDENTIALS", "Sign-in failed", "Incorrect email or password.")
    return {"token": create_token(user), "user": _profile(user)}


@router.get("/auth/me", response_model=schema.UserProfile, tags=["auth"])
def me(user: User = Depends(current_user)):
    return _profile(user)


# ------------------------------------------------------------------ AI plan
def _ai_settings() -> Dict[str, Any]:
    return {"plan": llm_settings.plan(), "has_paid_key": llm_settings.has_paid_key(), "key_hint": llm_settings.key_hint(),
            "provider": get_settings().llm_provider.lower()}


def _check_groq_key(key: str) -> None:
    """Ask Groq whether the key works before switching to it, so a typo shows here and not mid-analysis."""
    if get_settings().llm_provider.lower() == "fake":
        return
    try:
        groq.Groq(api_key=key, timeout=15, max_retries=0).models.list()
    except groq.AuthenticationError:
        raise ProblemError(400, "BAD_API_KEY", "API key rejected", "Groq did not accept this API key.")
    except groq.APIError:
        raise ProblemError(503, "GROQ_UNREACHABLE", "Could not check the key", "Groq could not be reached. Try again.")


@router.get("/settings/ai", response_model=schema.AiSettings, tags=["settings"])
def get_ai_settings(user: User = Depends(current_user)):
    return _ai_settings()


@router.put("/settings/ai", response_model=schema.AiSettings, tags=["settings"])
def update_ai_settings(body: schema.AiSettingsUpdate, user: User = Depends(current_user)):
    if user.role != "QP_APPROVER":
        raise ProblemError(403, "FORBIDDEN", "Not allowed", "Only a QP / QA Approver can change the AI plan.")
    key = (body.api_key or "").strip()
    if key and (len(key) < 20 or any(c.isspace() for c in key)):
        raise ProblemError(422, "BAD_API_KEY", "That doesn't look like an API key", "Paste the full key from the Groq console.")
    if body.plan == llm_settings.PAID and not key and (body.clear_key or not llm_settings.has_paid_key()):
        raise ProblemError(422, "API_KEY_REQUIRED", "API key required", "The paid plan needs a Groq API key.")
    if key:
        _check_groq_key(key)
    llm_settings.configure(body.plan, key or None, body.clear_key)
    log.info("ai_plan_changed", extra={"plan": body.plan, "by": str(user.id)})  # never the key
    return _ai_settings()


# ------------------------------------------------------------------ sessions
def _session_view(db: Session, session: RcaSession) -> Dict[str, Any]:
    return {"thread_id": str(session.id), "form": draft_store.get_state(db, session.id),
            "messages": draft_store.list_messages(db, session.id), "documents": draft_store.list_documents(db, session.id),
            "active_run_id": str(session.active_run_id) if session.active_run_id else None}


@router.post("/sessions", response_model=schema.SessionView, status_code=201, tags=["sessions"])
def create_session(user: User = Depends(current_user), db: Session = Depends(get_db)):
    session = draft_store.create_session(db, user)
    db.commit()
    return _session_view(db, session)


@router.get("/sessions/{session_id}", response_model=schema.SessionView, tags=["sessions"])
def get_session(session_id: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _session_view(db, draft_store.get_session(db, session_id, user))


@router.delete("/sessions/{session_id}", status_code=204, tags=["sessions"])
def delete_session(session_id: UUID, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    draft_store.get_session(db, session_id, user)
    draft_store.reset_session(db, session_id, actor_for(user), _request_id(request))
    db.commit()
    agent_graph.delete_thread(str(session_id))
    return Response(status_code=204)


# ------------------------------------------------------------------ documents
@router.post("/sessions/{session_id}/documents", response_model=schema.UploadResponse, status_code=201, tags=["documents"])
def upload_document(session_id: UUID, request: Request, file: UploadFile = File(...), user: User = Depends(current_user),
                    db: Session = Depends(get_db)):
    """Gate and parse only. Analysis runs through the message stream."""
    draft_store.get_session(db, session_id, user)
    state = draft_store.get_state(db, session_id)
    if state["record"]["status"] == RecordStatus.COMMITTED.value:
        raise ProblemError(409, "RECORD_COMMITTED", "This record is committed and immutable")
    stored = gate.store_upload(file.file)
    existing = db.execute(select(Document).where(Document.session_id == session_id, Document.sha256 == stored.sha256)).scalar_one_or_none()
    if existing:
        return {"document": draft_store.document_card(existing)}

    doc_index = envelope_builder.next_doc_index(db, session_id)
    source_type = {"application/pdf": "PDF_DOCUMENT", "message/rfc822": "EMAIL"}.get(stored.mime, "RAW_TEXT")
    name = Path(file.filename or "upload").name[:500]
    doc = Document(session_id=session_id, doc_index=doc_index, file_name=name, mime=stored.mime, size_bytes=stored.size,
                   sha256=stored.sha256, storage_path=str(stored.path), pages=stored.pages, source_type=source_type,
                   parse_status=ParseStatus.PARSING.value, uploaded_by=user.id)
    db.add(doc)
    db.flush()
    chunks, methods, warnings, anchor = _parse(stored, doc_index)
    envelope_builder.persist_chunks(db, session_id, doc.id, chunks)
    doc.extraction_methods, doc.warnings = methods, warnings
    doc.document_date = anchor.isoformat() if anchor else None
    if not chunks:
        doc.parse_status = ParseStatus.FAILED.value
        doc.error_code = "UNREADABLE"
        doc.warnings = list(warnings) + ["Scanned pages could not be read"]
    else:
        doc.parse_status = ParseStatus.PARSED_OCR.value if "OCR" in methods else ParseStatus.PARSED.value
    draft_store.add_document_ref(db, session_id, doc)
    actor = actor_for(user)
    audit_service.append(db, session_id, actor.type, actor.id, AuditAction.DOCUMENT_UPLOADED.value, new_value=name,
                         detail={"sha256": stored.sha256, "pages": stored.pages}, request_id=_request_id(request))
    db.commit()
    return {"document": draft_store.document_card(doc)}


def _parse(stored: gate.StoredFile, doc_index: int):
    from app.ingestion.pharma_norm import find_document_date

    if stored.mime == "application/pdf":
        chunks, methods, warnings = envelope_builder.parse_pdf(str(stored.path), doc_index)
        text_all = "\n".join(c["text"] for c in chunks)
        anchor = find_document_date(text_all)
        return chunks, methods, warnings, anchor
    raw = Path(stored.path).read_bytes()
    if stored.mime == "message/rfc822":
        chunks, anchor, warnings = envelope_builder.parse_email_bytes(raw, doc_index)
    else:
        chunks, anchor, warnings = envelope_builder.parse_plain_text(raw.decode("utf-8", errors="replace"), doc_index)
    return chunks, ["TEXT_LAYER"], warnings, anchor


# ------------------------------------------------------------------ messages (SSE)
@router.post("/sessions/{session_id}/messages", tags=["messages"], response_class=StreamingResponse,
             responses={200: {"content": {"text/event-stream": {}}}})
def send_message(session_id: UUID, body: schema.SendMessageRequest, request: Request, user: User = Depends(current_user),
                 db: Session = Depends(get_db)):
    settings = get_settings()
    draft_store.get_session(db, session_id, user)
    if len(body.message) > settings.max_message_chars:
        raise ProblemError(413, "MESSAGE_TOO_LONG", "Message too long", f"The limit is {settings.max_message_chars} characters.")
    if not body.message.strip() and not body.attachment_ids and not body.retry_stages:
        raise ProblemError(422, "EMPTY_MESSAGE", "Nothing to send")
    bad_stage = set(body.retry_stages) - {"intake", "causal", "gaps", "capa"}
    if bad_stage:
        raise ProblemError(422, "BAD_STAGE", "Unknown stage", ", ".join(sorted(bad_stage)))
    _rate_limit(user)

    state = draft_store.get_state(db, session_id)
    if state["record"]["status"] == RecordStatus.COMMITTED.value:
        raise ProblemError(409, "RECORD_COMMITTED", "This record is committed and immutable")
    if body.base_version is not None and body.base_version != state["record"]["version"]:
        raise ProblemError(409, "VERSION_CONFLICT", "Record changed", "Record updated elsewhere; reloaded.",
                           {"current_version": state["record"]["version"]})
    run_id = uuid.uuid4()
    draft_store.acquire_run(db, session_id, run_id)
    message_id = uuid.uuid4()
    if body.message.strip() or body.attachment_ids:
        db.add(ChatMessage(id=message_id, session_id=session_id, role="user", content=body.message,
                           attachments=body.attachment_ids, citations=[], warnings=[], actions=[], run_id=run_id))
    db.commit()

    inputs = {"user_message": body.message, "message_id": str(message_id), "attachment_ids": body.attachment_ids,
              "ingest_mode": body.ingest_mode, "retry_stages": body.retry_stages, "intent_args": {}}
    stream = runner.run_stream(session_id, run_id, actor_for(user), inputs, _request_id(request))
    return StreamingResponse(stream, media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "X-Run-Id": str(run_id)})


@router.post("/sessions/{session_id}/runs/{run_id}/cancel", tags=["messages"])
def cancel_run(session_id: UUID, run_id: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    draft_store.get_session(db, session_id, user)
    return {"cancelled": runner.cancel(run_id)}


# ------------------------------------------------------------------ form
@router.get("/sessions/{session_id}/form", response_model=RCAFormState, tags=["form"])
def get_form(session_id: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    draft_store.get_session(db, session_id, user)
    return draft_store.get_state(db, session_id)


@router.patch("/sessions/{session_id}/form", response_model=schema.PatchEvent, tags=["form"])
def patch_form(session_id: UUID, body: schema.PatchFormRequest, request: Request, user: User = Depends(current_user),
               db: Session = Depends(get_db)):
    draft_store.get_session(db, session_id, user)
    patch = patch_engine.apply_patch(db, session_id, body.ops, PatchSource.USER_MANUAL.value, actor_for(user),
                                     base_version=body.base_version, request_id=_request_id(request))
    db.commit()
    if patch is None:
        state = draft_store.get_state(db, session_id)
        return {"from_version": state["record"]["version"], "to_version": state["record"]["version"], "source": "USER_MANUAL",
                "ops": [], "stale": state["stale"], "record": state["record"], "summary": "No changes"}
    return patch


@router.post("/sessions/{session_id}/review", response_model=schema.PatchEvent, tags=["form"])
def review(session_id: UUID, body: schema.ReviewRequest, request: Request, user: User = Depends(current_user),
           db: Session = Depends(get_db)):
    draft_store.get_session(db, session_id, user)
    patch = review_service.apply_review(db, session_id, user, actor_for(user), body.path, body.decision, body.note, _request_id(request))
    db.commit()
    return patch


@router.post("/sessions/{session_id}/undo", response_model=schema.PatchEvent, tags=["form"])
def undo(session_id: UUID, body: schema.UndoRequest, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    draft_store.get_session(db, session_id, user)
    patch = patch_engine.undo_last(db, session_id, actor_for(user), body.to_version, _request_id(request))
    db.commit()
    return patch


# ------------------------------------------------------------------ commit
@router.post("/sessions/{session_id}/commit", response_model=schema.CommitResponse, tags=["commit"])
def commit(session_id: UUID, body: schema.CommitRequest, request: Request, user: User = Depends(current_user),
           idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"), db: Session = Depends(get_db)):
    draft_store.get_session(db, session_id, user)
    return commit_service.commit(db, session_factory(), session_id, user, body.base_version, body.signature.password,
                                 body.signature.meaning, idempotency_key, _request_id(request))


@router.get("/signature-meanings", tags=["commit"])
def signature_meanings(user: User = Depends(current_user)):
    return {"meanings": commit_service.MEANINGS}


# ------------------------------------------------------------------ audit
@router.get("/sessions/{session_id}/audit", tags=["audit"])
def session_audit(session_id: UUID, limit: int = Query(200, le=500), offset: int = 0, user: User = Depends(current_user),
                  db: Session = Depends(get_db)):
    draft_store.get_session(db, session_id, user)
    return {"rows": audit_service.list_rows(db, session_id, limit, offset)}


@router.get("/sessions/{session_id}/audit/verify", response_model=schema.AuditVerifyResponse, tags=["audit"])
def session_audit_verify(session_id: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    draft_store.get_session(db, session_id, user)
    return audit_service.verify_chain(db, session_id)


def _investigation(db: Session, investigation_id: UUID) -> Investigation:
    inv = db.get(Investigation, investigation_id)
    if inv is None:
        raise ProblemError(404, "INVESTIGATION_NOT_FOUND", "Investigation not found")
    return inv


@router.get("/investigations", tags=["investigations"])
def list_investigations(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.execute(select(Investigation).order_by(Investigation.committed_at.desc()).limit(200)).scalars().all()
    return {"items": [commit_service.serialize_investigation(db, r, full=False) for r in rows]}


@router.get("/investigations/{investigation_id}", tags=["investigations"])
def get_investigation(investigation_id: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    inv = _investigation(db, investigation_id)
    out = commit_service.serialize_investigation(db, inv)
    out["audit"] = audit_service.list_rows(db, inv.session_id, 500, 0)
    return out


@router.get("/investigations/{investigation_id}/audit", tags=["investigations"])
def investigation_audit(investigation_id: UUID, limit: int = Query(200, le=500), offset: int = 0, user: User = Depends(current_user),
                        db: Session = Depends(get_db)):
    inv = _investigation(db, investigation_id)
    return {"rows": audit_service.list_rows(db, inv.session_id, limit, offset)}


@router.get("/investigations/{investigation_id}/audit/verify", response_model=schema.AuditVerifyResponse, tags=["investigations"])
def investigation_audit_verify(investigation_id: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    inv = _investigation(db, investigation_id)
    return audit_service.verify_chain(db, inv.session_id)


# ------------------------------------------------------------------ demo samples (dev only; M2.3)
@router.get("/samples/{kind}", tags=["samples"])
def get_sample(kind: str, user: User = Depends(current_user)):
    name = _SAMPLE_NAMES.get(kind)
    settings = get_settings()
    if name is None or settings.app_env.lower() not in ("dev", "test", "local"):
        raise ProblemError(404, "SAMPLE_NOT_FOUND", "Sample not found")
    path = _SAMPLES_DIR / name
    if not path.exists():
        raise ProblemError(404, "SAMPLE_NOT_FOUND", "Sample not found", "Run scripts/make_samples.py first.")
    return FileResponse(path, filename=name)


# ------------------------------------------------------------------ health
@router.get("/health", tags=["health"])
def health():
    return {"status": "ok"}


@router.get("/health/ready", tags=["health"])
def ready(db: Session = Depends(get_db)):
    s = get_settings()
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    llm_ok = s.llm_provider.lower() == "fake" or bool(s.groq_api_key)
    if not (db_ok and llm_ok):
        raise ProblemError(503, "NOT_READY", "Not ready", f"database={'ok' if db_ok else 'down'} llm_key={'ok' if llm_ok else 'missing'}")
    return {"status": "ready", "database": "ok", "llm_provider": s.llm_provider}
