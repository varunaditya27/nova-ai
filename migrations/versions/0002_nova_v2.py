"""catch older databases up, then the nova-v2 tables

Revision ID: 0002_nova_v2
Revises: 0001_baseline
Create Date: 2026-12-25

Every step checks first, because "0001" was stamped on databases that did not all have the same tables.
Dropped: ``output_pref`` and ``persona_state`` were never written to; ``narrative_chain`` held titles
copied from memories, so forgetting a memory left its words behind there.
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from migrations.baseline_tables import TABLES

revision = "0002_nova_v2"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None

_JSON = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
_GONE = ("output_pref", "persona_state", "narrative_chain")


def _owned() -> list:
    return [sa.Column("user_id", sa.String(64), nullable=False), sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False)]


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    present = set(inspector.get_table_names())
    for name, create in TABLES.items():
        if name not in present and name not in _GONE:
            create()
    for name in _GONE:
        if name in present:
            op.drop_table(name)
    if "session" in present and "last_delivered_at" not in {c["name"] for c in inspector.get_columns("session")}:
        op.add_column("session", sa.Column("last_delivered_at", sa.DateTime(timezone=True), nullable=True))

    op.create_table("job_run", sa.Column("name", sa.String(48), nullable=False),
                    sa.Column("ran_at", sa.DateTime(timezone=True), nullable=False),
                    sa.Column("payload", _JSON, nullable=False), *_owned(),
                    sa.UniqueConstraint("user_id", "name", name="uq_job_run_user_name"))
    op.create_index("ix_job_run_name", "job_run", ["name"])
    op.create_index("ix_job_run_user_id", "job_run", ["user_id"])

    op.create_table("tool_record", sa.Column("record_id", sa.String(64), nullable=False),
                    sa.Column("kind", sa.String(16), nullable=False), sa.Column("status", sa.String(16), nullable=False),
                    sa.Column("text", sa.Text(), nullable=False),
                    sa.Column("due_at", sa.DateTime(timezone=True), nullable=True),
                    sa.Column("fired_at", sa.DateTime(timezone=True), nullable=True), *_owned())
    op.create_index("ix_tool_record_record_id", "tool_record", ["record_id"], unique=True)
    for column in ("kind", "status", "due_at", "user_id"):
        op.create_index(f"ix_tool_record_{column}", "tool_record", [column])

    op.create_table("user_setting", sa.Column("name", sa.String(48), nullable=False),
                    sa.Column("payload", _JSON, nullable=False), *_owned(),
                    sa.UniqueConstraint("user_id", "name", name="uq_user_setting_user_name"))
    op.create_index("ix_user_setting_user_id", "user_setting", ["user_id"])


def downgrade() -> None:
    for name in ("user_setting", "tool_record", "job_run"):
        op.drop_table(name)
    for name in _GONE:
        TABLES[name]()
