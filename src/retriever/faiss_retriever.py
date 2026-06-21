from __future__ import annotations

from pathlib import Path

from src.config.settings import get_settings
from src.retriever.vector_store import SearchResult, build_vector_store, search_vector_store


class FaissRetriever:
    """FAISS-ready retriever facade backed by a local vector-store file.

    The default implementation uses deterministic hashed vectors so the project
    can build a RAG index without downloading embedding models. Replace this
    facade with FAISS embeddings when production embeddings are available.
    """

    def __init__(self, vector_store_path: Path | None = None) -> None:
        settings = get_settings()
        self.vector_store_path = vector_store_path or settings.vector_store_path

    def build(self) -> int:
        settings = get_settings()
        return len(build_vector_store(settings.knowledge_base_path, self.vector_store_path))

    def retrieve(self, query: str, top_k: int = 4) -> list[SearchResult]:
        return search_vector_store(self.vector_store_path, query, top_k=top_k)

