"""Vector store protocol and shared data types."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Protocol, runtime_checkable


@dataclass
class ChunkRecord:
    """A prepared chunk ready to insert into the vector store."""
    chunk_index: int
    text: str
    start_seconds: float
    end_seconds: float
    meeting_title: str
    meeting_date: str       # ISO-8601 string; stored as DATETIME in DB
    embedding: list[float]


@dataclass
class SearchFilters:
    meeting_ids: Optional[list[str]] = None
    date_from: Optional[str] = None   # ISO-8601
    date_to: Optional[str] = None     # ISO-8601


@dataclass
class ScoredChunk:
    meeting_id: str
    chunk_index: int
    text: str
    start_seconds: float
    end_seconds: float
    meeting_title: str
    meeting_date: str
    similarity: float       # 1 - cosine_distance, higher = more similar


@runtime_checkable
class VectorStore(Protocol):
    def ensure_schema(self) -> None:
        """Create the meeting_chunks table if it doesn't exist."""
        ...

    def replace_meeting_chunks(
        self, meeting_id: str, chunks: list[ChunkRecord]
    ) -> int:
        """
        Idempotent: delete existing chunks for this meeting, then insert new ones.
        Returns the number of chunks inserted.
        """
        ...

    def delete_meeting(self, meeting_id: str) -> int:
        """Delete all chunks for a meeting. Returns count deleted."""
        ...

    def search(
        self,
        query_vec: list[float],
        top_k: int,
        filters: SearchFilters,
    ) -> list[ScoredChunk]:
        """Return top_k scored chunks, ordered by similarity descending."""
        ...


def get_vector_store(embedding_dim: int) -> VectorStore:
    """Factory: return configured vector store implementation."""
    from app.core.config import get_settings
    settings = get_settings()
    backend = settings.vector_backend.lower()

    if backend == "tidb":
        from app.services.vectorstore.tidb import TiDBVectorStore
        return TiDBVectorStore(embedding_dim=embedding_dim)
    elif backend == "mysql_numpy":
        from app.services.vectorstore.mysql_numpy import MySQLNumpyVectorStore
        return MySQLNumpyVectorStore(embedding_dim=embedding_dim)
    else:
        raise ValueError(f"Unknown VECTOR_BACKEND: {backend!r}")
