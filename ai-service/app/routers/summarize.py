"""
/v1/summarize router — 4-stage LLaMA chain via Groq.
Phase 6: used when AI_BACKEND=python in Spring.
"""

from __future__ import annotations

import time

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.logging import get_logger
from app.core.security import verify_internal_secret
from app.schemas.pipeline import SummarizeRequest, SummarizeResponse
from app.services.pipeline.summarize import run_summarize_pipeline

log = get_logger(__name__)
router = APIRouter(prefix="/v1", tags=["Pipeline"], dependencies=[Depends(verify_internal_secret)])


@router.post("/summarize", response_model=SummarizeResponse)
def summarize(req: SummarizeRequest) -> SummarizeResponse:
    """
    Run the 4-stage LLaMA summarization chain (A→B→C→D).
    Returns the same shape as the Java SummarizationService.
    """
    t0 = time.monotonic()
    log.info("Summarize request: segments=%d, title=%s", len(req.segments), req.title)

    try:
        result = run_summarize_pipeline(req.segments, title=req.title)
    except RuntimeError as e:
        log.error("Summarization failed: %s", e)
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Summarization failed.")

    elapsed = time.monotonic() - t0
    log.info("Summarized: decisions=%d, action_items=%d, chapters=%d, elapsed=%.2fs",
             len(result.decisions), len(result.action_items), len(result.chapters), elapsed)
    return result
