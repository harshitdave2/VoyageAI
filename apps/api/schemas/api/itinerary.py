"""
Itinerary API contract schemas.

HTTP-layer contracts for itinerary generation and retrieval endpoints.
The SSE streaming endpoint is defined here at the contract level;
the actual StreamingResponse implementation lives in Phase 4.
"""

from typing import Optional
from uuid import UUID

from schemas.base import APIBaseModel
from schemas.itinerary import ItineraryResponse, ItinerarySummary


class GenerateItineraryRequest(APIBaseModel):
    """
    POST /api/v1/itinerary/generate

    Triggers async itinerary generation for an existing trip.
    The response is minimal — actual data arrives via SSE stream.

    Phase 4: This endpoint sets trip.status = GENERATING and queues
    a Celery task (or runs inline for MVP). Returns immediately.
    """

    trip_id: UUID
    force_regenerate: bool = False
    """If True, discards any existing itinerary and regenerates from scratch."""


class GenerateItineraryResponse(APIBaseModel):
    """Immediate response to a generation request."""

    trip_id: UUID
    itinerary_id: Optional[UUID] = None
    status: str  # "generating" | "completed" (if cached)
    stream_url: str


class ItineraryDetailResponse(ItineraryResponse):
    """GET /api/v1/itinerary/{itinerary_id}"""
    pass


class ItineraryVersionListResponse(APIBaseModel):
    """GET /api/v1/trips/{trip_id}/itinerary/versions"""

    trip_id: UUID
    versions: list[ItinerarySummary]
