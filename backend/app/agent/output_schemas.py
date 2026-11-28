"""Structured-output schemas for LLM nodes. All output is validated here regardless of provider."""
from __future__ import annotations

from typing import Any, List, Literal, Optional

from pydantic import BaseModel, Field

Basis = Literal["EXTRACTED", "INFERRED", "NOT_PROVIDED"]
M = Literal["MACHINE", "METHOD", "MATERIAL", "MEASUREMENT", "MAN", "MILIEU"]
_CAP = 2000


class RouterOut(BaseModel):
    intent: Literal["INGEST", "EDIT", "REGENERATE", "EVIDENCE", "EXPLAIN", "QUESTION", "SMALLTALK"]


class StrField(BaseModel):
    value: Optional[str] = Field(default=None, max_length=_CAP)
    basis: Basis = "NOT_PROVIDED"
    chunk_ids: List[str] = Field(default_factory=list)


class ListField(BaseModel):
    value: List[str] = Field(default_factory=list)
    basis: Basis = "NOT_PROVIDED"
    chunk_ids: List[str] = Field(default_factory=list)


class QtyField(BaseModel):
    value: Optional[float] = None
    unit: Optional[Literal["kg", "g", "L", "drums", "batches"]] = None
    basis: Basis = "NOT_PROVIDED"
    chunk_ids: List[str] = Field(default_factory=list)


class SeverityField(BaseModel):
    level: Literal["MINOR", "MAJOR", "CRITICAL"]
    rationale: str = Field(max_length=600)
    chunk_ids: List[str] = Field(default_factory=list)


class DispositionField(BaseModel):
    option: Literal["HOLD", "REPROCESS", "REWORK", "REJECT", "USE_WITH_JUSTIFICATION"]
    rationale: str = Field(max_length=600)


class ImpactField(BaseModel):
    other_batches: Optional[str] = Field(default=None, max_length=_CAP)
    shared_equipment: Optional[str] = Field(default=None, max_length=_CAP)
    product_quality: Optional[str] = Field(default=None, max_length=_CAP)
    regulatory: Optional[str] = Field(default=None, max_length=_CAP)


class IntakeOut(BaseModel):
    deviation_ref: StrField = Field(default_factory=StrField)
    incident_source: StrField = Field(default_factory=StrField)
    occurrence_date: StrField = Field(default_factory=StrField)
    detection_date: StrField = Field(default_factory=StrField)
    api_name: StrField = Field(default_factory=StrField)
    pharmacopoeial_grade: StrField = Field(default_factory=StrField)
    batch_number: StrField = Field(default_factory=StrField)
    manufacturing_stage: StrField = Field(default_factory=StrField)
    equipment_ids: ListField = Field(default_factory=ListField)
    affected_quantity: QtyField = Field(default_factory=QtyField)
    deviation_category: Literal["PROCESS_PARAMETER_EXCURSION", "OOS_OOT_RESULT", "EQUIPMENT_FAILURE", "UTILITY_FAILURE",
                                "CONTAMINATION", "RAW_MATERIAL", "DOCUMENTATION_DATA_INTEGRITY", "ENVIRONMENTAL",
                                "PERSONNEL_PROCEDURAL", "PACKAGING_LABELLING", "OTHER"] = "OTHER"
    severity: SeverityField
    incident_summary: StrField = Field(default_factory=StrField)
    immediate_containment: StrField = Field(default_factory=StrField)
    impact_assessment: ImpactField = Field(default_factory=ImpactField)
    proposed_disposition: Optional[DispositionField] = None


class WhyOut(BaseModel):
    question: str = Field(max_length=600)
    finding: str = Field(max_length=_CAP)
    m_category: M
    basis: Literal["EXTRACTED", "INFERRED"] = "INFERRED"
    evidence_chunk_ids: List[str] = Field(default_factory=list)


class FactorOut(BaseModel):
    text: str = Field(max_length=600)
    is_primary: bool = False
    chunk_ids: List[str] = Field(default_factory=list)


class BranchOut(BaseModel):
    state: Literal["NOT_EVALUATED", "FACTORS_IDENTIFIED", "RULED_OUT"] = "NOT_EVALUATED"
    ruled_out_justification: Optional[str] = Field(default=None, max_length=600)
    ruled_out_chunk_ids: List[str] = Field(default_factory=list)
    factors: List[FactorOut] = Field(default_factory=list)


class FishboneOut(BaseModel):
    MACHINE: BranchOut = Field(default_factory=BranchOut)
    METHOD: BranchOut = Field(default_factory=BranchOut)
    MATERIAL: BranchOut = Field(default_factory=BranchOut)
    MEASUREMENT: BranchOut = Field(default_factory=BranchOut)
    MAN: BranchOut = Field(default_factory=BranchOut)
    MILIEU: BranchOut = Field(default_factory=BranchOut)


class RootCauseOut(BaseModel):
    statement: str = Field(max_length=_CAP)
    m_category: M
    basis: Literal["EXTRACTED", "INFERRED"] = "INFERRED"
    chunk_ids: List[str] = Field(default_factory=list)
    certainty_rationale: Optional[str] = Field(default=None, max_length=800)


class ContributingOut(BaseModel):
    text: str = Field(max_length=600)
    m_category: Optional[M] = None


class CausalOut(BaseModel):
    five_whys: List[WhyOut] = Field(min_length=3, max_length=7)
    fishbone: FishboneOut = Field(default_factory=FishboneOut)
    primary_root_cause: RootCauseOut
    mechanistic_rationale: Optional[str] = Field(default=None, max_length=_CAP)
    contributing_factors: List[ContributingOut] = Field(default_factory=list)


class GapOut(BaseModel):
    description: str = Field(max_length=800)
    required_evidence: str = Field(max_length=400)
    criticality: Literal["LOW", "MEDIUM", "HIGH"] = "MEDIUM"
    linked_paths: List[str] = Field(default_factory=list)


class GapsOut(BaseModel):
    gaps: List[GapOut] = Field(default_factory=list, max_length=10)


class EffectivenessOut(BaseModel):
    method: str = Field(max_length=600)
    expected_change: Optional[str] = Field(default=None, max_length=600)
    due_offset_days: Optional[int] = None


class CapaOut(BaseModel):
    type: Literal["CORRECTION", "CA", "PA"]
    action: str = Field(max_length=1000)
    owner_dept: Literal["QA", "QC_ANALYTICAL", "PRODUCTION", "MAINTENANCE_ENGINEERING", "UTILITIES",
                        "REGULATORY_AFFAIRS", "SUPPLY_CHAIN"]
    due_offset_days: Optional[int] = None
    rationale: str = Field(max_length=800)
    addresses: List[str] = Field(default_factory=list)
    effectiveness_check: Optional[EffectivenessOut] = None


class CapaPlanOut(BaseModel):
    actions: List[CapaOut] = Field(min_length=2, max_length=8)


class EditOp(BaseModel):
    op: Literal["set", "add", "remove"] = "set"
    path: str
    value: Any = None


class EditOut(BaseModel):
    ops: List[EditOp] = Field(default_factory=list, max_length=8)
    clarification_needed: Optional[str] = Field(default=None, max_length=300)


class EvidenceMatch(BaseModel):
    gap_id: str
    chunk_ids: List[str] = Field(default_factory=list)
    rationale: str = Field(max_length=400)


class EvidenceOut(BaseModel):
    matches: List[EvidenceMatch] = Field(default_factory=list)


class ExplainOut(BaseModel):
    text: str = Field(max_length=2000)
