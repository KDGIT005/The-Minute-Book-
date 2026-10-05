"""
FastEmbed local embedding provider.
ONLY for local development. NOT installed by default (see requirements-local.txt).
NOT suitable for free Render deployment (RAM limits).
"""

from __future__ import annotations

import math
from typing import List

from app.core.logging import get_logger

log = get_logger(__name__)


def _l2_normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vec))
    if norm < 1e-9:
        return vec
    return [x / norm for x in vec]


class FastEmbedProvider:
    def __init__(self, dim: int = 384):
        # Lazy import so the module is importable even without fastembed installed
        try:
            from fastembed import TextEmbedding
        except ImportError as e:
            raise ImportError(
                "fastembed is not installed. Run: pip install -r requirements-local.txt"
            ) from e

        # Use a small, fast model for local dev
        model_name = "BAAI/bge-small-en-v1.5"
        log.info("Loading FastEmbed model: %s (local-only mode)", model_name)
        self._model = TextEmbedding(model_name=model_name)
        self._dim = dim

    @property
    def dim(self) -> int:
        return self._dim

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        results = []
        for vec in self._model.embed(texts):
            results.append(_l2_normalize(list(vec)))
        return results

    def embed_query(self, text: str) -> list[float]:
        for vec in self._model.query_embed(text):
            return _l2_normalize(list(vec))
        return []
