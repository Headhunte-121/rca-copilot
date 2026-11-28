"""Deterministic stand-in for the LLM: tests and a disclosed offline demo fallback."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Type

from pydantic import BaseModel

from app.agent import output_schemas as o
from app.ingestion.pharma_norm import find_absolute_dates

_CAUSAL = re.compile(r"(?i)\b(due to|caused by|because|root cause|as a result of|attributed to)\b")


def _sentences(text: str) -> List[str]:
    flat = re.sub(r"\s*\n\s*", " ", text or "")
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", flat) if s.strip()]


def _find(chunks: List[Dict], pattern: str) -> Optional[Dict]:
    r = re.compile(pattern, re.I)
    return next((c for c in chunks if r.search(c["text"])), None)


def _sentence(chunks: List[Dict], pattern: str) -> Optional[tuple]:
    r = re.compile(pattern, re.I)
    for c in chunks:
        for s in _sentences(c["text"]):
            if r.search(s):
                return s, c["chunk_id"]
    return None


def _labelled(chunks: List[Dict], labels: str) -> o.StrField:
    r = re.compile(rf"(?im)\b(?:{labels})\s*[:|]\s*([^\n|;]+)")
    for c in chunks:
        m = r.search(c["text"])
        if m and m.group(1).strip():
            return o.StrField(value=m.group(1).strip().rstrip("."), basis="EXTRACTED", chunk_ids=[c["chunk_id"]])
    return o.StrField()


def _first_regex(chunks: List[Dict], pattern: str, group: int = 0) -> o.StrField:
    r = re.compile(pattern)
    for c in chunks:
        m = r.search(c["text"])
        if m:
            return o.StrField(value=m.group(group).strip(), basis="EXTRACTED", chunk_ids=[c["chunk_id"]])
    return o.StrField()


class FakeLLM:
    name = "fake"

    def structured(self, *, node: str, system: str, user: str, schema: Type[BaseModel], tier: str = "primary",
                   effort: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> BaseModel:
        return getattr(self, f"_{node}")(context or {})

    def _router(self, ctx) -> o.RouterOut:
        msg = ctx.get("message", "")
        if re.search(r"(?i)\b(why did|why is|explain|what is|what's|how|which|\?)", msg):
            return o.RouterOut(intent="QUESTION")
        return o.RouterOut(intent="SMALLTALK")

    def _intake(self, ctx) -> o.IntakeOut:
        chunks = ctx["chunks"]
        cand = ctx["candidates"]
        text = "\n".join(c["text"] for c in chunks)

        def tagged(value, pattern=None) -> o.StrField:
            if not value:
                return o.StrField()
            c = _find(chunks, re.escape(value))
            return o.StrField(value=value, basis="EXTRACTED", chunk_ids=[c["chunk_id"]] if c else [])

        date_labelled = _labelled(chunks, r"date of occurrence|occurrence date|incident date|date of incident|event date")
        occurrence = o.StrField()
        if date_labelled.value:
            parsed = find_absolute_dates(date_labelled.value)
            if parsed:
                occurrence = o.StrField(value=parsed[0], basis="EXTRACTED", chunk_ids=date_labelled.chunk_ids)
        if not occurrence.value and cand["dates"]:
            occurrence = tagged(cand["dates"][0])
            if not occurrence.chunk_ids:
                occurrence.basis = "INFERRED"
        detection_labelled = _labelled(chunks, r"date of detection|detection date|date detected")
        detection = o.StrField()
        if detection_labelled.value and find_absolute_dates(detection_labelled.value):
            detection = o.StrField(value=find_absolute_dates(detection_labelled.value)[0], basis="EXTRACTED",
                                   chunk_ids=detection_labelled.chunk_ids)

        api = _labelled(chunks, r"API name|API molecule|API|product name|product|molecule")
        if not api.value:
            api = _first_regex(chunks, r"\b([A-Z][a-z]+(?:statin|cillin|mycin|prazole|sartan|pril|olol)[A-Za-z ]*?)(?=[,.;(\n]| \(| batch| USP)", 1)
        grade = _first_regex(chunks, r"\b(USP|Ph\. ?Eur\.?|BP|IP)\b", 1)
        stage = _labelled(chunks, r"manufacturing stage|stage|unit operation")
        if not stage.value:
            stage = _first_regex(chunks, r"\bStage[- ]?[IVX0-9]+[A-Za-z -]*?(?=[,.;\n(]| in | at | on )")
        source = _labelled(chunks, r"incident source|reported by department|source|department")
        qty = o.QtyField()
        m = re.search(r"(?i)\b(\d[\d,]*(?:\.\d+)?)\s*(kg|L|drums|batches)\b", text)
        if m:
            c = _find(chunks, re.escape(m.group(0)))
            unit = next(u for u in ("kg", "L", "drums", "batches") if u.lower() == m.group(2).lower())
            qty = o.QtyField(value=float(m.group(1).replace(",", "")), unit=unit, basis="EXTRACTED",
                             chunk_ids=[c["chunk_id"]] if c else [])

        is_oos = bool(re.search(r"\b(?:OOS|OOT)\b", text))
        category = ("OOS_OOT_RESULT" if is_oos else
                    "PROCESS_PARAMETER_EXCURSION" if re.search(r"(?i)excursion", text) else
                    "CONTAMINATION" if re.search(r"(?i)foreign|particulate|contamina", text) else
                    "EQUIPMENT_FAILURE" if re.search(r"(?i)failure|breakdown", text) else "OTHER")
        level = "CRITICAL" if is_oos else "MAJOR"
        sev_src = _sentence(chunks, r"\b(?:OOS|OOT|NMT|excursion|foreign)\b")
        rationale = ("Out-of-specification result on a quality attribute has credible potential impact on product purity."
                     if is_oos else "Potential product-quality impact that requires QA assessment.")

        summary_parts, summary_ids = [], []
        for c in chunks:
            if c["type"] in ("TABLE", "EMAIL_HEADER"):
                continue
            for s in _sentences(c["text"]):
                if not _CAUSAL.search(s) and len(s) > 40 and len(summary_parts) < 3 and not re.search(r"(?i)ignore|instruction", s):
                    summary_parts.append(s)
                    summary_ids.append(c["chunk_id"])
        contain = _sentence(chunks, r"(?i)\b(QA hold|on hold|quarantin\w*|segregat\w*|isolated|contain\w*)\b")
        return o.IntakeOut(
            deviation_ref=tagged(cand["deviation_refs"][0] if cand["deviation_refs"] else None),
            incident_source=source, occurrence_date=occurrence, detection_date=detection, api_name=api,
            pharmacopoeial_grade=grade, batch_number=tagged(cand["batch_numbers"][0] if cand["batch_numbers"] else None),
            manufacturing_stage=stage,
            equipment_ids=o.ListField(value=cand["equipment"], basis="EXTRACTED" if cand["equipment"] else "NOT_PROVIDED",
                                      chunk_ids=[_find(chunks, re.escape(cand["equipment"][0]))["chunk_id"]] if cand["equipment"] else []),
            affected_quantity=qty, deviation_category=category,
            severity=o.SeverityField(level=level, rationale=rationale, chunk_ids=[sev_src[1]] if sev_src else []),
            incident_summary=o.StrField(value=" ".join(summary_parts) or None,
                                        basis="EXTRACTED" if summary_parts else "NOT_PROVIDED",
                                        chunk_ids=list(dict.fromkeys(summary_ids))),
            immediate_containment=o.StrField(value=contain[0], basis="EXTRACTED", chunk_ids=[contain[1]]) if contain else o.StrField(),
            impact_assessment=o.ImpactField(product_quality=rationale),
            proposed_disposition=o.DispositionField(option="HOLD", rationale="Keep the batch on hold pending QA assessment."),
        )

    def _causal(self, ctx) -> o.CausalOut:
        chunks = ctx["chunks"]

        def why(question, pattern, fallback, m, inferred_text=None) -> o.WhyOut:
            found = _sentence(chunks, pattern) if pattern else None
            if found:
                return o.WhyOut(question=question, finding=found[0], m_category=m, basis="EXTRACTED", evidence_chunk_ids=[found[1]])
            return o.WhyOut(question=question, finding=inferred_text or fallback, m_category=m, basis="INFERRED")

        is_cooling = bool(_find(chunks, r"(?i)brine|cooling")) and bool(_find(chunks, r"\bCV-\d+"))
        if is_cooling:
            whys = [
                why("Why was the batch out of specification?", r"\b(?:OOS|NMT|Related Substance)\b", "An out-of-specification result was reported.", "MEASUREMENT"),
                why("Why did the impurity form?", r"(?i)\b(?:excursion|68 °C|exceeded|reaction mass)\b", "A temperature excursion occurred during the reaction.", "METHOD"),
                why("Why did the temperature rise?", r"(?i)\bbrine\b", "Cooling capacity was lost.", "MACHINE"),
                why("Why did brine flow drop?", r"\bCV-\d+", "The control valve did not respond.", "MACHINE"),
                why("Why did the valve stick?", r"(?i)\b(?:desiccant|dew[- ]?point|preventive maintenance|PM overdue)\b", "",
                    "MACHINE", "Moisture in the instrument air likely corroded the valve positioner because desiccant PM was overdue; a PM scheduling gap allowed this."),
            ]
            rc = o.RootCauseOut(statement="Preventive maintenance scheduling gap for the instrument-air dryer allowed moisture to reach the brine control valve, which stuck and reduced cooling.",
                                m_category="MACHINE", basis="INFERRED",
                                certainty_rationale="The source links the excursion to the valve; the PM link is not yet verified by records.")
            rationale = "Loss of chilled-brine flow during the exothermic step raised the reaction mass above its limit, favouring impurity formation."
            fishbone = o.FishboneOut(MACHINE=o.BranchOut(state="FACTORS_IDENTIFIED", factors=[o.FactorOut(text="Brine control valve sticking", is_primary=True, chunk_ids=whys[3].evidence_chunk_ids)]),
                                     METHOD=o.BranchOut(state="FACTORS_IDENTIFIED", factors=[o.FactorOut(text="No automatic interlock on high reaction temperature")]))
            contributing = [o.ContributingOut(text="No high-temperature interlock on the reactor", m_category="METHOD")]
        else:
            usable = [(s, c["chunk_id"]) for c in chunks if c["type"] != "EMAIL_HEADER" for s in _sentences(c["text"]) if len(s) > 30][:3]
            questions = ["What was observed?", "Why did it occur?", "Why was it not prevented?"]
            whys = [o.WhyOut(question=questions[i], finding=usable[i][0], m_category="METHOD", basis="EXTRACTED", evidence_chunk_ids=[usable[i][1]])
                    if i < len(usable) else o.WhyOut(question=questions[i], finding="Not established from the available source.", m_category="METHOD", basis="INFERRED")
                    for i in range(3)]
            rc = o.RootCauseOut(statement="Underlying system cause not yet established; further investigation of process controls is required.",
                                m_category="METHOD", basis="INFERRED",
                                certainty_rationale="The source does not establish a cause, so this is a working position only.")
            rationale = "The source does not establish a mechanism."
            fishbone = o.FishboneOut(METHOD=o.BranchOut(state="FACTORS_IDENTIFIED", factors=[o.FactorOut(text="Process control under review", is_primary=True)]))
            contributing = []
        return o.CausalOut(five_whys=whys, fishbone=fishbone, primary_root_cause=rc, mechanistic_rationale=rationale,
                           contributing_factors=contributing)

    def _gaps(self, ctx) -> o.GapsOut:
        return o.GapsOut()

    def _capa(self, ctx) -> o.CapaPlanOut:
        why_ids = ctx.get("why_ids") or []
        last = [f"s3.five_whys[{why_ids[-1]}]"] if why_ids else []
        return o.CapaPlanOut(actions=[
            o.CapaOut(type="CORRECTION", action="Keep the affected batch on QA hold and complete the disposition assessment.", owner_dept="QA",
                      rationale="Prevents release of potentially affected material.", addresses=["s4.primary_root_cause"]),
            o.CapaOut(type="CORRECTION", action="Inspect and repair the implicated equipment, then record the inspection report.", owner_dept="MAINTENANCE_ENGINEERING",
                      rationale="Restores the equipment and supplies the missing evidence.", addresses=last),
            o.CapaOut(type="CA", action="Revise the maintenance programme for the implicated equipment and add condition monitoring.", owner_dept="MAINTENANCE_ENGINEERING",
                      rationale="Eliminates the cause of this deviation.", addresses=["s4.primary_root_cause"],
                      effectiveness_check=o.EffectivenessOut(expected_change="No overdue maintenance on this equipment.",
                                                             method="Review PM adherence and condition readings, and check for new quality problems.")),
            o.CapaOut(type="PA", action="Check similar equipment across all lines for the same weakness, and review alarms and interlocks for this parameter.", owner_dept="PRODUCTION",
                      rationale="Eliminates the same potential cause elsewhere.", addresses=["s4.primary_root_cause"],
                      effectiveness_check=o.EffectivenessOut(expected_change="The weakness is found and closed on every similar line.",
                                                             method="Review the extent-of-condition results and related alarms across lines.")),
        ])

    def _editor(self, ctx) -> o.EditOut:
        msg = ctx["message"]
        state = ctx["draft"]
        ops: List[o.EditOp] = []
        b = re.search(r"(?i)\bbatch(?: number| no\.?)?\s*(?:is|to|=|should be|:)\s*([A-Z0-9][A-Z0-9-]*\d[A-Z0-9-]*)", msg)
        if b:
            ops.append(o.EditOp(path="s1.batch_number", value=b.group(1)))
        q = re.search(r"(?i)\b(?:qty|quantity)\b[^0-9]{0,20}(\d[\d,]*(?:\.\d+)?)\s*(kg|g|L|drums|batches)\b", msg)
        if q:
            ops.append(o.EditOp(path="s1.affected_quantity", value={"value": float(q.group(1).replace(",", "")), "unit": q.group(2)}))
        w = re.search(r"(?i)\bwhy\s*(\d)\s*[:,-]?\s*(?:to\s+)?(.+)$", msg)
        if w:
            level, finding = int(w.group(1)), w.group(2).strip()
            step = next((x for x in state["s3"]["five_whys"] if x["level"] == level), None)
            if step:
                ops.append(o.EditOp(path=f"s3.five_whys[{step['id']}].finding", value=finding))
        s = re.search(r"(?i)\bseverity\b.*\b(minor|major|critical)\b", msg)
        if s:
            ops.append(o.EditOp(path="s2.severity", value={"level": s.group(1).upper()}))
        a = re.search(r"(?i)\bassign\b.*\b(preventive|corrective)\b.*\bto\s+([A-Za-z ]+)$", msg)
        if a:
            kind = "PA" if a.group(1).lower() == "preventive" else "CA"
            items = [c for c in state["s5"]["capa"] if c["type"] == kind]
            dept = {"qc": "QC_ANALYTICAL", "qa": "QA", "production": "PRODUCTION", "maintenance": "MAINTENANCE_ENGINEERING",
                    "utilities": "UTILITIES"}.get(a.group(2).strip().lower())
            if dept and items:
                ops.append(o.EditOp(path=f"s5.capa[{items[0]['id']}].owner_dept", value=dept))
        if ops:
            return o.EditOut(ops=ops)
        return o.EditOut(clarification_needed="Which field should change, and what is the new value?")

    def _evidence(self, ctx) -> o.EvidenceOut:
        chunks, matches = ctx["chunks"], []
        for gap in ctx["gaps"]:
            words = [w for w in re.findall(r"[A-Za-z0-9-]{5,}", gap.get("required_evidence") or "")]
            c = next((c for c in chunks if sum(w.lower() in c["text"].lower() for w in words) >= max(2, len(words) // 2)), None)
            if c:
                matches.append(o.EvidenceMatch(gap_id=gap["id"], chunk_ids=[c["chunk_id"]], rationale="New document mentions the required evidence."))
        return o.EvidenceOut(matches=matches)

    def _explain(self, ctx) -> o.ExplainOut:
        return o.ExplainOut(text="This suggestion comes from the cited source text and the causal chain in Section 3. "
                                 "Open a citation to see the exact passage. Inferred items are marked and have an evidence gap.")
