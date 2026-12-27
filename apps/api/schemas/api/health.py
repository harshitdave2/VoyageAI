"""
Health API schemas.

Typed response models for GET /api/v1/health.
Replaces the untyped `dict` return from Phase 1.
"""

from schemas.base import APIBaseModel
from schemas.enums import TripStatus  # noqa: F401 — imported for type completeness


class ServiceHealth(APIBaseModel):
    """Connectivity status of a single upstream dependency."""

    status: str  # "ok" | "unreachable" | "degraded"
    latency_ms: float | None = None
    """Round-trip time for the health probe, if measured."""


class HealthResponse(APIBaseModel):
    """
    Response schema for GET /api/v1/health.

    `status` reflects the worst dependency:
      - "ok"       → all dependencies healthy
      - "degraded" → at least one dependency unreachable
    """

    status: str
    version: str
    environment: str
    planner_mode: str = "demo"
    services: dict[str, str]
    """Maps dependency name → "ok" | "unreachable"."""
