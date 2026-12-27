"""
Hotel scoring — Phase 7B.

Deterministic weighted scoring for hotel ranking.
No randomness. No LLM calls.

Scoring dimensions and weights (must sum to 1.0):
  budget_match  0.35  — price proximity to user's budget_per_night
  rating        0.25  — guest rating (0–5 normalised)
  review_count  0.15  — log-scaled credibility signal
  style_match   0.15  — alignment with user's accommodation_style
  popularity    0.10  — provider-normalised popularity [0,1]

budget_match algorithm:
  - If budget_per_night is None → neutral score of 0.5
  - If price <= budget           → score = 1.0 (within budget)
  - If price > budget            → score = max(0, 1 - overshoot_ratio)
    where overshoot_ratio = (price - budget) / budget, capped at 1.0
    so a price 2× the budget scores 0.0.

style_match algorithm:
  - If accommodation_style is None → neutral score of 0.5
  - Exact match     → 1.0
  - Distance 1      → 0.6  (adjacent tier)
  - Distance 2      → 0.2  (two tiers away)
  - Distance 3+     → 0.0  (far tier)

review_count normalisation:
  - log-scaled against _REVIEW_SOFT_MAX = 15_000
  - score = min(log(1 + count) / log(1 + soft_max), 1.0)

Public API:
  WEIGHTS          — dict of weight constants
  HotelScorer      — stateless scoring class
    score_one()    — score a single HotelCandidate
    _budget_score()
    _rating_score()
    _review_score()
    _style_score()
"""

from __future__ import annotations

import math
from typing import Optional

from services.hotels.domain import HotelCandidate, HotelStyle, style_distance

# ---------------------------------------------------------------------------
# Scoring constants
# ---------------------------------------------------------------------------

WEIGHTS: dict[str, float] = {
    "budget_match": 0.35,
    "rating":       0.25,
    "review_count": 0.15,
    "style_match":  0.15,
    "popularity":   0.10,
}

assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9, (
    f"Hotel scorer weights must sum to 1.0, got {sum(WEIGHTS.values())}"
)

# Review count log-scale ceiling
_REVIEW_SOFT_MAX: int = 15_000

# Style distance → raw match score
_STYLE_DISTANCE_SCORES: dict[int, float] = {
    0: 1.0,
    1: 0.6,
    2: 0.2,
}


# ---------------------------------------------------------------------------
# HotelScorer
# ---------------------------------------------------------------------------

