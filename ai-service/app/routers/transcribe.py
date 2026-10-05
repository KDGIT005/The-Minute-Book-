"""
/v1/transcribe router — Whisper ASR via Groq.
Accepts multipart audio file; returns language, duration, segments.
Phase 6: used when AI_BACKEND=python in Spring.
"""

from __future__ import annotations

import time

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.core.logging import get_logger
from app.core.security import verify_internal_secret
from app.schemas.pipeline import TranscribeResponse
from app.services.pipeline.asr import transcribe_audio

log = get_logger(__name__)
router = APIRouter(prefix="/v1", tags=["Pipeline"], dependencies=[Depends(verify_internal_secret)])


@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe(
    file: UploadFile = File(...),
    title: str = Form(default=""),
) -> TranscribeResponse:
    """
    Transcribe audio using Groq Whisper large-v3-turbo.
    Returns timestamped segments.
    """
    t0 = time.monotonic()
    log.info("Transcribe request: filename=%s, title_len=%d", file.filename, len(title))

    audio_bytes = await file.read()
    if not audio_bytes:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Empty audio file.")

    try:
        result = transcribe_audio(audio_bytes, filename=file.filename or "audio.mp3", title=title)
    except RuntimeError as e:
        log.error("Transcription failed: %s", e)
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Transcription failed.")

    elapsed = time.monotonic() - t0
    log.info("Transcribed: segments=%d, duration=%ds, elapsed=%.2fs", len(result.segments), result.duration_seconds, elapsed)
    return result
