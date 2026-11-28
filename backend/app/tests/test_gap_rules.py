"""Which gaps get raised: linked to the claims they test, and only the rules can mark one high priority."""
from __future__ import annotations

from app.agent.gap_rules import run_rules
from app.agent.nodes.writer import _gap_ops, _same_cause


def why(n, finding, category=None):
    return {"id": f"why_{n}", "level": n, "finding": finding, "m_category": category}


def draft(whys=(), root_cause=None, severity="MAJOR", meta=None):
    return {"s1": {}, "s2": {"severity": {"level": severity}}, "s3": {"five_whys": list(whys)},
            "s4": {"primary_root_cause": root_cause, "evidence_gaps": []}, "meta": meta or {}, "stale": []}


def by_rule(gaps, rule):
    return [g for g in gaps if g["rule_id"] == rule]


def test_inferred_claims_share_one_gap_linked_to_each():
    state = draft([why(1, "A"), why(2, "B"), why(3, "C")],
                  meta={"s3.five_whys[why_1]": {"basis": "INFERRED"}, "s3.five_whys[why_3]": {"basis": "INFERRED"}})
    gaps = by_rule(run_rules(state, []), "R-GAP-12")
    assert len(gaps) == 1
    assert gaps[0]["linked_paths"] == ["s3.five_whys[why_1]", "s3.five_whys[why_3]"]


def test_passing_mention_of_operator_or_solvent_raises_nothing():
    state = draft([why(1, "The operator noticed solvent on the floor", "MAN"), why(2, "The valve stuck", "MACHINE")],
                  {"statement": "Overdue PM on the valve", "m_category": "MACHINE"})
    gaps = run_rules(state, [])
    assert not by_rule(gaps, "R-GAP-04") and not by_rule(gaps, "R-GAP-05")


def test_cause_in_a_category_raises_a_gap_linked_to_that_claim():
    state = draft([why(1, "Impurity high"), why(2, "Charge was mis-sequenced", "MAN")])
    assert by_rule(run_rules(state, []), "R-GAP-05")[0]["linked_paths"] == ["s3.five_whys[why_2]"]


def test_root_cause_wording_counts_as_implicated():
    state = draft([why(1, "Impurity high")], {"statement": "Solvent from the supplier was out of grade", "m_category": "METHOD"})
    assert by_rule(run_rules(state, []), "R-GAP-04")[0]["linked_paths"] == ["s4.primary_root_cause"]


def test_rule_criticality_does_not_change_with_severity():
    claims = [why(1, "Impurity high"), why(2, "The valve stuck", "MACHINE")]
    minor = run_rules(draft(claims, severity="MINOR"), [])
    assert by_rule(minor, "R-GAP-01")[0]["criticality"] == "HIGH"
    assert by_rule(minor, "R-GAP-08")[0]["criticality"] == "MEDIUM"


def ai_gap(text, criticality="MEDIUM", linked=("s3.five_whys[why_1]",)):
    return {"description": f"{text} is missing", "required_evidence": text, "criticality": criticality, "linked_paths": list(linked)}


def added(ops):
    return [op["value"] for op in ops if op["op"] == "add"]


def test_ai_gap_must_test_a_known_claim():
    state = draft([why(1, "Impurity high")])
    gaps = [ai_gap("general quality culture survey", linked=()), ai_gap("audit of filing cabinets", linked=("s9.nope",))]
    assert added(_gap_ops(state, [], gaps)) == []


def test_same_cause_matches_short_factor_to_full_finding():
    assert _same_cause("CV-102 pneumatic valve corroded and binding, restricting brine flow",
                       "The pneumatic control valve CV-102 was corroded and binding, preventing it from opening fully despite a 100 % command.")
    assert _same_cause("Instrument-air dryer preventive-maintenance 4 months overdue, leading to moisture in air lines",
                       "The instrument-air desiccant dryer maintenance was 4 months overdue, allowing moisture to accumulate in the air lines and cause corrosion inside the valve housing.")
    assert _same_cause("The preventive-maintenance schedule was not updated or triggered, so the work order for the dryer was never generated.",
                       "Preventive-maintenance scheduling system did not generate a work order for the air dryer.")


def test_same_cause_keeps_different_causes_apart():
    assert not _same_cause("No routine inspection of pneumatic valve CV-102 for corrosion as part of the valve-maintenance SOP.",
                           "The instrument-air desiccant dryer maintenance was 4 months overdue, allowing moisture to accumulate in the air lines and cause corrosion inside the valve housing.")
    assert not _same_cause("CV-102 pneumatic valve corroded and binding, restricting brine flow",
                           "Brine control valve sticking is a separate finding on another reactor jacket.")


def rule(rule_id, required):
    return {"rule_id": rule_id, "description": f"Rule {rule_id}", "required_evidence": required, "dedupe_key": f"{rule_id}:x",
            "criticality": "HIGH", "status": "OPEN", "linked_paths": [], "resolution_note": None}


def test_ai_gap_asking_for_a_record_a_rule_covers_is_dropped():
    state = draft([why(1, "Impurity high")])
    rules = [rule("R-GAP-01", "Maintenance teardown or inspection report for CV-102"),
             rule("R-GAP-07", "PM history and overdue record for the implicated equipment")]
    repeats = [ai_gap("Corrosion assay report and photographs for CV-102"), ai_gap("Preventive maintenance work order with issue date")]
    new = [v for v in added(_gap_ops(state, rules, repeats)) if v["rule_id"] is None]
    assert new == []


def test_specific_ai_gaps_survive_the_repeat_check():
    state = draft([why(1, "Impurity high")])
    rules = [rule("R-GAP-01", "Maintenance teardown or inspection report for CV-102"),
             rule("R-GAP-02", "Calibration certificate and last calibration record for CV-102")]
    keep = [ai_gap("High-resolution flow log from FT-110 for the excursion window"), ai_gap("Dew-point readings from the air dryer"),
            ai_gap("Calibration certificate for FT-110")]
    assert len([v for v in added(_gap_ops(state, rules, keep)) if v["rule_id"] is None]) == 3


def test_ai_gap_cannot_be_high_priority():
    state = draft([why(1, "Impurity high")])
    assert added(_gap_ops(state, [], [ai_gap("mother-liquor HPLC result", "HIGH")]))[0]["criticality"] == "MEDIUM"
