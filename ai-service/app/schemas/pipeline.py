"""Pydantic schemas for /v1/transcribe and /v1/summarize endpoints."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


# ── Transcription ─────────────────────────────────────────────────────────────

class TranscribeResponse(BaseModel):
    language: Optional[str]
    duration_seconds: int
    segments: list[dict]  # [{start, end, text}]


# ── Summarization ─────────────────────────────────────────────────────────────

class SummarizeRequest(BaseModel):
    segments: list[dict] = Field(..., min_length=1)  # [{start, end, text, speaker?}]
    title: Optional[str] = None


class DecisionOut(BaseModel):
    decision: str
    context: Optional[str] = None
    source_timestamp: Optional[float] = None


class ActionItemOut(BaseModel):
    task: str
    owner: Optional[str] = None
    deadline: Optional[str] = None
    priority: str = "medium"
    source_timestamp: Optional[float] = None


class ChapterOut(BaseModel):
    title: str
    start_timestamp: float


class SummarizeResponse(BaseModel):
    summary_markdown: str
    decisions: list[DecisionOut]
    action_items: list[ActionItemOut]
    chapters: list[ChapterOut]
