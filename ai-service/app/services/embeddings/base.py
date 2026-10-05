"""Base protocol for embedding providers."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class EmbeddingProvider(Protocol):
    """Interface all embedding providers must implement."""

    @property
    def dim(self) -> int:
        """Embedding vector dimension."""
        ...

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of document strings (RETRIEVAL_DOCUMENT task)."""
        ...

    def embed_query(self, text: str) -> list[float]:
        """Embed a single query string (RETRIEVAL_QUERY task)."""
        ...


def get_embedding_provider() -> EmbeddingProvider:
    """Factory: return the configured embedding provider."""
    from app.core.config import get_settings
    settings = get_settings()

    provider = settings.embedding_provider.lower()
    if provider == "gemini":
        from app.services.embeddings.gemini import GeminiEmbeddingProvider
        return GeminiEmbeddingProvider(
            api_key=settings.gemini_api_key,
            model=settings.embedding_model,
            dim=settings.embedding_dim,
        )
    elif provider == "fastembed":
        # Lazy import — only works if requirements-local.txt is installed
        try:
            from app.services.embeddings.fastembed_local import FastEmbedProvider
            return FastEmbedProvider(dim=settings.embedding_dim)
        except ImportError:
            raise RuntimeError(
                "EMBEDDING_PROVIDER=fastembed but fastembed is not installed. "
                "Run: pip install -r requirements-local.txt"
            )
    else:
        raise ValueError(f"Unknown EMBEDDING_PROVIDER: {provider!r}")
