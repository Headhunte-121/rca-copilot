"""Grounding validator: every claim cites a real chunk or is labelled INFERRED."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Sequence, Tuple

from app.ingestion.pharma_norm import find_absolute_dates, identifiers_in
from app.ingestion.provenance import links

MIN_OVERLAP = 0.6

# Values that must appear verbatim in the source; otherwise they are removed, never kept as a guess.
HARD_IDENTIFIER_FIELDS = {"s1.batch_number", "s1.deviation_ref"}
DATE_FIELDS = {"s1.occurrence_date", "s1.detection_date"}


class Corpus:
    def __init__(self, index: Dict[str, Dict]):
        self.index = index
        self.text = "\n".join(c.get("text", "") for c in index.values())
        self.lower = self.text.lower()
        self.dates = set(find_absolute_dates(self.text))

    def contains(self, value: str) -> bool:
        return bool(value) and value.lower() in self.lower

    def locate(self, value: Any) -> List[str]:
        """Find the chunk holding a value the model did not cite. Only text really present earns a citation."""
        if isinstance(value, dict) and "value" in value and "unit" in value:
            number = value["value"]
            text = f"{int(number) if float(number).is_integer() else number} {value['unit']}"
        elif isinstance(value, str):
            text = value
        else:
            return []
        needle = text.lower()
        for cid, chunk in self.index.items():
            body = chunk.get("text", "")
            if needle in body.lower() or (len(needle) == 10 and needle in find_absolute_dates(body)):
                return [cid]
        words = set(re.findall(r"[a-z0-9-]{4,}", needle))
        if len(words) < 4:
            return []
        best, best_share = None, 0.0
        for cid, chunk in self.index.items():
            share = len(words & set(re.findall(r"[a-z0-9-]{4,}", chunk.get("text", "").lower()))) / len(words)
            if share > best_share:
                best, best_share = cid, share
        return [best] if best and best_share >= MIN_OVERLAP else []

    def unknown_identifiers(self, text: str) -> List[str]:
        return [i for i in identifiers_in(text) if not self.contains(i)]


def ground_scalar(path: str, value: Any, basis: str, chunk_ids: Sequence[str], corpus: Corpus) -> Tuple[Any, str, List[Dict], List[str]]:
    """Returns (value, basis, provenance, warnings) for one field."""
    warnings: List[str] = []
    if value in (None, "", []) or basis == "NOT_PROVIDED":
        return None, "NOT_PROVIDED", [], warnings
    if path in HARD_IDENTIFIER_FIELDS and not corpus.contains(str(value)):
        warnings.append(f"Removed {value}: it does not appear in any source document.")
        return None, "NOT_PROVIDED", [], warnings
    if path in DATE_FIELDS and str(value) not in corpus.dates:
        warnings.append(f"Removed date {value}: it could not be traced to a source document.")
        return None, "NOT_PROVIDED", [], warnings
    needles = [str(value)] if isinstance(value, str) and len(str(value)) < 80 else []
    provenance = links(chunk_ids, corpus.index, needles)
    if not provenance and basis == "EXTRACTED":
        provenance = links(corpus.locate(value), corpus.index, needles)
    if not provenance:
        basis = "INFERRED"
    if isinstance(value, str):
        unknown = corpus.unknown_identifiers(value)
        if unknown:
            warnings.append(f"Identifier {', '.join(unknown)} is not in any source; the claim is marked inferred.")
            basis, provenance = "INFERRED", []
    return value, basis, provenance, warnings


def ground_tags(values: Sequence[str], chunk_ids: Sequence[str], corpus: Corpus) -> Tuple[List[str], str, List[Dict], List[str]]:
    kept = [v for v in values if corpus.contains(v)]
    warnings = [f"Removed equipment tag {v}: it does not appear in any source document." for v in values if v not in kept]
    if not kept:
        return [], "NOT_PROVIDED", [], warnings
    provenance = links(chunk_ids, corpus.index, kept) or links(corpus.locate(kept[0]), corpus.index, kept)
    return kept, "EXTRACTED" if provenance else "INFERRED", provenance, warnings


def ground_claim(text: str, basis: str, chunk_ids: Sequence[str], corpus: Corpus) -> Tuple[str, List[Dict], List[str]]:
    """Claims stay, but without valid evidence they are INFERRED, which raises an R-GAP-12 gap."""
    warnings: List[str] = []
    provenance = links(chunk_ids, corpus.index)
    dropped = [c for c in chunk_ids or [] if c not in corpus.index]
    if dropped:
        warnings.append(f"Removed citation to unknown evidence: {', '.join(dropped)}.")
    unknown = corpus.unknown_identifiers(text)
    if unknown:
        warnings.append(f"{', '.join(unknown)} is not in any source; the claim is marked inferred.")
        provenance = []
    return ("EXTRACTED" if provenance and basis != "INFERRED" else "INFERRED"), provenance, warnings
