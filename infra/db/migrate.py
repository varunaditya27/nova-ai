"""Bring the database to the current schema at startup.

The app used to call ``create_all`` on boot, which adds missing tables and silently ignores missing
columns, so an older database failed later, inside a turn."""
from __future__ import annotations

from pathlib import Path

import sqlalchemy as sa
from alembic import command
from alembic.config import Config

_ROOT = Path(__file__).resolve().parents[2]
_BASELINE = "0001_baseline"


def migrate(engine) -> None:
    config = Config()
    config.set_main_option("script_location", str(_ROOT / "migrations"))
    config.set_main_option("path_separator", "os")
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        tables = set(sa.inspect(connection).get_table_names())
        if "conversation_message" in tables and "alembic_version" not in tables:
            command.stamp(config, _BASELINE)            # made by create_all: 0002 fills in what it lacks
        command.upgrade(config, "head")
