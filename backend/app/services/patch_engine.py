"""The only way form state changes. Deterministic, atomic, audited."""
from __future__ import annotations

import copy
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.dependency_map import dependents
from app.core.errors import ProblemError
from app.models.tables import FormPatch, RcaDraft
from app.schemas.enums import AI_SOURCES, ActorType, AuditAction, Basis, ItemStatus, PatchSource, RecordStatus
from app.schemas.form_state import normalize_state
from app.schemas.registry import get_value, item_path, label_for, lookup, parent_of
from app.services import audit_service

_SOURCE_ACTION = {
    PatchSource.AI_INGEST.value: AuditAction.INITIAL_EXTRACTION.value,
    PatchSource.AI_EDIT.value: AuditAction.DIFFERENTIAL_EDIT.value,
    PatchSource.AI_REGEN.value: AuditAction.AI_REGENERATION.value,
    PatchSource.USER_MANUAL.value: AuditAction.MANUAL_EDIT.value,
    PatchSource.USER_REVIEW.value: AuditAction.ITEM_CONFIRMED.value,
    PatchSource.SYSTEM.value: AuditAction.INITIAL_EXTRACTION.value,
}
_AI = {s.value for s in AI_SOURCES}
_HUMAN_HELD = {ItemStatus.EDITED.value, ItemStatus.CONFIRMED.value}


class PatchRejected(ProblemError):
    def __init__(self, detail: str, conflicts: Optional[List[Dict[str, Any]]] = None, code: str = "PATCH_REJECTED",
                 status: int = 422):
        super().__init__(status, code, "Change rejected", detail, {"conflicts": conflicts or []})


@dataclass
class Actor:
    type: str
    id: Optional[str]
    name: Optional[str] = None


AI_ACTOR = Actor(ActorType.AI_AGENT.value, "AI_AGENT", "RCA Copilot")
SYSTEM_ACTOR = Actor(ActorType.SYSTEM.value, "SYSTEM", "System")


def lock_draft(db: Session, session_id: UUID) -> RcaDraft:
    draft = db.execute(select(RcaDraft).where(RcaDraft.session_id == session_id).with_for_update()).scalar_one_or_none()
    if draft is None:
        raise ProblemError(404, "SESSION_NOT_FOUND", "Investigation not found")
    db.refresh(draft)
    return draft


def _set_value(state: Dict[str, Any], path: str, value: Any) -> None:
    parent, (name, item_id) = parent_of(state, path)
    if item_id is None:
        if not isinstance(parent, dict):
            raise KeyError(path)
        parent[name] = value
        return
    items = parent[name]
    for i, it in enumerate(items):
        if it.get("id") == item_id:
            items[i] = value
            return
    raise KeyError(path)


def _add_value(state: Dict[str, Any], path: str, value: Any, index: Optional[int] = None) -> None:
    items = get_value(state, path)
    if not isinstance(items, list):
        raise KeyError(path)
    if not isinstance(value, dict) or not value.get("id"):
        raise ValueError("List items need a stable id")
    if any(x.get("id") == value["id"] for x in items):
        raise ValueError(f"Duplicate item id {value['id']}")
    items.insert(index if index is not None else len(items), value)


def _remove_value(state: Dict[str, Any], path: str) -> int:
    parent, (name, item_id) = parent_of(state, path)
    if item_id is None:
        raise KeyError(path)
    items = parent[name]
    for i, it in enumerate(items):
        if it.get("id") == item_id:
            del items[i]
            return i
    raise KeyError(path)


def _purge(state: Dict[str, Any], path: str) -> None:
    """Drop meta and stale marks for a removed item and everything under it."""
    for k in [k for k in state["meta"] if k == path or k.startswith(path + ".")]:
        del state["meta"][k]
    state["stale"] = [p for p in state["stale"] if p != path and not p.startswith(path + ".")]


