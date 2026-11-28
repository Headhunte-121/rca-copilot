"""E-signature and atomic commit to the QMS ledger."""
from __future__ import annotations

import copy
import hashlib
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import GateFailure, ProblemError
from app.core.security import actor_for, verify_credentials
from app.models.tables import (CapaRecord, ContributingFactor, Document, EvidenceGap, FiveWhysStep, FishboneFactor,
                               IdempotencyKey, Investigation, InvestigationDocument, RcaSession, User)
from app.schemas.enums import AuditAction, RecordStatus, UserRole
from app.services import audit_service, gates
from app.services.audit_service import canonical_json
from app.services.patch_engine import lock_draft

MEANINGS = ["I have reviewed and approve this investigation and CAPA plan"]


def record_hash(state: Dict[str, Any]) -> str:
    """SHA-256 of the canonical record content the signature is bound to."""
    content = {k: state[k] for k in ("schema_version", "s1", "s2", "s3", "s4", "s5", "meta", "documents")}
    content["gap_deferrals"] = state["review"]["gap_deferrals"]
    return hashlib.sha256(canonical_json(content).encode("utf-8")).hexdigest()


def _reject(factory, session_id: UUID, user: User, failures: List[Dict[str, Any]], request_id: Optional[str]) -> None:
    """Record COMMIT_REJECTED in its own transaction so it survives the rollback of the attempt."""
    db = factory()
    try:
        actor = actor_for(user)
        audit_service.append(db, session_id, actor.type, actor.id, AuditAction.COMMIT_REJECTED.value,
                             detail={"gate_failures": failures}, request_id=request_id)
        db.commit()
    finally:
        db.close()


def _next_ledger_id(db: Session, year: int) -> str:
    n = db.execute(text("INSERT INTO ledger_counters (year, last_value) VALUES (:y, 1) "
                        "ON CONFLICT (year) DO UPDATE SET last_value = ledger_counters.last_value + 1 "
                        "RETURNING last_value"), {"y": year}).scalar_one()
    return f"QMS-RCA-{year}-{n:06d}"


def _dt(value: Optional[str]) -> Optional[date]:
    return date.fromisoformat(value) if value else None


