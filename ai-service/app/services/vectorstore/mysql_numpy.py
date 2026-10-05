"""
MySQL + NumPy vector store for LOCAL DEVELOPMENT AND CI ONLY.

Plain MySQL 8 has no VECTOR type. This implementation stores embeddings as
LONGBLOB (raw float32 bytes), loads filtered candidate rows into memory,
and computes cosine similarity with NumPy.

DO NOT use in production. At scale this becomes slow and RAM-heavy.
Use VECTOR_BACKEND=tidb in production (TiDB Cloud has native vector support).
"""

from __future__ import annotations

import struct
from datetime import datetime
from typing import Optional

import numpy as np
from sqlalchemy import text

from app.core.logging import get_logger
from app.db import get_raw_engine
from app.services.vectorstore.base import ChunkRecord, SearchFilters, ScoredChunk

log = get_logger(__name__)


def _vec_to_blob(vec: list[float]) -> bytes:
    return struct.pack(f"{len(vec)}f", *vec)


def _blob_to_vec(blob: bytes, dim: int) -> np.ndarray:
    return np.array(struct.unpack(f"{dim}f", blob), dtype=np.float32)


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a < 1e-9 or norm_b < 1e-9:
        return 0.0
    return float(np.dot(a, b) / (norm_a * norm_b))


def _iso_to_dt(iso: str | None) -> datetime | None:
    if not iso:
        return None
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None


class MySQLNumpyVectorStore:
    """
    LOCAL / CI ONLY. Stores embeddings as LONGBLOB; computes cosine similarity in Python.
    """

    def __init__(self, embedding_dim: int):
        self._dim = embedding_dim

    def ensure_schema(self) -> None:
        engine = get_raw_engine()
        create_sql = """
        CREATE TABLE IF NOT EXISTS meeting_chunks (
            id            BIGINT AUTO_INCREMENT PRIMARY KEY,
            meeting_id    CHAR(36)     NOT NULL,
            chunk_index   INT          NOT NULL,
            text          TEXT         NOT NULL,
            start_seconds DOUBLE       NOT NULL,
            end_seconds   DOUBLE       NOT NULL,
            meeting_title VARCHAR(255) NOT NULL,
            meeting_date  DATETIME     NOT NULL,
            embedding     LONGBLOB     NOT NULL,
            created_at    TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY uq_meeting_chunk (meeting_id, chunk_index),
            KEY idx_mc_meeting (meeting_id),
            KEY idx_mc_date    (meeting_date)
        )
        """
        with engine.connect() as conn:
            conn.execute(text(create_sql))
            conn.commit()
        log.info("MySQL schema ensured for meeting_chunks (dim=%d, LOCAL mode)", self._dim)

    def replace_meeting_chunks(self, meeting_id: str, chunks: list[ChunkRecord]) -> int:
        engine = get_raw_engine()
        with engine.begin() as conn:
            conn.execute(
                text("DELETE FROM meeting_chunks WHERE meeting_id = :mid"),
                {"mid": meeting_id},
            )
            for c in chunks:
                blob = _vec_to_blob(c.embedding)
                conn.execute(text("""
                    INSERT INTO meeting_chunks
                        (meeting_id, chunk_index, text, start_seconds, end_seconds,
                         meeting_title, meeting_date, embedding)
                    VALUES
                        (:mid, :cidx, :txt, :start, :end, :title, :mdate, :emb)
                """), {
                    "mid": meeting_id,
                    "cidx": c.chunk_index,
                    "txt": c.text,
                    "start": c.start_seconds,
                    "end": c.end_seconds,
                    "title": c.meeting_title[:255],
                    "mdate": _iso_to_dt(c.meeting_date),
                    "emb": blob,
                })
        log.info("Indexed %d chunks for meeting %s (MySQL/NumPy)", len(chunks), meeting_id)
        return len(chunks)

    def delete_meeting(self, meeting_id: str) -> int:
        engine = get_raw_engine()
        with engine.begin() as conn:
            result = conn.execute(
                text("DELETE FROM meeting_chunks WHERE meeting_id = :mid"),
                {"mid": meeting_id},
            )
            deleted = result.rowcount
        log.info("Deleted %d chunks for meeting %s (MySQL/NumPy)", deleted, meeting_id)
        return deleted

    def search(
        self,
        query_vec: list[float],
        top_k: int,
        filters: SearchFilters,
    ) -> list[ScoredChunk]:
        engine = get_raw_engine()
        q = np.array(query_vec, dtype=np.float32)

        where_clauses: list[str] = []
        params: dict = {}

        if filters.meeting_ids:
            placeholders = ", ".join(f":mid{i}" for i in range(len(filters.meeting_ids)))
            where_clauses.append(f"meeting_id IN ({placeholders})")
            for i, mid in enumerate(filters.meeting_ids):
                params[f"mid{i}"] = mid

        if filters.date_from:
            where_clauses.append("meeting_date >= :date_from")
            params["date_from"] = _iso_to_dt(filters.date_from)

        if filters.date_to:
            where_clauses.append("meeting_date <= :date_to")
            params["date_to"] = _iso_to_dt(filters.date_to)

        where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""
        sql = f"""
            SELECT meeting_id, chunk_index, text, start_seconds, end_seconds,
                   meeting_title, meeting_date, embedding
            FROM meeting_chunks
            {where_sql}
        """

        with engine.connect() as conn:
            rows = conn.execute(text(sql), params).fetchall()

        if not rows:
            return []

        scored: list[tuple[float, ScoredChunk]] = []
        for row in rows:
            blob = bytes(row.embedding)
            if len(blob) != self._dim * 4:
                log.warning("Embedding blob wrong size for chunk %s/%s, skipping", row.meeting_id, row.chunk_index)
                continue
            vec = _blob_to_vec(blob, self._dim)
            sim = _cosine_similarity(q, vec)
            scored.append((sim, ScoredChunk(
                meeting_id=row.meeting_id,
                chunk_index=row.chunk_index,
                text=row.text,
                start_seconds=float(row.start_seconds),
                end_seconds=float(row.end_seconds),
                meeting_title=row.meeting_title,
                meeting_date=str(row.meeting_date),
                similarity=sim,
            )))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [s for _, s in scored[:top_k]]
