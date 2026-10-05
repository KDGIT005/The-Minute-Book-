"""Pydantic schemas for /v1/ask endpoint."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)
    top_k: int = Field(default=5, ge=1, le=10)
    meeting_ids: Optional[list[str]] = None   # None = all meetings
    date_from: Optional[str] = None            # ISO-8601
    date_to: Optional[str] = None              # ISO-8601


class CitationOut(BaseModel):
    index: int
    meeting_id: str
    meeting_title: str
    meeting_date: str
    start_seconds: float
    end_seconds: float
    snippet: str
    similarity: float


class AskResponse(BaseModel):
    found: bool
    answer: str
    citations: list[CitationOut]
