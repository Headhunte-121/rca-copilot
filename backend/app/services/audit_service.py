"""Append-only, hash-chained audit trail. The chain is per session."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models.tables import QmsAuditTrail

GENESIS = "0" * 64


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str, ensure_ascii=False)


def _hash_row(prev_hash: str, row: Dict[str, Any]) -> str:
    return hashlib.sha256((prev_hash + canonical_json(row)).encode("utf-8")).hexdigest()


def _as_text(value: Any) -> Optional[str]:
    if value is None or isinstance(value, str):
        return value
    return canonical_json(value)


def _utc_iso(ts: datetime) -> str:
    return ts.astimezone(timezone.utc).isoformat()


def _row_payload(r: QmsAuditTrail) -> Dict[str, Any]:
    return {
        "session_id": str(r.session_id),
        "investigation_id": str(r.investigation_id) if r.investigation_id else None,
        "actor_type": r.actor_type, "actor_id": r.actor_id, "action": r.action, "field_path": r.field_path,
        "old_value": r.old_value, "new_value": r.new_value, "detail": r.detail, "run_id": r.run_id,
        "request_id": r.request_id, "recorded_at": _utc_iso(r.recorded_at),
    }


def append(db: Session, session_id: UUID, actor_type: str, actor_id: Optional[str], action: str,
           field_path: Optional[str] = None, old_value: Any = None, new_value: Any = None, detail: Any = None,
           run_id: Any = None, request_id: Optional[str] = None, investigation_id: Optional[UUID] = None) -> QmsAuditTrail:
    # Serialize writers of one session's chain until this transaction ends.
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": str(session_id)})
    prev = db.execute(select(QmsAuditTrail.row_hash).where(QmsAuditTrail.session_id == session_id)
                      .order_by(QmsAuditTrail.seq.desc()).limit(1)).scalar()
    row = QmsAuditTrail(session_id=session_id, investigation_id=investigation_id, actor_type=str(actor_type),
                        actor_id=actor_id, action=str(action), field_path=field_path, old_value=_as_text(old_value),
                        new_value=_as_text(new_value), detail=_as_text(detail), run_id=str(run_id) if run_id else None,
                        request_id=request_id, recorded_at=datetime.now(timezone.utc), prev_hash=prev or GENESIS,
                        row_hash="")
    row.row_hash = _hash_row(row.prev_hash, _row_payload(row))
    db.add(row)
    db.flush()
    return row


def verify_chain(db: Session, session_id: UUID) -> Dict[str, Any]:
    rows = db.execute(select(QmsAuditTrail).where(QmsAuditTrail.session_id == session_id)
                      .order_by(QmsAuditTrail.seq)).scalars().all()
    prev = GENESIS
    for r in rows:
        db.refresh(r)
        if r.prev_hash != prev or _hash_row(prev, _row_payload(r)) != r.row_hash:
            return {"valid": False, "first_broken_seq": r.seq, "rows": len(rows)}
        prev = r.row_hash
    return {"valid": True, "first_broken_seq": None, "rows": len(rows)}


def list_rows(db: Session, session_id: UUID, limit: int = 200, offset: int = 0) -> List[Dict[str, Any]]:
    rows = db.execute(select(QmsAuditTrail).where(QmsAuditTrail.session_id == session_id)
                      .order_by(QmsAuditTrail.seq).limit(limit).offset(offset)).scalars().all()
    return [{"seq": r.seq, "recorded_at": _utc_iso(r.recorded_at), "actor_type": r.actor_type, "actor_id": r.actor_id,
             "action": r.action, "field_path": r.field_path, "old_value": r.old_value, "new_value": r.new_value,
             "run_id": r.run_id} for r in rows]
