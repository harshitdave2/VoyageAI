"""
Base scoring primitives shared by all entity scorers.

All functions are pure (no side effects, no I/O) so they are trivially testable.
All return values are in the range [0.0, 1.0] unless documented otherwise.

Design principles:
  - Scores are ADDITIVE (weighted sum), not MULTIPLICATIVE.
    A multiplicative chain kills any item that has a single zero score.
    An additive chain degrades gracefully — a zero dietary score hurts
    but doesn't produce a zero total.
  - EXCEPTION: dietary_hard_constraint() returns 0.0 and the caller MUST
    exclude the item entirely if it returns False (before computing any score).
    This simulates a pre-filter, not a scoring penalty.
  - All weights in the scorer files sum exactly to 1.0.
    Verify with: sum(WEIGHTS.values()) == 1.0
"""

from __future__ import annotations

import math
from decimal import Decimal
from typing import Optional


# ---------------------------------------------------------------------------
# Rating normalization
# ---------------------------------------------------------------------------

def normalize_rating(
    rating: Optional[Decimal | float | None],
    *,
    max_rating: float = 5.0,
    penalty_for_none: float = 0.3,
) -> float:
    """
    Normalize a rating to [0, 1].

    Args:
        rating:          Raw rating (0–5 scale for Google/Zomato).
        max_rating:      Upper bound of the rating scale.
        penalty_for_none: Score assigned when rating is None (unrated items
                          get a mild penalty — they may be good but unverified).

    Returns:
        float in [0.0, 1.0]
    """
    if rating is None:
        return penalty_for_none
    return min(float(rating) / max_rating, 1.0)


# ---------------------------------------------------------------------------
# Budget fit
# ---------------------------------------------------------------------------

def budget_fit(
    price: Optional[Decimal | float | None],
    budget: float,
    *,
    tolerance: float = 0.15,
) -> float:
    """
    Score how well a price fits within a budget.

    Scoring:
      price ≤ budget             → 1.0 (perfect fit)
      budget < price ≤ budget*(1+tolerance) → linearly decays to 0.0
      price > budget*(1+tolerance)           → 0.0 (hard miss)
      price is None              → 0.5 (unknown; mild penalty)

    Args:
        price:     Item price (hotel per_night_min, restaurant cost_for_two, etc.)
        budget:    User's allocated budget for this category.
        tolerance: Fraction over budget that still scores > 0.

    Returns:
        float in [0.0, 1.0]
    """
    if price is None or budget <= 0:
        return 0.5

    price_f = float(price)
    if price_f <= budget:
        return 1.0

    upper = budget * (1.0 + tolerance)
    if price_f >= upper:
        return 0.0

    # Linear decay from 1.0 (at budget) to 0.0 (at upper)
    return 1.0 - (price_f - budget) / (upper - budget)


# ---------------------------------------------------------------------------
# Tag / interest overlap
# ---------------------------------------------------------------------------

def tag_overlap_score(
    item_tags: list[str],
    user_interests: list[str],
    *,
    penalty_for_no_interests: float = 0.5,
) -> float:
    """
    Jaccard-like overlap between item tags and user interests.

    Uses a soft set overlap:
      score = |intersection| / |user_interests|

    This means an item that matches ALL of the user's interests scores 1.0
    even if it has additional tags the user didn't mention.

    Args:
        item_tags:             Tags on the hotel/restaurant/attraction.
        user_interests:        User's interest list from trip preferences.
        penalty_for_no_interests: Score when user has no interests (neutral).

    Returns:
        float in [0.0, 1.0]
    """
    if not user_interests:
        return penalty_for_no_interests

    norm_item = {t.lower().strip() for t in item_tags}
    norm_user = {i.lower().strip() for i in user_interests}

    if not norm_item:
        return 0.0

    intersection = norm_item & norm_user
    return len(intersection) / len(norm_user)


# ---------------------------------------------------------------------------
# Review volume (log scale, prevents huge bias toward review-count giants)
# ---------------------------------------------------------------------------

def review_volume_score(
    review_count: int,
    *,
    soft_max: int = 2000,
) -> float:
    """
    Normalize review count using a log scale.

    log(1 + count) / log(1 + soft_max)

    Items with 0 reviews score 0.0; items near soft_max score ≈ 1.0.
    Items far above soft_max still cap at 1.0.

    Args:
        review_count: Raw review count.
        soft_max:     Reference count for "well-reviewed" (default 2000 for India).

    Returns:
        float in [0.0, 1.0]
    """
    if review_count <= 0:
        return 0.0
    return min(math.log(1 + review_count) / math.log(1 + soft_max), 1.0)


# ---------------------------------------------------------------------------
# Accommodation style match
# ---------------------------------------------------------------------------

# Normalize both hyphen and underscore variants
_STYLE_RANK: dict[str, int] = {
    "budget": 0,
    "mid-range": 1,
    "mid_range": 1,
    "luxury": 2,
}


