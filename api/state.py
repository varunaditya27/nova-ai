"""Composition root: build the running app.

Every external backend can be injected, so tests run the whole app against in-memory SQLite and
scripted model clients with no network."""
from __future__ import annotations

import logging
from functools import partial
from typing import Optional

from api import writers
from api.app_state import AppState
from api.backends import build_stt_backend, build_voice_backend
from api.post_turn import PostTurnRunner
from api.steps import build_steps
from api.steps.tools import build_tool_manager
from backend.layer2_memory import default_identity_beliefs
from backend.pipeline import ConversationOrchestrator
from config import load_config
from infra.db import make_engine, make_session_factory
from infra.db.migrate import migrate

logger = logging.getLogger("nova.api")

__all__ = ["AppState", "build_app_state"]


def connect_vector_store(config: dict):
    """Chroma, or None when it is not there: recall then compares every memory, which is only slower."""
    from infra.vector_store import ChromaVectorStore
    try:
        return ChromaVectorStore(config["system"]["chroma_host"], config["system"]["chroma_port"])
    except Exception as exc:
        logger.warning("vector store unreachable (%s); recall scans every memory until it is back", exc)
        return None


def build_app_state(config: Optional[dict] = None, *, llm_clients=None, engine=None,
                    vector_store=None) -> AppState:
    config = config or load_config("layer1.yaml", "local.yaml")
    if llm_clients is None:
        from infra.llm import build_llm_clients
        llm_clients = build_llm_clients(config)
    if engine is None:
        engine = make_engine(config["system"]["database_url"])
        migrate(engine)
    app = AppState(config=config, llm_clients=llm_clients, engine=engine,
                   session_factory=make_session_factory(engine),
                   vector_store=vector_store or connect_vector_store(config),
                   default_user_id=config["system"]["default_user_id"],
                   voice_backend=build_voice_backend(config), stt_backend=build_stt_backend(config))
    if not app.memories.identity_beliefs():
        for belief in default_identity_beliefs():
            app.memories.save_identity(belief)
    app.tool_manager = build_tool_manager(app)
    app.post_turn = PostTurnRunner(partial(writers.reflect, app),
                                   background=app.setting("system", "post_turn_background", False))
    app.orchestrator = ConversationOrchestrator(build_steps(app, partial(writers.record, app)))
    return app
