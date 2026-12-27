"""
HTTP request/response logging middleware.

Injects a unique X-Request-Id header into every response and logs
the method, path, status code, and duration for every request.

The request_id is stored in request.state so downstream handlers
(and error reporters) can include it in their own log entries.
"""

import time
import uuid

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = structlog.get_logger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = str(uuid.uuid4())
        start = time.perf_counter()

        # Make the request_id available to route handlers and services.
        request.state.request_id = request_id

        # Bind request_id to structlog context so all log lines in this
        # request automatically include it (structlog contextvars).
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)

        logger.info(
            "request_started",
            method=request.method,
            path=request.url.path,
            client=request.client.host if request.client else "unknown",
        )

        response = await call_next(request)

        duration_ms = round((time.perf_counter() - start) * 1000, 2)

        logger.info(
            "request_completed",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=duration_ms,
        )

        response.headers["X-Request-Id"] = request_id
        return response
