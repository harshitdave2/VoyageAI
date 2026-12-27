"""
TransportService — orchestrates route discovery, scoring, and recommendation.

Flow:
  1. Fan out to TransportRepository (all registered providers)
  2. Apply hard filter: overnight exclusion if avoid_overnight=True
  3. Apply hard filter: mode filter (already done at repo layer, defensive re-check)
  4. Fallback if results are sparse (< MIN_RESULTS):
       - First relax mode filter (accept all modes)
       - If still sparse, return what we have (even if empty)
  5. Score all routes with TransportScorer
  6. Build TransportRecommendation (selected + alternatives + all_scored)

Fallback is tracked in TransportRecommendation.fallback_note for monitoring.

Output structure mirrors RecommendationResult[T] for consistency with
HotelScorer / RestaurantScorer / AttractionScorer outputs.
"""

from __future__ import annotations

import time as _time
from datetime import date
from decimal import Decimal
from typing import Optional

import structlog

from repositories.transport_repository import TransportRepository
from services.transport.domain import ArrivalWindow, DepartureWindow, TransportRecommendation
from services.transport.providers.seed_provider import SeedTransportProvider
from services.transport.scorer import ScoredRoute, TransportScorer

logger = structlog.get_logger(__name__)

# Result shape constants (mirrors recommendation_service.py)
MIN_RESULTS = 2   # minimum before fallback kicks in
TOP_N = 5         # number of scored routes returned in all_scored
ALT_N = 3         # number of alternatives (after selected)


class TransportService:
    """
    Orchestrates transport route discovery, scoring, and recommendation.

    Default providers: [SeedTransportProvider()]
    Inject custom providers for integration tests or future live providers.

    Usage:
        service = TransportService()
        recommendation = await service.search(
            origin="Delhi",
            destination="Mumbai",
            travel_date=date.today(),
            budget=5000.0,
        )
    """

    def __init__(
        self,
        providers=None,
    ) -> None:
        if providers is None:
            providers = [SeedTransportProvider()]
        self.repo = TransportRepository(providers)

    async def search(
        self,
        origin: str,
        destination: str,
        travel_date: date,
        modes: Optional[list[str]] = None,
        budget: Optional[float] = None,
        max_duration_minutes: int = 1440,
        departure_window: Optional[DepartureWindow] = None,
        arrival_window: Optional[ArrivalWindow] = None,
        avoid_overnight: bool = False,
    ) -> TransportRecommendation:
        """
        Search, score, and rank transport routes.

        Args:
            origin:               Origin city name.
            destination:          Destination city name.
            travel_date:          Travel date (passed to providers).
            modes:                Optional list of mode filters ("train", "bus", "flight").
            budget:               Max per-person price in INR (used for scoring).
            max_duration_minutes: Max acceptable duration (used in scoring decay).
            departure_window:     Soft preferred departure time range.
            arrival_window:       Soft preferred arrival time range.
            avoid_overnight:      If True, hard-exclude routes where
                                  arrival_time < departure_time.

        Returns:
            TransportRecommendation with selected, alternatives, all_scored,
            fallback_note, query_context, and route_count.
        """
        start = _time.monotonic()

        query_context = self._build_context(
            origin, destination, travel_date, modes, budget,
            departure_window, arrival_window, avoid_overnight,
        )

        # Step 1: Route discovery (fan-out to all providers)
        routes = await self.repo.search_routes(
            origin, destination, travel_date, modes
        )
        initial_count = len(routes)

        # Step 2: Hard filter — overnight exclusion
        if avoid_overnight:
            routes = self.repo.filter_overnight(routes, exclude=True)

        fallback_note: Optional[str] = None

        # Step 3: Fallback — relax mode filter if sparse
        if len(routes) < MIN_RESULTS and modes:
            logger.info(
                "transport_fallback",
                origin=origin,
                destination=destination,
                initial_count=initial_count,
                after_filter=len(routes),
                reason="relaxing_mode_filter",
            )
            all_mode_routes = await self.repo.search_routes(
                origin, destination, travel_date, modes=None
            )
            if avoid_overnight:
                all_mode_routes = self.repo.filter_overnight(all_mode_routes, exclude=True)

            if all_mode_routes:
                routes = all_mode_routes
                fallback_note = (
                    f"Few {'/'.join(modes)} routes found from {origin} to {destination}. "
                    f"Showing best available options across all modes."
                )

        # Step 4: Score all routes
        scorer = TransportScorer(
            budget=budget,
            max_duration_minutes=max_duration_minutes,
            departure_window=departure_window,
            arrival_window=arrival_window,
            preferred_modes=modes,
            avoid_overnight=avoid_overnight,
        )
        scored = scorer.score_all(routes)

        # Mark all as fallback if we relaxed constraints
        if fallback_note:
            for item in scored:
                item.is_fallback = True

        # Step 5: Build recommendation
        top = scored[:TOP_N]
        recommendation = TransportRecommendation(
            selected=top[0] if top else None,
            alternatives=top[1: ALT_N + 1],
            all_scored=top,
            fallback_note=fallback_note,
            query_context=query_context,
            route_count=initial_count,
        )

        elapsed_ms = int((_time.monotonic() - start) * 1000)
        logger.info(
            "transport_search_complete",
            origin=origin,
            destination=destination,
            routes_fetched=initial_count,
            routes_scored=len(scored),
            selected=top[0].route.route_id if top else None,
            fallback=fallback_note is not None,
            duration_ms=elapsed_ms,
        )

        return recommendation

    # ---------------------------------------------------------------------------
    # Internal helpers
    # ---------------------------------------------------------------------------

    @staticmethod
    def _build_context(
        origin: str,
        destination: str,
        travel_date: date,
        modes: Optional[list[str]],
        budget: Optional[float],
        departure_window: Optional[DepartureWindow],
        arrival_window: Optional[ArrivalWindow],
        avoid_overnight: bool,
    ) -> dict:
        """Snapshot of search parameters for logging and response metadata."""
        ctx: dict = {
            "origin": origin,
            "destination": destination,
            "date": str(travel_date),
            "modes": modes,
            "budget": budget,
        }
        if departure_window:
            ctx["departure_window"] = {
                "earliest": departure_window.earliest.strftime("%H:%M"),
                "latest": departure_window.latest.strftime("%H:%M"),
            }
        if arrival_window:
            ctx["arrival_window"] = {
                "earliest": arrival_window.earliest.strftime("%H:%M"),
                "latest": arrival_window.latest.strftime("%H:%M"),
            }
        if avoid_overnight:
            ctx["avoid_overnight"] = True
        return ctx
