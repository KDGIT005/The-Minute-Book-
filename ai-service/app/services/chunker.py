"""
Transcript chunker for RAG indexing.

Groups consecutive Whisper segments into chunks of roughly 800-1000 characters
(configurable) with one-segment overlap between consecutive chunks.
Never splits inside a segment; over-long segments become their own chunk
(split at sentence boundaries if > MAX_CHARS).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Sequence


MAX_CHARS: int = 1000       # target chunk size (characters)
SPLIT_THRESHOLD: int = 1500  # split a single segment above this size


@dataclass
class Segment:
    start: float
    end: float
    text: str
    speaker: str | None = None


@dataclass
class Chunk:
    text: str
    start_seconds: float
    end_seconds: float


def _split_sentence(text: str, max_chars: int) -> list[str]:
    """Split a long text at sentence boundaries, returning pieces <= max_chars."""
    # Sentence boundary: ., !, ?, or ; followed by space/end
    sentences = re.split(r'(?<=[.!?;])\s+', text)
    parts: list[str] = []
    current = ""
    for sent in sentences:
        if len(current) + len(sent) + 1 <= max_chars:
            current = (current + " " + sent).strip() if current else sent
        else:
            if current:
                parts.append(current)
            # If a single sentence exceeds max_chars, add it as-is
            current = sent
    if current:
        parts.append(current)
    return parts or [text]


def chunk_segments(
    segments: Sequence[Segment],
    max_chars: int = MAX_CHARS,
    split_threshold: int = SPLIT_THRESHOLD,
) -> list[Chunk]:
    """
    Group segments into chunks for embedding.

    Strategy:
    1. Accumulate consecutive segments until total text would exceed max_chars.
    2. Include the last segment from the previous chunk as overlap (1-segment overlap).
    3. If a single segment exceeds split_threshold, split it at sentence boundaries.
    """
    if not segments:
        return []

    segs = list(segments)
    chunks: list[Chunk] = []

    i = 0
    while i < len(segs):
        current_segs: list[Segment] = []
        current_len = 0

        while i < len(segs):
            seg = segs[i]
            seg_text = seg.text.strip()

            # Handle single over-long segment
            if not current_segs and len(seg_text) > split_threshold:
                parts = _split_sentence(seg_text, max_chars)
                for part in parts:
                    chunks.append(Chunk(
                        text=part,
                        start_seconds=seg.start,
                        end_seconds=seg.end,
                    ))
                i += 1
                break

            if current_len + len(seg_text) + 1 > max_chars and current_segs:
                break  # flush current group

            current_segs.append(seg)
            current_len += len(seg_text) + 1
            i += 1

        if current_segs:
            combined = " ".join(s.text.strip() for s in current_segs)
            chunks.append(Chunk(
                text=combined,
                start_seconds=current_segs[0].start,
                end_seconds=current_segs[-1].end,
            ))

            # One-segment overlap: step back by 1 only if current chunk had multiple segments
            # so the last segment repeats in the next chunk, but always make forward progress.
            if len(current_segs) > 1 and i < len(segs):
                i -= 1

    return chunks
