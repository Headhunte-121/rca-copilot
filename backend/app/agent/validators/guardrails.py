"""Facts vs. suggestions and identity guards."""
from __future__ import annotations

import re
from typing import List, Tuple

_CAUSAL = re.compile(r"(?i)\b(?:due to|caused by|because of|as a result of|attributed to|root cause|resulted from|owing to)\b")
_OPERATOR_ERROR = re.compile(r"(?i)\b(?:operator|human|personnel|analyst)\s+(?:error|mistake|negligence|fault)\b")
_SYSTEM_CAUSE = re.compile(r"(?i)\b(?:because|due to|training|procedure|SOP|design|interface|system|workload|supervision|ambiguous|process|reviewed|excluded|ruled out)\b")
_PERSON = re.compile(r"\b(?:Mr|Mrs|Ms|Dr|Prof|Shri|Smt)\.?\s+[A-Z][a-z]+")
_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def has_causal_language(text: str) -> bool:
    return bool(_CAUSAL.search(text or ""))


def strip_causal_sentences(text: str) -> Tuple[str, bool]:
    parts: List[str] = _SENTENCE.split(text or "")
    kept = [p for p in parts if not has_causal_language(p)]
    return " ".join(kept).strip(), len(kept) != len(parts)


def is_terminal_operator_error(statement: str) -> bool:
    """'Operator error' that doesn't address system causes. EU GMP 1.4(xiv) requires it to be justified against them."""
    if not _OPERATOR_ERROR.search(statement or ""):
        return False
    remainder = _OPERATOR_ERROR.sub("", statement)
    return not _SYSTEM_CAUSE.search(remainder)


def names_a_person(text: str) -> bool:
    return bool(_PERSON.search(text or ""))
