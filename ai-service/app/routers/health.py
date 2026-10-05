"""Health check router — no authentication required."""

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class HealthResponse(BaseModel):
    status: str
    service: str


@router.get("/health", response_model=HealthResponse, tags=["Health"])
def health() -> HealthResponse:
    """Returns 200 when the service is up. No auth required."""
    return HealthResponse(status="ok", service="ai-service")
