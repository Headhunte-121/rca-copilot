"""Deterministic ingestion pipeline: parse sources into immutable chunks, then build the envelope."""
from __future__ import annotations

import re
import uuid
from datetime import date, datetime, timezone
from typing import Dict, List, Optional, Tuple
from uuid import UUID

import pdfplumber
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.ingestion import email_parser, ocr, pdf_tables, pdf_text
from app.ingestion.pharma_norm import find_candidates, find_document_date, normalize_text, resolve_relative_dates
from app.ingestion.provenance import make_chunk
from app.ingestion.text_normalizer import clean_text, dehyphenate, is_heading, split_paragraphs
from app.models.tables import Document, DocumentChunk
from app.schemas.envelope import IngestionEnvelope

CORE_IDENTIFIERS = {"deviation_ref": "deviation_refs", "batch_number": "batch_numbers", "occurrence_date": "dates",
                    "equipment_ids": "equipment"}


def parse_pdf(path: str, doc_index: int) -> Tuple[List[Dict], List[str], List[str]]:
    """Returns (chunks, extraction_methods, warnings)."""
    s = get_settings()
    chunks: List[Dict] = []
    methods: List[str] = []
    warnings: List[str] = []
    with pdfplumber.open(path) as pdf:
        tables_by_page, lines_by_page = [], []
        for page in pdf.pages:
            tables, boxes = pdf_tables.extract_tables(page)
            tables_by_page.append(tables)
            lines_by_page.append(pdf_text.page_lines(page, boxes))
        suppress = pdf_text.repeated_margin_lines(lines_by_page, [p.height for p in pdf.pages])
        ocr_budget = s.ocr_max_pages
        section: Optional[str] = None
        for i, lines in enumerate(lines_by_page):
            page_no = i + 1
            block_no = 0
            tables = tables_by_page[i]
            narrative = pdf_text.blocks_from_lines(lines, suppress)
            joined = " ".join(narrative) + " ".join(t["text"] for t in tables)
            method = "TEXT_LAYER"
            if ocr.page_needs_ocr(joined):
                text = None
                if ocr_budget > 0:
                    text = ocr.ocr_page(path, i)
                    ocr_budget -= 1
                if text and text.strip():
                    method = "OCR"
                    narrative = split_paragraphs(clean_text(text))
                    tables = []
                else:
                    warnings.append(f"PAGE_{page_no}_UNREADABLE")
                    if not narrative and not tables:
                        continue
            if method not in methods:
                methods.append(method)
            for raw in narrative:
                text = normalize_text(clean_text(dehyphenate(raw)))
                first = text.split("\n", 1)[0]
                if is_heading(first):
                    section = first.rstrip(":").strip()[:200]
                    if "\n" not in text:
                        continue
                for piece in split_paragraphs(text):
                    block_no += 1
                    chunks.append(make_chunk(doc_index, page_no, block_no, "NARRATIVE", piece, method, section))
            for t in tables:
                block_no += 1
                chunks.append(make_chunk(doc_index, page_no, block_no, "TABLE", t["text"], method, "TABLE",
                                         {"headers": t["headers"], "rows": t["rows"]}))
    return chunks, methods, warnings


def _text_chunks(doc_index: int, text: str, type_: str, start_block: int = 0,
                 section: Optional[str] = None) -> List[Dict]:
    out: List[Dict] = []
    block = start_block
    for para in split_paragraphs(normalize_text(text)):
        first = para.split("\n", 1)[0]
        if is_heading(first):
            section = first.rstrip(":").strip()[:200]
            if "\n" not in para:
                continue
        block += 1
        out.append(make_chunk(doc_index, 1, block, type_, para, "TEXT_LAYER", section))
    return out


def parse_email_bytes(raw: bytes, doc_index: int) -> Tuple[List[Dict], Optional[date], List[str]]:
    parsed = email_parser.parse_eml(raw)
    warnings = [f"ATTACHMENT_NOT_PARSED:{a}" for a in parsed.attachments]
    body, _, rel_warn = resolve_relative_dates(parsed.body, parsed.sent_date)
    warnings += rel_warn
    chunks = [make_chunk(doc_index, 1, 1, "EMAIL_HEADER", parsed.header_text, "TEXT_LAYER", "Email header")]
    chunks += _text_chunks(doc_index, body, "NARRATIVE", 1, "Email body")
    return chunks, parsed.sent_date, warnings


def parse_plain_text(raw: str, doc_index: int) -> Tuple[List[Dict], Optional[date], List[str]]:
    text = email_parser.strip_boilerplate(clean_text(raw))
    anchor = find_document_date(text)
    body, _, warnings = resolve_relative_dates(text, anchor)
    return _text_chunks(doc_index, body, "NARRATIVE"), anchor, warnings


