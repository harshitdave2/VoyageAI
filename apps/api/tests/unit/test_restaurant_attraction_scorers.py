"""
Tests for RestaurantScorer and AttractionScorer.

Covers:
  - Dietary hard constraint filtering (vegetarian, halal, etc.)
  - Meal type scoring
  - Cuisine preference matching
  - Interest matching and category inference for attractions
  - Photography bonus with/without user interest
  - Crowd avoidance penalty
  - Fallback behaviour (exclude_dietary_failures=False)
  - Empty list handling
"""

from __future__ import annotations
from typing import Optional
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from models import Attraction, Restaurant
from services.ranking.restaurant_scorer import WEIGHTS as R_WEIGHTS
from services.ranking.restaurant_scorer import RestaurantScorer
from services.ranking.attraction_scorer import WEIGHTS as A_WEIGHTS
from services.ranking.attraction_scorer import AttractionScorer


# ---------------------------------------------------------------------------
# Shared factory helpers
# ---------------------------------------------------------------------------

def make_restaurant(
    *,
    name: str = "Test Restaurant",
    city: str = "Goa",
    price_bucket: str = "mid-range",
    avg_cost_for_two: Decimal = Decimal("600"),
    rating: Decimal = Decimal("4.2"),
    review_count: int = 300,
    cuisines: list[str] | None = None,
    is_vegetarian: bool = False,
    is_vegan_friendly: bool = False,
    is_jain_friendly: bool = False,
    is_halal: bool = False,
    is_gluten_free: bool = False,
    serves_breakfast: bool = False,
    serves_lunch: bool = True,
    serves_dinner: bool = True,
) -> Restaurant:
    r = MagicMock(spec=Restaurant)
    r.name = name
    r.city = city
    r.price_bucket = price_bucket
    r.avg_cost_for_two = avg_cost_for_two
    r.rating = rating
    r.review_count = review_count
    r.cuisines = cuisines or ["North Indian"]
    r.is_vegetarian = is_vegetarian
    r.is_vegan_friendly = is_vegan_friendly
    r.is_jain_friendly = is_jain_friendly
    r.is_halal = is_halal
    r.is_gluten_free = is_gluten_free
    r.serves_breakfast = serves_breakfast
    r.serves_lunch = serves_lunch
    r.serves_dinner = serves_dinner
    return r


def make_attraction(
    *,
    name: str = "Test Attraction",
    city: str = "Goa",
    category: str = "heritage",
    entry_fee: Decimal = Decimal("100"),
    rating: Decimal = Decimal("4.3"),
    review_count: int = 5000,
    avg_duration_hours: Decimal = Decimal("2.0"),
    photography_score: int = 7,
    best_time_of_day: str = "morning",
    best_season: str = "winter",
    tags: list[str] | None = None,
) -> Attraction:
    a = MagicMock(spec=Attraction)
    a.name = name
    a.city = city
    a.category = category
    a.entry_fee = entry_fee
    a.rating = rating
    a.review_count = review_count
    a.avg_duration_hours = avg_duration_hours
    a.photography_score = photography_score
    a.best_time_of_day = best_time_of_day
    a.best_season = best_season
    a.tags = tags or []
    return a


# ===========================================================================
# RestaurantScorer Tests
# ===========================================================================

class TestRestaurantScorerWeights:
    def test_weights_sum_to_one(self):
        assert abs(sum(R_WEIGHTS.values()) - 1.0) < 1e-9


