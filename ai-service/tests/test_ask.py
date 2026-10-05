"""
Tests for /v1/ask and security/validation endpoints.
Uses FastAPI TestClient with mocked embedding, vectorstore, and LLM services.
"""

from unittest.mock import MagicMock, patch
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.vectorstore.base import ScoredChunk

client = TestClient(app, raise_server_exceptions=False)
VALID_HEADERS = {"X-Internal-Secret": "test-secret-123"}


def test_health_public_no_auth():
    """Health endpoint must be public (no secret required)."""
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"


def test_auth_missing_secret():
    """Endpoints under /v1 must return 401 if X-Internal-Secret is omitted."""
    resp = client.post("/v1/ask", json={"question": "What happened?"})
    assert resp.status_code == 401
    assert "Invalid or missing" in resp.json()["detail"]


def test_auth_invalid_secret():
    """Endpoints under /v1 must return 401 if secret is incorrect."""
    resp = client.post(
        "/v1/ask",
        json={"question": "What happened?"},
        headers={"X-Internal-Secret": "wrong-secret"},
    )
    assert resp.status_code == 401


def test_ask_validation():
    """Question shorter than 3 chars or top_k out of range should be rejected with 422."""
    resp = client.post("/v1/ask", json={"question": "hi"}, headers=VALID_HEADERS)
    assert resp.status_code == 422

    resp2 = client.post(
        "/v1/ask",
        json={"question": "What happened?", "top_k": 20},
        headers=VALID_HEADERS,
    )
    assert resp2.status_code == 422


@patch("app.services.rag.get_vector_store")
@patch("app.services.rag.get_embedding_provider")
@patch("app.services.llm.chat_json")
def test_ask_happy_path(mock_chat, mock_get_embedder, mock_get_store):
    """Happy path: vector search returns high similarity hit, LLM generates cited answer."""
    # Mock embedder
    mock_embedder = MagicMock()
    mock_embedder.dim = 768
    mock_embedder.embed_query.return_value = [0.1] * 768
    mock_get_embedder.return_value = mock_embedder

    # Mock vector store
    mock_store = MagicMock()
    chunk1 = ScoredChunk(
        chunk_index=1,
        meeting_id="meet-101",
        meeting_title="Q3 Roadmap Sync",
        meeting_date="2026-03-15T10:00:00",
        start_seconds=12.5,
        end_seconds=45.0,
        text="We decided to launch the beta in July.",
        similarity=0.88,
    )
    mock_store.search.return_value = [chunk1]
    mock_get_store.return_value = mock_store

    # Mock LLM
    mock_chat.return_value = {
        "found": True,
        "answer": "The team decided to launch the beta in July [1].",
        "used_sources": [1],
    }

    resp = client.post(
        "/v1/ask",
        json={"question": "When is the beta launch?"},
        headers=VALID_HEADERS,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["found"] is True
    assert "July [1]" in data["answer"]
    assert len(data["citations"]) == 1
    cit = data["citations"][0]
    assert cit["index"] == 1
    assert cit["meeting_id"] == "meet-101"
    assert cit["meeting_title"] == "Q3 Roadmap Sync"
    assert cit["start_seconds"] == 12.5
    assert cit["similarity"] == 0.88


@patch("app.services.rag.get_vector_store")
@patch("app.services.rag.get_embedding_provider")
@patch("app.services.llm.chat_json")
def test_ask_not_found_below_min_similarity(mock_chat, mock_get_embedder, mock_get_store):
    """When chunks have similarity below RAG_MIN_SIMILARITY, LLM is NOT called, found=False."""
    mock_embedder = MagicMock()
    mock_embedder.dim = 768
    mock_embedder.embed_query.return_value = [0.1] * 768
    mock_get_embedder.return_value = mock_embedder

    mock_store = MagicMock()
    # similarity 0.20 is below default threshold 0.35
    low_chunk = ScoredChunk(
        chunk_index=2,
        meeting_id="meet-202",
        meeting_title="Unrelated Meeting",
        meeting_date="2026-01-10T10:00:00",
        start_seconds=0.0,
        end_seconds=30.0,
        text="Discussing server maintenance schedules.",
        similarity=0.20,
    )
    mock_store.search.return_value = [low_chunk]
    mock_get_store.return_value = mock_store

    resp = client.post(
        "/v1/ask",
        json={"question": "What was the budget for marketing?"},
        headers=VALID_HEADERS,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["found"] is False
    assert len(data["citations"]) == 0
    # Crucial assertion: LLM should NEVER be called when similarity is too low
    mock_chat.assert_not_called()


@patch("app.services.rag.get_vector_store")
@patch("app.services.rag.get_embedding_provider")
@patch("app.services.llm.chat_json")
def test_ask_filters_out_of_range_sources(mock_chat, mock_get_embedder, mock_get_store):
    """If LLM hallucinates an out-of-range source index (e.g. 99), it is safely filtered out."""
    mock_embedder = MagicMock()
    mock_embedder.dim = 768
    mock_embedder.embed_query.return_value = [0.1] * 768
    mock_get_embedder.return_value = mock_embedder

    mock_store = MagicMock()
    chunk1 = ScoredChunk(
        chunk_index=1,
        meeting_id="meet-101",
        meeting_title="Sprint Sync",
        meeting_date="2026-03-20T10:00:00",
        start_seconds=5.0,
        end_seconds=25.0,
        text="Sprint goals were completed.",
        similarity=0.75,
    )
    mock_store.search.return_value = [chunk1]
    mock_get_store.return_value = mock_store

    # LLM references index 1 and non-existent index 99
    mock_chat.return_value = {
        "found": True,
        "answer": "Goals were completed [1] and [99].",
        "used_sources": [1, 99],
    }

    resp = client.post(
        "/v1/ask",
        json={"question": "Were goals completed?"},
        headers=VALID_HEADERS,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["citations"]) == 1
    assert data["citations"][0]["index"] == 1


@patch("app.services.rag.get_vector_store")
@patch("app.services.rag.get_embedding_provider")
@patch("app.services.llm.chat_json")
def test_ask_llm_failure_maps_to_502(mock_chat, mock_get_embedder, mock_get_store):
    """If LLM call fails persistently, API responds with 502 Bad Gateway."""
    mock_embedder = MagicMock()
    mock_embedder.dim = 768
    mock_embedder.embed_query.return_value = [0.1] * 768
    mock_get_embedder.return_value = mock_embedder

    mock_store = MagicMock()
    chunk1 = ScoredChunk(
        chunk_index=1,
        meeting_id="meet-101",
        meeting_title="Sprint Sync",
        meeting_date="2026-03-20T10:00:00",
        start_seconds=5.0,
        end_seconds=25.0,
        text="Valid chunk text.",
        similarity=0.85,
    )
    mock_store.search.return_value = [chunk1]
    mock_get_store.return_value = mock_store

    mock_chat.side_effect = RuntimeError("Groq rate limit exceeded")

    resp = client.post(
        "/v1/ask",
        json={"question": "What is the update?"},
        headers=VALID_HEADERS,
    )
    assert resp.status_code == 502
    assert "AI pipeline encountered an error" in resp.json()["detail"]


def test_index_empty_segments_rejected():
    """POST /v1/index with empty segments list must return 422."""
    resp = client.post(
        "/v1/index",
        json={
            "meeting_id": "meet-101",
            "title": "Test Meeting",
            "meeting_date": "2026-03-20T10:00:00",
            "segments": [],
        },
        headers=VALID_HEADERS,
    )
    assert resp.status_code == 422
