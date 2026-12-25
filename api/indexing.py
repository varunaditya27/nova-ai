"""The vector index mirrors Postgres. It is an accelerator: losing it costs speed, never a memory."""
from __future__ import annotations

import logging

logger = logging.getLogger("nova.api")

_COLLECTION = "episodic"
_BATCH = 200


def index_episode(app, episode) -> None:
    if app.vector_store is None or not episode.embedding:
        return
    try:
        app.vector_store.upsert(_COLLECTION, ids=[str(episode.memory_id)], embeddings=[episode.embedding],
                                metadatas=[{"user_id": str(episode.user_id)}])
    except Exception:
        logger.exception("could not index a memory; recall will scan until the index is rebuilt")


def unindex(app, memory_ids) -> None:
    ids = [str(i) for i in memory_ids]
    if app.vector_store is None or not ids:
        return
    try:
        app.vector_store.delete(_COLLECTION, ids)
    except Exception:
        logger.exception("could not remove a memory from the index; it is already gone from the store")


def rebuild(app) -> int:
    """Index every episode the store has and the index lacks (a new Chroma volume, an import)."""
    episodes = [e for e in app.memories.candidate_memories(app.default_user_id) if e.embedding]
    if app.vector_store is None or app.vector_store.count(_COLLECTION) == len(episodes):
        return 0
    for start in range(0, len(episodes), _BATCH):
        batch = episodes[start:start + _BATCH]
        app.vector_store.upsert(_COLLECTION, ids=[str(e.memory_id) for e in batch],
                                embeddings=[e.embedding for e in batch],
                                metadatas=[{"user_id": str(e.user_id)} for e in batch])
    return len(episodes)
