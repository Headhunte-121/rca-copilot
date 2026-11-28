"""RCAFormState: the canonical record shape. API, agent, patch validator and TS types share it."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.enums import (Basis, CapaStatus, CapaType, Criticality, DeviationCategory, Disposition, FishboneState,
                               GapStatus, ItemStatus, MCategory, OwnerDept, RecordStatus, RootCauseCertainty, Severity, Unit, ViewPref)

TEXT_CAP = 4000  # free-text length cap


class _Model(BaseModel):
    model_config = ConfigDict(use_enum_values=True, extra="forbid")


class Evidence(_Model):
    """One provenance link: an ingested chunk, or a user statement (which is not documentary evidence)."""
    kind: Literal["DOCUMENT_CHUNK", "USER_STATEMENT"] = "DOCUMENT_CHUNK"
    chunk_id: Optional[str] = None
    document_id: Optional[str] = None
    document_name: Optional[str] = None
    page: Optional[int] = None
    snippet: Optional[str] = None
    method: Optional[str] = None
    message_id: Optional[str] = None


class Quantity(_Model):
    value: float
    unit: Unit


class SeverityValue(_Model):
    level: Severity
    rationale: str = Field(min_length=1, max_length=TEXT_CAP)


class ImpactAssessment(_Model):
    other_batches: Optional[str] = Field(default=None, max_length=TEXT_CAP)
    shared_equipment: Optional[str] = Field(default=None, max_length=TEXT_CAP)
    product_quality: Optional[str] = Field(default=None, max_length=TEXT_CAP)
    regulatory: Optional[str] = Field(default=None, max_length=TEXT_CAP)


class ProposedDisposition(_Model):
    option: Disposition
    rationale: str = Field(max_length=TEXT_CAP)


class FiveWhy(_Model):
    id: str
    level: int = Field(ge=1, le=7)
    question: str = Field(max_length=TEXT_CAP)
    finding: str = Field(max_length=TEXT_CAP)
    m_category: Optional[MCategory] = None
    evidence: List[Evidence] = Field(default_factory=list)


class FishboneFactorItem(_Model):
    id: str
    text: str = Field(max_length=TEXT_CAP)
    is_primary: bool = False
    evidence: List[Evidence] = Field(default_factory=list)


class FishboneCategory(_Model):
    state: FishboneState = FishboneState.NOT_EVALUATED
    ruled_out_justification: Optional[str] = Field(default=None, max_length=TEXT_CAP)
    ruled_out_evidence: List[Evidence] = Field(default_factory=list)
    factors: List[FishboneFactorItem] = Field(default_factory=list)


class Fishbone(_Model):
    MACHINE: FishboneCategory = Field(default_factory=FishboneCategory)
    METHOD: FishboneCategory = Field(default_factory=FishboneCategory)
    MATERIAL: FishboneCategory = Field(default_factory=FishboneCategory)
    MEASUREMENT: FishboneCategory = Field(default_factory=FishboneCategory)
    MAN: FishboneCategory = Field(default_factory=FishboneCategory)
    MILIEU: FishboneCategory = Field(default_factory=FishboneCategory)


class RootCause(_Model):
    statement: str = Field(min_length=1, max_length=TEXT_CAP)
    m_category: Optional[MCategory] = None
    certainty: Optional[RootCauseCertainty] = None  # EU GMP 1.4(xiv): name the most likely cause if the true one can't be found
    certainty_rationale: Optional[str] = Field(default=None, max_length=TEXT_CAP)


class ContributingFactorItem(_Model):
    id: str
    text: str = Field(max_length=TEXT_CAP)
    m_category: Optional[MCategory] = None


class EvidenceGapItem(_Model):
    id: str
    description: str = Field(max_length=TEXT_CAP)
    required_evidence: Optional[str] = Field(default=None, max_length=TEXT_CAP)
    criticality: Criticality
    linked_paths: List[str] = Field(default_factory=list)
    rule_id: Optional[str] = None
    dedupe_key: Optional[str] = None
    status: GapStatus = GapStatus.OPEN
    resolution_note: Optional[str] = Field(default=None, max_length=TEXT_CAP)


class EffectivenessCheck(_Model):
    method: str = Field(max_length=TEXT_CAP)
    expected_change: Optional[str] = Field(default=None, max_length=TEXT_CAP)
    due_offset_days: int = Field(ge=0, le=730)


class CapaItem(_Model):
    id: str
    type: CapaType
    action: str = Field(min_length=1, max_length=TEXT_CAP)
    owner_dept: OwnerDept
    due_offset_days: int = Field(ge=0, le=730)
    due_date: Optional[date] = None
    rationale: str = Field(max_length=TEXT_CAP)
    addresses: List[str] = Field(default_factory=list)
    status: CapaStatus = CapaStatus.PLANNED
    effectiveness_check: Optional[EffectivenessCheck] = None


class Section1(_Model):
    deviation_ref: Optional[str] = None
    incident_source: Optional[str] = None
    occurrence_date: Optional[date] = None
    detection_date: Optional[date] = None
    api_name: Optional[str] = None
    pharmacopoeial_grade: Optional[str] = None
    batch_number: Optional[str] = None
    manufacturing_stage: Optional[str] = None
    equipment_ids: List[str] = Field(default_factory=list)
    affected_quantity: Optional[Quantity] = None


class Section2(_Model):
    deviation_category: Optional[DeviationCategory] = None
    severity: Optional[SeverityValue] = None
    incident_summary: Optional[str] = Field(default=None, max_length=TEXT_CAP)
    immediate_containment: Optional[str] = Field(default=None, max_length=TEXT_CAP)
    impact_assessment: ImpactAssessment = Field(default_factory=ImpactAssessment)
    proposed_disposition: Optional[ProposedDisposition] = None


class Section3(_Model):
    view_pref: ViewPref = ViewPref.FIVE_WHYS
    five_whys: List[FiveWhy] = Field(default_factory=list)
    fishbone: Fishbone = Field(default_factory=Fishbone)


class Section4(_Model):
    primary_root_cause: Optional[RootCause] = None
    mechanistic_rationale: Optional[str] = Field(default=None, max_length=TEXT_CAP)
    contributing_factors: List[ContributingFactorItem] = Field(default_factory=list)
    evidence_gaps: List[EvidenceGapItem] = Field(default_factory=list)


class Section5(_Model):
    capa: List[CapaItem] = Field(default_factory=list)


class GapDeferral(_Model):
    justification: str = Field(min_length=1, max_length=TEXT_CAP)
    by: str
    by_name: Optional[str] = None
    at: datetime


class Signoff(_Model):
    signer_user_id: str
    printed_name: str
    role: str
    license_id: Optional[str] = None
    meaning: str
    signed_at: datetime
    ledger_id: str
    record_hash: str


class Review(_Model):
    gap_deferrals: Dict[str, GapDeferral] = Field(default_factory=dict)
    signoff: Optional[Signoff] = None


class RecordInfo(_Model):
    thread_id: str
    version: int = 0
    status: RecordStatus = RecordStatus.PENDING_INVESTIGATION
    ledger_id: Optional[str] = None
    committed_at: Optional[datetime] = None
    last_saved_at: Optional[datetime] = None


class FieldMeta(_Model):
    basis: Optional[Basis] = None
    status: Optional[ItemStatus] = None
    prior_status: Optional[ItemStatus] = None  # status to return to if a stale mark is undone
    updated_by: Optional[str] = None
    updated_by_name: Optional[str] = None
    updated_at: Optional[datetime] = None
    provenance: List[Evidence] = Field(default_factory=list)


class DocumentRef(_Model):
    id: str
    name: str
    sha256: str
    pages: int
    source_type: str


class RCAFormState(_Model):
    schema_version: str = "1.0"
    record: RecordInfo
    s1: Section1 = Field(default_factory=Section1)
    s2: Section2 = Field(default_factory=Section2)
    s3: Section3 = Field(default_factory=Section3)
    s4: Section4 = Field(default_factory=Section4)
    s5: Section5 = Field(default_factory=Section5)
    review: Review = Field(default_factory=Review)
    meta: Dict[str, FieldMeta] = Field(default_factory=dict)
    stale: List[str] = Field(default_factory=list)
    documents: List[DocumentRef] = Field(default_factory=list)


def empty_state(thread_id: str) -> Dict[str, Any]:
    return RCAFormState(record=RecordInfo(thread_id=thread_id)).model_dump(mode="json")


def normalize_state(state: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and re-serialize; raises pydantic.ValidationError on any type or enum violation."""
    return RCAFormState.model_validate(state).model_dump(mode="json")
