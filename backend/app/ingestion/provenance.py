"""Chunk IDs and provenance links. Format: D<docIndex>:p<page>:b<block>."""
from __future__ import annotations

from typing import Dict, Iterable, List, Optional

SNIPPET_CHARS = 180


def chunk_id(doc_index: int, page: int, block: int) -> str:
    return f"D{doc_index}:p{page}:b{block}"


def make_chunk(doc_index: int, page: int, block: int, type_: str, text: str, method: str = "TEXT_LAYER",
               section_hint: Optional[str] = None, table: Optional[Dict] = None) -> Dict:
    return {"chunk_id": chunk_id(doc_index, page, block), "page": page, "type": type_, "section_hint": section_hint,
            "method": method, "text": text, "table_data": table}


def snippet(text: str, needles: Iterable[str] = ()) -> str:
    """A short source quote, centred on the first needle found."""
    flat = " ".join((text or "").split())
    for n in needles:
        if not n:
            continue
        at = flat.lower().find(str(n).lower())
        if at != -1:
            start = max(0, at - 50)
            piece = flat[start:start + SNIPPET_CHARS]
            return ("…" if start else "") + piece + ("…" if start + SNIPPET_CHARS < len(flat) else "")
    return flat[:SNIPPET_CHARS] + ("…" if len(flat) > SNIPPET_CHARS else "")


def link(chunk: Dict, needles: Iterable[str] = ()) -> Dict:
    return {"kind": "DOCUMENT_CHUNK", "chunk_id": chunk["chunk_id"], "document_id": chunk.get("document_id"),
            "document_name": chunk.get("document_name"), "page": chunk.get("page"),
            "snippet": snippet(chunk.get("text", ""), needles), "method": chunk.get("method")}


def links(chunk_ids: Iterable[str], index: Dict[str, Dict], needles: Iterable[str] = ()) -> List[Dict]:
    needles = list(needles)
    out, seen = [], set()
    for cid in chunk_ids or []:
        if cid in index and cid not in seen:
            seen.add(cid)
            out.append(link(index[cid], needles))
    return out
