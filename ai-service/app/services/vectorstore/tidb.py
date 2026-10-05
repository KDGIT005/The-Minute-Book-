"""
TiDB Cloud vector store.
Uses TiDB's native VECTOR type and VEC_COSINE_DISTANCE for KNN search.

Notes (verified against TiDB Cloud docs, Oct 2025):
- Column type: VECTOR(dim)
- Query: ORDER BY VEC_COSINE_DISTANCE(embedding, cast(:q as VECTOR(dim))) LIMIT :k
- Bind the query vector as a JSON-array string: '[0.1, 0.2, ...]'
- similarity = 1 - cosine_distance (VEC_COSINE_DISTANCE returns 0.0 = identical)
- HNSW index behind ENABLE_VECTOR_INDEX env flag (default off); when a WHERE
  filter is applied, the index can't be used anyway — full scan is fine at this scale.
- meeting_id is CHAR(36) to match Spring meetings table PK.
"""

from __future__ import annotations

import json
from datetime import datetime

from sqlalchemy import text

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db import get_raw_engine
from app.services.vectorstore.base import ChunkRecord, SearchFilters, ScoredChunk

log = get_logger(__name__)


def _iso_to_dt(iso: str | None) -> datetime | None:
    if not iso:
        return None
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None


class TiDBVectorStore:
    def __init__(self, embedding_dim: int):
        self._dim = embedding_dim

    def ensure_schema(self) -> None:
        settings = get_settings()
        engine = get_raw_engine()

        create_sql = f"""
        CREATE TABLE IF NOT EXISTS meeting_chunks (
            id            BIGINT AUTO_INCREMENT PRIMARY KEY,
            meeting_id    CHAR(36)       NOT NULL,
            chunk_index   INT            NOT NULL,
            text          TEXT           NOT NULL,
            start_seconds DOUBLE         NOT NULL,
            end_seconds   DOUBLE         NOT NULL,
            meeting_title VARCHAR(255)   NOT NULL,
            meeting_date  DATETIME       NOT NULL,
            embedding     VECTOR({self._dim}) NOT NULL,
            created_at    TIMESTAMP      DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY uq_meeting_chunk (meeting_id, chunk_index),
            KEY idx_mc_meeting (meeting_id),
            KEY idx_mc_date    (meeting_date)
        )
        """

        with engine.connect() as conn:
            conn.execute(text(create_sql))
            conn.commit()

        if settings.enable_vector_index:
            hnsw_sql = f"""
            ALTER TABLE meeting_chunks
            ADD VECTOR INDEX idx_mc_embedding ((VEC_COSINE_DISTANCE(embedding)))
            """
            try:
                with engine.connect() as conn:
                    conn.execute(text(hnsw_sql))
                    conn.commit()
                log.info("HNSW vector index created on meeting_chunks.embedding")
            except Exception as e:
                log.warning("HNSW index already exists or couldn't be created: %s", e)

        log.info("TiDB schema ensured for meeting_chunks (dim=%d)", self._dim)

    def replace_meeting_chunks(self, meeting_id: str, chunks: list[ChunkRecord]) -> int:
        engine = get_raw_engine()
        with engine.begin() as conn:
            conn.execute(text("DELETE FROM meeting_chunks WHERE meeting_id = :mid"), {"mid": meeting_id})

            for c in chunks:
                vec_str = json.dumps(c.embedding)
                conn.execute(text("""
                    INSERT INTO meeting_chunks
                        (meeting_id, chunk_index, text, start_seconds, end_seconds,
                         meeting_title, meeting_date, embedding)
                    VALUES
                        (:mid, :cidx, :txt, :start, :end,
                         :title, :mdate, CAST(:vec AS VECTOR))
                """), {
                    "mid": meeting_id,
                    "cidx": c.chunk_index,
                    "txt": c.text,
                    "start": c.start_seconds,
                    "end": c.end_seconds,
                    "title": c.meeting_title[:255],
                    "mdate": _iso_to_dt(c.meeting_date),
                    "vec": vec_str,
                })

        log.info("Indexed %d chunks for meeting %s (TiDB)", len(chunks), meeting_id)
        return len(chunks)

    def delete_meeting(self, meeting_id: str) -> int:
        engine = get_raw_engine()
        with engine.begin() as conn:
            result = conn.execute(
                text("DELETE FROM meeting_chunks WHERE meeting_id = :mid"),
                {"mid": meeting_id},
            )
            deleted = result.rowcount
        log.info("Deleted %d chunks for meeting %s (TiDB)", deleted, meeting_id)
        return deleted

    def search(
        self,
        query_vec: list[float],
        top_k: int,
        filters: SearchFilters,
    ) -> list[ScoredChunk]:
        engine = get_raw_engine()
        vec_str = json.dumps(query_vec)

        where_clauses = []
        params: dict = {"vec": vec_str, "k": top_k}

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
        dim = self._dim

        sql = f"""
            SELECT
                meeting_id, chunk_index, text, start_seconds, end_seconds,
                meeting_title, meeting_date,
                (1 - VEC_COSINE_DISTANCE(embedding, CAST(:vec AS VECTOR({dim})))) AS similarity
            FROM meeting_chunks
            {where_sql}
            ORDER BY VEC_COSINE_DISTANCE(embedding, CAST(:vec AS VECTOR({dim}))) ASC
            LIMIT :k
        """

        with engine.connect() as conn:
            rows = conn.execute(text(sql), params).fetchall()

        return [
            ScoredChunk(
                meeting_id=row.meeting_id,
                chunk_index=row.chunk_index,
                text=row.text,
                start_seconds=float(row.start_seconds),
                end_seconds=float(row.end_seconds),
                meeting_title=row.meeting_title,
                meeting_date=str(row.meeting_date),
                similarity=float(row.similarity),
            )
            for row in rows
        ]
