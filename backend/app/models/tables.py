"""SQLAlchemy models for the QMS ledger. UUID PKs, TIMESTAMPTZ UTC, JSONB drafts."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import (BigInteger, Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, Numeric,
                        String, Text, UniqueConstraint, text)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


def _uuid() -> uuid.UUID:
    return uuid.uuid4()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


TS = DateTime(timezone=True)
PK = UUID(as_uuid=True)


class User(Base):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = mapped_column(PK, primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    license_id: Mapped[Optional[str]] = mapped_column(String(64))
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    failed_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    locked_until: Mapped[Optional[datetime]] = mapped_column(TS)
    created_at: Mapped[datetime] = mapped_column(TS, nullable=False, default=utcnow)
    __table_args__ = (CheckConstraint("role IN ('INVESTIGATOR','QP_APPROVER')", name="ck_users_role"),)


class RcaSession(Base):
    __tablename__ = "rca_sessions"
    id: Mapped[uuid.UUID] = mapped_column(PK, primary_key=True, default=_uuid)  # = thread_id
    created_by: Mapped[uuid.UUID] = mapped_column(PK, ForeignKey("users.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="ACTIVE")
    committed_investigation_id: Mapped[Optional[uuid.UUID]] = mapped_column(PK)
    expires_at: Mapped[Optional[datetime]] = mapped_column(TS)
    active_run_id: Mapped[Optional[uuid.UUID]] = mapped_column(PK)
    run_heartbeat_at: Mapped[Optional[datetime]] = mapped_column(TS)
    created_at: Mapped[datetime] = mapped_column(TS, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(TS, nullable=False, default=utcnow, onupdate=utcnow)
    __table_args__ = (CheckConstraint("status IN ('ACTIVE','COMMITTED')", name="ck_sessions_status"),)


class RcaDraft(Base):
    __tablename__ = "rca_drafts"
    session_id: Mapped[uuid.UUID] = mapped_column(PK, ForeignKey("rca_sessions.id", ondelete="CASCADE"), primary_key=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    state: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TS, nullable=False, default=utcnow, onupdate=utcnow)


class FormPatch(Base):
    """Applied patch history: resync, undo, and run-level audit linkage."""
    __tablename__ = "form_patches"
    id: Mapped[uuid.UUID] = mapped_column(PK, primary_key=True, default=_uuid)
    session_id: Mapped[uuid.UUID] = mapped_column(PK, ForeignKey("rca_sessions.id", ondelete="CASCADE"), nullable=False)
    from_version: Mapped[int] = mapped_column(Integer, nullable=False)
    to_version: Mapped[int] = mapped_column(Integer, nullable=False)
    source: Mapped[str] = mapped_column(String(16), nullable=False)
    run_id: Mapped[Optional[uuid.UUID]] = mapped_column(PK)
    actor_id: Mapped[Optional[str]] = mapped_column(String(64))
    summary: Mapped[Optional[str]] = mapped_column(Text)
    ops: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, nullable=False)
    undone: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    undo_data: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(TS, nullable=False, default=utcnow)
    __table_args__ = (UniqueConstraint("session_id", "to_version", name="uq_patch_session_version"),)


class Document(Base):
    __tablename__ = "documents"
    id: Mapped[uuid.UUID] = mapped_column(PK, primary_key=True, default=_uuid)
    session_id: Mapped[uuid.UUID] = mapped_column(PK, ForeignKey("rca_sessions.id", ondelete="CASCADE"), nullable=False)
    doc_index: Mapped[int] = mapped_column(Integer, nullable=False)
    file_name: Mapped[str] = mapped_column(String(512), nullable=False)
    mime: Mapped[str] = mapped_column(String(128), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    pages: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    parse_status: Mapped[str] = mapped_column(String(16), nullable=False, default="VALIDATING")
    error_code: Mapped[Optional[str]] = mapped_column(String(32))
    warnings: Mapped[List[str]] = mapped_column(JSONB, nullable=False, default=list)
    extraction_methods: Mapped[List[str]] = mapped_column(JSONB, nullable=False, default=list)
    document_date: Mapped[Optional[str]] = mapped_column(String(32))
    source_type: Mapped[str] = mapped_column(String(16), nullable=False, default="PDF_DOCUMENT")
    uploaded_by: Mapped[Optional[uuid.UUID]] = mapped_column(PK, ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(TS, nullable=False, default=utcnow)
    __table_args__ = (UniqueConstraint("session_id", "sha256", name="uq_doc_session_sha"),
                      UniqueConstraint("session_id", "doc_index", name="uq_doc_session_index"))


class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    id: Mapped[uuid.UUID] = mapped_column(PK, primary_key=True, default=_uuid)
    session_id: Mapped[uuid.UUID] = mapped_column(PK, ForeignKey("rca_sessions.id", ondelete="CASCADE"), nullable=False)
    document_id: Mapped[Optional[uuid.UUID]] = mapped_column(PK, ForeignKey("documents.id", ondelete="CASCADE"))
    chunk_id: Mapped[str] = mapped_column(String(32), nullable=False)  # D1:p2:b3
    page: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    type: Mapped[str] = mapped_column(String(16), nullable=False)
    section_hint: Mapped[Optional[str]] = mapped_column(String(256))
    method: Mapped[str] = mapped_column(String(16), nullable=False, default="TEXT_LAYER")
    text: Mapped[str] = mapped_column(Text, nullable=False)
    table_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB)
    __table_args__ = (UniqueConstraint("session_id", "chunk_id", name="uq_chunk_session_id"),
                      Index("ix_chunks_doc_chunk", "document_id", "chunk_id"))


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id: Mapped[uuid.UUID] = mapped_column(PK, primary_key=True, default=_uuid)
    session_id: Mapped[uuid.UUID] = mapped_column(PK, ForeignKey("rca_sessions.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    citations: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    warnings: Mapped[List[str]] = mapped_column(JSONB, nullable=False, default=list)
    attachments: Mapped[List[str]] = mapped_column(JSONB, nullable=False, default=list)
    actions: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)  # one-click follow-ups
    patch_to_version: Mapped[Optional[int]] = mapped_column(Integer)
    run_id: Mapped[Optional[uuid.UUID]] = mapped_column(PK)
    created_at: Mapped[datetime] = mapped_column(TS, nullable=False, default=utcnow)
    __table_args__ = (Index("ix_chat_session_created", "session_id", "created_at"),
                      CheckConstraint("role IN ('user','assistant','system')", name="ck_chat_role"))


# ---------------------------------------------------------------- committed (immutable) records
class Investigation(Base):
    __tablename__ = "investigations"
    id: Mapped[uuid.UUID] = mapped_column(PK, primary_key=True, default=_uuid)
    ledger_id: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    session_id: Mapped[uuid.UUID] = mapped_column(PK, ForeignKey("rca_sessions.id"), nullable=False, unique=True)
    deviation_ref: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    incident_source: Mapped[Optional[str]] = mapped_column(String(128))
    occurrence_date: Mapped[Optional[Date]] = mapped_column(Date)
    detection_date: Mapped[Optional[Date]] = mapped_column(Date)
    api_name: Mapped[str] = mapped_column(String(256), nullable=False)
    pharmacopoeial_grade: Mapped[Optional[str]] = mapped_column(String(64))
    batch_number: Mapped[str] = mapped_column(String(128), nullable=False)
    manufacturing_stage: Mapped[str] = mapped_column(String(256), nullable=False)
    equipment_ids: Mapped[List[str]] = mapped_column(ARRAY(String), nullable=False)
    affected_qty_value: Mapped[Optional[float]] = mapped_column(Numeric(14, 3))
    affected_qty_unit: Mapped[Optional[str]] = mapped_column(String(16))
    deviation_category: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    severity_rationale: Mapped[str] = mapped_column(Text, nullable=False)
    incident_summary: Mapped[str] = mapped_column(Text, nullable=False)
    immediate_containment: Mapped[str] = mapped_column(Text, nullable=False)
    impact_assessment: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB)
    proposed_disposition: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB)
    primary_root_cause: Mapped[str] = mapped_column(Text, nullable=False)
    root_cause_m_category: Mapped[Optional[str]] = mapped_column(String(16))
    root_cause_certainty: Mapped[Optional[str]] = mapped_column(String(16))
    root_cause_certainty_rationale: Mapped[Optional[str]] = mapped_column(Text)
    mechanistic_rationale: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="COMMITTED")
    committed_at: Mapped[datetime] = mapped_column(TS, nullable=False)
    signer_user_id: Mapped[uuid.UUID] = mapped_column(PK, ForeignKey("users.id"), nullable=False)
    signer_name: Mapped[str] = mapped_column(String(255), nullable=False)
    signer_role: Mapped[str] = mapped_column(String(64), nullable=False)
    signer_license_id: Mapped[Optional[str]] = mapped_column(String(64))
    signature_meaning: Mapped[str] = mapped_column(Text, nullable=False)
    record_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    schema_version: Mapped[str] = mapped_column(String(8), nullable=False, default="1.0")
    created_at: Mapped[datetime] = mapped_column(TS, nullable=False, default=utcnow)

    five_whys: Mapped[List["FiveWhysStep"]] = relationship(order_by="FiveWhysStep.step_level", viewonly=True)
    fishbone: Mapped[List["FishboneFactor"]] = relationship(viewonly=True)
    contributing: Mapped[List["ContributingFactor"]] = relationship(viewonly=True)
    gaps: Mapped[List["EvidenceGap"]] = relationship(viewonly=True)
    capa: Mapped[List["CapaRecord"]] = relationship(viewonly=True)

    __table_args__ = (
        Index("ix_inv_batch", "batch_number"),
        Index("ix_inv_api_stage", "api_name", "manufacturing_stage"),
        Index("ix_inv_equipment_gin", "equipment_ids", postgresql_using="gin"),
        CheckConstraint("status = 'COMMITTED'", name="ck_inv_status"),
        CheckConstraint("severity IN ('MINOR','MAJOR','CRITICAL')", name="ck_inv_severity"),
    )


class FiveWhysStep(Base):
    __tablename__ = "five_whys_steps"
    id: Mapped[uuid.UUID] = mapped_column(PK, primary_key=True, default=_uuid)
    investigation_id: Mapped[uuid.UUID] = mapped_column(PK, ForeignKey("investigations.id"), nullable=False)
    item_id: Mapped[str] = mapped_column(String(32), nullable=False)
    step_level: Mapped[int] = mapped_column(Integer, nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    finding: Mapped[str] = mapped_column(Text, nullable=False)
    m_category: Mapped[Optional[str]] = mapped_column(String(16))
    basis: Mapped[Optional[str]] = mapped_column(String(16))
    review_status: Mapped[Optional[str]] = mapped_column(String(16))
    evidence_refs: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    __table_args__ = (CheckConstraint("step_level BETWEEN 1 AND 7", name="ck_why_level"),
                      UniqueConstraint("investigation_id", "step_level", name="uq_why_level"))


class FishboneFactor(Base):
    __tablename__ = "fishbone_factors"
    id: Mapped[uuid.UUID] = mapped_column(PK, primary_key=True, default=_uuid)
    investigation_id: Mapped[uuid.UUID] = mapped_column(PK, ForeignKey("investigations.id"), nullable=False)
    item_id: Mapped[Optional[str]] = mapped_column(String(32))
    m_category: Mapped[str] = mapped_column(String(16), nullable=False)
    factor_text: Mapped[Optional[str]] = mapped_column(Text)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    state: Mapped[str] = mapped_column(String(24), nullable=False)
    ruled_out_justification: Mapped[Optional[str]] = mapped_column(Text)
    evidence_refs: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)


class ContributingFactor(Base):
    __tablename__ = "contributing_factors"
    id: Mapped[uuid.UUID] = mapped_column(PK, primary_key=True, default=_uuid)
    investigation_id: Mapped[uuid.UUID] = mapped_column(PK, ForeignKey("investigations.id"), nullable=False)
    item_id: Mapped[str] = mapped_column(String(32), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    m_category: Mapped[Optional[str]] = mapped_column(String(16))


class EvidenceGap(Base):
    __tablename__ = "evidence_gaps"
    id: Mapped[uuid.UUID] = mapped_column(PK, primary_key=True, default=_uuid)
    investigation_id: Mapped[uuid.UUID] = mapped_column(PK, ForeignKey("investigations.id"), nullable=False)
    item_id: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    required_evidence: Mapped[Optional[str]] = mapped_column(Text)
    criticality: Mapped[str] = mapped_column(String(8), nullable=False)
    rule_id: Mapped[Optional[str]] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(10), nullable=False)
    resolution_note: Mapped[Optional[str]] = mapped_column(Text)
    deferral_justification: Mapped[Optional[str]] = mapped_column(Text)
    resolved_by: Mapped[Optional[str]] = mapped_column(String(64))
    resolved_at: Mapped[Optional[datetime]] = mapped_column(TS)
    linked_paths: Mapped[List[str]] = mapped_column(JSONB, nullable=False, default=list)


class CapaRecord(Base):
    __tablename__ = "capa_records"
    id: Mapped[uuid.UUID] = mapped_column(PK, primary_key=True, default=_uuid)
    investigation_id: Mapped[uuid.UUID] = mapped_column(PK, ForeignKey("investigations.id"), nullable=False)
    item_id: Mapped[str] = mapped_column(String(32), nullable=False)
    capa_type: Mapped[str] = mapped_column(String(10), nullable=False)
    action_item: Mapped[str] = mapped_column(Text, nullable=False)
    owner_dept: Mapped[str] = mapped_column(String(32), nullable=False)
    due_offset_days: Mapped[int] = mapped_column(Integer, nullable=False)
    target_due_date: Mapped[Date] = mapped_column(Date, nullable=False)
    technical_rationale: Mapped[str] = mapped_column(Text, nullable=False)
    addresses: Mapped[List[str]] = mapped_column(JSONB, nullable=False, default=list)
    effectiveness_check: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="PLANNED")
    review_status: Mapped[Optional[str]] = mapped_column(String(16))
    __table_args__ = (CheckConstraint("capa_type IN ('CORRECTION','CA','PA')", name="ck_capa_type"),)


class InvestigationDocument(Base):
    __tablename__ = "investigation_documents"
    id: Mapped[uuid.UUID] = mapped_column(PK, primary_key=True, default=_uuid)
    investigation_id: Mapped[uuid.UUID] = mapped_column(PK, ForeignKey("investigations.id"), nullable=False)
    document_id: Mapped[uuid.UUID] = mapped_column(PK, ForeignKey("documents.id"), nullable=False)


class QmsAuditTrail(Base):
    __tablename__ = "qms_audit_trail"
    seq: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    session_id: Mapped[uuid.UUID] = mapped_column(PK, nullable=False)  # no FK: survives session reset
    investigation_id: Mapped[Optional[uuid.UUID]] = mapped_column(PK, ForeignKey("investigations.id"))
    actor_type: Mapped[str] = mapped_column(String(24), nullable=False)
    actor_id: Mapped[Optional[str]] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    field_path: Mapped[Optional[str]] = mapped_column(Text)
    old_value: Mapped[Optional[str]] = mapped_column(Text)
    new_value: Mapped[Optional[str]] = mapped_column(Text)
    detail: Mapped[Optional[str]] = mapped_column(Text)  # canonical JSON string (prompt_version, model_id, ...)
    run_id: Mapped[Optional[str]] = mapped_column(String(64))
    request_id: Mapped[Optional[str]] = mapped_column(String(64))
    recorded_at: Mapped[datetime] = mapped_column(TS, nullable=False)
    prev_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    row_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    __table_args__ = (Index("ix_audit_session_seq", "session_id", "seq"),)


class LedgerCounter(Base):
    __tablename__ = "ledger_counters"
    year: Mapped[int] = mapped_column(Integer, primary_key=True)
    last_value: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"
    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    session_id: Mapped[uuid.UUID] = mapped_column(PK, nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(PK, nullable=False)
    response: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(TS, nullable=False, default=utcnow)
