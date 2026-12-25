"""Keep the vector index complete: Chroma that was down at the start, a fresh volume, or an import."""
from __future__ import annotations

from api.indexing import rebuild
from api.state import connect_vector_store


def run(app) -> dict:
    if app.vector_store is None:
        app.vector_store = connect_vector_store(app.config)
    return {"connected": app.vector_store is not None, "indexed": rebuild(app)}
