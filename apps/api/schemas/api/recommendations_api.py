"""
Phase 4 API response schemas — Recommendations and Search.

These schemas define the exact JSON shapes returned by:
  GET /recommendations/hotels
  GET /recommendations/restaurants
  GET /recommendations/attractions
  GET /search/catalogue
  GET /search/cities
  GET /search/cities/{city}/summary

Design principles:
  - Every recommendation response includes score_breakdown (explainability)
  - reason is a human-readable string suitable for display in the frontend
  - fallback_note is only present when the catalogue was sparse
  - all_recommendations includes up to 5 ranked items
  - selected is always all_recommendations[0]
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from pydantic import Field

from schemas.base import APIBaseModel


# ---------------------------------------------------------------------------
# Shared sub-schemas
# ---------------------------------------------------------------------------

class ScoreBreakdown(APIBaseModel):
    """Per-dimension scoring contribution (0.0–1.0 each, weighted)."""
    rating: Optional[float] = None
    budget_fit: Optional[float] = None
    style_match: Optional[float] = None
    star_rating: Optional[float] = None
    review_volume: Optional[float] = None
    dietary_fit: Optional[float] = None
    price_fit: Optional[float] = None
    cuisine_match: Optional[float] = None
    meal_service: Optional[float] = None
    interest_match: Optional[float] = None
    photography: Optional[float] = None
    duration_fit: Optional[float] = None
    amenity_delta: Optional[float] = None
    crowd_delta: Optional[float] = None


# ---------------------------------------------------------------------------
# Hotel recommendation schemas
# ---------------------------------------------------------------------------

class HotelRecommendationItem(APIBaseModel):
    """A scored hotel recommendation."""
    id: UUID
    name: str
    city: str
    star_rating: int
    price_bucket: Optional[str]
    price_per_night_min: Optional[Decimal]
    price_per_night_max: Optional[Decimal]
    rating: Optional[Decimal]
    review_count: int
    description: Optional[str]
    address: Optional[str]
    latitude: Optional[Decimal]
    longitude: Optional[Decimal]
    has_wifi: bool
    has_ac: bool
    has_pool: bool
    has_gym: bool
    has_restaurant: bool
    serves_vegetarian: bool
    tags: list[str]
    thumbnail_url: Optional[str]
    # Ranking metadata
    score: float = Field(ge=0.0, le=1.0)
    score_breakdown: ScoreBreakdown
    reason: str
    is_fallback: bool = False


class HotelRecommendationsResponse(APIBaseModel):
    """Response envelope for hotel recommendations."""
    selected: Optional[HotelRecommendationItem] = None
    alternatives: list[HotelRecommendationItem] = Field(default_factory=list)
    all_recommendations: list[HotelRecommendationItem] = Field(default_factory=list)
    fallback_note: Optional[str] = None
    catalogue_size: int = Field(description="Total hotels retrieved before ranking")
    result_count: int
    query_context: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Restaurant recommendation schemas
# ---------------------------------------------------------------------------

class RestaurantRecommendationItem(APIBaseModel):
    """A scored restaurant recommendation."""
    id: UUID
    name: str
    city: str
    price_bucket: Optional[str]
    avg_cost_for_two: Optional[Decimal]
    rating: Optional[Decimal]
    review_count: int
    cuisines: list[str]
    description: Optional[str]
    address: Optional[str]
    latitude: Optional[Decimal]
    longitude: Optional[Decimal]
    is_vegetarian: bool
    is_vegan_friendly: bool
    is_jain_friendly: bool
    is_halal: bool
    is_gluten_free: bool
    serves_breakfast: bool
    serves_lunch: bool
    serves_dinner: bool
    tags: list[str]
    thumbnail_url: Optional[str]
    # Ranking metadata
    score: float = Field(ge=0.0, le=1.0)
    score_breakdown: ScoreBreakdown
    reason: str
    passes_dietary_filter: bool
    is_fallback: bool = False


class RestaurantRecommendationsResponse(APIBaseModel):
    """Response envelope for restaurant recommendations."""
    selected: Optional[RestaurantRecommendationItem] = None
    alternatives: list[RestaurantRecommendationItem] = Field(default_factory=list)
    all_recommendations: list[RestaurantRecommendationItem] = Field(default_factory=list)
    meal_type: str
    fallback_note: Optional[str] = None
    catalogue_size: int
    result_count: int
    query_context: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Attraction recommendation schemas
# ---------------------------------------------------------------------------

class AttractionRecommendationItem(APIBaseModel):
    """A scored attraction recommendation."""
    id: UUID
    name: str
    city: str
    category: str
    entry_fee: Decimal
    rating: Optional[Decimal]
    review_count: int
    avg_duration_hours: Optional[Decimal]
    description: Optional[str]
    address: Optional[str]
    latitude: Optional[Decimal]
    longitude: Optional[Decimal]
    photography_score: Optional[int]
    best_time_of_day: Optional[str]
    best_season: Optional[str]
    is_wheelchair_accessible: bool
    requires_booking: bool
    tags: list[str]
    opening_hours: Optional[str]
    thumbnail_url: Optional[str]
    # Ranking metadata
    score: float = Field(ge=0.0, le=1.0)
    score_breakdown: ScoreBreakdown
    reason: str
    is_fallback: bool = False


class AttractionRecommendationsResponse(APIBaseModel):
    """Response envelope for attraction recommendations."""
    selected: Optional[AttractionRecommendationItem] = None
    alternatives: list[AttractionRecommendationItem] = Field(default_factory=list)
    all_recommendations: list[AttractionRecommendationItem] = Field(default_factory=list)
    fallback_note: Optional[str] = None
    catalogue_size: int
    result_count: int
    query_context: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Search schemas
# ---------------------------------------------------------------------------

class CitySearchResult(APIBaseModel):
    """City autocomplete result."""
    name: str
    code: str
    state: str
    country: str
    latitude: Decimal
    longitude: Decimal
    city_type: str


class CatalogueSearchItem(APIBaseModel):
    """A single result from a cross-type catalogue search."""
    id: UUID
    content_type: str = Field(description="'hotel' | 'restaurant' | 'attraction'")
    name: str
    city: str
    rating: Optional[Decimal]
    price_bucket: Optional[str]
    description: Optional[str]
    tags: list[str]


class CatalogueSearchResponse(APIBaseModel):
    """Response for catalogue content search."""
    query: str
    city_filter: Optional[str]
    type_filter: Optional[str]
    results: list[CatalogueSearchItem]
    result_count: int


class CitySummaryResponse(APIBaseModel):
    """Content coverage summary for a city."""
    city: str
    hotels: int
    restaurants: int
    attractions: int
    total: int
    is_seeded: bool
