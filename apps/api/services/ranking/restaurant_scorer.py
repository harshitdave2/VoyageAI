"""
RestaurantScorer — scores Restaurant catalogue items against user preferences.

Scoring weights (must sum to 1.0):
  dietary_fit     0.35  — hard/soft match against dietary restrictions
  rating          0.25  — quality signal
  price_fit       0.20  — cost-for-two vs daily food budget
  cuisine_match   0.15  — overlap with preferred cuisines
  meal_service    0.05  — serves the target meal (breakfast/lunch/dinner)

IMPORTANT: dietary_fit uses a SOFT penalty model (0.0 if hard constraint
violated) rather than excluding restaurants pre-query. This means the
scorer itself can surface vegetarian restaurants for vegetarians as top
results. Hard exclusion is applied in CatalogueRepository.get_restaurants()
when dietary_flags are passed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from models import Restaurant
from services.ranking.base_scorer import (
    budget_fit,
    cuisine_match_score,
    normalize_rating,
    passes_dietary_constraint,
    review_volume_score,
)

WEIGHTS: dict[str, float] = {
    "dietary_fit": 0.35,
    "rating": 0.25,
    "price_fit": 0.20,
    "cuisine_match": 0.15,
    "meal_service": 0.05,
}

assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9, "Restaurant scorer weights must sum to 1.0"


@dataclass
class ScoredRestaurant:
    """Restaurant with ranking metadata."""

    restaurant: Restaurant
    score: float
    score_breakdown: dict[str, float]
    reason: str
    passes_dietary_filter: bool
    is_fallback: bool = False


class RestaurantScorer:
    """
    Scores a list of Restaurant ORM objects against user preference context.

    Restaurants that violate hard dietary constraints are marked
    passes_dietary_filter=False but are still scored (so callers can
    decide whether to include them as fallback results).

    Usage:
        scorer = RestaurantScorer(
            daily_food_budget=1200,
            dietary_restrictions=["vegetarian"],
            preferred_cuisines=["North Indian", "Mughlai"],
            target_meal="dinner",
        )
        scored = scorer.score_all(restaurants)
    """

    def __init__(
        self,
        daily_food_budget: float,
        dietary_restrictions: Optional[list[str]] = None,
        preferred_cuisines: Optional[list[str]] = None,
        target_meal: str = "lunch",  # "breakfast" | "lunch" | "dinner"
        num_people: int = 2,
    ) -> None:
        self.daily_food_budget = daily_food_budget
        self.dietary_restrictions = dietary_restrictions or []
        self.preferred_cuisines = preferred_cuisines or []
        self.target_meal = target_meal.lower()
        self.num_people = num_people

        # Per-person budget for a single meal (assume 3 meals/day split ~40% dinner)
        meal_fraction = {"breakfast": 0.2, "lunch": 0.35, "dinner": 0.45}.get(
            self.target_meal, 0.35
        )
        self.budget_for_two = daily_food_budget * meal_fraction * 2

    def score(self, restaurant: Restaurant) -> ScoredRestaurant:
        """Score a single restaurant."""

        # Dietary constraint check
        restaurant_flags = {
            "is_vegetarian": restaurant.is_vegetarian,
            "is_vegan_friendly": restaurant.is_vegan_friendly,
            "is_jain_friendly": restaurant.is_jain_friendly,
            "is_halal": restaurant.is_halal,
            "is_gluten_free": restaurant.is_gluten_free,
        }
        passes = passes_dietary_constraint(restaurant_flags, self.dietary_restrictions)

        # 1. Dietary fit (soft version for scoring)
        dietary_raw = 1.0 if passes else 0.0
        dietary_contrib = WEIGHTS["dietary_fit"] * dietary_raw

        # 2. Rating
        rating_raw = normalize_rating(restaurant.rating)
        rating_contrib = WEIGHTS["rating"] * rating_raw

        # 3. Price fit (cost for two vs budget_for_two)
        price_raw = budget_fit(
            restaurant.avg_cost_for_two,
            self.budget_for_two,
            tolerance=0.25,
        )
        price_contrib = WEIGHTS["price_fit"] * price_raw

        # 4. Cuisine match
        cuisine_raw = cuisine_match_score(
            restaurant.cuisines or [],
            self.preferred_cuisines,
        )
        cuisine_contrib = WEIGHTS["cuisine_match"] * cuisine_raw

        # 5. Meal service
        meal_map = {
            "breakfast": restaurant.serves_breakfast,
            "lunch": restaurant.serves_lunch,
            "dinner": restaurant.serves_dinner,
        }
        serves_meal = meal_map.get(self.target_meal, True)
        meal_raw = 1.0 if serves_meal else 0.3
        meal_contrib = WEIGHTS["meal_service"] * meal_raw

        total = (
            dietary_contrib
            + rating_contrib
            + price_contrib
            + cuisine_contrib
            + meal_contrib
        )
        final_score = max(0.0, min(1.0, total))

        breakdown = {
            "dietary_fit": round(dietary_contrib, 4),
            "rating": round(rating_contrib, 4),
            "price_fit": round(price_contrib, 4),
            "cuisine_match": round(cuisine_contrib, 4),
            "meal_service": round(meal_contrib, 4),
        }

        reason = self._build_reason(
            restaurant, passes, rating_raw, price_raw, cuisine_raw
        )

        return ScoredRestaurant(
            restaurant=restaurant,
            score=round(final_score, 4),
            score_breakdown=breakdown,
            reason=reason,
            passes_dietary_filter=passes,
        )

    def score_all(
        self,
        restaurants: list[Restaurant],
        *,
        exclude_dietary_failures: bool = True,
    ) -> list[ScoredRestaurant]:
        """
        Score and sort a list of restaurants.

        Args:
            exclude_dietary_failures: If True (default), restaurants that fail
                                      hard dietary constraints are excluded from
                                      the returned list. Set False to see fallbacks.
        """
        scored = [self.score(r) for r in restaurants]
        if exclude_dietary_failures:
            scored = [s for s in scored if s.passes_dietary_filter]
        return sorted(scored, key=lambda x: x.score, reverse=True)

    def _build_reason(
        self,
        r: Restaurant,
        passes_dietary: bool,
        rating_raw: float,
        price_raw: float,
        cuisine_raw: float,
    ) -> str:
        parts = []

        if not passes_dietary:
            restrictions = ", ".join(self.dietary_restrictions)
            parts.append(f"⚠ may not meet {restrictions} requirements")

        if r.is_vegetarian:
            parts.append("fully vegetarian")
        elif r.is_vegan_friendly:
            parts.append("vegan-friendly options available")

        if cuisine_raw >= 0.8:
            parts.append(f"serves preferred cuisines ({', '.join(r.cuisines[:2])})")
        elif r.cuisines:
            parts.append(f"serves {', '.join(r.cuisines[:2])}")

        if rating_raw >= 0.8:
            parts.append(f"highly rated ({r.rating}/5)")
        elif rating_raw >= 0.6:
            parts.append(f"well rated ({r.rating}/5)")

        if price_raw >= 0.9:
            parts.append("well within food budget")
        elif price_raw <= 0.3:
            parts.append("over food budget")

        return "; ".join(parts).capitalize() + "." if parts else f"Restaurant in {r.city}."
