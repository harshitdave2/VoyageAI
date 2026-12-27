"""
Generation endpoint request/response schemas — Phase 8B.

Minimal schemas — the real output is the SSE stream, not a JSON body.
"""

from uuid import UUID

from pydantic import Field

from schemas.base import APIBaseModel


class GenerateRequest(APIBaseModel):
    """Request body for POST /api/v1/generate."""

    trip_id: UUID = Field(
        description="UUID of the trip to generate an itinerary for."
    )


class GenerateAcceptedResponse(APIBaseModel):
    """
    HTTP 202 Accepted response — not used when streaming.

    Kept for non-SSE fallback or future polling endpoint.
    """

    trip_id: str
    status: str = "generating"
    message: str = "Itinerary generation started."
