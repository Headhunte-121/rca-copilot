"""Configuration from environment variables. Secrets never have defaults that work in prod."""
from __future__ import annotations

import logging
import secrets
from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_ROOT_DIR = _BACKEND_DIR.parent


class Settings(BaseSettings):
    # Root .env first, backend/.env second (later files win)
    model_config = SettingsConfigDict(
        env_file=(str(_ROOT_DIR / ".env"), str(_BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: str = "dev"
    # The app connects as a restricted role: INSERT + SELECT only on audit and committed tables.
    database_url: str = "postgresql+psycopg://rca_app:rca_app@localhost:5432/rca"
    migration_database_url: str = "postgresql+psycopg://rca:rca@localhost:5432/rca"
    tesseract_cmd: str = ""

    llm_provider: str = "groq"  # groq | fake
    groq_plan: str = "free"  # free: paced to the free-plan limits | paid: no client-side pacing
    groq_api_key: str = ""
    groq_paid_api_key: str = ""  # optional; a key can also be entered in the app's AI settings
    groq_model_primary: str = "openai/gpt-oss-120b"
    groq_model_fast: str = "openai/gpt-oss-20b"
    groq_model_fallback: str = ""
    groq_reasoning_effort_primary: str = "medium"
    groq_reasoning_effort_fast: str = "low"
    llm_timeout_s: float = 45
    llm_max_retries: int = 3
    # Per-model limits from Groq's rate-limit table (free plan values). 0 disables that check.
    groq_tpm_limit: int = 8000
    groq_rpm_limit: int = 30
    groq_tpd_limit: int = 200_000
    groq_rpd_limit: int = 1000

    max_upload_mb: int = 25
    max_pdf_pages: int = 100
    ocr_enabled: bool = True
    ocr_max_pages: int = 30
    storage_dir: str = "./storage"

    jwt_secret: str = ""
    jwt_ttl_min: int = 480
    cors_origins: str = "http://localhost:5173"

    seed_qp_name: str = "Dr. Demo Approver"
    seed_qp_role: str = "QA Head / Qualified Person (demo)"
    seed_qp_license: str = "DEMO-QP-001"
    seed_qp_email: str = "qp@demo.local"
    seed_qp_password: str = "ChangeMe-QP-1"
    seed_investigator_name: str = "Demo Investigator"
    seed_investigator_email: str = "investigator@demo.local"
    seed_investigator_password: str = "ChangeMe-INV-1"

    log_level: str = "INFO"

    # limits
    max_message_chars: int = 50_000
    rate_limit_messages_per_min: int = 30
    run_lock_ttl_s: int = 300  # must outlast one stage, including any rate-limit wait
    max_login_attempts: int = 5
    login_lock_minutes: int = 5

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def storage_path(self) -> Path:
        p = Path(self.storage_dir)
        if not p.is_absolute():
            p = _BACKEND_DIR / p
        return p

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def sqlalchemy_url(self) -> str:
        url = self.database_url
        if url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url

    @property
    def psycopg_dsn(self) -> str:
        """libpq-style DSN for the LangGraph checkpointer (psycopg 3)."""
        return self.sqlalchemy_url.replace("postgresql+psycopg://", "postgresql://", 1)

    def effective_jwt_secret(self) -> str:
        return self.jwt_secret or _DEV_SECRET


_DEV_SECRET = secrets.token_urlsafe(48)  # per-process; tokens do not survive restarts in dev


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    if not s.jwt_secret:
        if s.app_env.lower() not in ("dev", "test", "local"):
            raise RuntimeError("JWT_SECRET must be set outside dev/test.")
        logging.getLogger("app.config").warning("JWT_SECRET not set - using an ephemeral dev secret.")
    return s


def reset_settings_cache() -> None:
    get_settings.cache_clear()
