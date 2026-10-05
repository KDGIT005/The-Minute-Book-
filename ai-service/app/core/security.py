"""
Request authentication for the ai-service.
Every route except GET /health requires X-Internal-Secret header.
"""

import hmac

from fastapi import Header, HTTPException, status

from app.core.config import get_settings


def verify_internal_secret(x_internal_secret: str | None = Header(default=None, alias="X-Internal-Secret")) -> None:
    """
    FastAPI dependency: raises 401 if the header is missing or doesn't match.
    Uses hmac.compare_digest to prevent timing attacks.
    """
    if not x_internal_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Internal-Secret header.",
        )
    settings = get_settings()
    expected = settings.ai_service_secret
    if not hmac.compare_digest(x_internal_secret.encode(), expected.encode()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Internal-Secret header.",
        )
