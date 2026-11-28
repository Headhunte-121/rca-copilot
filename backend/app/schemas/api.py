"""Request and response bodies for the HTTP API."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.schemas.form_state import RCAFormState


class LoginRequest(BaseModel):
    email: str
    password: str


class UserProfile(BaseModel):
    id: str
    email: str
    display_name: str
    role: str
    license_id: Optional[str] = None


class LoginResponse(BaseModel):
    token: str
    user: UserProfile


class DocumentCard(BaseModel):
    id: str
    name: str
    size: int
    pages: int
    sha256: str
    status: str
    mime: str
    warnings: List[str] = Field(default_factory=list)
    error_code: Optional[str] = None
    source_type: str
    extraction_methods: List[str] = Field(default_factory=list)


class UploadResponse(BaseModel):
    document: DocumentCard


class ChatMessageOut(BaseModel):
    id: str
    role: str
    content: str
    citations: List[Dict[str, Any]] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    actions: List[Dict[str, Any]] = Field(default_factory=list)
    attachments: List[str] = Field(default_factory=list)
    patch_to_version: Optional[int] = None
    run_id: Optional[str] = None
    created_at: str


class SessionView(BaseModel):
    thread_id: str
    form: RCAFormState
    messages: List[ChatMessageOut] = Field(default_factory=list)
    documents: List[DocumentCard] = Field(default_factory=list)
    active_run_id: Optional[str] = None


class SendMessageRequest(BaseModel):
    message: str = ""
    attachment_ids: List[str] = Field(default_factory=list)
    base_version: Optional[int] = None
    ingest_mode: Optional[str] = Field(default=None, pattern="^(REPLACE|ADD_EVIDENCE)$")
    retry_stages: List[str] = Field(default_factory=list)


class PatchFormRequest(BaseModel):
    base_version: int
    ops: List[Dict[str, Any]]


class PatchEvent(BaseModel):
    from_version: int
    to_version: int
    source: str
    run_id: Optional[str] = None
    ops: List[Dict[str, Any]]
    summary: Optional[str] = None
    meta_changes: Dict[str, Any] = Field(default_factory=dict)
    stale: List[str] = Field(default_factory=list)
    record: Dict[str, Any] = Field(default_factory=dict)
    stale_added: List[str] = Field(default_factory=list)


class ReviewRequest(BaseModel):
    path: str
    decision: str = Field(pattern="^(CONFIRM|REJECT|RESOLVE|DEFER)$")
    note: Optional[str] = Field(default=None, max_length=4000)


class UndoRequest(BaseModel):
    to_version: Optional[int] = None


class SignatureRequest(BaseModel):
    password: str
    meaning: str


class CommitRequest(BaseModel):
    base_version: int
    signature: SignatureRequest


class CommitResponse(BaseModel):
    ledger_id: str
    committed_at: str
    record_hash: str
    signature: Dict[str, Any]
    investigation_id: str
    version: int


class AiSettings(BaseModel):
    plan: str = Field(pattern="^(free|paid)$")
    has_paid_key: bool
    key_hint: Optional[str] = None
    provider: str


class AiSettingsUpdate(BaseModel):
    plan: str = Field(pattern="^(free|paid)$")
    api_key: Optional[str] = Field(default=None, max_length=200)
    clear_key: bool = False


class AuditVerifyResponse(BaseModel):
    valid: bool
    first_broken_seq: Optional[int] = None
    rows: int