class TestRestaurantScorerDietaryFilter:
    def test_vegetarian_restaurant_passes_vegetarian_restriction(self):
        scorer = RestaurantScorer(daily_food_budget=1200.0, dietary_restrictions=["vegetarian"])
        veg = make_restaurant(is_vegetarian=True)
        result = scorer.score(veg)
        assert result.passes_dietary_filter is True

    def test_non_vegetarian_fails_vegetarian_restriction(self):
        scorer = RestaurantScorer(daily_food_budget=1200.0, dietary_restrictions=["vegetarian"])
        non_veg = make_restaurant(is_vegetarian=False)
        result = scorer.score(non_veg)
        assert result.passes_dietary_filter is False

    def test_dietary_fail_scores_zero_on_dietary_dimension(self):
        scorer = RestaurantScorer(daily_food_budget=1200.0, dietary_restrictions=["vegetarian"])
        non_veg = make_restaurant(is_vegetarian=False)
        result = scorer.score(non_veg)
        assert result.score_breakdown["dietary_fit"] == 0.0

    def test_score_all_excludes_dietary_failures_by_default(self):
        scorer = RestaurantScorer(daily_food_budget=1200.0, dietary_restrictions=["vegetarian"])
        restaurants = [
            make_restaurant(is_vegetarian=True, name="Veg"),
            make_restaurant(is_vegetarian=False, name="NonVeg"),
        ]
        scored = scorer.score_all(restaurants)
        assert all(s.passes_dietary_filter for s in scored)
        assert len(scored) == 1

    def test_score_all_includes_failures_when_flag_false(self):
        scorer = RestaurantScorer(daily_food_budget=1200.0, dietary_restrictions=["vegetarian"])
        restaurants = [
            make_restaurant(is_vegetarian=True),
            make_restaurant(is_vegetarian=False),
        ]
        scored = scorer.score_all(restaurants, exclude_dietary_failures=False)
        assert len(scored) == 2

    def test_halal_constraint(self):
        scorer = RestaurantScorer(daily_food_budget=1000.0, dietary_restrictions=["halal"])
        halal = make_restaurant(is_halal=True)
        non_halal = make_restaurant(is_halal=False)
        assert scorer.score(halal).passes_dietary_filter is True
        assert scorer.score(non_halal).passes_dietary_filter is False

    def test_no_restrictions_always_passes(self):
        scorer = RestaurantScorer(daily_food_budget=1000.0, dietary_restrictions=[])
        r = make_restaurant(is_vegetarian=False, is_halal=False)
        result = scorer.score(r)
        assert result.passes_dietary_filter is True


class TestRestaurantScorerMealType:
    def test_serves_target_meal_scores_higher(self):
        scorer_dinner = RestaurantScorer(daily_food_budget=1200.0, target_meal="dinner")
        serves_dinner = make_restaurant(serves_dinner=True)
        no_dinner = make_restaurant(serves_dinner=False)
        assert scorer_dinner.score(serves_dinner).score > scorer_dinner.score(no_dinner).score

    def test_breakfast_scorer_prefers_breakfast_places(self):
        scorer = RestaurantScorer(daily_food_budget=800.0, target_meal="breakfast")
        serves = make_restaurant(serves_breakfast=True)
        no_breakfast = make_restaurant(serves_breakfast=False)
        assert scorer.score(serves).score > scorer.score(no_breakfast).score


class TestRestaurantScorerCuisine:
    def test_preferred_cuisine_match_scores_higher(self):
        scorer = RestaurantScorer(
            daily_food_budget=1200.0,
            preferred_cuisines=["Rajasthani", "North Indian"],
        )
        matching = make_restaurant(cuisines=["Rajasthani", "Indian"])
        non_matching = make_restaurant(cuisines=["Greek", "Mediterranean"])
        assert scorer.score(matching).score > scorer.score(non_matching).score


class TestRestaurantScorerEdgeCases:
    def test_empty_list(self):
        scorer = RestaurantScorer(daily_food_budget=1200.0)
        assert scorer.score_all([]) == []

    def test_score_in_range(self):
        scorer = RestaurantScorer(daily_food_budget=1200.0)
        r = make_restaurant()
        result = scorer.score(r)
        assert 0.0 <= result.score <= 1.0

    def test_score_all_sorted_descending(self):
        scorer = RestaurantScorer(daily_food_budget=1200.0)
        restaurants = [
            make_restaurant(rating=Decimal("3.0"), avg_cost_for_two=Decimal("2000")),
            make_restaurant(rating=Decimal("4.5"), avg_cost_for_two=Decimal("600")),
            make_restaurant(rating=Decimal("4.0"), avg_cost_for_two=Decimal("800")),
        ]
        scored = scorer.score_all(restaurants)
        scores = [s.score for s in scored]
        assert scores == sorted(scores, reverse=True)


# ===========================================================================
# AttractionScorer Tests
# ===========================================================================

class TestAttractionScorerWeights:
    def test_weights_sum_to_one(self):
        assert abs(sum(A_WEIGHTS.values()) - 1.0) < 1e-9


