"""Deterministic evidence-gap rules. The LLM may add gaps; it can never suppress one of these."""
from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Optional

from app.ingestion.pharma_norm import INSTRUMENT_RE

_COMPONENT = r"valve|seal|sensor|agitator|impeller|pump|gasket|bearing|actuator|transmitter|positioner|mechanical seal|dryer|filter"
_FAILURE = r"fail\w*|stuck|stick\w*|seiz\w*|leak\w*|fault\w*|malfunction\w*|broke\w*|rupture\w*|block\w*|clog\w*|corrod\w*"
_COMPONENT_FAILURE = re.compile(rf"(?i)\b({_COMPONENT})\b[^.]{{0,80}}\b(?:{_FAILURE})\b|\b(?:{_FAILURE})\b[^.]{{0,60}}\b({_COMPONENT})\b")
_INSPECTION = re.compile(r"(?i)\b(?:teardown|inspection report|inspected|work order|WO-\d+|MO-\d+|maintenance report|strip[- ]?down)\b")
_CALIBRATION = re.compile(r"(?i)\bcalibrat\w*\b")
_RAW_ANALYTICAL = re.compile(r"(?i)\b(?:chromatogram|lab(?:oratory)? notebook|raw (?:analytical )?data|LIMS|sequence file)\b")
_PHASE_I = re.compile(r"(?i)\b(?:phase[- ]?(?:i|1)\b|laboratory investigation|lab investigation)")
_OOS = re.compile(r"\b(?:OOS|OOT)\b")
_MATERIAL = re.compile(r"(?i)\b(?:raw material|solvent|reagent|supplier|catalyst|starting material|key starting)\b")
_COA = re.compile(r"(?i)\b(?:CoA|certificate of analysis|retest)\b")
_PERSONNEL = re.compile(r"(?i)\b(?:operator|personnel|training|procedure|procedural|SOP|shift)\b")
_TRAINING = re.compile(r"(?i)\b(?:training record|SOP-[A-Z]{2,5}-\d+)\b")
_EXCURSION = re.compile(r"(?i)\bexcursion\b")
_TREND = re.compile(r"(?i)\b(?:batch (?:production )?record|BPR|SCADA|historian|trend)\b")
_SYSTEMIC_PM = re.compile(r"(?i)\b(?:preventive maintenance|PM\b|maintenance schedul\w*|maintenance programme|maintenance program|overdue|desiccant)")
_PM_HISTORY = re.compile(r"(?i)\b(?:PM (?:history|record|log)|maintenance (?:log|history|record)|CMMS)\b")
_RECURRENCE = re.compile(r"(?i)\b(?:recurrence|recurring|similar deviation\w*|previous deviation\w*|deviation history|prior deviation\w*)\b")
_OTHER_BATCHES = re.compile(r"(?i)\bother batch\w*\b|\bsubsequent batch\w*\b|\bshared equipment\b|\bcampaign\b")

_ID_LABELS = {"deviation_ref": ("Deviation reference", "HIGH"), "batch_number": ("Batch number", "HIGH"),
              "occurrence_date": ("Date of occurrence", "MEDIUM"), "equipment_ids": ("Equipment tag", "MEDIUM")}


def _gap(rule: str, subject: str, description: str, required: str, criticality: str,
         linked: Optional[List[str]] = None) -> Dict[str, Any]:
    return {"rule_id": rule, "dedupe_key": f"{rule}:{subject}", "description": description, "required_evidence": required,
            "criticality": criticality, "linked_paths": linked or [], "status": "OPEN", "resolution_note": None}


def _claims(state: Dict[str, Any]) -> List[Dict[str, str]]:
    out = []
    for w in state["s3"]["five_whys"]:
        out.append({"path": f"s3.five_whys[{w['id']}]", "text": f"{w['finding']}", "label": f"Why {w['level']}"})
    rc = state["s4"].get("primary_root_cause")
    if rc:
        out.append({"path": "s4.primary_root_cause", "text": rc["statement"], "label": "Root cause"})
    return out


def _implicated(state: Dict[str, Any], category: str, wording: re.Pattern) -> List[str]:
    """Claims that name this category as a cause. The symptom step and passing mentions ("the operator noticed") don't count."""
    paths = [f"s3.five_whys[{w['id']}]" for w in state["s3"]["five_whys"] if w["level"] > 1 and w.get("m_category") == category]
    rc = state["s4"].get("primary_root_cause")
    if rc and (rc.get("m_category") == category or wording.search(rc["statement"])):
        paths.append("s4.primary_root_cause")
    return paths


