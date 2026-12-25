"""Vector search over memories (ChromaDB). Optional: without it recall compares every memory."""
from infra.vector_store.chroma_client import ChromaVectorStore

__all__ = ["ChromaVectorStore"]
