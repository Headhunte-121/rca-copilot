"""Whitespace and typography cleanup shared by every input channel."""
from __future__ import annotations

import re
import unicodedata

_TRANSLATE = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-",
                            "−": "-", " ": " ", " ": " ", "​": "", "﻿": "", "­": ""})


def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "").translate(_TRANSLATE)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def dehyphenate(text: str) -> str:
    """Join 'Crystalli-\\nzation'. Tags such as 'GLR-\\n204' stay hyphenated because the tail starts with a digit."""
    return re.sub(r"([a-z]{2,})-\n([a-z]{2,})", r"\1\2", text)


def split_paragraphs(text: str, max_chars: int = 1200):
    """Paragraph blocks, long ones split on sentence boundaries so a number never leaves its sentence."""
    out = []
    for para in re.split(r"\n\s*\n", text):
        para = para.strip()
        if not para:
            continue
        while len(para) > max_chars:
            cut = para.rfind(". ", 0, max_chars)
            cut = cut + 1 if cut > max_chars // 3 else max_chars
            out.append(para[:cut].strip())
            para = para[cut:].strip()
        if para:
            out.append(para)
    return out


def is_heading(line: str) -> bool:
    line = line.strip()
    if not line or len(line) > 70 or line.endswith("."):
        return False
    if re.match(r"^\d+(\.\d+)*[.)]?\s+[A-Z]", line):
        return True
    words = line.rstrip(":").split()
    if len(words) > 9:
        return False
    return line.isupper() or line.endswith(":") and len(words) <= 6
