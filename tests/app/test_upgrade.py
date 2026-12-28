"""A database left by an older Nova opens with what was in it."""
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy.pool import StaticPool

from infra.db.migrate import migrate
from migrations.baseline_tables import TABLES


def test_an_old_database_keeps_its_rows_and_moves_retired_statuses():
    engine = sa.create_engine("sqlite+pysqlite://", poolclass=StaticPool)
    with engine.begin() as c:                       # as create_all left it: the old tables, no version stamp
        with Operations.context(MigrationContext.configure(c)):
            for create in TABLES.values():
                create()
        meta = sa.MetaData()
        meta.reflect(c)
        now = datetime.now(UTC)
        c.execute(meta.tables["conversation_message"].insert().values(
            message_id="m1", session_key="s", role="user", content="hello", bookmarked=False, is_milestone=False,
            payload={}, user_id="local-user", created_at=now))
        c.execute(meta.tables["goal"].insert().values(
            goal_id="g1", status="archived", payload={"status": "archived"}, user_id="local-user", created_at=now))

    migrate(engine)

    with engine.connect() as c:
        assert c.execute(sa.text("select content from conversation_message")).scalar() == "hello"
        assert c.execute(sa.text("select status from goal")).scalar() == "paused"
