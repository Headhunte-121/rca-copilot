"""Structured JSON logs. No document text or secrets are logged."""
from __future__ import annotations

import logging

import structlog

from app.core.config import get_settings


def configure_logging() -> None:
    level = getattr(logging, get_settings().log_level.upper(), logging.INFO)
    processors = [structlog.stdlib.add_log_level, structlog.stdlib.add_logger_name,
                  structlog.processors.TimeStamper(fmt="iso", utc=True), structlog.stdlib.ExtraAdder()]
    logging.basicConfig(level=level, format="%(message)s", force=True)
    handler = logging.getLogger().handlers[0]
    handler.setFormatter(structlog.stdlib.ProcessorFormatter(processor=structlog.processors.JSONRenderer(),
                                                             foreign_pre_chain=processors))
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("groq").setLevel(logging.WARNING)
