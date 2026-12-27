"""
FastAPI application factory.

This module is the single entry point for the API server.
All configuration, middleware, and routing is assembled here.
New routers added in later phases are registered in this file.
"""

from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.exceptions import AppException
from api.middleware.logging import LoggingMiddleware
from api.v1.router import v1_router
from cache.client import close_redis_pool
from config import settings
from db.session import engine
from schemas.api.common import ErrorResponse
from utils.logging import configure_logging


logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage startup and shutdown of shared resources.

    Startup tasks run before the first request is served.
    Shutdown tasks run after the last request completes.

    Phase 2+: Add DB pool warm-up, LLM client init, cache warm-up here.
    """
    # --- Startup ---
    configure_logging()
    logger.info(
        "api_starting",
        environment=settings.environment,
        version=settings.app_version,
    )
    yield

    # --- Shutdown ---
    logger.info("api_shutting_down")
    await engine.dispose()
    await close_redis_pool()
    logger.info("api_stopped")


def create_app() -> FastAPI:
    """
    Construct and configure the FastAPI application.

    Returns a fully configured app instance. Separated from module-level
    instantiation so tests can call create_app() to get a fresh instance.
    """
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="AI-powered travel planning API",
        # Disable interactive docs in production to reduce attack surface.
        docs_url="/api/docs" if settings.debug else None,
        redoc_url="/api/redoc" if settings.debug else None,
        openapi_url="/api/openapi.json" if settings.debug else None,
        lifespan=lifespan,
    )

    # ------------------------------------------------------------------
    # Middleware (applied in reverse order — last registered runs first)
    # ------------------------------------------------------------------

    # CORS: must be before LoggingMiddleware so preflight responses are
    # handled correctly.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Structured request/response logging with request-id injection.
    app.add_middleware(LoggingMiddleware)

    # ------------------------------------------------------------------
    # Routers
    # ------------------------------------------------------------------
    app.include_router(v1_router, prefix=settings.api_prefix)

    # ------------------------------------------------------------------
    # Global exception handlers
    # ------------------------------------------------------------------

    @app.exception_handler(AppException)
    async def app_exception_handler(
        request: Request, exc: AppException
    ) -> JSONResponse:
        """
        Translate all AppException subclasses to structured JSON error responses.

        The error body uses ErrorResponse so all error shapes are consistent
        across the API.
        """
        logger.warning(
            "app_exception",
            status_code=exc.status_code,
            code=exc.code,
            detail=exc.detail,
            path=request.url.path,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(
                detail=exc.detail,
                code=exc.code,
                request_id=request.headers.get("x-request-id"),
            ).model_dump(exclude_none=True),
        )

    return app


# Module-level app instance used by uvicorn and tests.
app = create_app()
