"""
Tests for the Gemini embedding provider.
Uses respx to mock the HTTP calls without hitting the real API.
"""

import math
import pytest
import respx
import httpx
import json

from tests.conftest import *  # ensure env vars set


def _make_embedding_response(n: int, dim: int = 768) -> dict:
    """Build a fake Gemini batchEmbedContents response with n unit vectors."""
    vecs = [[1.0 / math.sqrt(dim)] * dim for _ in range(n)]
    return {"embeddings": [{"values": v} for v in vecs]}


@respx.mock
def test_embed_documents_returns_correct_count():
    from app.services.embeddings.gemini import GeminiEmbeddingProvider
    provider = GeminiEmbeddingProvider(api_key="fake-key", model="gemini-embedding-001", dim=768)

    texts = ["Hello world", "Goodbye world"]
    mock_resp = _make_embedding_response(2)

    respx.post("https://generativelanguage.googleapis.com/v1beta/models/gemini-embedding-001:batchEmbedContents").mock(
        return_value=httpx.Response(200, json=mock_resp)
    )

    result = provider.embed_documents(texts)
    assert len(result) == 2
    assert len(result[0]) == 768


@respx.mock
def test_embed_query_returns_single_vector():
    from app.services.embeddings.gemini import GeminiEmbeddingProvider
    provider = GeminiEmbeddingProvider(api_key="fake-key", model="gemini-embedding-001", dim=768)

    mock_resp = _make_embedding_response(1)
    respx.post("https://generativelanguage.googleapis.com/v1beta/models/gemini-embedding-001:batchEmbedContents").mock(
        return_value=httpx.Response(200, json=mock_resp)
    )

    result = provider.embed_query("What decisions were made?")
    assert isinstance(result, list)
    assert len(result) == 768


@respx.mock
def test_embed_normalizes_when_reduced_dim():
    """When dim != 768 (full default), vectors should be L2-normalized."""
    import math
    from app.services.embeddings.gemini import GeminiEmbeddingProvider
    provider = GeminiEmbeddingProvider(api_key="fake-key", model="gemini-embedding-001", dim=512)
    provider._needs_normalize = True  # force normalization for test

    # Return a non-normalized vector
    raw_vec = [2.0] * 512
    mock_resp = {"embeddings": [{"values": raw_vec}]}
    respx.post("https://generativelanguage.googleapis.com/v1beta/models/gemini-embedding-001:batchEmbedContents").mock(
        return_value=httpx.Response(200, json=mock_resp)
    )

    result = provider.embed_documents(["test"])
    norm = math.sqrt(sum(x * x for x in result[0]))
    assert abs(norm - 1.0) < 1e-4, f"Expected unit norm, got {norm}"


@respx.mock
def test_embed_retries_on_429():
    """Provider should retry on 429 and succeed on the third attempt."""
    from app.services.embeddings.gemini import GeminiEmbeddingProvider
    import unittest.mock as mock

    provider = GeminiEmbeddingProvider(api_key="fake-key", model="gemini-embedding-001", dim=768)

    mock_resp_ok = _make_embedding_response(1)
    call_count = 0

    def side_effect(request, **kwargs):
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            return httpx.Response(429)
        return httpx.Response(200, json=mock_resp_ok)

    respx.post("https://generativelanguage.googleapis.com/v1beta/models/gemini-embedding-001:batchEmbedContents").mock(
        side_effect=side_effect
    )

    with mock.patch("time.sleep"):  # don't actually sleep in tests
        result = provider.embed_documents(["retry test"])

    assert len(result) == 1
    assert call_count == 3


def test_embed_empty_list_returns_empty():
    from app.services.embeddings.gemini import GeminiEmbeddingProvider
    provider = GeminiEmbeddingProvider(api_key="fake-key", model="gemini-embedding-001", dim=768)
    assert provider.embed_documents([]) == []