def commit(db: Session, factory, session_id: UUID, user: User, base_version: int, password: str, meaning: str,
           idempotency_key: Optional[str], request_id: Optional[str] = None) -> Dict[str, Any]:
    # 1. Idempotent replay: AT-26
    if not idempotency_key:
        raise ProblemError(400, "IDEMPOTENCY_KEY_REQUIRED", "Idempotency-Key header is required")
    prior = db.get(IdempotencyKey, idempotency_key)
    if prior is not None:
        if prior.session_id != session_id or prior.user_id != user.id:
            raise ProblemError(409, "IDEMPOTENCY_KEY_REUSED", "Idempotency key already used elsewhere")
        return prior.response

    def fail(failures: List[Dict[str, Any]]) -> None:
        db.rollback()
        _reject(factory, session_id, user, failures, request_id)
        raise GateFailure(failures, failures[0]["message"])

    # 2. Re-authenticate (G7). Throttle counters persist even on rejection.
    if user.role != UserRole.QP_APPROVER.value:
        fail([{"gate": "G7", "message": "Signature rejected: the QP / QA Approver role is required.", "path": ""}])
    if meaning not in MEANINGS:
        fail([{"gate": "G7", "message": "Signature rejected: select the meaning of signature.", "path": ""}])
    ok = verify_credentials(db, user, password)
    db.commit()
    if not ok:
        fail([{"gate": "G7", "message": "Signature rejected.", "path": ""}])

    # 3. Row lock + version + not-yet-committed
    draft = lock_draft(db, session_id)
    state = copy.deepcopy(draft.state)
    if state["record"]["status"] == RecordStatus.COMMITTED.value:
        fail([{"gate": "G9", "message": f"Already committed ({state['record']['ledger_id']}).", "path": ""}])
    if base_version != draft.version:
        fail([{"gate": "G8", "message": "Record changed since you loaded it.", "path": ""}])

    # 4. Server re-computes G1-G6; the client checklist is never trusted.
    failures = gates.evaluate(state)
    if failures:
        fail(failures)

    # 5-6. Server clock, absolute dates, record hash
    now = datetime.now(timezone.utc)
    for c in state["s5"]["capa"]:
        c["due_date"] = (now.date() + timedelta(days=c["due_offset_days"])).isoformat()
    digest = record_hash(state)

    # 7. Single transaction (12.6)
    ledger_id = _next_ledger_id(db, now.year)
    s1, s2, s4 = state["s1"], state["s2"], state["s4"]
    qty = s1.get("affected_quantity") or {}
    inv = Investigation(
        ledger_id=ledger_id, session_id=session_id, deviation_ref=s1["deviation_ref"],
        incident_source=s1.get("incident_source"), occurrence_date=_dt(s1.get("occurrence_date")),
        detection_date=_dt(s1.get("detection_date")), api_name=s1["api_name"],
        pharmacopoeial_grade=s1.get("pharmacopoeial_grade"), batch_number=s1["batch_number"],
        manufacturing_stage=s1["manufacturing_stage"], equipment_ids=s1["equipment_ids"],
        affected_qty_value=qty.get("value"), affected_qty_unit=qty.get("unit"),
        deviation_category=s2["deviation_category"], severity=s2["severity"]["level"],
        severity_rationale=s2["severity"]["rationale"], incident_summary=s2["incident_summary"],
        immediate_containment=s2["immediate_containment"], impact_assessment=s2.get("impact_assessment"),
        proposed_disposition=s2.get("proposed_disposition"), primary_root_cause=s4["primary_root_cause"]["statement"],
        root_cause_m_category=s4["primary_root_cause"].get("m_category"),
        root_cause_certainty=s4["primary_root_cause"].get("certainty"),
        root_cause_certainty_rationale=s4["primary_root_cause"].get("certainty_rationale"),
        mechanistic_rationale=s4.get("mechanistic_rationale"), status=RecordStatus.COMMITTED.value, committed_at=now,
        signer_user_id=user.id, signer_name=user.display_name, signer_role=user.role, signer_license_id=user.license_id,
        signature_meaning=meaning, record_hash=digest, schema_version=state["schema_version"])
    db.add(inv)
    try:
        db.flush()
    except IntegrityError as e:
        db.rollback()
        if "deviation_ref" in str(e.orig):
            fail([{"gate": "G1", "message": f"Deviation ref {s1['deviation_ref']} already exists in the ledger.",
                   "path": "s1.deviation_ref"}])
        raise

    meta = state["meta"]
    for w in state["s3"]["five_whys"]:
        path = f"s3.five_whys[{w['id']}]"
        db.add(FiveWhysStep(investigation_id=inv.id, item_id=w["id"], step_level=w["level"], question=w["question"],
                            finding=w["finding"], m_category=w.get("m_category"),
                            basis=(meta.get(path) or {}).get("basis"), review_status=(meta.get(path) or {}).get("status"),
                            evidence_refs=w.get("evidence") or []))
    for cat, branch in state["s3"]["fishbone"].items():
        if not branch["factors"]:
            db.add(FishboneFactor(investigation_id=inv.id, m_category=cat, state=branch["state"],
                                  ruled_out_justification=branch.get("ruled_out_justification"),
                                  evidence_refs=branch.get("ruled_out_evidence") or []))
        for f in branch["factors"]:
            db.add(FishboneFactor(investigation_id=inv.id, item_id=f["id"], m_category=cat, factor_text=f["text"],
                                  is_primary=f.get("is_primary", False), state=branch["state"],
                                  evidence_refs=f.get("evidence") or []))
    for f in s4["contributing_factors"]:
        db.add(ContributingFactor(investigation_id=inv.id, item_id=f["id"], text=f["text"], m_category=f.get("m_category")))
    deferrals = state["review"]["gap_deferrals"]
    for g in s4["evidence_gaps"]:
        d = deferrals.get(g["id"]) or {}
        m = meta.get(f"s4.evidence_gaps[{g['id']}]") or {}
        db.add(EvidenceGap(investigation_id=inv.id, item_id=g["id"], description=g["description"],
                           required_evidence=g.get("required_evidence"), criticality=g["criticality"],
                           rule_id=g.get("rule_id"), status=g["status"], resolution_note=g.get("resolution_note"),
                           deferral_justification=d.get("justification"),
                           resolved_by=m.get("updated_by") if g["status"] != "OPEN" else None,
                           resolved_at=datetime.fromisoformat(m["updated_at"]) if g["status"] != "OPEN" and m.get("updated_at") else None,
                           linked_paths=g.get("linked_paths") or []))
    for c in state["s5"]["capa"]:
        db.add(CapaRecord(investigation_id=inv.id, item_id=c["id"], capa_type=c["type"], action_item=c["action"],
                          owner_dept=c["owner_dept"], due_offset_days=c["due_offset_days"],
                          target_due_date=date.fromisoformat(c["due_date"]), technical_rationale=c["rationale"],
                          addresses=c.get("addresses") or [], effectiveness_check=c.get("effectiveness_check"),
                          status=c["status"], review_status=(meta.get(f"s5.capa[{c['id']}]") or {}).get("status")))
    for doc_id in db.execute(select(Document.id).where(Document.session_id == session_id)).scalars():
        db.add(InvestigationDocument(investigation_id=inv.id, document_id=doc_id))
    db.flush()

    actor = actor_for(user)
    signoff = {"signer_user_id": str(user.id), "printed_name": user.display_name, "role": user.role,
               "license_id": user.license_id, "meaning": meaning, "signed_at": now.isoformat(), "ledger_id": ledger_id,
               "record_hash": digest}
    audit_service.append(db, session_id, actor.type, actor.id, AuditAction.SIGNATURE_APPLIED.value, new_value=signoff,
                         request_id=request_id, investigation_id=inv.id)
    audit_service.append(db, session_id, actor.type, actor.id, AuditAction.COMMIT_RECORD.value, new_value=ledger_id,
                         detail={"record_hash": digest, "open_high_gaps": gates.open_high_gaps(state)},
                         request_id=request_id, investigation_id=inv.id)

    session = db.get(RcaSession, session_id)
    session.status = "COMMITTED"
    session.committed_investigation_id = inv.id
    state["review"]["signoff"] = signoff
    state["record"].update(status=RecordStatus.COMMITTED.value, ledger_id=ledger_id, committed_at=now.isoformat(),
                           version=draft.version + 1, last_saved_at=now.isoformat())
    draft.state = state
    draft.version += 1
    response = {"ledger_id": ledger_id, "committed_at": now.isoformat(), "record_hash": digest, "signature": signoff,
                "investigation_id": str(inv.id), "version": draft.version}
    db.add(IdempotencyKey(key=idempotency_key, session_id=session_id, user_id=user.id, response=response))
    db.commit()
    return response


