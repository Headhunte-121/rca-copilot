"""Bounded OCR fallback. If Tesseract is missing the caller raises a gap instead of guessing."""
from __future__ import annotations

import logging
import re
from typing import Optional

import pypdfium2 as pdfium

from app.core.config import get_settings

log = logging.getLogger("app.ocr")
MIN_TEXT_CHARS = 40
MIN_ALPHA_RATIO = 0.45


def page_needs_ocr(text: str) -> bool:
    text = (text or "").strip()
    if len(text) < MIN_TEXT_CHARS:
        return True
    letters = len(re.findall(r"[A-Za-z]", text))
    return letters / max(len(text), 1) < MIN_ALPHA_RATIO


def _tesseract():
    s = get_settings()
    if not s.ocr_enabled:
        return None
    try:
        import pytesseract

        if s.tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = s.tesseract_cmd
        pytesseract.get_tesseract_version()
        return pytesseract
    except Exception as e:  # missing binary or package: OCR is an optional path
        log.info("OCR unavailable: %s", type(e).__name__)
        return None


def ocr_available() -> bool:
    return _tesseract() is not None


def ocr_page(pdf_path: str, page_index: int) -> Optional[str]:
    engine = _tesseract()
    if engine is None:
        return None
    doc = pdfium.PdfDocument(pdf_path)
    try:
        image = doc[page_index].render(scale=300 / 72).to_pil()
        return engine.image_to_string(image, lang="eng")
    except Exception as e:  # a single unreadable page must not fail the whole document
        log.warning("OCR failed on page %s: %s", page_index + 1, type(e).__name__)
        return None
    finally:
        doc.close()
