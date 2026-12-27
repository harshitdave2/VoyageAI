"""
AttractionDiscoveryService — orchestrates attraction discovery, scoring, and ranking.

Phase 7A — no external APIs. Backed by InMemoryAttractionRepository.

Flow:
  1. Fetch candidates from AttractionRepository.search_city()
  2. filter(): Apply hard and soft filters (pace, entry_fee, must_see_only)
  3. rank(): Score all candidates with category match, rating, review count,
             and popularity; sort descending.
  4. Build DiscoveryResult with ranked ScoredAttraction objects.

Scoring weights (must sum to 1.0):
  category_match  0.35  — category alignment with interests + trip style
  rating          0.25  — quality signal (0–5 normalized)
  review_count    0.20  — popularity/credibility (log-scaled)
  popularity      0.20  — provider-normalised popularity signal [0,1]

Score is always in [0.0, 1.0].

Fallback:
  If filtering eliminates all candidates, filters are relaxed and
  DiscoveryResult.fallback_note is populated.

Design mirrors TransportService / BudgetService:
  - Stateless (no database dependencies in Phase 7A)
  - Injectable repository (testable without side effects)
  - Structured logging via structlog
  - DiscoveryResult mirrors RecommendationResult[T] shape
"""

from __future__ import annotations

import math
import time as _time
from typing import Optional

import structlog

from services.attractions.domain import (
    Attraction,
    AttractionCandidate,
    AttractionCategory,
    DiscoveryResult,
    ScoredAttraction,
    TravelPace,
    TripStyle,
)
from services.attractions.exceptions import (
    AttractionFilterError,
    AttractionNotFoundError,
)
from services.attractions.repository import (
    AttractionRepository,
    InMemoryAttractionRepository,
)

logger = structlog.get_logger(__name__)

# ---------------------------------------------------------------------------
# Scoring constants
# ---------------------------------------------------------------------------

WEIGHTS: dict[str, float] = {
    "category_match": 0.35,
    "rating":         0.25,
    "review_count":   0.20,
    "popularity":     0.20,
}

assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9, (
    f"Attraction discovery scorer weights must sum to 1.0, got {sum(WEIGHTS.values())}"
)

# Review count normalisation ceiling (log-scale)
_REVIEW_SOFT_MAX: int = 50_000

# Pace → max attractions per day (used for top-N capping per day, informational)
_PACE_MAX: dict[TravelPace, int] = {
    TravelPace.SLOW:     4,
    TravelPace.MODERATE: 8,
    TravelPace.FAST:     15,
}

# Trip style → boosted categories
_STYLE_CATEGORY_BOOST: dict[TripStyle, list[AttractionCategory]] = {
    TripStyle.CULTURAL:    [AttractionCategory.HERITAGE, AttractionCategory.MUSEUM],
    TripStyle.ADVENTURE:   [AttractionCategory.ADVENTURE, AttractionCategory.NATURE,
                            AttractionCategory.WATERFALL],
    TripStyle.RELAXATION:  [AttractionCategory.BEACH, AttractionCategory.NATURE,
                            AttractionCategory.HILL_STATION],
    TripStyle.PHOTOGRAPHY: [AttractionCategory.PHOTOGRAPHY, AttractionCategory.HERITAGE,
                            AttractionCategory.NATURE, AttractionCategory.WATERFALL],
    TripStyle.PILGRIMAGE:  [AttractionCategory.RELIGIOUS],
    TripStyle.MIXED:       list(AttractionCategory),
}

# Interest keyword → AttractionCategory mapping
_INTEREST_TO_CATEGORIES: dict[str, list[AttractionCategory]] = {
    "heritage":     [AttractionCategory.HERITAGE],
    "history":      [AttractionCategory.HERITAGE, AttractionCategory.MUSEUM],
    "culture":      [AttractionCategory.HERITAGE, AttractionCategory.MUSEUM,
                     AttractionCategory.FOOD],
    "nature":       [AttractionCategory.NATURE, AttractionCategory.WATERFALL,
                     AttractionCategory.HILL_STATION],
    "wildlife":     [AttractionCategory.NATURE],
    "adventure":    [AttractionCategory.ADVENTURE],
    "trekking":     [AttractionCategory.ADVENTURE, AttractionCategory.NATURE],
    "photography":  [AttractionCategory.PHOTOGRAPHY, AttractionCategory.HERITAGE,
                     AttractionCategory.NATURE],
    "religious":    [AttractionCategory.RELIGIOUS],
    "spiritual":    [AttractionCategory.RELIGIOUS],
    "temples":      [AttractionCategory.RELIGIOUS],
    "museum":       [AttractionCategory.MUSEUM],
    "art":          [AttractionCategory.MUSEUM, AttractionCategory.PHOTOGRAPHY],
    "shopping":     [AttractionCategory.SHOPPING],
    "market":       [AttractionCategory.SHOPPING, AttractionCategory.FOOD],
    "nightlife":    [AttractionCategory.NIGHTLIFE],
    "food":         [AttractionCategory.FOOD, AttractionCategory.SHOPPING],
    "beach":        [AttractionCategory.BEACH],
    "water":        [AttractionCategory.BEACH, AttractionCategory.WATERFALL],
    "outdoors":     [AttractionCategory.NATURE, AttractionCategory.ADVENTURE],
    "scenic":       [AttractionCategory.PHOTOGRAPHY, AttractionCategory.NATURE],
    "viewpoint":    [AttractionCategory.PHOTOGRAPHY],
    "pilgrimage":   [AttractionCategory.RELIGIOUS],
    "waterfall":    [AttractionCategory.WATERFALL],
    "hill station": [AttractionCategory.HILL_STATION],
}

