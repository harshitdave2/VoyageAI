"""
Structured logging configuration using structlog.

Call configure_logging() once during application startup (in lifespan).
After that, obtain loggers anywhere with:

    import structlog
    logger = structlog.get_logger(__name__)
    logger.info("something_happened", key="value")

In development (DEBUG=true), output is human-readable console format.
In production, output is JSON (one line per event), suitable for log
aggregators like Loki, Datadog, or CloudWatch.
"""

import logging
import sys

import structlog

from config import settings


def configure_logging() -> None:
    """
    Configure structlog and the standard library logging.

    Should be called exactly once, at application startup.
    """
    log_level = logging.DEBUG if settings.debug else logging.INFO

    # Configure stdlib logging so third-party libraries (SQLAlchemy,
    # uvicorn, httpx) also emit structured-compatible output.
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )

    # Shared processors applied to every log event.
    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    if settings.debug:
        # Pretty, colorised output for local development.
        renderer: structlog.types.Processor = structlog.dev.ConsoleRenderer()
    else:
        # Machine-readable JSON for production log pipelines.
        renderer = structlog.processors.JSONRenderer()

    structlog.configure(
        processors=[*shared_processors, renderer],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
