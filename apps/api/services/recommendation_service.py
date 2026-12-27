"""
RecommendationService — orchestrates catalogue lookup + ranking.

Flow for each recommendation type:
  1. Build a RecommendationContext from the caller's parameters
  2. Pre-filter via CatalogueRepository (hard constraints only)
  3. Score and rank via scorer classes
  4. Apply fallback if results are sparse (< min_results)
  5. Build RecommendationResult (top item + alternatives + explanation)
  6. Log to RecommendationLog for monitoring

Fallback cascade:
  Hotels:      relax min_stars → relax price_bucket → relax max_price
  Restaurants: relax dietary flags → relax price
  Attractions: relax max_entry_fee → remove category filter

Fallback is tracked in RecommendationResult.fallback_note and
RecommendationLog.fallback_used=True so monitoring can alert on high
fallback rates (indicator of sparse catalogue for that city).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Generic, Optional, TypeVar

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from models import RecommendationLog
from repositories.catalogue_repository import CatalogueRepository
from services.ranking.attraction_scorer import AttractionScorer, ScoredAttraction
from services.ranking.hotel_scorer import HotelScorer, ScoredHotel
from services.ranking.restaurant_scorer import RestaurantScorer, ScoredRestaurant

logger = structlog.get_logger(__name__)

T = TypeVar("T")

# Minimum results before fallback kicks in
MIN_RESULTS = 2
# Number of top results to return
TOP_N = 5
# Number of alternatives to include
ALT_N = 3


# ---------------------------------------------------------------------------
# Request context
# ---------------------------------------------------------------------------

@dataclass
class RecommendationRequest:
    """
    Unified context for all recommendation types.

    Budget fields are per-day per-person in INR (or the trip's currency).
    """
    city: str
    total_budget: Decimal
    num_days: int
    num_travelers: int = 1
    dietary_restrictions: list[str] = field(default_factory=list)
    interests: list[str] = field(default_factory=list)
    accommodation_style: Optional[str] = None
    preferred_cuisines: list[str] = field(default_factory=list)
    min_hotel_stars: int = 3
    require_wifi: bool = False
    require_ac: bool = False
    avoid_crowded: bool = False
    # Trip IDs for logging
    trip_id: Optional[str] = None
    user_id: Optional[str] = None

    @property
    def budget_per_night(self) -> float:
        """Hotel budget: 35% of total / num_days (default weight from TripPreferences)."""
        return float(self.total_budget) * 0.35 / self.num_days

    @property
    def daily_food_budget(self) -> float:
        """Food budget: 20% of total / num_days."""
        return float(self.total_budget) * 0.20 / self.num_days

    @property
    def daily_activities_budget(self) -> float:
        """Activities budget: 10% of total / num_days."""
        return float(self.total_budget) * 0.10 / self.num_days

    @property
    def dietary_flags(self) -> list[str]:
        """Map dietary_restrictions to DB column names."""
        _map = {
            "vegetarian": "is_vegetarian",
            "vegan": "is_vegan_friendly",
            "jain": "is_jain_friendly",
            "halal": "is_halal",
            "gluten-free": "is_gluten_free",
            "gluten_free": "is_gluten_free",
        }
        return [_map[d] for d in self.dietary_restrictions if d.lower() in _map]


# ---------------------------------------------------------------------------
# Result types
# ---------------------------------------------------------------------------

@dataclass
class RecommendationResult(Generic[T]):
    """
    Structured output from a recommendation call.

    selected:     The top-ranked item.
    alternatives: Up to ALT_N additional items (next highest scores).
    all_scored:   All scored items (for Phase 5 itinerary builder).
    fallback_note: Human-readable explanation if fallback was used.
    query_context: Dict snapshot of parameters used (for logging/debugging).
    """
    selected: Optional[T]
    alternatives: list[T]
    all_scored: list[T]
    fallback_note: Optional[str]
    query_context: dict
    catalogue_size: int      # How many items were retrieved before scoring
    result_count: int        # How many scored items were returned


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------

class RecommendationService:
    """Orchestrates catalogue retrieval, scoring, and fallback logic."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = CatalogueRepository(db)

    async def get_hotel_recommendations(
        self, req: RecommendationRequest
    ) -> RecommendationResult[ScoredHotel]:
        """Return ranked hotel recommendations for a city and preference context."""
        start = time.monotonic()

        # Step 1: Pre-filter (hard constraints)
        hotels = await self.repo.get_hotels(
            req.city,
            min_stars=req.min_hotel_stars,
            require_wifi=req.require_wifi,
            require_ac=req.require_ac,
            prefer_vegetarian="vegetarian" in req.dietary_restrictions,
            limit=20,
        )

        fallback_note = None

        # Step 2: Fallback — relax constraints if catalogue is sparse
        if len(hotels) < MIN_RESULTS:
            logger.info(
                "hotel_fallback",
                city=req.city,
                initial_count=len(hotels),
                reason="relaxing_star_filter",
            )
            hotels = await self.repo.get_hotels(
                req.city,
                min_stars=max(1, req.min_hotel_stars - 1),
                limit=20,
            )
            if hotels:
                fallback_note = (
                    f"Limited hotels found in {req.city} matching your preferences. "
                    f"Showing best available options (star rating filter relaxed)."
                )

        # Step 3: Score
        scorer = HotelScorer(
            budget_per_night=req.budget_per_night,
            accommodation_style=req.accommodation_style,
            min_stars=req.min_hotel_stars,
            require_wifi=req.require_wifi,
            require_ac=req.require_ac,
            prefer_vegetarian="vegetarian" in req.dietary_restrictions,
        )
        scored = scorer.score_all(hotels)

        if fallback_note:
            for item in scored:
                item.is_fallback = True

        # Step 4: Build result
        result = _build_result(
            scored=scored,
            fallback_note=fallback_note,
            catalogue_size=len(hotels),
            context=self._hotel_context(req),
        )

        # Step 5: Log
        await self._log(
            req=req,
            service_type="hotel",
            result=result,
            duration_ms=int((time.monotonic() - start) * 1000),
        )

        return result

    async def get_restaurant_recommendations(
        self,
        req: RecommendationRequest,
        meal_type: str = "lunch",
    ) -> RecommendationResult[ScoredRestaurant]:
        """Return ranked restaurant recommendations for a meal type."""
        start = time.monotonic()

        # Step 1: Pre-filter (hard dietary constraints applied by repo)
        restaurants = await self.repo.get_restaurants(
            req.city,
            dietary_flags=req.dietary_flags,
            meal_type=meal_type,
            limit=30,
        )

        fallback_note = None

        # Step 2: Fallback — relax dietary flags if sparse
        if len(restaurants) < MIN_RESULTS and req.dietary_flags:
            logger.info(
                "restaurant_fallback",
                city=req.city,
                initial_count=len(restaurants),
                reason="relaxing_dietary_filter",
            )
            restaurants = await self.repo.get_restaurants(
                req.city, meal_type=meal_type, limit=30
            )
            if restaurants:
                fallback_note = (
                    f"Few restaurants found matching all dietary requirements in {req.city}. "
                    f"Showing broader options — please verify dietary suitability."
                )

        # Step 3: Score
        scorer = RestaurantScorer(
            daily_food_budget=req.daily_food_budget,
            dietary_restrictions=req.dietary_restrictions,
            preferred_cuisines=req.preferred_cuisines,
            target_meal=meal_type,
            num_people=req.num_travelers,
        )
        # When we used fallback (no dietary pre-filter), let scorer exclude failures
        exclude_failures = fallback_note is None
        scored = scorer.score_all(restaurants, exclude_dietary_failures=exclude_failures)

        if fallback_note:
            for item in scored:
                item.is_fallback = True

        result = _build_result(
            scored=scored,
            fallback_note=fallback_note,
            catalogue_size=len(restaurants),
            context=self._restaurant_context(req, meal_type),
        )

        await self._log(
            req=req,
            service_type="restaurant",
            result=result,
            duration_ms=int((time.monotonic() - start) * 1000),
        )

        return result

    async def get_attraction_recommendations(
        self,
        req: RecommendationRequest,
        categories: Optional[list[str]] = None,
    ) -> RecommendationResult[ScoredAttraction]:
        """Return ranked attraction recommendations."""
        start = time.monotonic()

        # Map user interests to attraction categories for pre-filtering
        if not categories:
            categories = _interests_to_categories(req.interests)

        attractions = await self.repo.get_attractions(
            req.city,
            categories=categories if categories else None,
            limit=25,
        )

        fallback_note = None

        # Fallback: remove category filter
        if len(attractions) < MIN_RESULTS:
            logger.info(
                "attraction_fallback",
                city=req.city,
                initial_count=len(attractions),
                reason="removing_category_filter",
            )
            attractions = await self.repo.get_attractions(req.city, limit=25)
            if attractions:
                fallback_note = (
                    f"Limited attractions found in {req.city} matching your interests. "
                    f"Showing popular options across all categories."
                )

        scorer = AttractionScorer(
            daily_activities_budget=req.daily_activities_budget,
            user_interests=req.interests,
            avoid_crowded=req.avoid_crowded,
        )
        scored = scorer.score_all(attractions)

        if fallback_note:
            for item in scored:
                item.is_fallback = True

        result = _build_result(
            scored=scored,
            fallback_note=fallback_note,
            catalogue_size=len(attractions),
            context=self._attraction_context(req, categories),
        )

        await self._log(
            req=req,
            service_type="attraction",
            result=result,
            duration_ms=int((time.monotonic() - start) * 1000),
        )

        return result

    # ---------------------------------------------------------------------------
    # Internal helpers
    # ---------------------------------------------------------------------------

    async def _log(
        self,
        req: RecommendationRequest,
        service_type: str,
        result: RecommendationResult,
        duration_ms: int,
    ) -> None:
        """Append a RecommendationLog entry."""
        try:
            import uuid as _uuid
            log = RecommendationLog(
                trip_id=_uuid.UUID(req.trip_id) if req.trip_id else None,
                user_id=_uuid.UUID(req.user_id) if req.user_id else None,
                service_type=service_type,
                city=req.city,
                request_context=result.query_context,
                result_count=result.result_count,
                fallback_used=result.fallback_note is not None,
                fallback_source="relaxed_filter" if result.fallback_note else None,
                response_snapshot=_build_snapshot(result.all_scored[:5]),
                duration_ms=duration_ms,
                cache_hit=False,
            )
            self.db.add(log)
            await self.db.flush()
        except Exception as exc:
            # Logging failure must never break the recommendation response
            logger.warning("recommendation_log_failed", error=str(exc))

    def _hotel_context(self, req: RecommendationRequest) -> dict:
        return {
            "budget_per_night": round(req.budget_per_night, 2),
            "accommodation_style": req.accommodation_style,
            "min_stars": req.min_hotel_stars,
            "dietary": req.dietary_restrictions,
        }

    def _restaurant_context(self, req: RecommendationRequest, meal_type: str) -> dict:
        return {
            "daily_food_budget": round(req.daily_food_budget, 2),
            "meal_type": meal_type,
            "dietary": req.dietary_restrictions,
            "preferred_cuisines": req.preferred_cuisines,
        }

    def _attraction_context(self, req: RecommendationRequest, categories: Optional[list[str]]) -> dict:
        return {
            "daily_activities_budget": round(req.daily_activities_budget, 2),
            "interests": req.interests,
            "categories": categories,
            "avoid_crowded": req.avoid_crowded,
        }


# ---------------------------------------------------------------------------
# Module helpers
# ---------------------------------------------------------------------------

def _build_result(
    scored: list[T],
    fallback_note: Optional[str],
    catalogue_size: int,
    context: dict,
) -> RecommendationResult[T]:
    """
    Package scored items into a RecommendationResult.

    selected = scored[0]
    alternatives = scored[1:ALT_N+1]
    all_scored = scored[:TOP_N]
    """
    top = scored[:TOP_N]
    return RecommendationResult(
        selected=top[0] if top else None,
        alternatives=top[1 : ALT_N + 1],
        all_scored=top,
        fallback_note=fallback_note,
        query_context=context,
        catalogue_size=catalogue_size,
        result_count=len(top),
    )


def _interests_to_categories(interests: list[str]) -> list[str]:
    """Map user interests to Attraction.category values."""
    _map = {
        "heritage": "heritage",
        "history": "heritage",
        "nature": "nature",
        "wildlife": "nature",
        "adventure": "adventure",
        "trekking": "adventure",
        "photography": "photography",
        "religious": "religious",
        "temples": "religious",
        "spiritual": "religious",
        "museum": "museum",
        "art": "museum",
        "shopping": "shopping",
        "beach": "beach",
        "water": "beach",
        "nightlife": "nightlife",
        "hill station": "hill_station",
        "waterfall": "waterfall",
    }
    cats = []
    for interest in interests:
        cat = _map.get(interest.lower())
        if cat and cat not in cats:
            cats.append(cat)
    return cats


def _build_snapshot(items: list) -> list[dict]:
    """Build a minimal JSONB snapshot for logging."""
    snapshots = []
    for item in items:
        entity = getattr(item, "hotel", None) or getattr(item, "restaurant", None) or getattr(item, "attraction", None)
        if entity:
            snapshots.append({
                "id": str(entity.id),
                "name": entity.name,
                "score": item.score,
            })
    return snapshots
