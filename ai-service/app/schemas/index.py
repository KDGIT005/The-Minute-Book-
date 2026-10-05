"""Pydantic schemas for /v1/index endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class SegmentIn(BaseModel):
    """A single Whisper transcript segment."""
    start: float
    end: float
    text: str
    speaker: Optional[str] = None


class IndexRequest(BaseModel):
    """Payload sent by Spring Boot to index a meeting."""
    meeting_id: str = Field(..., description="CHAR(36) UUID matching meetings.id")
    title: str = Field(..., min_length=1, max_length=500)
    meeting_date: str = Field(..., description="ISO-8601 datetime string")
    segments: list[SegmentIn] = Field(..., min_length=1)


class IndexResponse(BaseModel):
    meeting_id: str
    chunks_indexed: int
    embedding_dim: int


class DeleteIndexResponse(BaseModel):
    meeting_id: str
    chunks_deleted: int
