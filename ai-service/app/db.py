"""Database engine + session factory for the ai-service."""

from __future__ import annotations

import certifi
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator

from app.core.config import get_settings
from app.core.logging import get_logger

log = get_logger(__name__)


def _build_connect_args(settings) -> dict:
    """Return pymysql connect_args appropriate for the env (TLS or plain)."""
    if settings.db_ssl:
        return {
            "ssl": {
                "ca": certifi.where(),
            }
        }
    return {}


def get_engine():
    settings = get_settings()
    connect_args = _build_connect_args(settings)

    engine = create_engine(
        settings.db_url,
        connect_args=connect_args,
        pool_pre_ping=True,       # validate connections before use
        pool_recycle=1800,        # recycle every 30 min (serverless DB idle drops)
        pool_size=5,
        max_overflow=10,
        echo=False,
    )
    log.info("DB engine created: %s:%s/%s (ssl=%s)", settings.db_host, settings.db_port, settings.db_name, settings.db_ssl)
    return engine


# Module-level singletons
_engine = None
_SessionLocal = None


def init_db():
    global _engine, _SessionLocal
    _engine = get_engine()
    _SessionLocal = sessionmaker(bind=_engine, autocommit=False, autoflush=False)


def get_session() -> Generator[Session, None, None]:
    if _SessionLocal is None:
        raise RuntimeError("Database not initialised. Call init_db() first.")
    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_raw_engine():
    if _engine is None:
        raise RuntimeError("Database not initialised. Call init_db() first.")
    return _engine
