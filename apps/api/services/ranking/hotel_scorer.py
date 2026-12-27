"""
HotelScorer — scores Hotel catalogue items against user trip preferences.

Scoring weights (must sum to 1.0):
  rating          0.30  — quality signal (most predictive)
  budget_fit      0.25  — price per night vs allocated hotel budget
  style_match     0.20  — budget / mid-range / luxury tier alignment
  star_rating     0.15  — meets minimum star requirement
  review_volume   0.10  — credibility of rating signal

Explainability:
  Every ScoredHotel carries a score_breakdown dict with the weighted
  contribution of each dimension, so callers (and future AI prompts)
  can quote WHY a hotel was chosen.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional

from models import Hotel
from services.ranking.base_scorer import (
    accommodation_style_score,
    budget_fit,
    normalize_rating,
    review_volume_score,
    star_rating_score,
)

# ---------------------------------------------------------------------------
# Weights — sum must equal 1.0
# ---------------------------------------------------------------------------

WEIGHTS: dict[str, float] = {
    "rating": 0.30,
    "budget_fit": 0.25,
    "style_match": 0.20,
    "star_rating": 0.15,
    "review_volume": 0.10,
}

assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9, "Hotel scorer weights must sum to 1.0"


# ---------------------------------------------------------------------------
# Output type
# ---------------------------------------------------------------------------

@dataclass
class ScoredHotel:
    """Hotel with ranking metadata."""

    hotel: Hotel
    score: float                              # 0.0 – 1.0
    score_breakdown: dict[str, float]         # dimension → weighted contribution
    reason: str                               # human-readable explanation
    is_fallback: bool = False                 # True if relaxed-filter result


# ---------------------------------------------------------------------------
# Scorer
# ---------------------------------------------------------------------------

class HotelScorer:
    """
    Scores a list of Hotel ORM objects against user preference context.

    Usage:
        scorer = HotelScorer(
            budget_per_night=3500,
            accommodation_style="mid_range",
            min_stars=3,
            require_wifi=True,
        )
        scored = scorer.score_all(hotels)
        sorted_hotels = sorted(scored, key=lambda x: x.score, reverse=True)
    """

    def __init__(
        self,
        budget_per_night: float,
        accommodation_style: Optional[str] = None,
        min_stars: int = 3,
        require_wifi: bool = False,
        require_ac: bool = False,
        require_breakfast: bool = False,
        prefer_vegetarian: bool = False,
    ) -> None:
        self.budget_per_night = budget_per_night
        self.accommodation_style = accommodation_style
        self.min_stars = min_stars
        self.require_wifi = require_wifi
        self.require_ac = require_ac
        self.require_breakfast = require_breakfast
        self.prefer_vegetarian = prefer_vegetarian

    def score(self, hotel: Hotel) -> ScoredHotel:
        """Score a single hotel. Returns a ScoredHotel dataclass."""

        # 1. Rating component
        rating_raw = normalize_rating(hotel.rating)
        rating_contrib = WEIGHTS["rating"] * rating_raw

        # 2. Budget fit — use min price as the reference
        budget_raw = budget_fit(
            hotel.price_per_night_min,
            self.budget_per_night,
            tolerance=0.20,
        )
        budget_contrib = WEIGHTS["budget_fit"] * budget_raw

        # 3. Style match
        style_raw = accommodation_style_score(
            hotel.price_bucket, self.accommodation_style
        )
        style_contrib = WEIGHTS["style_match"] * style_raw

        # 4. Star rating
        star_raw = star_rating_score(hotel.star_rating, self.min_stars)
        star_contrib = WEIGHTS["star_rating"] * star_raw

        # 5. Review volume
        volume_raw = review_volume_score(hotel.review_count)
        volume_contrib = WEIGHTS["review_volume"] * volume_raw

        total = (
            rating_contrib
            + budget_contrib
            + style_contrib
            + star_contrib
            + volume_contrib
        )

        # Amenity adjustments (soft bonus/penalty, bounded to ±0.1)
        amenity_delta = 0.0
        if self.require_wifi and not hotel.has_wifi:
            amenity_delta -= 0.08
        if self.require_ac and not hotel.has_ac:
            amenity_delta -= 0.06
        if self.require_breakfast and not hotel.has_restaurant:
            amenity_delta -= 0.05
        if self.prefer_vegetarian and hotel.serves_vegetarian:
            amenity_delta += 0.04

        final_score = max(0.0, min(1.0, total + amenity_delta))

        breakdown = {
            "rating": round(rating_contrib, 4),
            "budget_fit": round(budget_contrib, 4),
            "style_match": round(style_contrib, 4),
            "star_rating": round(star_contrib, 4),
            "review_volume": round(volume_contrib, 4),
            "amenity_delta": round(amenity_delta, 4),
        }

        reason = self._build_reason(
            hotel, rating_raw, budget_raw, style_raw, star_raw
        )

        return ScoredHotel(
            hotel=hotel,
            score=round(final_score, 4),
            score_breakdown=breakdown,
            reason=reason,
        )

    def score_all(self, hotels: list[Hotel]) -> list[ScoredHotel]:
        """Score and sort a list of hotels descending by score."""
        scored = [self.score(h) for h in hotels]
        return sorted(scored, key=lambda x: x.score, reverse=True)

    def _build_reason(
        self,
        hotel: Hotel,
        rating_raw: float,
        budget_raw: float,
        style_raw: float,
        star_raw: float,
    ) -> str:
        """Build a human-readable explanation for why this hotel was chosen."""
        parts = []

        if rating_raw >= 0.8:
            parts.append(f"highly rated ({hotel.rating}/5)")
        elif rating_raw >= 0.6:
            parts.append(f"well rated ({hotel.rating}/5)")

        if budget_raw >= 0.9:
            parts.append("well within budget")
        elif budget_raw >= 0.5:
            parts.append("within acceptable budget range")
        else:
            parts.append("slightly over budget")

        if style_raw >= 0.9:
            parts.append(f"matches {self.accommodation_style} style preference")
        elif style_raw >= 0.5:
            parts.append("close to preferred accommodation style")

        if hotel.star_rating >= self.min_stars:
            parts.append(f"{hotel.star_rating}-star property")

        if hotel.has_wifi:
            parts.append("has WiFi")
        if hotel.has_pool:
            parts.append("has pool")

        if not parts:
            return f"Available option in {hotel.city}"

        return "; ".join(parts).capitalize() + "."
