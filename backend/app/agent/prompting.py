"""Versioned prompt files and untrusted-data wrapping."""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple

_DIR = Path(__file__).parent / "prompts"
_VERSIONED = re.compile(r"^(.+)\.v(\d+)\.md$")
_CONTEXT_CHARS = 24_000
_STOP = set("the a an of to and or in on at for with is was were be by from this that it as are".split())


@lru_cache
def load_prompt(node: str) -> Tuple[str, str]:
    """Return (text, version) of the highest version of a node's prompt, prefixed with the shared rules."""
    best = None
    for p in _DIR.glob(f"{node}.v*.md"):
        m = _VERSIONED.match(p.name)
        if m and (best is None or int(m.group(2)) > best[0]):
            best = (int(m.group(2)), p)
    if best is None:
        raise FileNotFoundError(f"No prompt for node {node}")
    shared = (_DIR / "_shared.md").read_text(encoding="utf-8")
    return shared + "\n\n" + best[1].read_text(encoding="utf-8"), f"{node}.v{best[0]}"


def format_chunks(chunks: Iterable[Dict]) -> str:
    """Wrap evidence as quoted data. Chunk text may hold anything; closing tags in it are neutralized."""
    by_doc: Dict[str, List[str]] = {}
    for c in chunks:
        doc = c["chunk_id"].split(":")[0]
        text = c["text"].replace("</document", "<\\/document")
        by_doc.setdefault(doc, []).append(f"[{c['chunk_id']} | {c['type']} | {c.get('section_hint') or '-'}]\n{text}")
    return "\n\n".join(f'<document id="{d}">\n' + "\n\n".join(parts) + "\n</document>" for d, parts in by_doc.items())


def budget(chunks: Sequence[Dict], limit: int = _CONTEXT_CHARS) -> List[Dict]:
    out, used = [], 0
    for c in chunks:
        used += len(c["text"])
        if used > limit and out:
            break
        out.append(c)
    return out


def retrieve(chunks: Sequence[Dict], query: str, k: int = 25) -> List[Dict]:
    """Top-K keyword retrieval for long documents, returned in document order."""
    if sum(len(c["text"]) for c in chunks) <= _CONTEXT_CHARS:
        return list(chunks)
    terms = {w for w in re.findall(r"[a-z0-9-]{3,}", query.lower()) if w not in _STOP}

    def score(c: Dict) -> int:
        text = c["text"].lower()
        return sum(text.count(t) for t in terms) + (3 if c["type"] == "TABLE" else 0)

    top = sorted(chunks, key=score, reverse=True)[:k]
    keep = {c["chunk_id"] for c in top}
    return budget([c for c in chunks if c["chunk_id"] in keep])
