"""Liveness and database readiness endpoints."""

from fastapi import APIRouter, status
from sqlalchemy import text

from app.api.v1.deps import DbSession
from app.core.config import get_settings
from app.core.exceptions import AppError

router = APIRouter()


@router.get("/health")
def liveness() -> dict[str, str]:
    """Return basic service liveness status."""
    settings = get_settings()
    return {
        "status": "ok",
        "service": "api",
        "environment": settings.app_env,
    }


@router.get("/health/ready")
def readiness(db: DbSession) -> dict[str, str]:
    """Verify database connectivity and return readiness status."""
    settings = get_settings()
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise AppError(
            detail="Database connectivity check failed.",
            code="database_unavailable",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        ) from exc

    return {
        "status": "ready",
        "service": "api",
        "database": "ok",
        "ai_provider": settings.ai_provider,
    }