def _check_ai_rules(state: Dict[str, Any], op: Dict[str, Any], source: str, explicit: bool) -> None:
    path = op["path"]
    field = lookup(path)
    if field is None:
        raise PatchRejected(f"Path not in registry: {path}")
    if not field.ai_writable:
        raise PatchRejected(f"AI may not write {path}")
    if op.get("status") == ItemStatus.CONFIRMED.value:
        raise PatchRejected("AI may not confirm items")
    value = op.get("value")
    if path.startswith("s4.evidence_gaps") and isinstance(value, dict) and value.get("status", "OPEN") != "OPEN":
        raise PatchRejected("AI may not resolve or defer evidence gaps")
    meta = state["meta"].get(item_path(path)) or {}
    if not explicit and meta.get("status") in _HUMAN_HELD:
        raise PatchRejected(f"AI may not overwrite reviewed value at {path}")


def apply_patch(db: Session, session_id: UUID, ops: List[Dict[str, Any]], source: str, actor: Actor,
                run_id: Any = None, summary: Optional[str] = None, base_version: Optional[int] = None,
                request_id: Optional[str] = None, detail: Any = None, explicit: bool = False,
                record_updates: Optional[Dict[str, Any]] = None, action: Optional[str] = None,
                restore: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """Validate and apply ops inside the caller's transaction. Returns the patch event, or None for a no-op."""
    source = str(source)
    draft = lock_draft(db, session_id)
    if draft.state["record"]["status"] == RecordStatus.COMMITTED.value:
        raise PatchRejected("This record is committed and immutable.", code="RECORD_COMMITTED", status=409)
    if base_version is not None and base_version != draft.version:
        conflicts = [{"path": o.get("path"), "current_value": get_value(draft.state, o["path"])}
                     for o in ops if o.get("path")]
        raise PatchRejected("Record changed since you loaded it.", conflicts, "VERSION_CONFLICT", 409)

    state = copy.deepcopy(draft.state)
    now = datetime.now(timezone.utc).isoformat()
    meta_before: Dict[str, Any] = {}
    stale_before = list(state["stale"])
    is_ai = source in _AI
    applied: List[Dict[str, Any]] = []
    touched_items: List[str] = []

    def remember(key: str) -> None:
        if key not in meta_before:
            meta_before[key] = copy.deepcopy(state["meta"].get(key))

    for op in ops:
        kind = op.get("op")
        if kind in ("mark_stale", "clear_stale"):
            paths = [p for p in op.get("paths", []) if get_value(state, p) is not None]
            for p in paths:
                remember(p)
                if kind == "mark_stale" and p not in state["stale"]:
                    state["stale"].append(p)
                    m = state["meta"].setdefault(p, {})
                    m["prior_status"], m["status"] = m.get("status"), ItemStatus.STALE.value
                elif kind == "clear_stale" and p in state["stale"]:
                    state["stale"].remove(p)
                    m = state["meta"].setdefault(p, {})
                    m["status"], m["prior_status"] = m.get("prior_status") or ItemStatus.AI_SUGGESTED.value, None
            if paths:
                applied.append({"op": kind, "paths": paths})
            continue

        path = op.get("path") or ""
        try:
            field = lookup(path)
        except ValueError as e:
            raise PatchRejected(str(e))
        if field is None:
            raise PatchRejected(f"Path not in registry: {path}")
        if is_ai:
            _check_ai_rules(state, op, source, explicit)
        elif not field.user_writable and source != PatchSource.USER_REVIEW.value:
            raise PatchRejected(f"Path is written by services only: {path}")

        current = get_value(state, path)
        if kind == "review":  # status-only change: no value mutation, human sources only
            if is_ai:
                raise PatchRejected("AI may not review items")
            key = item_path(path)
            remember(key)
            m = state["meta"].setdefault(key, {})
            m.update(status=op["status"], prior_status=None, updated_by=actor.id, updated_by_name=actor.name,
                     updated_at=now)
            if key in state["stale"]:
                state["stale"].remove(key)
            applied.append({"op": "review", "path": path, "status": op["status"]})
            continue

        if "old_value" in op and kind in ("set", "remove") and op["old_value"] != current:
            raise PatchRejected(f"{label_for(path)} changed before this edit was applied.",
                                [{"path": path, "current_value": current, "attempted": op.get("value")}],
                                "OLD_VALUE_MISMATCH", 409)
        try:
            if kind == "set":
                current_basis = (state["meta"].get(item_path(path)) or {}).get("basis")
                if op.get("value") == current and (not op.get("basis") or op["basis"] == current_basis):
                    # No-op dropped (a new NOT_PROVIDED basis on an empty field still records). A re-run that
                    # reaches the same value has still re-evaluated the item, so its stale mark clears.
                    key = item_path(path)
                    if source == PatchSource.AI_REGEN.value and key in state["stale"]:
                        remember(key)
                        state["stale"].remove(key)
                        state["meta"].setdefault(key, {}).update(status=ItemStatus.AI_SUGGESTED.value, prior_status=None)
                        applied.append({"op": "clear_stale", "paths": [key]})
                    continue
                if current is None and "[" in path and path.endswith("]"):
                    raise KeyError(path)
                _set_value(state, path, op.get("value"))
                out = {"op": "set", "path": path, "value": op.get("value"), "old_value": current}
                key = item_path(path)
            elif kind == "add":
                _add_value(state, path, op.get("value"), op.get("index"))
                out = {"op": "add", "path": path, "value": op.get("value"), "index": op.get("index")}
                key = f"{path}[{op['value']['id']}]"
            elif kind == "remove":
                remember(path)
                index = _remove_value(state, path)
                _purge(state, path)
                applied.append({"op": "remove", "path": path, "old_value": current, "index": index})
                continue
            else:
                raise PatchRejected(f"Unknown op {kind}")
        except (KeyError, ValueError, TypeError) as e:
            raise PatchRejected(f"Cannot apply {kind} at {path}: {e}")

        remember(key)
        basis = op.get("basis") or (Basis.USER_ENTERED.value if source in (PatchSource.USER_MANUAL.value,
                                                                            PatchSource.AI_EDIT.value) else None)
        status = (ItemStatus.AI_SUGGESTED.value if source in (PatchSource.AI_INGEST.value, PatchSource.AI_REGEN.value)
                  else ItemStatus.EDITED.value)
        if source == PatchSource.USER_REVIEW.value:  # gap resolution notes and undo keep their own status
            status = (state["meta"].get(key) or {}).get("status") or status
        state["meta"][key] = {"basis": basis, "status": status, "prior_status": None, "updated_by": actor.id,
                              "updated_by_name": actor.name, "updated_at": now, "provenance": op.get("provenance") or []}
        if key in state["stale"]:
            state["stale"].remove(key)
        if basis:
            out["basis"] = basis
        if op.get("provenance"):
            out["provenance"] = op["provenance"]
        applied.append(out)
        touched_items.append(path)

    # Staleness propagation (6.6): edits flag dependents; the Copilot offers a re-run, it never rewrites silently.
    stale_added: List[str] = []
    if source in (PatchSource.USER_MANUAL.value, PatchSource.AI_EDIT.value):
        edited = {item_path(p) for p in touched_items}
        for p in touched_items:
            for dep in dependents(state, p):
                if dep not in edited and dep not in state["stale"] and dep not in stale_added:
                    stale_added.append(dep)
        for dep in stale_added:
            remember(dep)
            state["stale"].append(dep)
            m = state["meta"].setdefault(dep, {})
            m["prior_status"], m["status"] = m.get("status"), ItemStatus.STALE.value
        if stale_added:
            applied.append({"op": "mark_stale", "paths": stale_added})

    if restore:  # undo: put metadata and stale marks back exactly as they were
        for k, v in restore.get("meta_before", {}).items():
            remember(k)
            if v is None:
                state["meta"].pop(k, None)
            else:
                state["meta"][k] = v
        state["stale"] = list(restore.get("stale_before", state["stale"]))

    if not applied and not record_updates:
        return None

    from_version = draft.version
    to_version = from_version + 1
    state["record"].update(version=to_version, last_saved_at=now, **(record_updates or {}))
    try:
        state = normalize_state(state)
    except ValidationError as e:
        first = e.errors()[0]
        where = ".".join(str(x) for x in first.get("loc", []))
        raise PatchRejected(f"Value failed validation at {where}: {first.get('msg')}", code="VALIDATION_FAILED")

    meta_changes = {k: state["meta"].get(k) for k in meta_before}
    for op_out in applied:
        if op_out["op"] in ("set",):
            key = item_path(op_out["path"])
            meta_changes[key] = state["meta"].get(key)
        elif op_out["op"] == "add":
            key = f"{op_out['path']}[{op_out['value']['id']}]"
            meta_changes[key] = state["meta"].get(key)

    draft.state = state
    draft.version = to_version
    db.flush()

    audit_action = action or _SOURCE_ACTION.get(source, AuditAction.MANUAL_EDIT.value)
    actor_type = actor.type
    for op_out in applied:
        kind = op_out["op"]
        if kind in ("mark_stale", "clear_stale"):
            for p in op_out["paths"]:
                audit_service.append(db, session_id, actor_type, actor.id, AuditAction.STALENESS_PROPAGATED.value, p,
                                     None, kind, detail, run_id, request_id)
            continue
        audit_service.append(db, session_id, actor_type, actor.id, audit_action, op_out["path"],
                             op_out.get("old_value"), op_out.get("value", op_out.get("status")), detail, run_id, request_id)

    summary = summary or summarize(applied)
    db.add(FormPatch(session_id=session_id, from_version=from_version, to_version=to_version, source=source,
                     run_id=run_id, actor_id=actor.id, summary=summary, ops=applied,
                     undo_data={"meta_before": meta_before, "stale_before": stale_before}))
    db.flush()
    return {"from_version": from_version, "to_version": to_version, "source": source,
            "run_id": str(run_id) if run_id else None, "ops": applied, "summary": summary,
            "meta_changes": meta_changes, "stale": state["stale"], "record": state["record"],
            "stale_added": stale_added}


def summarize(ops: List[Dict[str, Any]]) -> str:
    labels: List[str] = []
    for op in ops:
        if op.get("op") in ("mark_stale", "clear_stale"):
            continue
        label = label_for(op["path"])
        if label not in labels:
            labels.append(label)
    return "Updated " + ", ".join(labels[:6]) + ("…" if len(labels) > 6 else "") if labels else "No field changes"


def undo_last(db: Session, session_id: UUID, actor: Actor, to_version: Optional[int] = None,
              request_id: Optional[str] = None) -> Dict[str, Any]:
    """Undo the latest AI patch (or a named one) as a new audited patch. The ledger of patches is never rewritten."""
    query = select(FormPatch).where(FormPatch.session_id == session_id, FormPatch.undone.is_(False),
                                    FormPatch.source.in_(list(_AI)))
    if to_version is not None:
        query = query.where(FormPatch.to_version == to_version)
    target = db.execute(query.order_by(FormPatch.to_version.desc()).limit(1)).scalar_one_or_none()
    if target is None:
        raise ProblemError(404, "NOTHING_TO_UNDO", "Nothing to undo")

    inverse: List[Dict[str, Any]] = []
    for op in reversed(target.ops):
        kind = op["op"]
        if kind == "set":
            inverse.append({"op": "set", "path": op["path"], "value": op.get("old_value"), "old_value": op.get("value")})
        elif kind == "add":
            inverse.append({"op": "remove", "path": f"{op['path']}[{op['value']['id']}]", "old_value": op["value"]})
        elif kind == "remove":
            parent = op["path"][: op["path"].rfind("[")]
            inverse.append({"op": "add", "path": parent, "value": op["old_value"], "index": op.get("index")})
    patch = apply_patch(db, session_id, inverse, PatchSource.USER_REVIEW.value, actor, summary=f"Undid: {target.summary}",
                        request_id=request_id, action=AuditAction.UNDO.value, restore=target.undo_data)
    target.undone = True
    db.flush()
    return patch
