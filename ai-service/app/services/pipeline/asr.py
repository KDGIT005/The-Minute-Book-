"""
Whisper ASR via Groq API.
Port of the Java TranscriptionService — same model, same options.
"""

from __future__ import annotations

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger
from app.schemas.pipeline import TranscribeResponse

log = get_logger(__name__)

_GROQ_TRANSCRIBE_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
_ASR_MODEL = "whisper-large-v3-turbo"


def transcribe_audio(audio_bytes: bytes, filename: str, title: str = "") -> TranscribeResponse:
    """
    Transcribe audio bytes using Groq Whisper large-v3-turbo.
    Returns timestamped segments matching the Java TranscriptionService shape.
    """
    settings = get_settings()
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is not configured.")

    files = {"file": (filename, audio_bytes, "audio/mpeg")}
    data = {
        "model": _ASR_MODEL,
        "response_format": "verbose_json",
        "timestamp_granularities[]": "segment",
    }
    if title:
        data["prompt"] = title

    headers = {"Authorization": f"Bearer {settings.groq_api_key}"}

    log.info("Calling Groq Whisper: filename=%s, title=%s", filename, title or "(none)")
    with httpx.Client(timeout=300.0) as client:
        resp = client.post(_GROQ_TRANSCRIBE_URL, headers=headers, files=files, data=data)

    if resp.status_code != 200:
        raise RuntimeError(f"Groq Whisper API returned {resp.status_code}")

    body = resp.json()
    duration = int(body.get("duration", 0))
    language = body.get("language")

    segments_raw = body.get("segments", [])
    segments = []
    for seg in segments_raw:
        segments.append({
            "start": seg.get("start", 0.0),
            "end": seg.get("end", 0.0),
            "text": seg.get("text", "").strip(),
            "speaker": "Speaker",  # No diarization (matches Java MVP)
        })

    log.info("Transcription complete: segments=%d, duration=%ds, language=%s", len(segments), duration, language)
    return TranscribeResponse(language=language, duration_seconds=duration, segments=segments)
