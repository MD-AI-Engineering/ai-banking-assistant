
"""Health monitoring endpoints for FinAssist AI."""

from fastapi import APIRouter

from backend.app.api.responses import HEALTH_ERROR_RESPONSES
from backend.app.core.logging import get_logger

router = APIRouter(tags=["Health"])
logger = get_logger("api.health")


@router.get(
    "/health",
    summary="Application health check",
    description="Returns the current application health status.",
    responses=HEALTH_ERROR_RESPONSES,
)
def health() -> dict[str, str]:
    """Return the application health status."""

    logger.info("Health check requested")

    return {"status": "ok"}
