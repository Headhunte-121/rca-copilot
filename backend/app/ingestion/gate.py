"""File validation gate: content sniffing, limits, SHA-256, content-addressed storage."""
from __future__ import annotations

import hashlib
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Optional

import pypdfium2 as pdfium

from app.core.config import get_settings
from app.core.errors import ProblemError

try:
    import magic  # type: ignore
except Exception:  # libmagic may be unavailable; the signature sniff below still enforces the allow-list
    magic = None

ALLOWED = {"application/pdf", "text/plain", "message/rfc822"}
_COPY_CHUNK = 1024 * 1024


def rejected(status: int, code: str, detail: str) -> ProblemError:
    return ProblemError(status, code, "File rejected", detail)


def _looks_like_email(head: bytes) -> bool:
    text = head[:4096].decode("utf-8", errors="ignore").lower()
    return sum(1 for h in ("from:", "date:", "subject:", "to:", "received:", "mime-version:")
               if f"\n{h}" in f"\n{text}") >= 2


def sniff_mime(path: Path) -> str:
    """Decide the type from content, never from the extension."""
    with open(path, "rb") as f:
        head = f.read(8192)
    if head.startswith(b"%PDF-"):
        return "application/pdf"
    if not head or head.startswith((b"MZ", b"PK\x03\x04", b"\x7fELF", b"\xd0\xcf\x11\xe0")) or b"\x00" in head:
        if magic is not None and head:
            try:
                return magic.from_file(str(path), mime=True)
            except Exception:
                return "application/octet-stream"
        return "application/octet-stream"
    try:
        head.decode("utf-8")
    except UnicodeDecodeError as e:
        if e.start < len(head) - 4:  # a split multi-byte character at the buffer edge is fine
            try:
                head.decode("cp1252")
            except UnicodeDecodeError:
                return "application/octet-stream"
    return "message/rfc822" if _looks_like_email(head) else "text/plain"


def check_pdf(path: Path) -> int:
    """Return the page count; refuse encrypted or unreadable PDFs."""
    s = get_settings()
    try:
        doc = pdfium.PdfDocument(str(path))
    except pdfium.PdfiumError as e:
        if "password" in str(e).lower():
            raise rejected(422, "ENCRYPTED", "This PDF is password-protected. Remove the password and upload again.")
        raise rejected(422, "CORRUPT", "This PDF could not be read. It may be damaged.")
    try:
        pages = len(doc)
    finally:
        doc.close()
    with open(path, "rb") as f:
        raw = f.read()
    if b"/Encrypt" in raw:
        raise rejected(422, "ENCRYPTED", "This PDF is encrypted. Remove the protection and upload again.")
    if pages < 1:
        raise rejected(422, "CORRUPT", "This PDF has no pages.")
    if pages > s.max_pdf_pages:
        raise rejected(413, "TOO_LARGE", f"This PDF has {pages} pages; the limit is {s.max_pdf_pages}.")
    return pages


@dataclass
class StoredFile:
    path: Path
    sha256: str
    size: int
    mime: str
    pages: int


def store_upload(stream: BinaryIO) -> StoredFile:
    """Stream to disk (no full-memory read), hash incrementally, then validate and move into the store."""
    s = get_settings()
    root = s.storage_path
    root.mkdir(parents=True, exist_ok=True)
    tmp = tempfile.NamedTemporaryFile(delete=False, dir=root, prefix="upload_", suffix=".tmp")
    tmp_path = Path(tmp.name)
    digest = hashlib.sha256()
    size = 0
    try:
        with tmp:
            while True:
                chunk = stream.read(_COPY_CHUNK)
                if not chunk:
                    break
                size += len(chunk)
                if size > s.max_upload_bytes:
                    raise rejected(413, "TOO_LARGE", f"Files are limited to {s.max_upload_mb} MB.")
                digest.update(chunk)
                tmp.write(chunk)
        if size == 0:
            raise rejected(422, "CORRUPT", "This file is empty.")
        mime = sniff_mime(tmp_path)
        if mime not in ALLOWED:
            raise rejected(415, "UNSUPPORTED_TYPE", "Supported files are PDF, EML and TXT.")
        pages = check_pdf(tmp_path) if mime == "application/pdf" else 1
        sha = digest.hexdigest()
        final = root / sha[:2] / sha
        final.parent.mkdir(parents=True, exist_ok=True)
        if final.exists():
            tmp_path.unlink(missing_ok=True)
        else:
            shutil.move(str(tmp_path), final)
        return StoredFile(final, sha, size, mime, pages)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
