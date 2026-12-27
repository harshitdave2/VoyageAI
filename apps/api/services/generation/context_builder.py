"""
PlanningContextBuilder — Phase 8B (Architecture Change #1).

Constructs a fully enriched PlanningContext by running the complete
Phase 5 + Phase 7 enrichment pipeline before AI execution.

Pipeline order (matches repository architecture):
  1. Load TripPreferences
  2. BudgetService.create_allocation()
  3. TransportService.search()
  4. ConstraintEngine.build_constraints()
  5. AttractionDiscoveryService.discover()
  6. HotelDiscoveryService.discover()
  7. Assemble PlanningContext

The orchestrator NEVER builds PlanningContext directly.
This class is the single point of context construction.

Design:
  - All services are stateless — instantiated per build() call.
  - Failures in enrichment services are logged and defaulted to None,
    allowing the AI pipeline to operate with graceful degradation.
  - BudgetService and ConstraintEngine are required; Transport, Attraction,
    and Hotel discovery are optional enrichments.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Optional

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from models import Trip, TripPreferences
from repositories.trip_preference_repository import TripPreferenceRepository
from services.ai.context import PlanningContext
from services.attractions.domain import DiscoveryResult
from services.attractions.service import AttractionDiscoveryService
from services.budget.domain import BudgetAllocation, BudgetProfile
from services.budget.service import BudgetService
from services.constraints.domain import ConstraintSet
from services.constraints.engine import (
    BudgetInput,
    ConstraintEngine,
    PreferenceInput,
    TransportInput,
    TripInput,
)
from services.hotels.domain import HotelDiscoveryResult
from services.hotels.service import HotelDiscoveryService
from services.transport.domain import TransportRecommendation
from services.transport.service import TransportService

logger = structlog.get_logger(__name__)


class PlanningContextBuilder:
    """
    Constructs a fully enriched PlanningContext from a Trip record.

    Usage::

        builder = PlanningContextBuilder()
        context = await builder.build(trip, db)

    All Phase 5 (Budget, Transport, Constraints) and Phase 7 (Attraction
    and Hotel Discovery) services are run before the PlanningContext is
    assembled. Failures in optional enrichment services (transport,
    attraction, hotel) are logged and defaulted to None — the AI
    templates have defensive guards for missing data.
    """

    def __init__(
        self,
        *,
        budget_service: Optional[BudgetService] = None,
        transport_service: Optional[TransportService] = None,
        constraint_engine: Optional[ConstraintEngine] = None,
        attraction_service: Optional[AttractionDiscoveryService] = None,
        hotel_service: Optional[HotelDiscoveryService] = None,
    ) -> None:
        self._budget_service = budget_service or BudgetService()
        self._transport_service = transport_service or TransportService()
        self._constraint_engine = constraint_engine or ConstraintEngine()
        self._attraction_service = attraction_service or AttractionDiscoveryService()
        self._hotel_service = hotel_service or HotelDiscoveryService()

    async def build(
        self,
        trip: Trip,
        db: AsyncSession,
    ) -> PlanningContext:
        """
        Build a fully enriched PlanningContext from a Trip record.

        Steps:
          1. Load TripPreferences from the database.
          2. Run BudgetService to get BudgetAllocation.
          3. Run TransportService to get TransportRecommendation.
          4. Run ConstraintEngine to build ConstraintSet.
          5. Run AttractionDiscoveryService for destination enrichment.
          6. Run HotelDiscoveryService for destination enrichment.
          7. Assemble and return the immutable PlanningContext.

        Args:
            trip: The Trip ORM object (must be loaded with basic fields).
            db:   AsyncSession for loading related data (preferences).

        Returns:
            A fully populated, immutable PlanningContext.
        """
        log = logger.bind(
            trip_id=str(trip.id),
            destination=trip.destination_city,
        )
        log.info("context_builder_started")

        # 1. Load preferences
        preferences = await self._load_preferences(trip, db)

        # 2. Budget allocation
        budget_allocation = self._build_budget_allocation(trip, preferences)

        # 3. Transport recommendation
        transport_recommendation = await self._build_transport(trip, preferences)

        # 4. Constraints
        constraint_set = self._build_constraints(
            trip, preferences, budget_allocation, transport_recommendation
        )

        # 5. Attraction discovery
        attraction_result = self._build_attraction_discovery(trip, preferences)

        # 6. Hotel discovery
        hotel_result = self._build_hotel_discovery(
            trip, preferences, budget_allocation
        )

        from services.route_plan import route_plan, snapshot

        legs = route_plan(trip) if snapshot(trip) else []
        # 7. Assemble PlanningContext
        context = PlanningContext(
            trip_id=str(trip.id),
            origin_city=trip.origin_city,
            destination_city=trip.destination_city,
            departure_date=trip.departure_date,
            num_days=trip.num_days,
            num_travelers=trip.num_travelers,
            constraint_set=constraint_set,
            context_version="1.0",
            metadata={"route": legs},
            budget_allocation=budget_allocation,
            transport_recommendation=transport_recommendation,
            attraction_discovery_result=attraction_result,
            hotel_discovery_result=hotel_result,
        )

        log.info(
            "context_builder_completed",
            has_budget=budget_allocation is not None,
            has_transport=transport_recommendation is not None,
            has_attractions=attraction_result is not None,
            has_hotels=hotel_result is not None,
        )

        return context

    # ------------------------------------------------------------------
    # Step 1: Load preferences
    # ------------------------------------------------------------------

    async def _load_preferences(
        self,
        trip: Trip,
        db: AsyncSession,
    ) -> Optional[TripPreferences]:
        """Load TripPreferences from the database."""
        try:
            pref_repo = TripPreferenceRepository(db)
            prefs = await pref_repo.get_by_trip_id(trip.id)
            if prefs:
                logger.debug("preferences_loaded", trip_id=str(trip.id))
            else:
                logger.info("preferences_not_found", trip_id=str(trip.id))
            return prefs
        except Exception as exc:
            logger.warning(
                "preferences_load_failed",
                trip_id=str(trip.id),
                error=str(exc),
            )
            return None

    # ------------------------------------------------------------------
    # Step 2: Budget allocation
    # ------------------------------------------------------------------

    def _build_budget_allocation(
        self,
        trip: Trip,
        preferences: Optional[TripPreferences],
    ) -> Optional[BudgetAllocation]:
        """Run BudgetService to produce a BudgetAllocation."""
        try:
            # Determine accommodation style from preferences or default
            accommodation_style = "mid_range"
            if preferences and preferences.accommodation_style:
                accommodation_style = preferences.accommodation_style.split(".")[-1].lower().replace("-", "_")

            profile = BudgetProfile(
                total_budget=trip.total_budget,
                num_days=trip.num_days,
                num_travelers=trip.num_travelers,
                accommodation_style=accommodation_style,
                city=trip.destination_city,
                currency=trip.currency,
            )

            allocation = self._budget_service.create_allocation(profile)
            logger.info(
                "budget_allocation_built",
                trip_id=str(trip.id),
                strategy=allocation.strategy_name,
                feasible=allocation.is_feasible,
            )
            return allocation
        except Exception as exc:
            logger.error(
                "budget_allocation_failed",
                trip_id=str(trip.id),
                error=str(exc),
            )
            return None

    # ------------------------------------------------------------------
    # Step 3: Transport recommendation
    # ------------------------------------------------------------------

    async def _build_transport(
        self,
        trip: Trip,
        preferences: Optional[TripPreferences],
    ) -> Optional[TransportRecommendation]:
        """Run TransportService to get transport recommendation."""
        try:
            modes = trip.transport_modes if trip.transport_modes else None
            avoid_overnight = False
            if preferences and preferences.avoid_overnight_travel:
                avoid_overnight = True

            budget_per_person = float(
                trip.total_budget / Decimal(str(max(trip.num_travelers, 1)))
            )

            recommendation = await self._transport_service.search(
                origin=trip.origin_city,
                destination=trip.destination_city,
                travel_date=trip.departure_date,
                modes=modes,
                budget=budget_per_person,
                avoid_overnight=avoid_overnight,
            )
            logger.info(
                "transport_recommendation_built",
                trip_id=str(trip.id),
                route_count=recommendation.route_count,
                has_selected=recommendation.selected is not None,
            )
            return recommendation
        except Exception as exc:
            logger.warning(
                "transport_recommendation_failed",
                trip_id=str(trip.id),
                error=str(exc),
            )
            return None

    # ------------------------------------------------------------------
    # Step 4: Constraints
    # ------------------------------------------------------------------

    def _build_constraints(
        self,
        trip: Trip,
        preferences: Optional[TripPreferences],
        budget_allocation: Optional[BudgetAllocation],
        transport_recommendation: Optional[TransportRecommendation],
    ) -> ConstraintSet:
        """
        Run ConstraintEngine to build a ConstraintSet.

        This is required — returns a default ConstraintSet even if
        budget/transport data is missing.
        """
        from services.budget.domain import BudgetCategory  # noqa: PLC0415

        # TripInput
        trip_input = TripInput(
            origin_city=trip.origin_city,
            destination_city=trip.destination_city,
            departure_date=trip.departure_date,
            num_days=trip.num_days,
            num_travelers=trip.num_travelers,
            trip_id=str(trip.id),
        )

        # PreferenceInput from trip + preferences
        transport_modes = trip.transport_modes or ["train"]
        dietary = trip.dietary_prefs or []
        interests = trip.interests or []
        pace = "moderate"
        accommodation_style = "mid_range"
        seat_class = None
        mobility_notes = None

        if preferences:
            pace = (preferences.preferred_pace or "moderate").split(".")[-1].lower()
            accommodation_style = (preferences.accommodation_style or "mid_range").split(".")[-1].lower().replace("-", "_")
            seat_class = preferences.preferred_seat_class
            if preferences.mobility_requirements:
                mobility_notes = "; ".join(preferences.mobility_requirements)

        preference_input = PreferenceInput(
            transport_modes=transport_modes,
            dietary=dietary,
            interests=interests,
            pace=pace,
            accommodation_style=accommodation_style,
            seat_class=seat_class,
            mobility_notes=mobility_notes,
        )

        # BudgetInput from allocation or defaults
        if budget_allocation:
            budget_input = BudgetInput(
                total_budget=budget_allocation.profile.total_budget,
                transport_budget=budget_allocation.amount(BudgetCategory.TRANSPORT),
                accommodation_daily=budget_allocation.daily_amount(BudgetCategory.ACCOMMODATION),
                food_daily=budget_allocation.daily_amount(BudgetCategory.FOOD),
                activities_daily=budget_allocation.daily_amount(BudgetCategory.ACTIVITIES),
                local_travel_daily=budget_allocation.daily_amount(BudgetCategory.LOCAL_TRAVEL),
                shopping_budget=budget_allocation.amount(BudgetCategory.SHOPPING),
                emergency_reserve=budget_allocation.amount(BudgetCategory.EMERGENCY),
                misc_budget=budget_allocation.amount(BudgetCategory.MISC),
                is_feasible=budget_allocation.is_feasible,
                feasibility_message=budget_allocation.feasibility_message,
                currency=trip.currency,
            )
        else:
            # Minimal defaults when budget allocation failed
            budget_input = BudgetInput(
                total_budget=trip.total_budget,
                transport_budget=Decimal("0"),
                accommodation_daily=None,
                food_daily=None,
                activities_daily=None,
                local_travel_daily=None,
                shopping_budget=None,
                emergency_reserve=Decimal("0"),
                misc_budget=None,
                is_feasible=True,
                currency=trip.currency,
            )

        # TransportInput from recommendation
        transport_input = TransportInput()
        if transport_recommendation and transport_recommendation.selected:
            selected = transport_recommendation.selected
            route = getattr(selected, "route", selected)
            transport_input = TransportInput(
                transport_feasible=True,
                has_fallback=transport_recommendation.fallback_note is not None,
                selected_mode=getattr(route, "mode", None),
                selected_route_cost=getattr(route, "total_price", None),
            )

        constraint_set = self._constraint_engine.build_constraints(
            trip=trip_input,
            preferences=preference_input,
            budget=budget_input,
            transport=transport_input,
        )

        logger.info(
            "constraint_set_built",
            trip_id=str(trip.id),
            is_valid=constraint_set.is_valid,
            violations=len(constraint_set.violations),
        )
        return constraint_set

    # ------------------------------------------------------------------
    # Step 5: Attraction discovery
    # ------------------------------------------------------------------

    def _build_attraction_discovery(
        self,
        trip: Trip,
        preferences: Optional[TripPreferences],
    ) -> Optional[DiscoveryResult]:
        """Run AttractionDiscoveryService for the destination city."""
        try:
            interests = trip.interests or []
            result = self._attraction_service.discover(
                city=trip.destination_city,
                interests=interests,
            )
            logger.info(
                "attraction_discovery_built",
                trip_id=str(trip.id),
                total_candidates=result.total_candidates,
                ranked_count=len(result.ranked_attractions),
            )
            return result
        except Exception as exc:
            logger.warning(
                "attraction_discovery_failed",
                trip_id=str(trip.id),
                error=str(exc),
            )
            return None

    # ------------------------------------------------------------------
    # Step 6: Hotel discovery
    # ------------------------------------------------------------------

    def _build_hotel_discovery(
        self,
        trip: Trip,
        preferences: Optional[TripPreferences],
        budget_allocation: Optional[BudgetAllocation],
    ) -> Optional[HotelDiscoveryResult]:
        """Run HotelDiscoveryService for the destination city."""
        try:
            from services.budget.domain import BudgetCategory  # noqa: PLC0415

            # Compute budget per night from allocation
            budget_per_night = None
            if budget_allocation:
                accom_daily = budget_allocation.daily_amount(BudgetCategory.ACCOMMODATION)
                if accom_daily:
                    budget_per_night = float(accom_daily)

            accommodation_style = None
            if preferences and preferences.accommodation_style:
                accommodation_style = preferences.accommodation_style.split(".")[-1].lower().replace("-", "_")

            result = self._hotel_service.discover(
                city=trip.destination_city,
                budget_per_night=budget_per_night,
                accommodation_style=accommodation_style,
            )
            logger.info(
                "hotel_discovery_built",
                trip_id=str(trip.id),
                total_candidates=result.total_candidates,
                ranked_count=len(result.ranked_hotels),
            )
            return result
        except Exception as exc:
            logger.warning(
                "hotel_discovery_failed",
                trip_id=str(trip.id),
                error=str(exc),
            )
            return None
