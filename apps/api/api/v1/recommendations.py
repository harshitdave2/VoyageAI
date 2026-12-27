"""
Recommendation API endpoints.

All endpoints are public (no auth required) — recommendations are a
catalogue read operation. Auth is optional so logged-in users can
have their trip context auto-populated in Phase 5.

Endpoints:
  GET /recommendations/hotels
  GET /recommendations/restaurants
  GET /recommendations/attractions

Budget parameters are mandatory because the scoring system requires them.
If a caller doesn't have a trip_id, they must pass budget explicitly.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from dependencies import get_db
from schemas.api.recommendations_api import (
    AttractionRecommendationItem,
    AttractionRecommendationsResponse,
    HotelRecommendationItem,
    HotelRecommendationsResponse,
    RestaurantRecommendationItem,
    RestaurantRecommendationsResponse,
    ScoreBreakdown,
)
from services.recommendation_service import RecommendationRequest, RecommendationResult, RecommendationService
from services.ranking.hotel_scorer import ScoredHotel
from services.ranking.restaurant_scorer import ScoredRestaurant
from services.ranking.attraction_scorer import ScoredAttraction
from models import Hotel, Restaurant, Attraction

router = APIRouter(tags=["Recommendations"])


# ---------------------------------------------------------------------------
# Hotels
# ---------------------------------------------------------------------------

@router.get(
    "/hotels",
    response_model=HotelRecommendationsResponse,
    summary="Get hotel recommendations for a city",
    description=(
        "Returns ranked hotel recommendations based on budget, accommodation style, "
        "dietary preferences, and star rating requirements. Results include a scoring "
        "breakdown explaining why each hotel was ranked."
    ),
)
async def get_hotel_recommendations(
    city: Annotated[str, Query(description="Destination city name", examples=["Goa"])],
    total_budget: Annotated[Decimal, Query(description="Total trip budget in INR", examples=[30000], gt=0)],
    num_days: Annotated[int, Query(description="Number of trip days", examples=[3], ge=1)],
    num_travelers: int = Query(default=1, ge=1, description="Number of travelers"),
    accommodation_style: Optional[str] = Query(default=None, description="'budget' | 'mid_range' | 'luxury'"),
    min_stars: int = Query(default=3, ge=1, le=5, description="Minimum hotel star rating"),
    require_wifi: bool = Query(default=False),
    require_ac: bool = Query(default=False),
    dietary: Optional[str] = Query(default=None, description="Comma-separated dietary requirements: vegetarian,vegan,halal,jain,gluten-free"),
    db: AsyncSession = Depends(get_db),
) -> HotelRecommendationsResponse:
    dietary_list = [d.strip() for d in dietary.split(",")] if dietary else []

    req = RecommendationRequest(
        city=city,
        total_budget=total_budget,
        num_days=num_days,
        num_travelers=num_travelers,
        accommodation_style=accommodation_style,
        min_hotel_stars=min_stars,
        require_wifi=require_wifi,
        require_ac=require_ac,
        dietary_restrictions=dietary_list,
    )

    service = RecommendationService(db)
    result = await service.get_hotel_recommendations(req)

    return HotelRecommendationsResponse(
        selected=_to_hotel_item(result.selected) if result.selected else None,
        alternatives=[_to_hotel_item(s) for s in result.alternatives],
        all_recommendations=[_to_hotel_item(s) for s in result.all_scored],
        fallback_note=result.fallback_note,
        catalogue_size=result.catalogue_size,
        result_count=result.result_count,
        query_context=result.query_context,
    )


# ---------------------------------------------------------------------------
# Restaurants
# ---------------------------------------------------------------------------

@router.get(
    "/restaurants",
    response_model=RestaurantRecommendationsResponse,
    summary="Get restaurant recommendations for a city",
    description=(
        "Returns ranked restaurant recommendations based on dietary restrictions, "
        "cuisine preferences, budget, and target meal type. Dietary violations are "
        "treated as hard constraints — restaurants that violate them are excluded."
    ),
)
async def get_restaurant_recommendations(
    city: Annotated[str, Query(description="Destination city name", examples=["Jaipur"])],
    total_budget: Annotated[Decimal, Query(description="Total trip budget in INR", examples=[25000], gt=0)],
    num_days: Annotated[int, Query(description="Number of trip days", examples=[3], ge=1)],
    num_travelers: int = Query(default=2, ge=1),
    meal_type: str = Query(default="lunch", description="'breakfast' | 'lunch' | 'dinner'"),
    dietary: Optional[str] = Query(default=None, description="Comma-separated dietary requirements"),
    cuisines: Optional[str] = Query(default=None, description="Comma-separated preferred cuisines"),
    db: AsyncSession = Depends(get_db),
) -> RestaurantRecommendationsResponse:
    dietary_list = [d.strip() for d in dietary.split(",")] if dietary else []
    cuisine_list = [c.strip() for c in cuisines.split(",")] if cuisines else []

    req = RecommendationRequest(
        city=city,
        total_budget=total_budget,
        num_days=num_days,
        num_travelers=num_travelers,
        dietary_restrictions=dietary_list,
        preferred_cuisines=cuisine_list,
    )

    service = RecommendationService(db)
    result = await service.get_restaurant_recommendations(req, meal_type=meal_type)

    return RestaurantRecommendationsResponse(
        selected=_to_restaurant_item(result.selected) if result.selected else None,
        alternatives=[_to_restaurant_item(s) for s in result.alternatives],
        all_recommendations=[_to_restaurant_item(s) for s in result.all_scored],
        meal_type=meal_type,
        fallback_note=result.fallback_note,
        catalogue_size=result.catalogue_size,
        result_count=result.result_count,
        query_context=result.query_context,
    )


# ---------------------------------------------------------------------------
# Attractions
# ---------------------------------------------------------------------------

@router.get(
    "/attractions",
    response_model=AttractionRecommendationsResponse,
    summary="Get attraction recommendations for a city",
    description=(
        "Returns ranked attraction recommendations based on user interests, "
        "activities budget, and photography preferences. Interest-to-category "
        "mapping is applied automatically (e.g., 'heritage' → heritage category)."
    ),
)
async def get_attraction_recommendations(
    city: Annotated[str, Query(description="Destination city name", examples=["Delhi"])],
    total_budget: Annotated[Decimal, Query(description="Total trip budget in INR", examples=[20000], gt=0)],
    num_days: Annotated[int, Query(description="Number of trip days", examples=[3], ge=1)],
    interests: Optional[str] = Query(default=None, description="Comma-separated interests: photography,heritage,nature,adventure,beach"),
    avoid_crowded: bool = Query(default=False, description="Prefer less crowded attractions"),
    categories: Optional[str] = Query(default=None, description="Force specific categories (overrides interest mapping)"),
    db: AsyncSession = Depends(get_db),
) -> AttractionRecommendationsResponse:
    interests_list = [i.strip() for i in interests.split(",")] if interests else []
    categories_list = [c.strip() for c in categories.split(",")] if categories else None

    req = RecommendationRequest(
        city=city,
        total_budget=total_budget,
        num_days=num_days,
        interests=interests_list,
        avoid_crowded=avoid_crowded,
    )

    service = RecommendationService(db)
    result = await service.get_attraction_recommendations(req, categories=categories_list)

    return AttractionRecommendationsResponse(
        selected=_to_attraction_item(result.selected) if result.selected else None,
        alternatives=[_to_attraction_item(s) for s in result.alternatives],
        all_recommendations=[_to_attraction_item(s) for s in result.all_scored],
        fallback_note=result.fallback_note,
        catalogue_size=result.catalogue_size,
        result_count=result.result_count,
        query_context=result.query_context,
    )


# ---------------------------------------------------------------------------
# ORM → Schema converters
# ---------------------------------------------------------------------------

def _to_hotel_item(scored: ScoredHotel) -> HotelRecommendationItem:
    h: Hotel = scored.hotel
    return HotelRecommendationItem(
        id=h.id,
        name=h.name,
        city=h.city,
        star_rating=h.star_rating,
        price_bucket=h.price_bucket,
        price_per_night_min=h.price_per_night_min,
        price_per_night_max=h.price_per_night_max,
        rating=h.rating,
        review_count=h.review_count,
        description=h.description,
        address=h.address,
        latitude=h.latitude,
        longitude=h.longitude,
        has_wifi=h.has_wifi,
        has_ac=h.has_ac,
        has_pool=h.has_pool,
        has_gym=h.has_gym,
        has_restaurant=h.has_restaurant,
        serves_vegetarian=h.serves_vegetarian,
        tags=h.tags or [],
        thumbnail_url=h.thumbnail_url,
        score=scored.score,
        score_breakdown=ScoreBreakdown(**scored.score_breakdown),
        reason=scored.reason,
        is_fallback=scored.is_fallback,
    )


def _to_restaurant_item(scored: ScoredRestaurant) -> RestaurantRecommendationItem:
    r: Restaurant = scored.restaurant
    return RestaurantRecommendationItem(
        id=r.id,
        name=r.name,
        city=r.city,
        price_bucket=r.price_bucket,
        avg_cost_for_two=r.avg_cost_for_two,
        rating=r.rating,
        review_count=r.review_count,
        cuisines=r.cuisines or [],
        description=r.description,
        address=r.address,
        latitude=r.latitude,
        longitude=r.longitude,
        is_vegetarian=r.is_vegetarian,
        is_vegan_friendly=r.is_vegan_friendly,
        is_jain_friendly=r.is_jain_friendly,
        is_halal=r.is_halal,
        is_gluten_free=r.is_gluten_free,
        serves_breakfast=r.serves_breakfast,
        serves_lunch=r.serves_lunch,
        serves_dinner=r.serves_dinner,
        tags=r.tags or [],
        thumbnail_url=r.thumbnail_url,
        score=scored.score,
        score_breakdown=ScoreBreakdown(**scored.score_breakdown),
        reason=scored.reason,
        passes_dietary_filter=scored.passes_dietary_filter,
        is_fallback=scored.is_fallback,
    )


def _to_attraction_item(scored: ScoredAttraction) -> AttractionRecommendationItem:
    a: Attraction = scored.attraction
    return AttractionRecommendationItem(
        id=a.id,
        name=a.name,
        city=a.city,
        category=a.category,
        entry_fee=a.entry_fee,
        rating=a.rating,
        review_count=a.review_count,
        avg_duration_hours=a.avg_duration_hours,
        description=a.description,
        address=a.address,
        latitude=a.latitude,
        longitude=a.longitude,
        photography_score=a.photography_score,
        best_time_of_day=a.best_time_of_day,
        best_season=a.best_season,
        is_wheelchair_accessible=a.is_wheelchair_accessible,
        requires_booking=a.requires_booking,
        tags=a.tags or [],
        opening_hours=a.opening_hours,
        thumbnail_url=a.thumbnail_url,
        score=scored.score,
        score_breakdown=ScoreBreakdown(**scored.score_breakdown),
        reason=scored.reason,
        is_fallback=scored.is_fallback,
    )
