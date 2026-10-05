"""
/v1/ask router — RAG question answering.
"""

from __future__ import annotations

import time

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.logging import get_logger
from app.core.security import verify_internal_secret
from app.schemas.ask import AskRequest, AskResponse
from app.services.rag import run_rag

log = get_logger(__name__)
router = APIRouter(prefix="/v1", tags=["Ask"], dependencies=[Depends(verify_internal_secret)])


@router.post("/ask", response_model=AskResponse)
def ask_question(req: AskRequest) -> AskResponse:
    """
    Answer a natural-language question over indexed meeting transcripts.
    Returns found=false (200) when no relevant content exists — no LLM call made.
    """
    t0 = time.monotonic()
    log.info("Ask request: question_len=%d, top_k=%d, meeting_ids=%s", len(req.question), req.top_k, req.meeting_ids)

    try:
        result = run_rag(req)
    except RuntimeError as e:
        log.error("RAG pipeline failed: %s", e)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The AI pipeline encountered an error. Please try again.",
        )

    elapsed = time.monotonic() - t0
    log.info("Ask complete: found=%s, citations=%d, elapsed=%.2fs", result.found, len(result.citations), elapsed)
    return result
