"""Shared pytest fixtures for ai-service tests."""

import os
import pytest

# Set minimal env vars before any app code is imported
os.environ.setdefault("AI_SERVICE_SECRET", "test-secret-123")
os.environ.setdefault("DB_HOST", "localhost")
os.environ.setdefault("DB_PORT", "3306")
os.environ.setdefault("DB_NAME", "minutebook_test")
os.environ.setdefault("DB_USER", "root")
os.environ.setdefault("DB_PASSWORD", "")
os.environ.setdefault("VECTOR_BACKEND", "mysql_numpy")
os.environ.setdefault("EMBEDDING_PROVIDER", "gemini")
os.environ.setdefault("GEMINI_API_KEY", "fake-gemini-key-for-tests")
os.environ.setdefault("GROQ_API_KEY", "fake-groq-key-for-tests")
os.environ.setdefault("EMBEDDING_DIM", "768")
os.environ.setdefault("ENABLE_DOCS", "true")


@pytest.fixture
def valid_headers():
    return {"X-Internal-Secret": "test-secret-123"}


@pytest.fixture
def invalid_headers():
    return {"X-Internal-Secret": "wrong-secret"}
