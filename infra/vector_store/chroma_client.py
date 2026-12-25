"""ChromaDB over HTTP. It holds vectors and ids only: the words live in Postgres, so forgetting has
one place to reach."""
from __future__ import annotations

from typing import Optional

import chromadb

_NAMES = {"episodic": "episodic_memory"}


class ChromaVectorStore:
    def __init__(self, host: str, port: int) -> None:
        self._client = chromadb.HttpClient(host=host, port=int(port))

    def _collection(self, name: str):
        return self._client.get_or_create_collection(name=_NAMES[name], metadata={"hnsw:space": "cosine"})

    def upsert(self, collection: str, ids: list[str], embeddings: list[list[float]],
               metadatas: Optional[list[dict]] = None) -> None:
        self._collection(collection).upsert(ids=ids, embeddings=embeddings, metadatas=metadatas)

    def query(self, collection: str, embedding: list[float], n_results: int, where: Optional[dict] = None) -> list[str]:
        """The ids nearest to ``embedding``, nearest first."""
        found = self._collection(collection).query(query_embeddings=[embedding], n_results=n_results, where=where)
        return found["ids"][0]

    def delete(self, collection: str, ids: list[str]) -> None:
        self._collection(collection).delete(ids=ids)

    def count(self, collection: str) -> int:
        return self._collection(collection).count()
