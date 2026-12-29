"""baseline schema

Revision ID: 0001_baseline
Revises:
Create Date: 2026-07-05
"""
from alembic import op

from migrations.baseline_tables import TABLES

revision = "0001_baseline"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    for create in TABLES.values():
        create()


def downgrade() -> None:
    for name in reversed(TABLES):
        op.drop_table(name)
