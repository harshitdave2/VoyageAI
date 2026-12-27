"""
Trip API contract schemas — Phase 3.

HTTP-layer request/response wrappers for trip CRUD endpoints.
"""

from datetime import date
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import Field

from schemas.api.common import PaginatedResponse
from schemas.base import APIBaseModel
from schemas.constants import (
    MAX_TOTAL_BUDGET,
    MAX_TRAVELERS,
    MAX_TRIP_DAYS,
    MIN_TRAVELERS,
    MIN_TRIP_DAYS,
)
from schemas.enums import TripStatus
from schemas.preferences import TravelerPreferences
from schemas.trip import TripRequest, TripResponse, TripSummary


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------

class CreateTripRequest(TripRequest):
    """
    POST /api/v1/trips

    Identical to TripRequest in MVP.
    Separate class so we can add HTTP-specific fields later
    (e.g. idempotency_key) without touching the domain schema.
    """
    pass


class CreateTripResponse(APIBaseModel):
    """
    Response for a successful trip creation.

    The trip starts in PENDING status. No itinerary is generated in Phase 3.
    The client polls GET /trips/{trip_id} for status updates.
    """

    trip_id: UUID
    status: str = "pending"
    message: str = "Trip created successfully. Submit for planning when ready."


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------

TripListResponse = PaginatedResponse[TripSummary]
"""GET /api/v1/trips — paginated list of the user's trips."""


class TripDetailResponse(TripResponse):
    """GET /api/v1/trips/{trip_id} — full trip detail."""
    pass


# ---------------------------------------------------------------------------
# Update
# ---------------------------------------------------------------------------

class UpdateTripRequest(APIBaseModel):
    """
    PUT /api/v1/trips/{trip_id}

    All fields are optional. Only provided fields are updated.
    Only trips in PENDING status can be updated.
    """

    # Route (both or neither)
    origin_city: Optional[str] = Field(
        default=None, min_length=2, max_length=100
    )
    destination_city: Optional[str] = Field(
        default=None, min_length=2, max_length=100
    )

    additional_destinations: list[str] | None = Field(default=None, max_length=9)
    stop_days: list[int] | None = Field(default=None, max_length=10)
    preferred_departure: str | None = None

    # Dates
    departure_date: Optional[date] = None
    return_date: Optional[date] = None
    num_days: Optional[int] = Field(
        default=None, ge=MIN_TRIP_DAYS, le=MAX_TRIP_DAYS
    )

    # Budget
    total_budget: Optional[Decimal] = Field(
        default=None, gt=Decimal("0"), le=MAX_TOTAL_BUDGET
    )
    currency: Optional[str] = Field(
        default=None, min_length=3, max_length=3
    )

    # Travelers
    num_travelers: Optional[int] = Field(
        default=None, ge=MIN_TRAVELERS, le=MAX_TRAVELERS
    )

    # Preferences (full replacement if provided)
    preferences: Optional[TravelerPreferences] = None


# ---------------------------------------------------------------------------
# Share
# ---------------------------------------------------------------------------

class ShareTripResponse(APIBaseModel):
    """Response for POST /api/v1/trips/{trip_id}/share"""

    share_url: str
    share_token: str
    is_public: bool
