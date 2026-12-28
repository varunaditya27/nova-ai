"""The whole app with the real model and an empty database in memory."""
from __future__ import annotations

import logging
import tempfile
from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy.pool import StaticPool

from api.state import build_app_state
from config import load_config
from infra.db import init_db


def fresh():
    logging.disable(logging.WARNING)
    config = load_config("local.yaml", env=_local())
    config["system"].update(post_turn_background=False, data_dir=tempfile.mkdtemp())
    config["llm"]["ollama"]["timeout_seconds"] = 900              # a slow computer is slow, not wrong
    engine = sa.create_engine("sqlite+pysqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    init_db(engine)
    return build_app_state(config, engine=engine)


def _local() -> dict:
    """Ollama on this computer, unless the environment says otherwise."""
    import os
    return {"OLLAMA_BASE_URL": "http://127.0.0.1:11434", "CHROMA_HOST": "127.0.0.1", "CHROMA_PORT": "9", **os.environ}


def say(app, message: str, when: datetime, sitting: str = "s1"):
    now = when.astimezone(timezone.utc)          # as the app passes it; SQLite drops the zone, so a local time reads as UTC
    return app.orchestrator.run_turn(app.default_user_id, message, now=now, session_id=sitting)
