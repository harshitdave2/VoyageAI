"""
Transport API endpoints — Phase 5A.

Endpoints:
  GET /transport/search          — raw route discovery (unscored)
  GET /transport/recommendations — scored + ranked route recommendations

Both endpoints are read-only (no auth required) and backed by
TransportService, which defaults to SeedTransportProvider.

Adding a live provider (IRCTC, Amadeus etc.) in the future only requires
updating the TransportService constructor — no changes here.
"""

from __future__ import annotations

from datetime import date, time
from decimal import Decimal
from typing import Annotated, Optional

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from schemas.api.transport_api import (
    ScoredRouteItem,
    TransportRecommendationResponse,
    TransportRouteItem,
    TransportScoreBreakdown,
    TransportSearchResponse,
)
from services.transport.domain import ArrivalWindow, DepartureWindow, TransportRecommendation
from services.transport.providers.seed_provider import SeedTransportProvider
from services.transport.scorer import ScoredRoute
from services.transport.service import TransportService
from services.transport.domain import TransportRoute

router = APIRouter(tags=["Transport"])

_MODES_DESCRIPTION = (
    "Comma-separated transport modes: train, bus, flight. "
    "Leave blank to search all modes."
)


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _parse_modes(modes_str: Optional[str]) -> Optional[list[str]]:
    """Parse a comma-separated modes string into a list, or None."""
    if not modes_str:
        return None
    return [m.strip().lower() for m in modes_str.split(",") if m.strip()]


def _parse_time(t_str: Optional[str]) -> Optional[time]:
    """Parse an HH:MM string into a datetime.time, or None."""
    if not t_str:
        return None
    try:
        h, m = t_str.split(":")
        return time(int(h), int(m))
    except (ValueError, AttributeError):
        return None


def _route_to_item(route: TransportRoute) -> TransportRouteItem:
    return TransportRouteItem(
        route_id=route.route_id,
        origin=route.origin,
        destination=route.destination,
        mode=route.mode,
        operator=route.operator,
        service_name=route.service_name,
        service_number=route.service_number,
        vehicle_class=route.vehicle_class,
        departure_time=route.departure_time,
        arrival_time=route.arrival_time,
        total_duration_minutes=route.total_duration_minutes,
        total_price=route.total_price,
        comfort_score=route.comfort_score,
        is_direct=route.is_direct,
        availability=route.availability,
        provider_name=route.provider_name,
        booking_url=route.booking_url,
        attributes=route.attributes,
    )


def _scored_to_item(scored: ScoredRoute) -> ScoredRouteItem:
    route = scored.route
    breakdown = TransportScoreBreakdown(
        cost=scored.score_breakdown.get("cost", 0.0),
        duration=scored.score_breakdown.get("duration", 0.0),
        comfort=scored.score_breakdown.get("comfort", 0.0),
        departure_time=scored.score_breakdown.get("departure_time", 0.0),
        arrival_time=scored.score_breakdown.get("arrival_time", 0.0),
        directness=scored.score_breakdown.get("directness", 0.0),
        mode_delta=scored.score_breakdown.get("mode_delta", 0.0),
    )
    return ScoredRouteItem(
        route_id=route.route_id,
        origin=route.origin,
        destination=route.destination,
        mode=route.mode,
        operator=route.operator,
        service_name=route.service_name,
        service_number=route.service_number,
        vehicle_class=route.vehicle_class,
        departure_time=route.departure_time,
        arrival_time=route.arrival_time,
        total_duration_minutes=route.total_duration_minutes,
        total_price=route.total_price,
        comfort_score=route.comfort_score,
        is_direct=route.is_direct,
        availability=route.availability,
        provider_name=route.provider_name,
        booking_url=route.booking_url,
        attributes=route.attributes,
        score=scored.score,
        score_breakdown=breakdown,
        reason=scored.reason,
        is_fallback=scored.is_fallback,
    )


def _build_service() -> TransportService:
    """Construct TransportService with default seed provider."""
    return TransportService(providers=[SeedTransportProvider()])


# ---------------------------------------------------------------------------
# GET /transport/search
# ---------------------------------------------------------------------------

