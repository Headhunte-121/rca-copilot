"""Initial QMS schema, immutability triggers and audit protections.

Revision ID: 0001
Revises:
"""
from alembic import op

from app.core.db import Base
from app.models import tables  # noqa: F401

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

IMMUTABLE_TABLES = ["investigations", "five_whys_steps", "fishbone_factors", "contributing_factors", "evidence_gaps",
                    "capa_records", "investigation_documents"]


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind)

    op.execute("""
        CREATE FUNCTION reject_mutation() RETURNS trigger AS $$
        BEGIN
          RAISE EXCEPTION '% on % is not allowed: the record is append-only', TG_OP, TG_TABLE_NAME
            USING ERRCODE = 'integrity_constraint_violation';
        END;
        $$ LANGUAGE plpgsql;
    """)
    for table in IMMUTABLE_TABLES + ["qms_audit_trail"]:
        op.execute(f"CREATE TRIGGER {table}_immutable BEFORE UPDATE OR DELETE ON {table} "
                   "FOR EACH ROW EXECUTE FUNCTION reject_mutation();")
        op.execute(f"CREATE TRIGGER {table}_no_truncate BEFORE TRUNCATE ON {table} "
                   "FOR EACH STATEMENT EXECUTE FUNCTION reject_mutation();")

    # A committed draft is frozen too: only the transition into COMMITTED may write it.
    op.execute("""
        CREATE FUNCTION reject_committed_draft_change() RETURNS trigger AS $$
        BEGIN
          IF OLD.state->'record'->>'status' = 'COMMITTED' THEN
            RAISE EXCEPTION 'committed draft % is immutable', OLD.session_id
              USING ERRCODE = 'integrity_constraint_violation';
          END IF;
          IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
          RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)
    op.execute("CREATE TRIGGER rca_drafts_committed_frozen BEFORE UPDATE OR DELETE ON rca_drafts "
               "FOR EACH ROW EXECUTE FUNCTION reject_committed_draft_change();")


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS reject_committed_draft_change() CASCADE;")
    op.execute("DROP FUNCTION IF EXISTS reject_mutation() CASCADE;")
    Base.metadata.drop_all(op.get_bind())
