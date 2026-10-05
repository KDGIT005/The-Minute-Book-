"""
/v1/index router — index and delete meeting chunks.

POST /v1/index          — idempotent: deletes existing chunks and re-indexes
DELETE /v1/index/{id}   — remove all chunks for a meeting
"""

from __future__ import annotations

import time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.logging import get_logger
from app.core.security import verify_internal_secret
from app.schemas.index import DeleteIndexResponse, IndexRequest, IndexResponse
from app.services.chunker import Segment, chunk_segments
from app.services.embeddings.base import get_embedding_provider
from app.services.vectorstore.base import ChunkRecord, get_vector_store

log = get_logger(__name__)
router = APIRouter(prefix="/v1", tags=["Index"], dependencies=[Depends(verify_internal_secret)])


@router.post("/index", response_model=IndexResponse)
def index_meeting(req: IndexRequest) -> IndexResponse:
    """
    Chunk, embed, and store the meeting's transcript segments.
    Idempotent: existing chunks for this meeting are replaced atomically.
    """
    t0 = time.monotonic()
    log.info("Indexing meeting=%s, segments=%d", req.meeting_id, len(req.segments))

    embedder = get_embedding_provider()
    store = get_vector_store(embedder.dim)

    # Convert to internal Segment type
    segments = [
        Segment(start=s.start, end=s.end, text=s.text, speaker=s.speaker)
        for s in req.segments
    ]

    chunks = chunk_segments(segments)
    if not chunks:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No chunks produced from the provided segments.",
        )

    # Build context-enriched texts for embedding
    context_texts = [
        f"Meeting: {req.title} ({req.meeting_date[:10]})\n{c.text}"
        for c in chunks
    ]

    embeddings = embedder.embed_documents(context_texts)
    if len(embeddings) != len(chunks):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Embedding provider returned unexpected number of vectors.",
        )

    chunk_records = [
        ChunkRecord(
            chunk_index=i,
            text=chunks[i].text,
            start_seconds=chunks[i].start_seconds,
            end_seconds=chunks[i].end_seconds,
            meeting_title=req.title,
            meeting_date=req.meeting_date,
            embedding=embeddings[i],
        )
        for i in range(len(chunks))
    ]

    inserted = store.replace_meeting_chunks(req.meeting_id, chunk_records)
    elapsed = time.monotonic() - t0
    log.info("Indexed meeting=%s: %d chunks in %.2fs", req.meeting_id, inserted, elapsed)

    return IndexResponse(
        meeting_id=req.meeting_id,
        chunks_indexed=inserted,
        embedding_dim=embedder.dim,
    )


@router.delete("/index/{meeting_id}", response_model=DeleteIndexResponse)
def delete_meeting_index(meeting_id: str) -> DeleteIndexResponse:
    """Remove all chunks for a meeting from the vector store."""
    embedder = get_embedding_provider()
    store = get_vector_store(embedder.dim)
    deleted = store.delete_meeting(meeting_id)
    log.info("Deleted %d chunks for meeting=%s", deleted, meeting_id)
    return DeleteIndexResponse(meeting_id=meeting_id, chunks_deleted=deleted)
