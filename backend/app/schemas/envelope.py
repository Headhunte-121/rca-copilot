"""Ingestion Envelope: the output contract of M3."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class EnvelopeChunk(BaseModel):
    chunk_id: str
    page: int = 1
    type: str
    section_hint: Optional[str] = None
    method: str = "TEXT_LAYER"
    text: str
    document_id: Optional[str] = None
    document_name: Optional[str] = None


class EnvelopeTable(BaseModel):
    chunk_id: str
    title: Optional[str] = None
    headers: List[str] = Field(default_factory=list)
    rows: List[List[str]] = Field(default_factory=list)


class Candidates(BaseModel):
    batch_numbers: List[str] = Field(default_factory=list)
    equipment: List[str] = Field(default_factory=list)
    instruments: List[str] = Field(default_factory=list)
    dates: List[str] = Field(default_factory=list)
    deviation_refs: List[str] = Field(default_factory=list)
    sop_refs: List[str] = Field(default_factory=list)
    work_orders: List[str] = Field(default_factory=list)


class EnvelopeMetadata(BaseModel):
    source_type: str
    document_id: Optional[str] = None
    file_name: Optional[str] = None
    sha256: Optional[str] = None
    ingested_at: str
    total_pages: int = 1
    document_date: Optional[str] = None
    extraction_methods: List[str] = Field(default_factory=list)


class IngestionEnvelope(BaseModel):
    envelope_id: str
    metadata: EnvelopeMetadata
    chunks: List[EnvelopeChunk] = Field(default_factory=list)
    tables: List[EnvelopeTable] = Field(default_factory=list)
    candidates: Candidates = Field(default_factory=Candidates)
    not_provided: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    raw_normalized_text: str = ""