def serialize_investigation(db: Session, inv: Investigation, full: bool = True) -> Dict[str, Any]:
    out = {
        "id": str(inv.id), "ledger_id": inv.ledger_id, "session_id": str(inv.session_id), "deviation_ref": inv.deviation_ref,
        "api_name": inv.api_name, "batch_number": inv.batch_number, "manufacturing_stage": inv.manufacturing_stage,
        "equipment_ids": inv.equipment_ids, "severity": inv.severity, "deviation_category": inv.deviation_category,
        "status": inv.status, "committed_at": inv.committed_at.isoformat(), "signer_name": inv.signer_name,
        "signer_role": inv.signer_role, "signer_license_id": inv.signer_license_id,
        "signature_meaning": inv.signature_meaning, "record_hash": inv.record_hash,
    }
    if not full:
        return out
    out.update(
        incident_source=inv.incident_source,
        occurrence_date=inv.occurrence_date.isoformat() if inv.occurrence_date else None,
        detection_date=inv.detection_date.isoformat() if inv.detection_date else None,
        pharmacopoeial_grade=inv.pharmacopoeial_grade,
        affected_quantity={"value": float(inv.affected_qty_value), "unit": inv.affected_qty_unit}
        if inv.affected_qty_value is not None else None,
        severity_rationale=inv.severity_rationale, incident_summary=inv.incident_summary,
        immediate_containment=inv.immediate_containment, impact_assessment=inv.impact_assessment,
        proposed_disposition=inv.proposed_disposition, primary_root_cause=inv.primary_root_cause,
        root_cause_m_category=inv.root_cause_m_category, root_cause_certainty=inv.root_cause_certainty,
        root_cause_certainty_rationale=inv.root_cause_certainty_rationale, mechanistic_rationale=inv.mechanistic_rationale,
        five_whys=[{"level": w.step_level, "question": w.question, "finding": w.finding, "m_category": w.m_category,
                    "basis": w.basis, "evidence": w.evidence_refs} for w in inv.five_whys],
        fishbone=[{"m_category": f.m_category, "text": f.factor_text, "is_primary": f.is_primary, "state": f.state}
                  for f in inv.fishbone],
        contributing_factors=[{"text": f.text, "m_category": f.m_category} for f in inv.contributing],
        evidence_gaps=[{"description": g.description, "required_evidence": g.required_evidence,
                        "criticality": g.criticality, "rule_id": g.rule_id, "status": g.status,
                        "resolution_note": g.resolution_note, "deferral_justification": g.deferral_justification}
                       for g in inv.gaps],
        capa=[{"type": c.capa_type, "action": c.action_item, "owner_dept": c.owner_dept,
               "due_offset_days": c.due_offset_days, "target_due_date": c.target_due_date.isoformat(),
               "rationale": c.technical_rationale, "status": c.status, "review_status": c.review_status,
               "effectiveness_check": c.effectiveness_check} for c in inv.capa],
    )
    return out