def run_rules(state: Dict[str, Any], chunks: Iterable[Dict[str, Any]], recurrence_hits: int = 0) -> List[Dict[str, Any]]:
    corpus = "\n".join(c.get("text", "") for c in chunks)
    s1, s2, meta = state["s1"], state["s2"], state["meta"]
    claims = _claims(state)
    claim_text = "\n".join(c["text"] for c in claims)
    severity = (s2.get("severity") or {}).get("level")
    category = s2.get("deviation_category")
    gaps: List[Dict[str, Any]] = []

    # R-GAP-01: component failure claimed, no inspection evidence
    if not _INSPECTION.search(corpus):
        seen = set()
        for c in claims:
            for m in _COMPONENT_FAILURE.finditer(c["text"]):
                component = (m.group(1) or m.group(2)).lower()
                tag = next(iter(INSTRUMENT_RE.findall(c["text"])), None)
                subject = tag or component
                # A later claim naming only "the valve" is the same gap as an earlier one naming CV-102.
                if subject in seen or (tag is None and component in seen):
                    continue
                seen.update({subject, component})
                gaps.append(_gap("R-GAP-01", subject, f"{c['label']} claims a {component} failure ({subject}) but no "
                                 "inspection, teardown or work-order record references it.",
                                 f"Maintenance teardown or inspection report for {subject}", "HIGH", [c["path"]]))

    # R-GAP-02: instrument implicated, no calibration record for that tag
    for tag in dict.fromkeys(INSTRUMENT_RE.findall(claim_text)):
        window = [c for c in corpus.split("\n") if tag in c and _CALIBRATION.search(c)]
        if not window:
            linked = [c["path"] for c in claims if tag in c["text"]]
            gaps.append(_gap("R-GAP-02", tag, f"No calibration status or record for {tag} is in the evidence.",
                             f"Calibration certificate and last calibration record for {tag}",
                             "HIGH" if severity == "CRITICAL" else "MEDIUM", linked))

    # R-GAP-03: OOS/OOT without raw analytical data or lab investigation
    if category == "OOS_OOT_RESULT" or _OOS.search(corpus):
        if not _RAW_ANALYTICAL.search(corpus):
            gaps.append(_gap("R-GAP-03", "raw-data", "OOS/OOT result reported without raw analytical data.",
                             "Chromatograms and lab notebook reference for the OOS result", "HIGH"))
        if not _PHASE_I.search(corpus):
            gaps.append(_gap("R-GAP-03", "phase-1", "No OOS Phase-I laboratory investigation outcome is in the evidence.",
                             "OOS Phase-I laboratory investigation report", "HIGH"))

    # R-GAP-04: material implicated, no supplier CoA
    material_claims = _implicated(state, "MATERIAL", _MATERIAL)
    if material_claims and not _COA.search(corpus):
        gaps.append(_gap("R-GAP-04", "coa", "A raw material or solvent is implicated but no supplier CoA or retest data is available.",
                         "Supplier certificate of analysis and retest data", "MEDIUM", material_claims))

    # R-GAP-05: personnel/procedure implicated, no training or SOP reference
    personnel_claims = _implicated(state, "MAN", _PERSONNEL)
    if personnel_claims and not _TRAINING.search(corpus):
        gaps.append(_gap("R-GAP-05", "training", "Personnel or procedure is implicated but no training record or SOP version is referenced.",
                         "Training records and the applicable SOP version", "MEDIUM", personnel_claims))

    # R-GAP-06: excursion without batch record or trend
    if (category == "PROCESS_PARAMETER_EXCURSION" or _EXCURSION.search(corpus)) and not _TREND.search(corpus):
        gaps.append(_gap("R-GAP-06", "trend", "Process-parameter excursion without a batch record or SCADA/historian trend for the window.",
                         "Batch production record and SCADA/historian trend for the excursion window", "HIGH"))

    # R-GAP-07: systemic maintenance cause, no PM history
    if _SYSTEMIC_PM.search(claim_text) and not _PM_HISTORY.search(corpus):
        linked = [c["path"] for c in claims if _SYSTEMIC_PM.search(c["text"])]
        gaps.append(_gap("R-GAP-07", "pm", "The cause is attributed to maintenance, but no PM history or overdue record is in the evidence.",
                         "PM history and overdue record for the implicated equipment",
                         "HIGH" if severity == "CRITICAL" else "MEDIUM", linked))

    # R-GAP-08: no recurrence check. Committed records add real history (12.3).
    if not _RECURRENCE.search(corpus):
        extra = (f" The ledger holds {recurrence_hits} committed record(s) with the same API or equipment and category."
                 if recurrence_hits else "")
        gaps.append(_gap("R-GAP-08", "recurrence", "No recurrence or history check is documented." + extra,
                         "Similar deviations on the same equipment and product, last 12-24 months", "MEDIUM"))

    # R-GAP-09: other batches / shared equipment not assessed
    impact = s2.get("impact_assessment") or {}
    if severity in ("CRITICAL", "MAJOR") and not (impact.get("other_batches") and _OTHER_BATCHES.search(corpus)):
        gaps.append(_gap("R-GAP-09", "impact", "Other batches or shared equipment may be affected and have not been assessed.",
                         "Documented impact assessment covering other batches and shared equipment", "HIGH"))

    # R-GAP-10: no containment
    containment_meta = meta.get("s2.immediate_containment") or {}
    if not s2.get("immediate_containment") or containment_meta.get("basis") == "NOT_PROVIDED":
        gaps.append(_gap("R-GAP-10", "containment", "No immediate containment is documented.",
                         "Record of containment actions such as QA hold or segregation", "HIGH", ["s2.immediate_containment"]))

    # R-GAP-11: core identifiers not provided
    for field, (label, criticality) in _ID_LABELS.items():
        value = s1.get(field)
        if value in (None, "", []) or (meta.get(f"s1.{field}") or {}).get("basis") == "NOT_PROVIDED":
            gaps.append(_gap("R-GAP-11", field, f"{label} is not provided in the source.",
                             f"{label} from the deviation record", criticality, [f"s1.{field}"]))

    # R-GAP-12: one gap covering every inferred claim. Each claim also carries its own marker on the form.
    inferred = [c for c in claims if (meta.get(c["path"]) or {}).get("basis") == "INFERRED"]
    if inferred:
        labels = ", ".join(c["label"] for c in inferred)
        gaps.append(_gap("R-GAP-12", "inferred", f"{labels}: inferred, with no documentary evidence.",
                         f"Documentary evidence that confirms or refutes: {labels}", "MEDIUM", [c["path"] for c in inferred]))
    return gaps
