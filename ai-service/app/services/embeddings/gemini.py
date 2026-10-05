"""
Gemini embedding provider using the REST API via httpx.

Uses task types:
- RETRIEVAL_DOCUMENT for indexing chunks
- RETRIEVAL_QUERY for search queries

Batches requests to stay within per-request limits.
Retries on 429/5xx with exponential backoff + jitter.
L2-normalises when dimension != full default (the API only pre-normalises full vectors).
"""

from __future__ import annotations

import math
import random
import time
from typing import List

import httpx

from app.core.logging import get_logger

log = get_logger(__name__)

_GEMINI_EMBED_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:batchEmbedContents"
_MAX_BATCH = 100       # Gemini free tier allows up to 100 texts per batch request
_MAX_RETRIES = 3
_BASE_DELAY = 1.0      # seconds


def _l2_normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vec))
    if norm < 1e-9:
        return vec
    return [x / norm for x in vec]


class GeminiEmbeddingProvider:
    def __init__(self, api_key: str, model: str, dim: int):
        if not api_key:
            raise ValueError("GEMINI_API_KEY is required for the gemini embedding provider.")
        self._api_key = api_key
        self._model = model
        self._dim = dim
        self._full_default_dim = 768  # gemini-embedding-001 full dim
        self._needs_normalize = (dim != self._full_default_dim)

    @property
    def dim(self) -> int:
        return self._dim

    def _post_with_retry(self, url: str, payload: dict) -> dict:
        """POST with exponential backoff + jitter on 429/5xx."""
        for attempt in range(1, _MAX_RETRIES + 1):
            try:
                with httpx.Client(timeout=60.0) as client:
                    resp = client.post(url, json=payload, params={"key": self._api_key})
                if resp.status_code == 429 or resp.status_code >= 500:
                    if attempt == _MAX_RETRIES:
                        resp.raise_for_status()
                    delay = _BASE_DELAY * (2 ** (attempt - 1)) + random.uniform(0, 0.5)
                    log.warning("Gemini API %s (attempt %d/%d). Retrying in %.1fs", resp.status_code, attempt, _MAX_RETRIES, delay)
                    time.sleep(delay)
                    continue
                if resp.status_code == 400 or resp.status_code == 403:
                    log.error("Gemini API authentication/request error: %s", resp.text)
                    raise RuntimeError(
                        "Invalid or missing GEMINI_API_KEY. Please obtain a free Gemini API key from "
                        "https://aistudio.google.com/ and set it in your .env file."
                    )
                resp.raise_for_status()
                return resp.json()
            except httpx.TimeoutException as e:
                if attempt == _MAX_RETRIES:
                    raise RuntimeError(f"Gemini embedding request timed out after {_MAX_RETRIES} attempts") from e
                time.sleep(_BASE_DELAY * attempt)
        raise RuntimeError("Unreachable")

    def _embed_batch(self, texts: list[str], task_type: str) -> list[list[float]]:
        url = _GEMINI_EMBED_URL.format(model=self._model)
        requests_payload = []
        for text in texts:
            req = {
                "model": f"models/{self._model}",
                "content": {"parts": [{"text": text}]},
                "taskType": task_type,
                "outputDimensionality": self._dim,
            }
            requests_payload.append(req)

        payload = {"requests": requests_payload}
        data = self._post_with_retry(url, payload)

        embeddings = []
        for item in data.get("embeddings", []):
            vec = item.get("values", [])
            if self._needs_normalize:
                vec = _l2_normalize(vec)
            embeddings.append(vec)
        return embeddings

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        results: list[list[float]] = []
        for i in range(0, len(texts), _MAX_BATCH):
            batch = texts[i : i + _MAX_BATCH]
            log.info("Embedding document batch %d–%d (%d texts)", i, i + len(batch), len(batch))
            results.extend(self._embed_batch(batch, "RETRIEVAL_DOCUMENT"))
        return results

    def embed_query(self, text: str) -> list[float]:
        results = self._embed_batch([text], "RETRIEVAL_QUERY")
        return results[0] if results else []
