"""Health-check router — verifies DB, Redis, and pgvector status."""

from fastapi import APIRouter, Request
from sqlalchemy import text

from app.db import async_session

router = APIRouter()


@router.get("/health")
async def health_check(request: Request) -> dict:
    """Return system health: DB, Redis, pgvector."""
    status_report: dict = {"status": "ok"}

    # Database check
    try:
        async with async_session() as session:
            await session.execute(text("SELECT 1"))
        status_report["db"] = "connected"
    except Exception as e:
        status_report["db"] = f"error: {e}"
        status_report["status"] = "degraded"

    # Redis check
    redis_client = getattr(request.app.state, "redis", None)
    if redis_client:
        try:
            await redis_client.ping()
            status_report["redis"] = "connected"
        except Exception as e:
            status_report["redis"] = f"error: {e}"
            status_report["status"] = "degraded"
    else:
        status_report["redis"] = "not configured"
        status_report["status"] = "degraded"

    # pgvector check
    status_report["pgvector"] = getattr(request.app.state, "has_pgvector", False)

    return status_report
