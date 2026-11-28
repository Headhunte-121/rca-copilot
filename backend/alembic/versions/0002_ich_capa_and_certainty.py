"""ICH Q10 CAPA types and root cause certainty.

Revision ID: 0002
Revises: 0001

0001 builds tables from the current models, so on a fresh database these changes already exist. Every step is safe to repeat.
"""
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE investigations ADD COLUMN IF NOT EXISTS root_cause_certainty VARCHAR(16)")
    op.execute("ALTER TABLE investigations ADD COLUMN IF NOT EXISTS root_cause_certainty_rationale TEXT")
    op.execute("ALTER TABLE capa_records ALTER COLUMN capa_type TYPE VARCHAR(10)")
    op.execute("""
        DO $$
        DECLARE c text;
        BEGIN
          FOR c IN SELECT conname FROM pg_constraint
                   WHERE conrelid = 'capa_records'::regclass AND contype = 'c' AND conname LIKE '%capa_type%'
          LOOP
            EXECUTE format('ALTER TABLE capa_records DROP CONSTRAINT %I', c);
          END LOOP;
        END $$;
    """)
    op.execute("ALTER TABLE capa_records ADD CONSTRAINT ck_capa_type CHECK (capa_type IN ('CORRECTION','CA','PA'))")


def downgrade() -> None:
    raise NotImplementedError("The ledger is append-only: committed corrections cannot be converted back.")
