"""Health-check API endpoints."""

from fastapi import APIRouter

from app.database.session import check_database_health
from app.schemas.health import HealthResponse
from app.utils.config import get_settings

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse, summary="Service health check")
def health_check() -> HealthResponse:
    """Return service and database connectivity status."""
    settings = get_settings()
    db_ok = check_database_health()
    return HealthResponse(
        status="ok",
        environment=settings.APP_ENV,
        database="connected" if db_ok else "unavailable",
    )