def next_doc_index(db: Session, session_id: UUID) -> int:
    current = db.execute(select(func.max(Document.doc_index)).where(Document.session_id == session_id)).scalar()
    return (current or 0) + 1


def persist_chunks(db: Session, session_id: UUID, document_id: Optional[UUID], chunks: List[Dict]) -> None:
    for c in chunks:
        db.add(DocumentChunk(session_id=session_id, document_id=document_id, chunk_id=c["chunk_id"], page=c["page"],
                             type=c["type"], section_hint=c.get("section_hint"), method=c["method"], text=c["text"],
                             table_data=c.get("table_data")))
    db.flush()


def add_user_text(db: Session, session_id: UUID, text: str) -> Tuple[List[Dict], Optional[date], List[str]]:
    """Pasted text becomes D0 chunks with paragraph indices. Later pastes continue the numbering."""
    existing = db.execute(select(func.count()).select_from(DocumentChunk)
                          .where(DocumentChunk.session_id == session_id, DocumentChunk.type == "USER_TEXT")).scalar() or 0
    cleaned = email_parser.strip_boilerplate(clean_text(text))
    anchor = find_document_date(cleaned)
    body, _, warnings = resolve_relative_dates(cleaned, anchor)
    chunks = _text_chunks(0, body, "USER_TEXT", existing)
    persist_chunks(db, session_id, None, chunks)
    return chunks, anchor, warnings


def chunk_dict(c: DocumentChunk, doc_names: Dict[UUID, str]) -> Dict:
    return {"chunk_id": c.chunk_id, "page": c.page, "type": c.type, "section_hint": c.section_hint, "method": c.method,
            "text": c.text, "document_id": str(c.document_id) if c.document_id else None,
            "document_name": doc_names.get(c.document_id, "Pasted text") if c.document_id else "Pasted text",
            "table_data": c.table_data}


def evidence_index(db: Session, session_id: UUID) -> Dict[str, Dict]:
    """All chunks ever ingested in this thread, keyed by chunk id (multi-document threads extend it)."""
    names = dict(db.execute(select(Document.id, Document.file_name).where(Document.session_id == session_id)).all())
    rows = db.execute(select(DocumentChunk).where(DocumentChunk.session_id == session_id)).scalars().all()
    return {c.chunk_id: chunk_dict(c, names) for c in rows}


def build_envelope(db: Session, session_id: UUID, new_chunk_ids: List[str], documents: List[Document],
                   anchor: Optional[date] = None, warnings: Optional[List[str]] = None) -> Dict:
    """Assemble the envelope for this run from chunks in the evidence index."""
    index = evidence_index(db, session_id)
    selected = [index[c] for c in new_chunk_ids if c in index]
    selected.sort(key=_chunk_sort_key)
    text = "\n\n".join(c["text"] for c in selected)
    raw_candidates = find_candidates(text)
    warnings = list(warnings or [])
    methods: List[str] = []
    for d in documents:
        warnings += list(d.warnings or [])
        methods += [m for m in (d.extraction_methods or []) if m not in methods]
        if d.document_date and anchor is None:
            anchor = date.fromisoformat(d.document_date)
    not_provided = [field for field, key in CORE_IDENTIFIERS.items() if not raw_candidates[key]]
    primary = documents[0] if documents else None
    source_type = primary.source_type if primary else "RAW_TEXT"
    envelope = IngestionEnvelope(
        envelope_id=str(uuid.uuid4()),
        metadata={"source_type": source_type, "document_id": str(primary.id) if primary else None,
                  "file_name": primary.file_name if primary else None, "sha256": primary.sha256 if primary else None,
                  "ingested_at": datetime.now(timezone.utc).isoformat(), "total_pages": sum(d.pages for d in documents) or 1,
                  "document_date": anchor.isoformat() if anchor else None, "extraction_methods": methods or ["TEXT_LAYER"]},
        chunks=[{k: v for k, v in c.items() if k != "table_data"} for c in selected],
        tables=[{"chunk_id": c["chunk_id"], "title": c.get("section_hint"), "headers": c["table_data"]["headers"],
                 "rows": c["table_data"]["rows"]} for c in selected if c.get("table_data")],
        candidates=raw_candidates, not_provided=not_provided, warnings=list(dict.fromkeys(warnings)),
        raw_normalized_text=text)
    return envelope.model_dump()


def _chunk_sort_key(c: Dict):
    m = re.match(r"D(\d+):p(\d+):b(\d+)", c["chunk_id"])
    return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)
