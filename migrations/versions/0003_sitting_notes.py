"""Nova's note of each sitting."""
import sqlalchemy as sa
from alembic import op

revision = "0003_sitting_notes"
down_revision = "0002_nova_v2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("session", sa.Column("note", sa.Text(), nullable=False, server_default=""))
    op.add_column("session", sa.Column("noted_through", sa.Integer(), nullable=False, server_default="0"))


def downgrade() -> None:
    op.drop_column("session", "noted_through")
    op.drop_column("session", "note")
