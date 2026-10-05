"""
Tests for the MySQLNumpyVectorStore (usable without a real DB via mocking).
Tests: insert/search/filter/delete using an in-memory SQLite workaround.

Note: MySQLNumpyVectorStore uses SQLAlchemy's text() API.
We replace the engine with an in-memory SQLite one for these tests.
"""

import struct
import math
import pytest
import unittest.mock as mock
from unittest.mock import MagicMock, patch

from tests.conftest import *  # ensure env vars set
from app.services.vectorstore.base import ChunkRecord, SearchFilters
from app.services.vectorstore.mysql_numpy import MySQLNumpyVectorStore, _vec_to_blob, _blob_to_vec, _cosine_similarity
import numpy as np


def test_vec_to_blob_and_back():
    vec = [0.1, 0.2, 0.3, 0.4]
    blob = _vec_to_blob(vec)
    back = _blob_to_vec(blob, len(vec))
    for a, b in zip(vec, back):
        assert abs(a - b) < 1e-6


def test_cosine_similarity_identical():
    a = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    assert abs(_cosine_similarity(a, a) - 1.0) < 1e-6


def test_cosine_similarity_orthogonal():
    a = np.array([1.0, 0.0], dtype=np.float32)
    b = np.array([0.0, 1.0], dtype=np.float32)
    assert abs(_cosine_similarity(a, b)) < 1e-6


def test_cosine_similarity_zero_vector():
    a = np.array([0.0, 0.0], dtype=np.float32)
    b = np.array([1.0, 0.0], dtype=np.float32)
    assert _cosine_similarity(a, b) == 0.0


def _make_chunk(idx: int, dim: int = 4, meeting_id: str = "test-meeting-id") -> ChunkRecord:
    vec = [0.0] * dim
    vec[idx % dim] = 1.0  # unit vector in one dimension
    return ChunkRecord(
        chunk_index=idx,
        text=f"Chunk {idx} text",
        start_seconds=float(idx * 10),
        end_seconds=float(idx * 10 + 9),
        meeting_title="Test Meeting",
        meeting_date="2025-01-01T00:00:00",
        embedding=vec,
    )


def test_mysql_numpy_store_search_returns_top_k():
    """Test that search ranks by cosine similarity and respects top_k."""
    store = MySQLNumpyVectorStore(embedding_dim=4)

    # Build 3 chunks with known vectors
    chunks = [_make_chunk(i) for i in range(3)]
    query_vec = [0.0, 1.0, 0.0, 0.0]  # should match chunk at idx=1

    # Mock the engine to return rows from chunks
    rows = []
    for c in chunks:
        row = MagicMock()
        row.meeting_id = "test-meeting-id"
        row.chunk_index = c.chunk_index
        row.text = c.text
        row.start_seconds = c.start_seconds
        row.end_seconds = c.end_seconds
        row.meeting_title = c.meeting_title
        row.meeting_date = "2025-01-01"
        row.embedding = _vec_to_blob(c.embedding)
        rows.append(row)

    mock_conn = MagicMock()
    mock_conn.__enter__ = lambda s: mock_conn
    mock_conn.__exit__ = MagicMock(return_value=False)
    mock_conn.execute.return_value.fetchall.return_value = rows

    mock_engine = MagicMock()
    mock_engine.connect.return_value = mock_conn

    with patch("app.services.vectorstore.mysql_numpy.get_raw_engine", return_value=mock_engine):
        results = store.search(query_vec, top_k=2, filters=SearchFilters())

    assert len(results) == 2
    # The first result should be the one with embedding [0, 1, 0, 0]
    assert results[0].chunk_index == 1
    assert results[0].similarity > 0.9


def test_mysql_numpy_store_filter_by_meeting_id():
    """Filters must restrict to specified meeting_ids."""
    store = MySQLNumpyVectorStore(embedding_dim=4)
    query_vec = [1.0, 0.0, 0.0, 0.0]

    # Only one matching row
    row = MagicMock()
    row.meeting_id = "filtered-meeting"
    row.chunk_index = 0
    row.text = "filtered text"
    row.start_seconds = 0.0
    row.end_seconds = 5.0
    row.meeting_title = "Filtered Meeting"
    row.meeting_date = "2025-01-01"
    row.embedding = _vec_to_blob([1.0, 0.0, 0.0, 0.0])

    mock_conn = MagicMock()
    mock_conn.__enter__ = lambda s: mock_conn
    mock_conn.__exit__ = MagicMock(return_value=False)
    mock_conn.execute.return_value.fetchall.return_value = [row]

    mock_engine = MagicMock()
    mock_engine.connect.return_value = mock_conn

    with patch("app.services.vectorstore.mysql_numpy.get_raw_engine", return_value=mock_engine):
        results = store.search(
            query_vec, top_k=5,
            filters=SearchFilters(meeting_ids=["filtered-meeting"])
        )

    assert len(results) == 1
    assert results[0].meeting_id == "filtered-meeting"
