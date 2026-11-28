"""Unit tests for deterministic pieces: normalizers, email cleaner, policy and PDF reconstruction helpers."""
from __future__ import annotations

from datetime import date

from app.agent import capa_policy
from app.agent.model_gateway import _loads
from app.agent.validators import guardrails
from app.agent.validators.grounding import Corpus, ground_scalar
from app.ingestion import email_parser, pharma_norm
from app.ingestion.pdf_text import blocks_from_lines, repeated_margin_lines
from app.ingestion.text_normalizer import dehyphenate
from app.schemas.registry import item_path, lookup, parse_path


def test_units_stay_attached():
    assert pharma_norm.normalize_units("at 68°C and 50kg") == "at 68 °C and 50 kg"
    assert pharma_norm.normalize_units("0.15 %  w/w").startswith("0.15 %")


def test_spec_language():
    assert pharma_norm.normalize_spec_language("≤ 0.15 %") == "NMT 0.15 %"
    assert pharma_norm.normalize_spec_language("not less than 98 %") == "NLT 98 %"
    assert "OOS" in pharma_norm.normalize_spec_language("out-of-specification result")


def test_relative_dates_need_an_anchor():
    text, resolved, warnings = pharma_norm.resolve_relative_dates("Yesterday 3 PM it failed", date(2026, 11, 3))
    assert resolved == ["2026-11-02"] and "[2026-11-02]" in text and not warnings
    text, resolved, warnings = pharma_norm.resolve_relative_dates("Yesterday 3 PM it failed", None)
    assert resolved == [] and warnings == ["AMBIGUOUS_DATE"] and "[" not in text


def test_tag_recognition():
    c = pharma_norm.find_candidates("Batch No.: AT-260901 in GLR-204 with CV-102, ref DEV-2026-0891, SOP-MNT-012, WO-4471, 2026-11-02")
    assert c["batch_numbers"] == ["AT-260901"] and c["equipment"] == ["GLR-204"] and c["instruments"] == ["CV-102"]
    assert c["deviation_refs"] == ["DEV-2026-0891"] and c["sop_refs"] == ["SOP-MNT-012"] and c["work_orders"] == ["WO-4471"]
    assert c["dates"] == ["2026-11-02"]


def test_dehyphenate_keeps_tags():
    assert dehyphenate("Crystalli-\nzation in GLR-\n204") == "Crystallization in GLR-\n204"


def test_forwarded_incident_is_kept_labelled():
    body = "FYI.\n\n---------- Forwarded message ----------\nBatch AT-1 had an excursion in GLR-204.\n"
    out = email_parser.strip_boilerplate(body)
    assert "[Forwarded content]" in out and "AT-1" in out


def test_margin_lines_suppressed():
    pages = [[(5, 15, "ACME Confidential page 1"), (100, 110, "Real text one")],
             [(5, 15, "ACME Confidential page 2"), (100, 110, "Real text two")]]
    suppress = repeated_margin_lines(pages, [800, 800])
    assert blocks_from_lines(pages[0], suppress) == ["Real text one"]


def test_capa_windows():
    assert capa_policy.clamp_offset("CRITICAL", "CORRECTION", 30) == 7
    assert capa_policy.clamp_offset("CRITICAL", "CA", 5) == 30
    assert capa_policy.clamp_offset("CRITICAL", "PA", 5) == 30
    assert capa_policy.clamp_offset("MINOR", "PA", None) == 120


def test_guardrails():
    assert guardrails.is_terminal_operator_error("Operator error.")
    assert not guardrails.is_terminal_operator_error("Operator error; batch records reviewed and equipment causes excluded.")
    assert not guardrails.is_terminal_operator_error("Operator error because the SOP step was ambiguous.")
    assert guardrails.strip_causal_sentences("It rose to 68 °C. This was due to a valve.") == ("It rose to 68 °C.", True)
    assert guardrails.names_a_person("Assign to Mr. Henderson")


def test_grounding_locates_uncited_values_but_never_invents():
    index = {"D1:p1:b1": {"chunk_id": "D1:p1:b1", "text": "Batch No. AT-260901 size 450 kg on 2026-11-02 in GLR-204", "page": 1},
             "D1:p2:b1": {"chunk_id": "D1:p2:b1", "text": "The batch was placed on QA hold in ERP and the mother liquor was segregated.", "page": 2}}
    corpus = Corpus(index)
    value, basis, prov, _ = ground_scalar("s1.batch_number", "AT-260901", "EXTRACTED", [], corpus)
    assert value == "AT-260901" and basis == "EXTRACTED" and prov[0]["chunk_id"] == "D1:p1:b1"
    _, basis, prov, _ = ground_scalar("s1.affected_quantity", {"value": 450.0, "unit": "kg"}, "EXTRACTED", [], corpus)
    assert basis == "EXTRACTED" and prov[0]["chunk_id"] == "D1:p1:b1"
    text = "Batch placed on QA hold in ERP; mother liquor segregated."
    _, basis, prov, _ = ground_scalar("s2.immediate_containment", text, "EXTRACTED", [], corpus)
    assert basis == "EXTRACTED" and prov[0]["chunk_id"] == "D1:p2:b1"
    assert ground_scalar("s1.batch_number", "ZZ-1", "EXTRACTED", [], corpus)[0] is None
    assert ground_scalar("s1.api_name", "Unrelated molecule name", "EXTRACTED", [], corpus)[1] == "INFERRED"


def test_gateway_normalizes_typographic_hyphens():
    assert _loads('{"tag": "CV‑102"}') == {"tag": "CV-102"}


def test_path_grammar():
    assert parse_path("s5.capa[capa_1].action") == [("s5", None), ("capa", "capa_1"), ("action", None)]
    assert item_path("s5.capa[capa_1].action") == "s5.capa[capa_1]"
    assert lookup("s3.fishbone.MACHINE.factors[fb_1].text") is not None
    assert lookup("s1.not_a_field") is None
    assert lookup("record.status") is None
