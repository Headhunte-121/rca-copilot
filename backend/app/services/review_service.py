"""Human review actions: confirm, reject, resolve, defer. Every action is a USER_REVIEW patch."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.errors import ProblemError
from app.models.tables import User
from app.schemas.enums import AuditAction, ItemStatus, PatchSource, UserRole
from app.schemas.registry import get_value, label_for, parse_path
from app.services import draft_store, patch_engine
from app.services.patch_engine import Actor


def apply_review(db: Session, session_id: UUID, user: User, actor: Actor, path: str, decision: str,
                 note: Optional[str] = None, request_id: Optional[str] = None) -> Dict[str, Any]:
    state = draft_store.get_state(db, session_id)
    if get_value(state, path) is None:
        raise ProblemError(404, "ITEM_NOT_FOUND", "Item not found", f"No item at {path}")
    label = label_for(path)
    decision = decision.upper()

    if decision in ("CONFIRM", "REJECT"):
        status = ItemStatus.CONFIRMED.value if decision == "CONFIRM" else ItemStatus.REJECTED.value
        action = AuditAction.ITEM_CONFIRMED.value if decision == "CONFIRM" else AuditAction.ITEM_REJECTED.value
        return patch_engine.apply_patch(db, session_id, [{"op": "review", "path": path, "status": status}],
                                        PatchSource.USER_REVIEW.value, actor, summary=f"{label}: {decision.lower()}ed",
                                        action=action, request_id=request_id)

    if not path.startswith("s4.evidence_gaps["):
        raise ProblemError(422, "BAD_DECISION", "Invalid decision", f"{decision} applies to evidence gaps only.")
    if not (note or "").strip():
        raise ProblemError(422, "NOTE_REQUIRED", "A note is required",
                           "Record the evidence reviewed." if decision == "RESOLVE" else "Record the QP justification.")
    gap_id = parse_path(path)[1][1]

    if decision == "RESOLVE":
        ops = [{"op": "set", "path": f"{path}.status", "value": "RESOLVED"},
               {"op": "set", "path": f"{path}.resolution_note", "value": note.strip()}]
        return patch_engine.apply_patch(db, session_id, ops, PatchSource.USER_REVIEW.value, actor,
                                        summary="Evidence gap resolved", action=AuditAction.GAP_RESOLVED.value,
                                        request_id=request_id)
    if decision == "DEFER":
        if user.role != UserRole.QP_APPROVER.value:
            raise ProblemError(403, "FORBIDDEN", "Qualified Person required", "Only a QP / QA Approver can defer a gap.")
        deferral = {"justification": note.strip(), "by": str(user.id), "by_name": user.display_name,
                    "at": datetime.now(timezone.utc).isoformat()}
        ops = [{"op": "set", "path": f"{path}.status", "value": "DEFERRED"},
               {"op": "set", "path": f"review.gap_deferrals.{gap_id}", "value": deferral}]
        return patch_engine.apply_patch(db, session_id, ops, PatchSource.USER_REVIEW.value, actor,
                                        summary="Evidence gap deferred", action=AuditAction.GAP_DEFERRED.value,
                                        request_id=request_id)
    raise ProblemError(422, "BAD_DECISION", "Invalid decision", f"Unknown decision {decision}.")
