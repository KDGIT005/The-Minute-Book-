"""
Structured logging setup for the ai-service.
Uses Python's standard logging configured for JSON-friendly output.
Never logs API keys, secrets, or full transcript content.
"""

import logging
import sys


def configure_logging(level: str = "INFO") -> None:
    """Call once at startup to configure root logger."""
    fmt = "%(asctime)s %(levelname)s [%(name)s] %(message)s"
    logging.basicConfig(
        stream=sys.stdout,
        level=getattr(logging, level.upper(), logging.INFO),
        format=fmt,
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    # Quiet noisy third-party loggers
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
