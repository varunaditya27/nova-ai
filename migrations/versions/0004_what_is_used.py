"""Reminders and notes know which message they came from; what nothing read is gone.

``sync_delta`` relayed changes between devices, and no device ever sent any. The dropped columns were written and never read;
what they held is in each row's payload."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0004_what_is_used"
down_revision = "0003_sitting_notes"
branch_labels = None
depends_on = None

_JSON = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
_UNREAD = (("tool_action", "tool_name", True), ("tool_action", "action_type", True), ("tool_action", "outcome", True),
           ("retrospective", "has_been_surfaced", True), ("safety_event", "resolved", False),
           ("episodic_memory", "vector_id", False))
_RETIRED = {"tentative": "active", "archived": "paused"}         # goal statuses nothing sets any more


def upgrade() -> None:
    op.add_column("tool_record", sa.Column("source_message_ids", _JSON, nullable=False, server_default="[]"))
    for table, column, indexed in _UNREAD:
        if indexed:
            op.drop_index(f"ix_{table}_{column}", table_name=table)
        op.drop_column(table, column)
    op.drop_table("sync_delta")
    goals, bind = sa.table("goal", sa.column("id"), sa.column("status"), sa.column("payload", _JSON)), op.get_bind()
    for row in bind.execute(sa.select(goals).where(goals.c.status.in_(_RETIRED))).all():
        status = _RETIRED[row.status]
        kept = {**row.payload, "status": status}
        bind.execute(goals.update().where(goals.c.id == row.id).values(status=status, payload=kept))


def downgrade() -> None:
    from migrations.baseline_tables import TABLES

    TABLES["sync_delta"]()
    op.add_column("episodic_memory", sa.Column("vector_id", sa.String(64), nullable=True))
    for table, column in (("safety_event", "resolved"), ("retrospective", "has_been_surfaced")):
        op.add_column(table, sa.Column(column, sa.Boolean(), nullable=False, server_default=sa.false()))
    for column, size in (("tool_name", 48), ("action_type", 16), ("outcome", 16)):
        op.add_column("tool_action", sa.Column(column, sa.String(size), nullable=False, server_default=""))
    for table, column, indexed in _UNREAD:
        if indexed:
            op.create_index(f"ix_{table}_{column}", table, [column])
    op.drop_column("tool_record", "source_message_ids")
