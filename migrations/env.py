"""Alembic environment. The app hands over its own connection (``infra/db/migrate.py``); on the command
line the address comes from ``DATABASE_URL``, the same variable the app reads."""
import os

from alembic import context
from sqlalchemy import create_engine, pool

import infra.db.models  # noqa: F401 — registers every table
from infra.db.base import Base

config = context.config


def _run(connection) -> None:
    context.configure(connection=connection, target_metadata=Base.metadata, render_as_batch=True, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


handed_over = config.attributes.get("connection")
if handed_over is not None:
    _run(handed_over)
else:
    url = os.environ.get("DATABASE_URL") or config.get_main_option("sqlalchemy.url")
    with create_engine(url, poolclass=pool.NullPool).connect() as connection:
        _run(connection)
        connection.commit()