@router.get(
    "/search",
    response_model=TransportSearchResponse,
    summary="Search transport routes",
    description=(
        "Returns all available transport routes between origin and destination "
        "on the given date. Results are unscored and unsorted — use "
        "/transport/recommendations for ranked results.\n\n"
        "Supported cities: Delhi, Mumbai, Goa, Jaipur, Munnar (case-insensitive).\n"
        "Supported modes: train, bus, flight."
    ),
)
async def search_transport(
    origin: Annotated[
        str,
        Query(description="Origin city name", examples=["Delhi"]),
    ],
    destination: Annotated[
        str,
        Query(description="Destination city name", examples=["Mumbai"]),
    ],
    travel_date: Annotated[
        date,
        Query(description="Travel date (YYYY-MM-DD)", examples=["2026-12-01"]),
    ],
    transport_mode: Optional[str] = Query(
        default=None,
        description=_MODES_DESCRIPTION,
        examples=["train,flight"],
    ),
) -> TransportSearchResponse:
    modes = _parse_modes(transport_mode)
    service = _build_service()

    routes = await service.repo.search_routes(
        origin, destination, travel_date, modes
    )

    return TransportSearchResponse(
        routes=[_route_to_item(r) for r in routes],
        total=len(routes),
        origin=origin,
        destination=destination,
        travel_date=travel_date,
        query_context={
            "origin": origin,
            "destination": destination,
            "date": str(travel_date),
            "modes": modes,
        },
    )


# ---------------------------------------------------------------------------
# GET /transport/recommendations
# ---------------------------------------------------------------------------

@router.get(
    "/recommendations",
    response_model=TransportRecommendationResponse,
    summary="Get ranked transport recommendations",
    description=(
        "Returns scored and ranked transport routes between origin and destination. "
        "Routes are evaluated on cost, journey duration, comfort, departure/arrival "
        "time fit, and directness. A score breakdown and human-readable reason are "
        "included for each result.\n\n"
        "If fewer than 2 routes match the mode filter, the search is automatically "
        "broadened to all modes (fallback_note will explain this)."
    ),
)
async def get_transport_recommendations(
    origin: Annotated[
        str,
        Query(description="Origin city name", examples=["Delhi"]),
    ],
    destination: Annotated[
        str,
        Query(description="Destination city name", examples=["Goa"]),
    ],
    travel_date: Annotated[
        date,
        Query(description="Travel date (YYYY-MM-DD)", examples=["2026-12-15"]),
    ],
    transport_mode: Optional[str] = Query(
        default=None,
        description=_MODES_DESCRIPTION,
        examples=["flight"],
    ),
    budget: Optional[Decimal] = Query(
        default=None,
        gt=0,
        description="Maximum per-person transport budget in INR",
        examples=[6000],
    ),
    max_duration_minutes: int = Query(
        default=1440,
        ge=30,
        le=4320,
        description="Maximum acceptable journey duration in minutes (default 24h)",
    ),
    departure_earliest: Optional[str] = Query(
        default=None,
        description="Earliest acceptable departure time (HH:MM, 24h format)",
        examples=["06:00"],
    ),
    departure_latest: Optional[str] = Query(
        default=None,
        description="Latest acceptable departure time (HH:MM, 24h format)",
        examples=["10:00"],
    ),
    arrival_earliest: Optional[str] = Query(
        default=None,
        description="Earliest acceptable arrival time (HH:MM, 24h format)",
        examples=["08:00"],
    ),
    arrival_latest: Optional[str] = Query(
        default=None,
        description="Latest acceptable arrival time (HH:MM, 24h format)",
        examples=["14:00"],
    ),
    avoid_overnight: bool = Query(
        default=False,
        description="Exclude routes where arrival_time < departure_time (overnight journeys)",
    ),
) -> TransportRecommendationResponse:
    modes = _parse_modes(transport_mode)

    # Build optional time windows
    dep_window: Optional[DepartureWindow] = None
    dep_earliest = _parse_time(departure_earliest)
    dep_latest = _parse_time(departure_latest)
    if dep_earliest and dep_latest:
        dep_window = DepartureWindow(earliest=dep_earliest, latest=dep_latest)

    arr_window: Optional[ArrivalWindow] = None
    arr_earliest = _parse_time(arrival_earliest)
    arr_latest = _parse_time(arrival_latest)
    if arr_earliest and arr_latest:
        arr_window = ArrivalWindow(earliest=arr_earliest, latest=arr_latest)

    service = _build_service()
    result: TransportRecommendation = await service.search(
        origin=origin,
        destination=destination,
        travel_date=travel_date,
        modes=modes,
        budget=float(budget) if budget else None,
        max_duration_minutes=max_duration_minutes,
        departure_window=dep_window,
        arrival_window=arr_window,
        avoid_overnight=avoid_overnight,
    )

    return TransportRecommendationResponse(
        selected=_scored_to_item(result.selected) if result.selected else None,
        alternatives=[_scored_to_item(s) for s in result.alternatives],
        all_recommendations=[_scored_to_item(s) for s in result.all_scored],
        fallback_note=result.fallback_note,
        route_count=result.route_count,
        result_count=len(result.all_scored),
        query_context=result.query_context,
    )
