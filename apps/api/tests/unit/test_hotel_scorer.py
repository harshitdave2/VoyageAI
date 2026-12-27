"""
Tests for HotelScorer — scoring logic and edge cases.

Uses mock Hotel ORM objects built with MagicMock.
No database access required.
"""

from __future__ import annotations

from decimal import Decimal

from unittest.mock import MagicMock

import pytest

from models import Hotel
from services.ranking.hotel_scorer import WEIGHTS, HotelScorer


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def make_hotel(
    *,
    name: str = "Test Hotel",
    city: str = "Goa",
    star_rating: int = 3,
    price_bucket: str = "mid-range",
     price_per_night_min: Decimal | None = Decimal("3000"),
    price_per_night_max: Decimal = Decimal("5000"),
    rating: Decimal | None = Decimal("4.2"),
    review_count: int = 500,
    has_wifi: bool = True,
    has_ac: bool = True,
    has_pool: bool = False,
    has_gym: bool = False,
    has_restaurant: bool = False,
    serves_vegetarian: bool = True,
) -> Hotel:
    h = MagicMock(spec=Hotel)
    h.name = name
    h.city = city
    h.star_rating = star_rating
    h.price_bucket = price_bucket
    h.price_per_night_min = price_per_night_min
    h.price_per_night_max = price_per_night_max
    h.rating = rating
    h.review_count = review_count
    h.has_wifi = has_wifi
    h.has_ac = has_ac
    h.has_pool = has_pool
    h.has_gym = has_gym
    h.has_restaurant = has_restaurant
    h.serves_vegetarian = serves_vegetarian
    return h


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestHotelScorerWeights:
    def test_weights_sum_to_one(self):
        assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9


class TestHotelScorerBasic:
    def test_score_returns_float_in_range(self):
        scorer = HotelScorer(budget_per_night=3000.0)
        hotel = make_hotel()
        result = scorer.score(hotel)
        assert 0.0 <= result.score <= 1.0

    def test_score_breakdown_keys_present(self):
        scorer = HotelScorer(budget_per_night=3000.0)
        hotel = make_hotel()
        result = scorer.score(hotel)
        assert "rating" in result.score_breakdown
        assert "budget_fit" in result.score_breakdown
        assert "style_match" in result.score_breakdown

    def test_reason_is_non_empty_string(self):
        scorer = HotelScorer(budget_per_night=3000.0)
        hotel = make_hotel()
        result = scorer.score(hotel)
        assert isinstance(result.reason, str)
        assert len(result.reason) > 0

    def test_is_fallback_default_false(self):
        scorer = HotelScorer(budget_per_night=3000.0)
        hotel = make_hotel()
        result = scorer.score(hotel)
        assert result.is_fallback is False


class TestHotelScorerRanking:
    def test_better_rating_scores_higher(self):
        scorer = HotelScorer(budget_per_night=5000.0)
        hotel_low = make_hotel(rating=Decimal("3.0"), price_per_night_min=Decimal("3000"))
        hotel_high = make_hotel(rating=Decimal("4.8"), price_per_night_min=Decimal("3000"))
        score_low = scorer.score(hotel_low).score
        score_high = scorer.score(hotel_high).score
        assert score_high > score_low

    def test_in_budget_beats_over_budget(self):
        scorer = HotelScorer(budget_per_night=3000.0, accommodation_style="mid-range")
        within = make_hotel(price_per_night_min=Decimal("2500"), rating=Decimal("4.0"))
        over = make_hotel(price_per_night_min=Decimal("6000"), rating=Decimal("4.0"))
        assert scorer.score(within).score > scorer.score(over).score

    def test_style_match_matters(self):
        scorer = HotelScorer(budget_per_night=5000.0, accommodation_style="budget")
        budget_hotel = make_hotel(price_bucket="budget")
        luxury_hotel = make_hotel(price_bucket="luxury")
        assert scorer.score(budget_hotel).score > scorer.score(luxury_hotel).score

    def test_score_all_is_sorted_descending(self):
        scorer = HotelScorer(budget_per_night=4000.0)
        hotels = [
            make_hotel(rating=Decimal("3.0"), name="Low"),
            make_hotel(rating=Decimal("4.5"), name="High"),
            make_hotel(rating=Decimal("4.0"), name="Mid"),
        ]
        scored = scorer.score_all(hotels)
        scores = [s.score for s in scored]
        assert scores == sorted(scores, reverse=True)


class TestHotelScorerAmenityPenalties:
    def test_missing_required_wifi_penalty(self):
        scorer_with = HotelScorer(budget_per_night=3000.0, require_wifi=True)
        scorer_without = HotelScorer(budget_per_night=3000.0, require_wifi=False)
        hotel_no_wifi = make_hotel(has_wifi=False)
        score_penalised = scorer_with.score(hotel_no_wifi).score
        score_normal = scorer_without.score(hotel_no_wifi).score
        assert score_penalised < score_normal

    def test_vegetarian_serving_bonus(self):
        scorer = HotelScorer(budget_per_night=3000.0, prefer_vegetarian=True)
        veg_hotel = make_hotel(serves_vegetarian=True)
        non_veg_hotel = make_hotel(serves_vegetarian=False)
        assert scorer.score(veg_hotel).score > scorer.score(non_veg_hotel).score

    def test_score_never_below_zero(self):
        scorer = HotelScorer(
            budget_per_night=1000.0,
            accommodation_style="budget",
            min_stars=5,
            require_wifi=True,
            require_ac=True,
        )
        worst_hotel = make_hotel(
            star_rating=1,
            price_per_night_min=Decimal("20000"),
            rating=Decimal("1.0"),
            review_count=0,
            has_wifi=False,
            has_ac=False,
            price_bucket="luxury",
        )
        assert scorer.score(worst_hotel).score >= 0.0

    def test_score_never_above_one(self):
        scorer = HotelScorer(budget_per_night=10000.0, prefer_vegetarian=True)
        best_hotel = make_hotel(
            star_rating=5,
            price_per_night_min=Decimal("1000"),
            rating=Decimal("5.0"),
            review_count=50000,
            has_wifi=True,
            has_ac=True,
            has_pool=True,
            price_bucket="mid-range",
        )
        assert scorer.score(best_hotel).score <= 1.0


class TestHotelScorerEdgeCases:
    def test_empty_hotel_list(self):
        scorer = HotelScorer(budget_per_night=3000.0)
        assert scorer.score_all([]) == []

    def test_hotel_with_no_rating(self):
        scorer = HotelScorer(budget_per_night=3000.0)
        hotel = make_hotel(rating=None)
        result = scorer.score(hotel)
        # Should still return a valid score (penalty applied)
        assert 0.0 <= result.score <= 1.0

    def test_hotel_with_no_price(self):
        scorer = HotelScorer(budget_per_night=3000.0)
        hotel = make_hotel(price_per_night_min=None)
        result = scorer.score(hotel)
        assert 0.0 <= result.score <= 1.0
