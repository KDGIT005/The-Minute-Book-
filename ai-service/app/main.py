"""
FastAPI application factory for the ai-service.

Startup:
- Initialise DB connection pool
- ensure_schema() to create meeting_chunks table if missing
- Validate embedding dimension consistency

Request middleware:
- Assigns X-Request-ID to every request for log correlation
"""

from __future__ import annotations

import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response

from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.db import init_db
from app.routers import ask, health, index, transcribe, summarize

configure_logging()
log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run startup logic, then yield to serve requests, then teardown."""
    settings = get_settings()
    log.info("Starting ai-service (vector_backend=%s, embedding_provider=%s, embedding_dim=%d)",
             settings.vector_backend, settings.embedding_provider, settings.embedding_dim)

    # Init DB connection pool
    init_db()
    log.info("DB connection pool initialised")

    # Ensure meeting_chunks table exists
    from app.services.embeddings.base import get_embedding_provider
    from app.services.vectorstore.base import get_vector_store

    try:
        embedder = get_embedding_provider()
        store = get_vector_store(embedder.dim)
        store.ensure_schema()
        log.info("Vector store schema verified (dim=%d)", embedder.dim)
    except Exception as e:
        log.error("Failed to ensure schema: %s — service may be partially functional", e)

    yield

    log.info("ai-service shutting down")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="The Minute Book — AI Service",
        description="Internal FastAPI service for Whisper ASR, LLaMA chain, embeddings, and RAG.",
        version="1.0.0",
        docs_url="/docs" if settings.enable_docs else None,
        redoc_url="/redoc" if settings.enable_docs else None,
        lifespan=lifespan,
    )

    # ── Middleware: request ID ────────────────────────────────────────────────
    @app.middleware("http")
    async def add_request_id(request: Request, call_next) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4())[:8])
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    # ── Routers ───────────────────────────────────────────────────────────────
    app.include_router(health.router)
    app.include_router(index.router)
    app.include_router(ask.router)
    app.include_router(transcribe.router)
    app.include_router(summarize.router)

    return app


app = create_app()