# Default top-N to return if not specified
DEFAULT_TOP_N = 10


# ---------------------------------------------------------------------------
# AttractionDiscoveryService
# ---------------------------------------------------------------------------

class AttractionDiscoveryService:
    """
    Orchestrates attraction discovery, scoring, and ranking.

    Default repository: InMemoryAttractionRepository
    Inject a custom repository for integration tests or future live data.

    Usage::

        service = AttractionDiscoveryService()
        result = service.discover(
            city="Jaipur",
            interests=["heritage", "photography"],
            trip_style=TripStyle.CULTURAL,
            pace=TravelPace.MODERATE,
        )
        for scored in result.ranked_attractions:
            print(scored.summary())
    """

    def __init__(
        self,
        repository: Optional[AttractionRepository] = None,
    ) -> None:
        self._repo = repository or InMemoryAttractionRepository()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def discover(
        self,
        city: str,
        interests: Optional[list[str]] = None,
        trip_style: Optional[TripStyle] = None,
        pace: Optional[TravelPace] = None,
        *,
        max_entry_fee: Optional[float] = None,
        min_rating: Optional[float] = None,
        must_see_only: bool = False,
        categories: Optional[list[AttractionCategory]] = None,
        top_n: int = DEFAULT_TOP_N,
    ) -> DiscoveryResult:
        """
        Discover, filter, and rank attractions for a destination city.

        Args:
            city:          Destination city name.
            interests:     User interest keywords (e.g. ["heritage", "food"]).
            trip_style:    Overall trip style influencing category weighting.
            pace:          Travel pace (affects top_n cap per day).
            max_entry_fee: Optional hard cap on entry fee in INR.
            min_rating:    Optional minimum attraction rating (0.0–5.0).
            must_see_only: If True, only return must-see attractions.
            categories:    Optional whitelist of AttractionCategory values.
            top_n:         Maximum number of ranked results to return.

        Returns:
            DiscoveryResult with ranked ScoredAttraction objects.

        Raises:
            AttractionFilterError: If filter parameters are invalid.
            AttractionNotFoundError: If city is unknown AND fallback also empty.
        """
        start = _time.monotonic()

        # Validate filter params
        self._validate_filters(max_entry_fee, min_rating, city)

        normalised_interests = [i.lower().strip() for i in (interests or [])]

        # Step 1: Fetch candidates
        candidates = self._repo.search_city(city)
        total_candidates = len(candidates)

        log = logger.bind(
            city=city,
            interests=normalised_interests,
            trip_style=trip_style.value if trip_style else None,
            pace=pace.value if pace else None,
            total_candidates=total_candidates,
        )
        log.info("attraction_discovery_started")

        fallback_note: Optional[str] = None

        # Step 2: Filter
        filtered = self.filter(
            candidates,
            max_entry_fee=max_entry_fee,
            min_rating=min_rating,
            must_see_only=must_see_only,
            categories=categories,
        )
        filtered_count = len(filtered)

        # Fallback: if filtering removed everything, relax to all candidates
        if total_candidates > 0 and filtered_count == 0:
            filtered = candidates
            filtered_count = len(filtered)
            parts = []
            if must_see_only:
                parts.append("must-see filter relaxed")
            if categories:
                parts.append("category filter relaxed")
            if min_rating is not None:
                parts.append(f"minimum rating ({min_rating}) relaxed")
            if max_entry_fee is not None:
                parts.append(f"max entry fee (₹{max_entry_fee:.0f}) relaxed")
            fallback_note = (
                f"No attractions matched all filters in {city}. "
                + ("Showing broader results: " + ", ".join(parts) if parts else "Showing all.")
            )
            log.info("attraction_discovery_fallback", reason=fallback_note)

        # Step 3: Rank (score and sort)
        scored = self.rank(
            filtered,
            interests=normalised_interests,
            trip_style=trip_style,
        )

        # Mark all as fallback if we relaxed constraints
        if fallback_note:
            scored = [
                ScoredAttraction(
                    attraction=s.attraction,
                    score=s.score,
                    score_breakdown=s.score_breakdown,
                    reason=s.reason,
                    is_fallback=True,
                    rank=s.rank,
                )
                for s in scored
            ]

        # Step 4: Cap to top_n
        top = scored[:max(1, top_n)]

        elapsed_ms = int((_time.monotonic() - start) * 1000)
        log.info(
            "attraction_discovery_complete",
            filtered_count=filtered_count,
            ranked_count=len(top),
            fallback=fallback_note is not None,
            duration_ms=elapsed_ms,
        )

        return DiscoveryResult(
            city=city,
            interests=tuple(normalised_interests),
            trip_style=trip_style,
            pace=pace,
            ranked_attractions=tuple(top),
            total_candidates=total_candidates,
            filtered_count=filtered_count,
            fallback_note=fallback_note,
            metadata={
                "weights": WEIGHTS,
                "top_n": top_n,
                "duration_ms": elapsed_ms,
            },
        )

    def rank(
        self,
        candidates: list[AttractionCandidate],
        *,
        interests: Optional[list[str]] = None,
        trip_style: Optional[TripStyle] = None,
    ) -> list[ScoredAttraction]:
        """
        Score and rank a list of AttractionCandidate objects.

        Scoring dimensions:
          - category_match: alignment with interests + trip style
          - rating:         normalized 0–5 rating (None → 0.3 penalty)
          - review_count:   log-scaled popularity/credibility signal
          - popularity:     provider-normalised [0,1] signal

        Args:
            candidates: Raw candidates from the repository.
            interests:  User interest keywords (pre-normalised to lowercase).
            trip_style: Trip style for category boosting.

        Returns:
            List of ScoredAttraction sorted descending by score (best first).
            Each ScoredAttraction.rank is 1-indexed.
        """
        normalised_interests = [i.lower().strip() for i in (interests or [])]
        scored = []
        for c in candidates:
            attraction = c.to_attraction()
            scored_item = self._score_one(attraction, normalised_interests, trip_style)
            scored.append(scored_item)

        # Sort descending by score
        scored.sort(key=lambda x: x.score, reverse=True)

        # Assign 1-indexed ranks
        ranked = []
        for idx, item in enumerate(scored, start=1):
            ranked.append(
                ScoredAttraction(
                    attraction=item.attraction,
                    score=item.score,
                    score_breakdown=item.score_breakdown,
                    reason=item.reason,
                    is_fallback=item.is_fallback,
                    rank=idx,
                )
            )
        return ranked

    def filter(
        self,
        candidates: list[AttractionCandidate],
        *,
        max_entry_fee: Optional[float] = None,
        min_rating: Optional[float] = None,
        must_see_only: bool = False,
        categories: Optional[list[AttractionCategory]] = None,
    ) -> list[AttractionCandidate]:
        """
        Apply hard filters to a list of AttractionCandidate objects.

        Filters applied (all are hard — failing any filter excludes the item):
          - max_entry_fee:  Exclude attractions where entry_fee > max_entry_fee
          - min_rating:     Exclude attractions where rating < min_rating
                            (unrated attractions pass if min_rating <= 0)
          - must_see_only:  Exclude non-must-see attractions
          - categories:     Exclude attractions not in the whitelist

        Args:
            candidates:    Raw candidates from the repository.
            max_entry_fee: Hard cap on entry fee in INR.
            min_rating:    Minimum acceptable rating (0.0–5.0).
            must_see_only: If True, only return must-see attractions.
            categories:    Whitelist of AttractionCategory values.

        Returns:
            Filtered list of AttractionCandidate.
        """
        result = []
        for c in candidates:
            # Entry fee filter
            if max_entry_fee is not None and c.entry_fee > max_entry_fee:
                continue

            # Rating filter (unrated items: pass if min_rating is 0 or not set)
            if min_rating is not None and min_rating > 0:
                if c.rating is None or c.rating < min_rating:
                    continue

            # Must-see filter
            if must_see_only and not c.is_must_see:
                continue

            # Category filter
            if categories and c.category not in categories:
                continue

            result.append(c)
        return result

    # ------------------------------------------------------------------
    # Internal scoring
    # ------------------------------------------------------------------

    def _score_one(
        self,
        attraction: Attraction,
        interests: list[str],
        trip_style: Optional[TripStyle],
    ) -> ScoredAttraction:
        """Score a single Attraction object. Returns ScoredAttraction (rank=1 placeholder)."""

        # 1. Category match
        cat_raw = self._category_match_score(attraction, interests, trip_style)
        cat_contrib = WEIGHTS["category_match"] * cat_raw

        # 2. Rating
        rating_raw = self._rating_score(attraction.rating)
        rating_contrib = WEIGHTS["rating"] * rating_raw

        # 3. Review count (log-scaled)
        review_raw = self._review_score(attraction.review_count)
        review_contrib = WEIGHTS["review_count"] * review_raw

        # 4. Popularity
        pop_contrib = WEIGHTS["popularity"] * attraction.popularity

        total = cat_contrib + rating_contrib + review_contrib + pop_contrib

        # Must-see bonus (soft, bounded to +0.05)
        must_see_delta = 0.05 if attraction.is_must_see else 0.0

        final_score = max(0.0, min(1.0, total + must_see_delta))

        breakdown = {
            "category_match": round(cat_contrib, 4),
            "rating":         round(rating_contrib, 4),
            "review_count":   round(review_contrib, 4),
            "popularity":     round(pop_contrib, 4),
            "must_see_bonus": round(must_see_delta, 4),
        }

        reason = self._build_reason(attraction, cat_raw, rating_raw, interests)

        return ScoredAttraction(
            attraction=attraction,
            score=round(final_score, 4),
            score_breakdown=breakdown,
            reason=reason,
            rank=1,  # assigned in rank()
        )

    @staticmethod
    def _category_match_score(
        attraction: Attraction,
        interests: list[str],
        trip_style: Optional[TripStyle],
    ) -> float:
        """
        Score category alignment with user interests and trip style.

        1. Collect implied categories from interest keywords.
        2. Add boosted categories from trip style.
        3. If attraction.category is in the union → 1.0
        4. If interests/style are empty → 0.5 (neutral)
        5. Also check tag overlap for partial matches.

        Returns float in [0.0, 1.0].
        """
        if not interests and trip_style is None:
            return 0.5

        implied: set[AttractionCategory] = set()

        # From interests
        for interest in interests:
            for key, cats in _INTEREST_TO_CATEGORIES.items():
                if key in interest or interest in key:
                    implied.update(cats)

        # From trip style
        if trip_style is not None:
            implied.update(_STYLE_CATEGORY_BOOST.get(trip_style, []))

        if not implied:
            return 0.5

        if attraction.category in implied:
            return 1.0

        # Partial: check if any tag matches an interest keyword
        tag_set = set(attraction.tags)
        interest_set = set(interests)
        overlap = tag_set & interest_set
        if overlap:
            return 0.6

        return 0.1

    @staticmethod
    def _rating_score(rating: Optional[float]) -> float:
        """Normalize rating [0,5] → [0,1]. None → 0.3 (unrated penalty)."""
        if rating is None:
            return 0.3
        return min(rating / 5.0, 1.0)

    @staticmethod
    def _review_score(review_count: int) -> float:
        """Log-scale review count normalisation."""
        if review_count <= 0:
            return 0.0
        return min(math.log(1 + review_count) / math.log(1 + _REVIEW_SOFT_MAX), 1.0)

    @staticmethod
    def _build_reason(
        attraction: Attraction,
        cat_raw: float,
        rating_raw: float,
        interests: list[str],
    ) -> str:
        """Build a human-readable ranking explanation."""
        parts: list[str] = []

        if cat_raw >= 0.9:
            parts.append(f"strong match for {attraction.category_label} interest")
        elif cat_raw >= 0.5:
            parts.append(f"partial match for your interests")

        if rating_raw >= 0.85:
            r = attraction.rating
            parts.append(f"highly rated ({r:.1f}/5)" if r else "highly rated")
        elif rating_raw >= 0.7:
            r = attraction.rating
            parts.append(f"well rated ({r:.1f}/5)" if r else "well rated")

        if attraction.is_must_see:
            parts.append("must-see attraction")

        if attraction.is_free:
            parts.append("free entry")
        elif attraction.entry_fee <= 100:
            parts.append(f"budget-friendly (₹{attraction.entry_fee:.0f})")

        if attraction.best_time_of_day:
            parts.append(f"best visited in the {attraction.best_time_of_day}")

        if not parts:
            return f"{attraction.name} in {attraction.city}."

        return "; ".join(parts).capitalize() + "."

    @staticmethod
    def _validate_filters(
        max_entry_fee: Optional[float],
        min_rating: Optional[float],
        city: str,
    ) -> None:
        """Raise AttractionFilterError if filter params are invalid."""
        invalid: list[str] = []
        if max_entry_fee is not None and max_entry_fee < 0:
            invalid.append("max_entry_fee")
        if min_rating is not None and not (0.0 <= min_rating <= 5.0):
            invalid.append("min_rating")
        if invalid:
            raise AttractionFilterError(
                f"Invalid filter parameters: {invalid}. "
                f"max_entry_fee must be ≥ 0; min_rating must be in [0.0, 5.0].",
                city=city,
                invalid_params=invalid,
            )
