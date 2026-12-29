"""One text, one embedding call: a turn compares its message with goals, facts and memories, and each
comparison used to embed it again."""
from __future__ import annotations

from functools import lru_cache

from backend.layer2_memory.embedding import cosine_similarity


class CachedEmbedder:
    def __init__(self, client, size: int = 512) -> None:
        self._embed = lru_cache(maxsize=size)(lambda text: tuple(client.embed([text])[0]))

    def embed(self, text: str) -> list[float]:
        return list(self._embed((text or "").strip()))

    def similarity(self, a: str, b: str) -> float:
        return cosine_similarity(self.embed(a), self.embed(b))
