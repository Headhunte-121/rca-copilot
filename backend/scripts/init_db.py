"""Bring a database to a runnable state: migrations, checkpoint tables, restricted app role, seed data.

Usage: python scripts/init_db.py
Run from backend/ with the venv active. Safe to re-run.
"""
from __future__ import annotations

import sys
from pathlib import Path
from urllib.parse import urlparse

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

import psycopg  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from langgraph.checkpoint.postgres import PostgresSaver  # noqa: E402
from psycopg import sql  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.security import hash_password  # noqa: E402

IMMUTABLE = ["investigations", "five_whys_steps", "fishbone_factors", "contributing_factors", "evidence_gaps",
             "capa_records", "investigation_documents", "qms_audit_trail"]


def _dsn(url: str) -> str:
    return url.replace("postgresql+psycopg://", "postgresql://", 1)


def migrate(url: str) -> None:
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "alembic"))
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    command.upgrade(cfg, "head")


def setup_checkpoints(url: str) -> None:
    with PostgresSaver.from_conn_string(_dsn(url)) as saver:
        saver.setup()


def setup_app_role(owner_url: str, app_url: str) -> None:
    """Grant the app role ordinary access, then take away UPDATE/DELETE/TRUNCATE on the ledger (12.5 step 1)."""
    app = urlparse(_dsn(app_url))
    owner = urlparse(_dsn(owner_url))
    if app.username == owner.username:
        print("App and migration users are the same: privilege separation skipped.")
        return
    role, password = sql.Identifier(app.username), sql.Literal(app.password or "")
    with psycopg.connect(_dsn(owner_url), autocommit=True) as c:
        exists = c.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (app.username,)).fetchone()
        if exists:
            c.execute(sql.SQL("ALTER ROLE {} LOGIN PASSWORD {}").format(role, password))
        else:
            c.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(role, password))
        c.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(role))
        c.execute(sql.SQL("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {}").format(role))
        c.execute(sql.SQL("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {}").format(role))
        for table in IMMUTABLE:
            c.execute(sql.SQL("REVOKE UPDATE, DELETE, TRUNCATE ON {} FROM {}").format(sql.Identifier(table), role))


def seed(owner_url: str) -> None:
    s = get_settings()
    users = [(s.seed_qp_email, s.seed_qp_name, "QP_APPROVER", s.seed_qp_license, s.seed_qp_password),
             (s.seed_investigator_email, s.seed_investigator_name, "INVESTIGATOR", None, s.seed_investigator_password)]
    with psycopg.connect(_dsn(owner_url), autocommit=True) as c:
        for email, name, role, license_id, password in users:
            c.execute("""INSERT INTO users (id, email, display_name, role, license_id, password_hash, is_active, failed_attempts, created_at)
                         VALUES (gen_random_uuid(), %s, %s, %s, %s, %s, true, 0, now())
                         ON CONFLICT (email) DO UPDATE SET display_name = EXCLUDED.display_name, role = EXCLUDED.role,
                           license_id = EXCLUDED.license_id, password_hash = EXCLUDED.password_hash""",
                      (email.lower(), name, role, license_id, hash_password(password)))


def main() -> None:
    s = get_settings()
    owner, app = s.migration_database_url, s.sqlalchemy_url
    migrate(owner)
    setup_checkpoints(owner)
    setup_app_role(owner, app)
    seed(owner)
    print("Database ready.")


if __name__ == "__main__":
    main()
