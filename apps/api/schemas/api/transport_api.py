"""
Transport API schemas — request and response Pydantic models.

TransportSearchRequest    — query parameters for /transport/search
TransportRecommendationRequest — query parameters for /transport/recommendations
TransportRouteItem        — serializable route (no score)
ScoredRouteItem           — TransportRouteItem + score metadata
TransportSearchResponse   — raw routes response
TransportRecommendationResponse — scored + ranked routes response
"""

from __future__ import annotations

from datetime import date, time
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from schemas.base import APIBaseModel


# ---------------------------------------------------------------------------
# Score breakdown schema
# ---------------------------------------------------------------------------

class TransportScoreBreakdown(APIBaseModel):
    """Weighted contribution of each scoring dimension (all in [0.0, 1.0])."""
    cost: float = Field(ge=0.0, le=1.0)
    duration: float = Field(ge=0.0, le=1.0)
    comfort: float = Field(ge=0.0, le=1.0)
    departure_time: float = Field(ge=0.0, le=1.0)
    arrival_time: float = Field(ge=0.0, le=1.0)
    directness: float = Field(ge=0.0, le=1.0)
    mode_delta: float = Field(default=0.0)


# ---------------------------------------------------------------------------
# Route item (serialized TransportRoute)
# ---------------------------------------------------------------------------

class TransportRouteItem(APIBaseModel):
    """A single transport route, serialized for API responses."""

    route_id: str
    origin: str
    destination: str
    mode: str
    operator: str
    service_name: str
    service_number: str
    vehicle_class: str
    departure_time: time
    arrival_time: time
    total_duration_minutes: int
    total_price: Decimal
    comfort_score: float
    is_direct: bool
    availability: str
    provider_name: str
    booking_url: Optional[str] = None
    attributes: dict = Field(default_factory=dict)


class ScoredRouteItem(TransportRouteItem):
    """TransportRouteItem enriched with recommendation scoring metadata."""

    score: float = Field(ge=0.0, le=1.0, description="Composite recommendation score [0, 1]")
    score_breakdown: TransportScoreBreakdown
    reason: str = Field(description="Human-readable explanation for the recommendation")
    is_fallback: bool = Field(
        default=False,
        description="True if returned due to relaxed search criteria",
    )


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------

class TransportSearchResponse(APIBaseModel):
    """Response for GET /transport/search — raw unscored routes."""

    routes: list[TransportRouteItem]
    total: int
    origin: str
    destination: str
    travel_date: date
    query_context: dict


class TransportRecommendationResponse(APIBaseModel):
    """
    Response for GET /transport/recommendations — scored and ranked routes.

    Mirrors HotelRecommendationsResponse / AttractionRecommendationsResponse
    for consistency across the recommendation layer.
    """

    selected: Optional[ScoredRouteItem] = Field(
        default=None,
        description="Highest-scored route. None if no routes found.",
    )
    alternatives: list[ScoredRouteItem] = Field(
        default_factory=list,
        description="Up to 3 next-best routes in descending score order.",
    )
    all_recommendations: list[ScoredRouteItem] = Field(
        default_factory=list,
        description="All scored routes (up to 5), for itinerary builder use.",
    )
    fallback_note: Optional[str] = Field(
        default=None,
        description="Explanation if search criteria were relaxed to find results.",
    )
    route_count: int = Field(
        description="Number of routes retrieved before scoring.",
    )
    result_count: int = Field(
        description="Number of scored results returned.",
    )
    query_context: dict = Field(
        description="Snapshot of search parameters used.",
    )