class HotelScorer:
    """
    Stateless, deterministic hotel scorer.

    All methods are pure functions (no side-effects, no state).
    Inject this into HotelDiscoveryService for testability.
    """

    def score_one(
        self,
        hotel: HotelCandidate,
        *,
        budget_per_night: Optional[float] = None,
        accommodation_style: Optional[HotelStyle] = None,
    ) -> tuple[float, dict[str, float], str]:
        """
        Compute a composite score for a single HotelCandidate.

        Args:
            hotel:               The candidate to score.
            budget_per_night:    User's nightly budget in INR (or None = no constraint).
            accommodation_style: User's preferred style (or None = no preference).

        Returns:
            Tuple of (score, breakdown, reason):
              score     — float in [0.0, 1.0]
              breakdown — dict with per-dimension weighted contributions
              reason    — human-readable ranking explanation
        """
        # Compute raw dimension scores
        budget_raw = self._budget_score(hotel.average_price_per_night, budget_per_night)
        rating_raw = self._rating_score(hotel.rating)
        review_raw = self._review_score(hotel.review_count)
        style_raw  = self._style_score(hotel.style, accommodation_style)
        pop_raw    = hotel.popularity_score

        # Weighted contributions
        budget_contrib  = WEIGHTS["budget_match"]  * budget_raw
        rating_contrib  = WEIGHTS["rating"]        * rating_raw
        review_contrib  = WEIGHTS["review_count"]  * review_raw
        style_contrib   = WEIGHTS["style_match"]   * style_raw
        pop_contrib     = WEIGHTS["popularity"]    * pop_raw

        # Recommended bonus (soft, max +0.05)
        recommended_delta = 0.05 if hotel.is_recommended else 0.0

        total = (
            budget_contrib + rating_contrib + review_contrib
            + style_contrib + pop_contrib + recommended_delta
        )
        final_score = max(0.0, min(1.0, round(total, 4)))

        breakdown: dict[str, float] = {
            "budget_match":     round(budget_contrib, 4),
            "rating":           round(rating_contrib, 4),
            "review_count":     round(review_contrib, 4),
            "style_match":      round(style_contrib, 4),
            "popularity":       round(pop_contrib, 4),
            "recommended_bonus": round(recommended_delta, 4),
        }

        reason = self._build_reason(
            hotel,
            budget_raw=budget_raw,
            rating_raw=rating_raw,
            style_raw=style_raw,
            budget_per_night=budget_per_night,
        )

        return final_score, breakdown, reason

    # ------------------------------------------------------------------
    # Dimension scorers (static — testable independently)
    # ------------------------------------------------------------------

    @staticmethod
    def _budget_score(price: float, budget: Optional[float]) -> float:
        """
        Score how well a hotel's price fits the user's nightly budget.

        - budget=None → neutral 0.5
        - price <= budget → 1.0 (within budget)
        - price > budget → 1 - (price - budget) / budget, floored at 0.0
          (a hotel costing 2× budget scores 0.0)
        """
        if budget is None or budget <= 0:
            return 0.5
        if price <= budget:
            return 1.0
        overshoot = (price - budget) / budget
        return max(0.0, 1.0 - overshoot)

    @staticmethod
    def _rating_score(rating: Optional[float]) -> float:
        """Normalise rating [0,5] → [0,1]. None → 0.3 (unrated penalty)."""
        if rating is None:
            return 0.3
        return min(rating / 5.0, 1.0)

    @staticmethod
    def _review_score(review_count: int) -> float:
        """Log-scale review count normalisation against _REVIEW_SOFT_MAX."""
        if review_count <= 0:
            return 0.0
        return min(
            math.log(1 + review_count) / math.log(1 + _REVIEW_SOFT_MAX),
            1.0,
        )

    @staticmethod
    def _style_score(
        hotel_style: HotelStyle,
        preferred_style: Optional[HotelStyle],
    ) -> float:
        """
        Score style alignment.

        None preference → neutral 0.5.
        Exact match → 1.0; adjacent → 0.6; two away → 0.2; further → 0.0.
        """
        if preferred_style is None:
            return 0.5
        dist = style_distance(hotel_style, preferred_style)
        return _STYLE_DISTANCE_SCORES.get(dist, 0.0)

    @staticmethod
    def _build_reason(
        hotel: HotelCandidate,
        *,
        budget_raw: float,
        rating_raw: float,
        style_raw: float,
        budget_per_night: Optional[float],
    ) -> str:
        """Build a human-readable one-line ranking explanation."""
        parts: list[str] = []

        if style_raw >= 0.9:
            parts.append(f"exact {hotel.style_label} style match")
        elif style_raw >= 0.5:
            parts.append(f"close style match ({hotel.style_label})")

        if budget_per_night and budget_raw >= 1.0:
            parts.append(f"within budget (₹{hotel.average_price_per_night:.0f}/night)")
        elif budget_per_night and budget_raw >= 0.5:
            parts.append(
                f"slightly over budget (₹{hotel.average_price_per_night:.0f}/night)"
            )
        elif budget_per_night and budget_raw < 0.5:
            parts.append(
                f"over budget (₹{hotel.average_price_per_night:.0f}/night)"
            )

        if rating_raw >= 0.9:
            r = hotel.rating
            parts.append(f"excellent rating ({r:.1f}/5)" if r else "excellent rating")
        elif rating_raw >= 0.76:
            r = hotel.rating
            parts.append(f"good rating ({r:.1f}/5)" if r else "good rating")

        if hotel.is_recommended:
            parts.append("editorial pick")

        if hotel.zone:
            parts.append(f"{hotel.zone} location")

        if not parts:
            return f"{hotel.name} in {hotel.city}."

        return "; ".join(parts).capitalize() + "."
