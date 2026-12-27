"""
Health check endpoint.

GET /api/v1/health

Returns the operational status of the API and its upstream dependencies
(database and cache). Used by Docker Compose healthchecks, load balancers,
and monitoring systems.

Response codes:
    200 — API is running; check `status` field for dependency health.
    503 — Reserved for future: raise if a critical dependency is down.

Intentionally lightweight: no auth required, no heavy computation.
"""

import structlog
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

import redis.asyncio as aioredis
from config import settings
from dependencies import get_db, get_redis
from schemas.api.health import HealthResponse

router = APIRouter(tags=["Health"])
logger = structlog.get_logger(__name__)


@router.get(
    "/health",
    summary="Health check",
    response_description="Service health status",
    response_model=HealthResponse,
)
async def health_check(
    db: AsyncSession = Depends(get_db),
    redis_client: aioredis.Redis = Depends(get_redis),
) -> HealthResponse:
    """
    Verify that the API, database, and cache are all reachable.

    This endpoint performs a lightweight connectivity check on each
    dependency. It does not validate data integrity or business logic.
    """
    # --- Database ---
    db_status: str
    try:
        await db.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception as exc:
        logger.warning("health_check_db_failed", error=str(exc))
        db_status = "unreachable"

    # --- Redis ---
    cache_status: str
    try:
        await redis_client.ping()
        cache_status = "ok"
    except Exception as exc:
        logger.warning("health_check_cache_failed", error=str(exc))
        cache_status = "unreachable"

    overall = "ok" if db_status == "ok" and cache_status == "ok" else "degraded"

    return HealthResponse(
        status=overall,
        version=settings.app_version,
        environment=settings.environment,
        planner_mode="ai" if settings.openai_api_key.strip() else ("unconfigured" if settings.is_production else "demo"),
        services={
            "database": db_status,
            "cache": cache_status,
        },
    )
