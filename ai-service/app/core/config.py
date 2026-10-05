"""
Configuration for the ai-service.
All settings come from environment variables (never hardcoded).
Loaded via pydantic-settings for validation and IDE auto-complete.
"""

from __future__ import annotations

import os
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",  # ignore unknown env vars
    )

    # ── Internal security ─────────────────────────────────────────────────────
    ai_service_secret: str = "change-me-long-random"

    # ── Database ──────────────────────────────────────────────────────────────
    db_host: str = "localhost"
    db_port: int = 3306
    db_name: str = "minutebook"
    db_user: str = "root"
    db_password: str = ""
    db_ssl: bool = False  # True for TiDB Cloud (requires TLS)

    # ── AI providers ──────────────────────────────────────────────────────────
    groq_api_key: str = ""
    gemini_api_key: str = ""

    # ── Embedding ─────────────────────────────────────────────────────────────
    embedding_provider: str = "gemini"  # gemini | fastembed
    embedding_model: str = "gemini-embedding-001"
    embedding_dim: int = 768

    # ── Vector store ─────────────────────────────────────────────────────────
    vector_backend: str = "mysql_numpy"  # tidb | mysql_numpy
    enable_vector_index: bool = False    # HNSW index (TiDB only, default off)

    # ── RAG generation ───────────────────────────────────────────────────────
    llm_model: str = "llama-3.3-70b-versatile"
    rag_top_k: int = 5
    rag_min_similarity: float = 0.35

    # ── FastAPI docs ──────────────────────────────────────────────────────────
    enable_docs: bool = True  # set False in prod to hide /docs and /redoc

    # ── Derived helpers ───────────────────────────────────────────────────────
    @property
    def db_url(self) -> str:
        ssl_fragment = "?ssl_ca=REQUIRED" if self.db_ssl else ""
        return (
            f"mysql+pymysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}{ssl_fragment}"
        )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (singleton for the process lifetime)."""
    return Settings()
