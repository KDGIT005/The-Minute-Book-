"""
Tests for the transcript chunker.
Covers: empty input, single segment, overlap, long segment splitting, timestamps.
"""

import pytest
from app.services.chunker import Segment, chunk_segments, MAX_CHARS, SPLIT_THRESHOLD


def test_empty_input():
    assert chunk_segments([]) == []


def test_single_short_segment():
    segs = [Segment(start=0.0, end=5.0, text="Hello world")]
    chunks = chunk_segments(segs)
    assert len(chunks) == 1
    assert chunks[0].text == "Hello world"
    assert chunks[0].start_seconds == 0.0
    assert chunks[0].end_seconds == 5.0


def test_single_long_segment_splits():
    long_text = "This is a sentence. " * 100  # ~2000 chars
    segs = [Segment(start=0.0, end=60.0, text=long_text)]
    chunks = chunk_segments(segs, split_threshold=100)
    assert len(chunks) > 1
    for c in chunks:
        assert c.start_seconds == 0.0
        assert c.end_seconds == 60.0


def test_overlap_between_chunks():
    """The last segment of chunk N should also appear in chunk N+1."""
    # Create many short segments that will force multiple chunks
    segs = [Segment(start=float(i), end=float(i+1), text=f"Segment {i} text here padding.") for i in range(60)]
    chunks = chunk_segments(segs, max_chars=300)
    # There must be multiple chunks
    assert len(chunks) >= 2
    # The text sets should have some overlap (last text of chunk 0 in chunk 1)
    last_text_chunk0 = chunks[0].text.split()[-3:]  # last few words
    chunk1_text = chunks[1].text
    assert any(w in chunk1_text for w in last_text_chunk0), "Expected one-segment overlap between consecutive chunks"


def test_timestamps_preserved():
    segs = [
        Segment(start=0.0, end=5.0, text="First segment."),
        Segment(start=5.0, end=10.0, text="Second segment."),
        Segment(start=10.0, end=15.0, text="Third segment."),
    ]
    chunks = chunk_segments(segs)
    # All three fit in one chunk
    assert len(chunks) == 1
    assert chunks[0].start_seconds == 0.0
    assert chunks[0].end_seconds == 15.0


def test_multi_chunk_timestamps():
    """start_seconds and end_seconds must reflect the actual segments in each chunk."""
    # Each segment is ~280 chars — 4 of them exceed max_chars=300
    segs = [Segment(start=float(i * 10), end=float(i * 10 + 9), text=("x " * 140).strip()) for i in range(4)]
    chunks = chunk_segments(segs, max_chars=300)
    assert chunks[0].start_seconds == 0.0
    # Last chunk ends at the last segment's end
    assert chunks[-1].end_seconds == 39.0


def test_text_content_in_chunks():
    segs = [Segment(start=0.0, end=1.0, text="Alpha"), Segment(start=1.0, end=2.0, text="Beta")]
    chunks = chunk_segments(segs)
    assert "Alpha" in chunks[0].text
    assert "Beta" in chunks[0].text