class TestAttractionScorerInterestMatch:
    def test_heritage_interest_matches_heritage_category(self):
        scorer = AttractionScorer(
            daily_activities_budget=800.0,
            user_interests=["heritage"],
        )
        heritage = make_attraction(category="heritage")
        nature = make_attraction(category="nature")
        assert scorer.score(heritage).score > scorer.score(nature).score

    def test_photography_interest_boosts_photo_score(self):
        scorer_photo = AttractionScorer(
            daily_activities_budget=800.0,
            user_interests=["photography"],
        )
        scorer_none = AttractionScorer(
            daily_activities_budget=800.0,
            user_interests=[],
        )
        # Use a photography-category attraction so interest_match fires too
        attraction = make_attraction(
            category="photography",
            photography_score=9,
            tags=["photography", "viewpoint"],
        )
        # Photo interest scorer should beat empty interests on a photography-tagged spot
        score_photo = scorer_photo.score(attraction).score
        score_none = scorer_none.score(attraction).score
        assert score_photo > score_none, (
            f"Expected photography interest to boost score: {score_photo} vs {score_none}"
        )

    def test_no_interests_gives_neutral_score(self):
        scorer = AttractionScorer(daily_activities_budget=800.0, user_interests=[])
        attraction = make_attraction()
        result = scorer.score(attraction)
        assert 0.0 <= result.score <= 1.0


class TestAttractionScorerBudget:
    def test_free_entry_always_fits_budget(self):
        scorer = AttractionScorer(daily_activities_budget=100.0)
        free = make_attraction(entry_fee=Decimal("0"))
        paid = make_attraction(entry_fee=Decimal("500"))
        assert scorer.score(free).score_breakdown["budget_fit"] >= scorer.score(paid).score_breakdown["budget_fit"]

    def test_over_budget_reduces_score(self):
        scorer = AttractionScorer(daily_activities_budget=200.0)
        affordable = make_attraction(entry_fee=Decimal("100"))
        expensive = make_attraction(entry_fee=Decimal("2000"))
        assert scorer.score(affordable).score > scorer.score(expensive).score


class TestAttractionScorerCrowdPenalty:
    def test_crowded_place_penalised_when_avoid_crowded(self):
        scorer_avoid = AttractionScorer(
            daily_activities_budget=800.0,
            avoid_crowded=True,
        )
        scorer_normal = AttractionScorer(
            daily_activities_budget=800.0,
            avoid_crowded=False,
        )
        busy = make_attraction(review_count=10000)
        assert scorer_avoid.score(busy).score <= scorer_normal.score(busy).score

    def test_quiet_place_not_penalised_with_avoid_crowded(self):
        scorer = AttractionScorer(daily_activities_budget=800.0, avoid_crowded=True)
        quiet = make_attraction(review_count=100)
        result = scorer.score(quiet)
        assert result.score_breakdown["crowd_delta"] == 0.0


class TestAttractionScorerEdgeCases:
    def test_empty_list(self):
        scorer = AttractionScorer(daily_activities_budget=800.0)
        assert scorer.score_all([]) == []

    def test_score_in_range(self):
        scorer = AttractionScorer(daily_activities_budget=800.0, user_interests=["photography"])
        a = make_attraction()
        result = scorer.score(a)
        assert 0.0 <= result.score <= 1.0

    def test_score_all_sorted_descending(self):
        scorer = AttractionScorer(
            daily_activities_budget=800.0,
            user_interests=["heritage"],
        )
        attractions = [
            make_attraction(category="heritage", rating=Decimal("4.8")),
            make_attraction(category="beach", rating=Decimal("3.5")),
            make_attraction(category="heritage", rating=Decimal("4.0")),
        ]
        scored = scorer.score_all(attractions)
        scores = [s.score for s in scored]
        assert scores == sorted(scores, reverse=True)

    def test_score_never_below_zero(self):
        scorer = AttractionScorer(
            daily_activities_budget=50.0,
            avoid_crowded=True,
        )
        worst = make_attraction(
            entry_fee=Decimal("5000"),
            rating=Decimal("1.0"),
            review_count=100000,
            photography_score=1,
        )
        assert scorer.score(worst).score >= 0.0

    def test_score_never_above_one(self):
        scorer = AttractionScorer(
            daily_activities_budget=10000.0,
            user_interests=["photography", "heritage"],
        )
        best = make_attraction(
            category="photography",
            entry_fee=Decimal("0"),
            rating=Decimal("5.0"),
            review_count=100,
            photography_score=10,
            avg_duration_hours=Decimal("2.0"),
            tags=["photography", "heritage"],
        )
        assert scorer.score(best).score <= 1.0
