"""
AttractionScorer — scores Attraction catalogue items against user preferences.

Scoring weights (must sum to 1.0):
  interest_match  0.35  — tag overlap with user's declared interests
  rating          0.25  — quality signal
  budget_fit      0.20  — entry_fee vs daily activities budget
  photography     0.15  — photography score (weighted by photo interest)
  duration_fit    0.05  — visit duration fits within a day

Category → interest tag mapping:
  heritage     → ['heritage', 'history', 'culture']
  nature       → ['nature', 'wildlife', 'outdoors']
  photography  → ['photography', 'viewpoint']
  adventure    → ['adventure', 'trekking', 'sports']
  religious    → ['religious', 'spiritual', 'temples']
  museum       → ['museum', 'art', 'history']
  beach        → ['beach', 'water', 'sun']
  hill_station → ['hill station', 'nature', 'scenic']
  ...

This map allows category-based interest inference even when tags are sparse.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from models import Attraction
from services.ranking.base_scorer import (
    budget_fit,
    duration_fit_score,
    normalize_rating,
    photography_score_normalized,
    tag_overlap_score,
)

WEIGHTS: dict[str, float] = {
    "interest_match": 0.35,
    "rating": 0.25,
    "budget_fit": 0.20,
    "photography": 0.15,
    "duration_fit": 0.05,
}

assert (
    abs(sum(WEIGHTS.values()) - 1.0) < 1e-9
), "Attraction scorer weights must sum to 1.0"

# Category → implied interest tags for interest inference
_CATEGORY_TAGS: dict[str, list[str]] = {
    "heritage": ["heritage", "history", "culture", "monument"],
    "nature": ["nature", "wildlife", "outdoors", "green"],
    "adventure": ["adventure", "trekking", "sports", "outdoor"],
    "photography": ["photography", "viewpoint", "scenic"],
    "religious": ["religious", "spiritual", "temple", "pilgrim"],
    "museum": ["museum", "art", "history", "culture"],
    "shopping": ["shopping", "market", "local"],
    "nightlife": ["nightlife", "entertainment", "food"],
    "beach": ["beach", "water", "sun", "sea"],
    "hill_station": ["hill station", "scenic", "nature", "cool"],
    "waterfall": ["waterfall", "nature", "photography", "scenic"],
    "other": [],
}


@dataclass
class ScoredAttraction:
    """Attraction with ranking metadata."""

    attraction: Attraction
    score: float
    score_breakdown: dict[str, float]
    reason: str
    is_fallback: bool = False


class AttractionScorer:
    """
    Scores a list of Attraction ORM objects against user preference context.

    Interest matching is enhanced by category inference — an attraction
    categorized as 'heritage' gets implicit 'history' and 'culture' tags
    even if its tags[] column is sparse.

    Usage:
        scorer = AttractionScorer(
            daily_activities_budget=800,
            user_interests=["photography", "heritage"],
        )
        scored = scorer.score_all(attractions)
    """

    def __init__(
        self,
        daily_activities_budget: float,
        user_interests: Optional[list[str]] = None,
        avoid_crowded: bool = False,
        available_hours_per_day: float = 8.0,
    ) -> None:
        self.daily_activities_budget = daily_activities_budget
        self.user_interests = [i.lower() for i in (user_interests or [])]
        self.avoid_crowded = avoid_crowded
        self.available_hours_per_day = available_hours_per_day

    def _enrich_tags(self, attraction: Attraction) -> list[str]:
        """Merge stored tags with category-implied tags."""
        stored = [t.lower() for t in (attraction.tags or [])]
        implied = _CATEGORY_TAGS.get(attraction.category, [])
        return list(set(stored + implied))

    def score(self, attraction: Attraction) -> ScoredAttraction:
        """Score a single attraction."""

        enriched_tags = self._enrich_tags(attraction)

        # 1. Interest match
        interest_raw = tag_overlap_score(enriched_tags, self.user_interests)
        interest_contrib = WEIGHTS["interest_match"] * interest_raw

        # 2. Rating
        rating_raw = normalize_rating(attraction.rating)
        rating_contrib = WEIGHTS["rating"] * rating_raw

        # 3. Budget fit — use daily_activities_budget as reference
        #    Entry fee is per-person; total for party considered in service layer
        budget_raw = budget_fit(
            attraction.entry_fee,
            self.daily_activities_budget,
            tolerance=0.30,
        )
        budget_contrib = WEIGHTS["budget_fit"] * budget_raw

        # 4. Photography
        photo_raw = photography_score_normalized(
            attraction.photography_score, self.user_interests
        )
        photo_contrib = WEIGHTS["photography"] * photo_raw

        # 5. Duration fit
        duration_raw = duration_fit_score(
            attraction.avg_duration_hours,
            available_hours_per_day=self.available_hours_per_day,
        )
        duration_contrib = WEIGHTS["duration_fit"] * duration_raw

        total = (
            interest_contrib
            + rating_contrib
            + budget_contrib
            + photo_contrib
            + duration_contrib
        )

        # Crowd avoidance penalty
        crowd_delta = 0.0
        if self.avoid_crowded and attraction.review_count > 5000:
            crowd_delta = -0.07  # Reduce score for very busy attractions

        final_score = max(0.0, min(1.0, total + crowd_delta))

        breakdown = {
            "interest_match": round(interest_contrib, 4),
            "rating": round(rating_contrib, 4),
            "budget_fit": round(budget_contrib, 4),
            "photography": round(photo_contrib, 4),
            "duration_fit": round(duration_contrib, 4),
            "crowd_delta": round(crowd_delta, 4),
        }

        reason = self._build_reason(
            attraction, interest_raw, rating_raw, budget_raw, photo_raw
        )

        return ScoredAttraction(
            attraction=attraction,
            score=round(final_score, 4),
            score_breakdown=breakdown,
            reason=reason,
        )

    def score_all(self, attractions: list[Attraction]) -> list[ScoredAttraction]:
        """Score and sort attractions descending by score."""
        scored = [self.score(a) for a in attractions]
        return sorted(scored, key=lambda x: x.score, reverse=True)

    def _build_reason(
        self,
        a: Attraction,
        interest_raw: float,
        rating_raw: float,
        budget_raw: float,
        photo_raw: float,
    ) -> str:
        parts = []

        if interest_raw >= 0.7:
            matched = [i for i in self.user_interests if i in self._enrich_tags(a)]
            if matched:
                parts.append(f"matches your interest in {', '.join(matched[:2])}")

        if photo_raw >= 0.7 and any("photo" in i for i in self.user_interests):
            score = a.photography_score
            if score:
                parts.append(f"excellent photography spot (score: {score}/10)")

        if rating_raw >= 0.8:
            parts.append(f"highly rated ({a.rating}/5)")
        elif rating_raw >= 0.6:
            parts.append(f"well rated ({a.rating}/5)")

        if budget_raw >= 0.9:
            if float(a.entry_fee) == 0:
                parts.append("free entry")
            else:
                parts.append("within activities budget")
        elif budget_raw <= 0.3:
            parts.append("over activities budget")

        if a.best_time_of_day:
            parts.append(f"best visited in the {a.best_time_of_day}")

        return "; ".join(parts).capitalize() + "." if parts else f"Attraction in {a.city}."