def accommodation_style_score(
    hotel_price_bucket: Optional[str],
    user_preferred_style: Optional[str],
) -> float:
    """
    Score how well a hotel's price bucket matches the user's style preference.

    Exact match → 1.0
    Adjacent tier → 0.5
    Two tiers apart → 0.0

    Args:
        hotel_price_bucket:   Hotel's price_bucket column value.
        user_preferred_style: User's accommodation_style preference.

    Returns:
        float in [0.0, 1.0]
    """
    if not hotel_price_bucket or not user_preferred_style:
        return 0.5  # Unknown — neutral

    hotel_rank = _STYLE_RANK.get(hotel_price_bucket.lower(), -1)
    user_rank = _STYLE_RANK.get(user_preferred_style.lower(), -1)

    if hotel_rank == -1 or user_rank == -1:
        return 0.5

    distance = abs(hotel_rank - user_rank)
    return max(0.0, 1.0 - distance * 0.5)


# ---------------------------------------------------------------------------
# Star rating fit
# ---------------------------------------------------------------------------

def star_rating_score(star_rating: int, min_stars: int) -> float:
    """
    Score a hotel's star rating against the user's minimum.

    star_rating >= min_stars → 1.0 (fully acceptable)
    one star below min       → 0.4 (might be ok)
    two+ stars below min     → 0.0 (does not meet requirement)

    Returns float in [0.0, 1.0]
    """
    gap = star_rating - min_stars
    if gap >= 0:
        return 1.0
    if gap == -1:
        return 0.4
    return 0.0


# ---------------------------------------------------------------------------
# Dietary hard constraint
# ---------------------------------------------------------------------------

_DIETARY_COLUMN_MAP: dict[str, str] = {
    "vegetarian": "is_vegetarian",
    "vegan": "is_vegan_friendly",
    "jain": "is_jain_friendly",
    "halal": "is_halal",
    "gluten-free": "is_gluten_free",
    "gluten_free": "is_gluten_free",
}


def passes_dietary_constraint(
    restaurant_flags: dict[str, bool],
    dietary_restrictions: list[str],
) -> bool:
    """
    Return True only if the restaurant meets ALL hard dietary constraints.

    This is a FILTER function, not a scorer. If it returns False,
    the caller should exclude the restaurant from ranking entirely.

    Args:
        restaurant_flags:     Dict of {column_name: bool} from the ORM object.
        dietary_restrictions: User's dietary requirements list.

    Returns:
        bool
    """
    for restriction in dietary_restrictions:
        col = _DIETARY_COLUMN_MAP.get(restriction.lower())
        if col and not restaurant_flags.get(col, False):
            return False
    return True


# ---------------------------------------------------------------------------
# Cuisine preference match
# ---------------------------------------------------------------------------

def cuisine_match_score(
    restaurant_cuisines: list[str],
    preferred_cuisines: list[str],
) -> float:
    """
    Score overlap between a restaurant's cuisines and user preferences.

    Uses the same soft overlap logic as tag_overlap_score.
    Neutral (0.5) if user has no cuisine preference.
    """
    return tag_overlap_score(
        restaurant_cuisines,
        preferred_cuisines,
        penalty_for_no_interests=0.5,
    )


# ---------------------------------------------------------------------------
# Duration fit (for attractions)
# ---------------------------------------------------------------------------

def duration_fit_score(
    avg_duration_hours: Optional[Decimal | float | None],
    available_hours_per_day: float = 8.0,
) -> float:
    """
    Score how well an attraction's visit duration fits into a day.

    Attractions that take < 4 hours score 1.0 (easily fit).
    Attractions that take 4–8 hours score 0.7 (takes a half/full day).
    Attractions that take > 8 hours score 0.3 (requires a dedicated day).
    Unknown duration → 0.5

    Returns float in [0.0, 1.0]
    """
    if avg_duration_hours is None:
        return 0.5

    hours = float(avg_duration_hours)
    if hours <= 4.0:
        return 1.0
    if hours <= available_hours_per_day:
        return 0.7
    return 0.3


# ---------------------------------------------------------------------------
# Photography interest bonus
# ---------------------------------------------------------------------------

def photography_score_normalized(
    photography_score: Optional[int],
    user_interests: list[str],
) -> float:
    """
    Score the photography value of an attraction, weighted by user interest.

    If user has 'photography' in interests, the full photography_score
    is factored in. Otherwise, it contributes at 30% weight.

    Args:
        photography_score: 1–10 value from the attractions table.
        user_interests:    User's interests list.

    Returns:
        float in [0.0, 1.0]
    """
    if photography_score is None:
        return 0.3  # Unknown — slight penalty

    raw = photography_score / 10.0
    has_photo_interest = any(
        "photo" in i.lower() for i in user_interests
    )
    return raw if has_photo_interest else raw * 0.3
