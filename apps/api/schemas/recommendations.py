"""
Recommendation domain schemas.

These schemas represent content items selected from the content_catalogue
for inclusion in an itinerary. Each schema:
  - Carries its catalogue_id so the frontend can fetch live details
  - Includes a `scoring_metadata` field capturing WHY it was chosen
    (resolves the Phase 1 schema gap: no scoring provenance was stored)
  - Is self-contained for serialisation into itineraries.day_plans JSONB

Scoring metadata design:
  Rather than a separate table (which forces a join on every itinerary read),
  scoring data is embedded as a JSONB field on each recommendation.
  The service layer populates `ScoringMetadata` so future versions can
  audit and improve ranking without schema migrations.
"""

from decimal import Decimal
from typing import Annotated, Optional
from uuid import UUID

from pydantic import Field

from schemas.base import APIBaseModel, MoneyAmount, PhotographyScore, Rating
from schemas.enums import (
    AttractionCategory,
    AvailabilityIndicator,
    BestTimeOfDay,
    DietaryPreference,
    MealType,
)


# ---------------------------------------------------------------------------
# Scoring provenance (embedded in each recommendation)
# ---------------------------------------------------------------------------

class ScoringMetadata(APIBaseModel):
    """
    Records how and why a content item was selected.

    Stored in itineraries.day_plans JSONB alongside each recommendation.
    Used for:
      - Offline ranking improvement (compare scores to user feedback)
      - A/B testing different scoring strategies
      - Debugging "why did I get this hotel?" questions

    Phase 3+: Used as training signal for the personalization embedding.
    """

    score: float = Field(ge=0.0, le=1.0, description="Normalised composite score (0–1).")
    rank: int = Field(ge=1, description="Rank within the candidate pool (1 = best).")
    candidates_considered: int = Field(
        ge=1,
        description="Total catalogue items evaluated before this was chosen.",
    )
    score_components: dict[str, float] = Field(
        default_factory=dict,
        description=(
            "Breakdown of the composite score by dimension. "
            "Example: {'rating': 0.4, 'price_match': 0.35, 'interest_overlap': 0.25}"
        ),
    )
    strategy_version: str = Field(
        default="v1_rule_based",
        description="Identifies the scoring algorithm version for reproducibility.",
    )


# ---------------------------------------------------------------------------
# Hotel recommendations
# ---------------------------------------------------------------------------

class HotelRecommendation(APIBaseModel):
    """
    A hotel selected for a specific night of the trip.

    `total_cost` = price_per_night × num_nights_at_this_hotel.
    For simplicity in MVP, num_nights equals the trip length.
    Multi-hotel trips (Phase 3+) will have different num_nights per hotel.
    """

    catalogue_id: UUID
    name: str
    address: str
    rating: Rating
    star_rating: Optional[Annotated[int, Field(ge=1, le=5)]] = None
    price_per_night: MoneyAmount
    total_cost: MoneyAmount
    tags: list[str] = Field(
        default_factory=list,
        description="Feature tags, e.g. ['wifi', 'breakfast_included', 'pool'].",
    )
    images: list[str] = Field(
        default_factory=list,
        description="URLs to content_catalogue images.",
    )
    booking_url: Optional[str] = None
    highlights: list[str] = Field(
        default_factory=list,
        description="AI-generated 2-3 sentence highlights for this property.",
    )
    availability: AvailabilityIndicator = AvailabilityIndicator.UNKNOWN
    scoring: Optional[ScoringMetadata] = None


# ---------------------------------------------------------------------------
# Restaurant recommendations
# ---------------------------------------------------------------------------

class RestaurantRecommendation(APIBaseModel):
    """
    A restaurant recommended for a specific meal slot.

    One restaurant per meal slot (breakfast / lunch / dinner).
    Dietary tags reflect the restaurant's actual offerings, not the
    traveler's requirements — the service layer guarantees compatibility.
    """

    catalogue_id: UUID
    name: str
    address: str
    rating: Rating
    cuisines: list[str] = Field(
        min_length=1,
        description="Cuisine styles, e.g. ['North Indian', 'Punjabi'].",
    )
    dietary_tags: list[DietaryPreference] = Field(
        default_factory=list,
        description="Dietary preferences this restaurant can accommodate.",
    )
    meal_type: MealType
    avg_cost_for_two: MoneyAmount
    is_vegetarian_only: bool = False
    opening_hours: Optional[str] = None
    booking_required: bool = False
    images: list[str] = Field(default_factory=list)
    notes: Optional[str] = Field(
        default=None,
        description="AI-generated note, e.g. 'Famous for their unlimited thali'.",
    )
    scoring: Optional[ScoringMetadata] = None


# ---------------------------------------------------------------------------
# Attraction recommendations
# ---------------------------------------------------------------------------

class AttractionRecommendation(APIBaseModel):
    """
    An attraction recommended for a specific day.

    `photography_score` is populated for all attractions (not just
    photographer-requested trips) so the frontend can display it as a
    "photogenicity" badge when photography is in user interests.
    """

    catalogue_id: UUID
    name: str
    address: str
    category: AttractionCategory
    entry_fee: MoneyAmount = Decimal("0")
    duration_hours: Annotated[float, Field(ge=0.5, le=12.0)]
    best_time: BestTimeOfDay = BestTimeOfDay.ANYTIME
    photography_score: Optional[PhotographyScore] = None
    photography_allowed: bool = True
    opening_hours: Optional[str] = None
    tips: list[str] = Field(
        default_factory=list,
        description="AI-generated tips: best angles, crowd avoidance, accessibility notes.",
    )
    images: list[str] = Field(default_factory=list)
    rating: Optional[Rating] = None
    scoring: Optional[ScoringMetadata] = None


# ---------------------------------------------------------------------------
# Consolidated recommendation context (passed to AI Orchestrator)
# ---------------------------------------------------------------------------

class RecommendationContext(APIBaseModel):
    """
    All resolved recommendations handed to the AI Orchestrator for day planning.

    This is an intermediate schema — not persisted directly. The orchestrator
    selects from these candidates and embeds chosen items in DayPlan schemas.

    The full context is stored in itineraries.recommendation_context JSONB
    (a schema change recommended in the DB review) for audit and replay.
    """

    hotels: list[HotelRecommendation] = Field(
        max_length=5,
        description="Top hotel candidates, pre-scored and ranked.",
    )
    restaurants_by_day: list[list[RestaurantRecommendation]] = Field(
        description="Outer list = days, inner list = meal slots (breakfast/lunch/dinner).",
    )
    attractions_by_day: list[list[AttractionRecommendation]] = Field(
        description="Outer list = days, inner list = ranked attraction candidates.",
    )
    fallback_used: bool = Field(
        default=False,
        description="True if live API was used because catalogue had <3 results.",
    )
    resolution_notes: list[str] = Field(
        default_factory=list,
        description="Service-layer warnings, e.g. 'No vegan restaurants found; showing vegetarian'.",
    )
