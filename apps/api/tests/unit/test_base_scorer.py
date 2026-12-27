"""
Tests for base_scorer.py — all pure function tests, no I/O.

Tests cover:
  - normalize_rating: None penalty, boundary values, overflow clamp
  - budget_fit: within, at, over, tolerance edge, None price
  - tag_overlap_score: exact, partial, no overlap, empty inputs
  - review_volume_score: 0 reviews, scale behaviour
  - accommodation_style_score: exact, adjacent, two-tier, None values
  - star_rating_score: meets, one below, two below
  - passes_dietary_constraint: all pass, partial fail
  - cuisine_match_score: delegated to tag_overlap
  - duration_fit_score: short, medium, long, None
  - photography_score_normalized: with/without photo interest
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from services.ranking.base_scorer import (
    accommodation_style_score,
    budget_fit,
    cuisine_match_score,
    duration_fit_score,
    normalize_rating,
    passes_dietary_constraint,
    photography_score_normalized,
    review_volume_score,
    star_rating_score,
    tag_overlap_score,
)


# ---------------------------------------------------------------------------
# normalize_rating
# ---------------------------------------------------------------------------

class TestNormalizeRating:
    def test_perfect_score(self):
        assert normalize_rating(Decimal("5.0")) == 1.0

    def test_zero_score(self):
        assert normalize_rating(Decimal("0.0")) == 0.0

    def test_midpoint(self):
        result = normalize_rating(Decimal("2.5"))
        assert abs(result - 0.5) < 0.001

    def test_none_returns_penalty(self):
        result = normalize_rating(None)
        assert result == 0.3

    def test_custom_penalty(self):
        result = normalize_rating(None, penalty_for_none=0.1)
        assert result == 0.1

    def test_over_max_clamped_to_one(self):
        result = normalize_rating(6.0)
        assert result == 1.0

    def test_float_input(self):
        result = normalize_rating(4.0)
        assert abs(result - 0.8) < 0.001


# ---------------------------------------------------------------------------
# budget_fit
# ---------------------------------------------------------------------------

class TestBudgetFit:
    def test_within_budget(self):
        assert budget_fit(Decimal("2000"), 3000) == 1.0

    def test_exactly_at_budget(self):
        assert budget_fit(Decimal("3000"), 3000) == 1.0

    def test_slightly_over_within_tolerance(self):
        # 3150 is 5% over 3000 (tolerance=15%) → should score > 0
        result = budget_fit(Decimal("3150"), 3000, tolerance=0.15)
        assert 0.0 < result < 1.0

    def test_over_tolerance_is_zero(self):
        # 4000 > 3000 * 1.15 = 3450 → 0.0
        result = budget_fit(Decimal("4000"), 3000, tolerance=0.15)
        assert result == 0.0

    def test_none_price_returns_neutral(self):
        result = budget_fit(None, 3000)
        assert result == 0.5

    def test_zero_budget_returns_neutral(self):
        result = budget_fit(Decimal("1000"), 0)
        assert result == 0.5

    def test_exact_tolerance_boundary(self):
        # At budget * (1 + tolerance) exactly → should be 0.0
        result = budget_fit(Decimal("3450"), 3000, tolerance=0.15)
        assert result == 0.0


# ---------------------------------------------------------------------------
# tag_overlap_score
# ---------------------------------------------------------------------------

class TestTagOverlapScore:
    def test_full_match(self):
        score = tag_overlap_score(["heritage", "photography"], ["heritage", "photography"])
        assert score == 1.0

    def test_partial_match(self):
        # 1 of 2 user interests matched
        score = tag_overlap_score(["heritage", "beach"], ["heritage", "nature"])
        assert abs(score - 0.5) < 0.001

    def test_no_match(self):
        score = tag_overlap_score(["beach", "nightlife"], ["heritage", "photography"])
        assert score == 0.0

    def test_empty_user_interests_returns_neutral(self):
        score = tag_overlap_score(["heritage"], [])
        assert score == 0.5

    def test_empty_item_tags_returns_zero(self):
        score = tag_overlap_score([], ["heritage"])
        assert score == 0.0

    def test_case_insensitive(self):
        score = tag_overlap_score(["Heritage", "BEACH"], ["heritage"])
        assert score == 1.0

    def test_extra_item_tags_dont_hurt(self):
        # Item has more tags than user interests — score based on user's list
        score = tag_overlap_score(["heritage", "nature", "photography", "beach"], ["heritage"])
        assert score == 1.0


# ---------------------------------------------------------------------------
# review_volume_score
# ---------------------------------------------------------------------------

class TestReviewVolumeScore:
    def test_zero_reviews(self):
        assert review_volume_score(0) == 0.0

    def test_one_review(self):
        result = review_volume_score(1)
        assert 0.0 < result < 1.0

    def test_at_soft_max(self):
        result = review_volume_score(2000)
        assert result == 1.0

    def test_above_soft_max_clamped(self):
        result = review_volume_score(50000)
        assert result == 1.0

    def test_log_scale_is_monotonic(self):
        scores = [review_volume_score(n) for n in [10, 100, 500, 1000, 2000]]
        assert scores == sorted(scores), "Review volume scores should be monotonically increasing"


# ---------------------------------------------------------------------------
# accommodation_style_score
# ---------------------------------------------------------------------------

class TestAccommodationStyleScore:
    def test_exact_match_budget(self):
        assert accommodation_style_score("budget", "budget") == 1.0

    def test_exact_match_luxury(self):
        assert accommodation_style_score("luxury", "luxury") == 1.0

    def test_adjacent_tiers(self):
        result = accommodation_style_score("budget", "mid-range")
        assert abs(result - 0.5) < 0.001

    def test_two_tiers_apart(self):
        result = accommodation_style_score("budget", "luxury")
        assert result == 0.0

    def test_hyphen_vs_underscore_normalized(self):
        # Both "mid-range" and "mid_range" should produce the same result
        r1 = accommodation_style_score("mid-range", "mid-range")
        r2 = accommodation_style_score("mid_range", "mid_range")
        assert r1 == r2 == 1.0

    def test_none_bucket_returns_neutral(self):
        result = accommodation_style_score(None, "budget")
        assert result == 0.5

    def test_none_style_returns_neutral(self):
        result = accommodation_style_score("budget", None)
        assert result == 0.5


# ---------------------------------------------------------------------------
# star_rating_score
# ---------------------------------------------------------------------------

class TestStarRatingScore:
    def test_meets_minimum(self):
        assert star_rating_score(4, 3) == 1.0

    def test_exactly_minimum(self):
        assert star_rating_score(3, 3) == 1.0

    def test_one_star_below(self):
        result = star_rating_score(2, 3)
        assert result == 0.4

    def test_two_stars_below(self):
        result = star_rating_score(1, 3)
        assert result == 0.0


# ---------------------------------------------------------------------------
# passes_dietary_constraint
# ---------------------------------------------------------------------------

class TestPassesDietaryConstraint:
    def test_all_constraints_met(self):
        flags = {"is_vegetarian": True, "is_halal": True}
        assert passes_dietary_constraint(flags, ["vegetarian", "halal"]) is True

    def test_one_constraint_fails(self):
        flags = {"is_vegetarian": True, "is_halal": False}
        assert passes_dietary_constraint(flags, ["vegetarian", "halal"]) is False

    def test_no_constraints_always_passes(self):
        flags = {"is_vegetarian": False}
        assert passes_dietary_constraint(flags, []) is True

    def test_unknown_restriction_ignored(self):
        flags = {"is_vegetarian": True}
        assert passes_dietary_constraint(flags, ["vegan-dolphin"]) is True

    def test_gluten_free_underscore_variant(self):
        flags = {"is_gluten_free": True}
        assert passes_dietary_constraint(flags, ["gluten_free"]) is True

    def test_missing_column_fails(self):
        # If the column is not in flags, it defaults to False
        flags = {}
        assert passes_dietary_constraint(flags, ["vegetarian"]) is False


# ---------------------------------------------------------------------------
# duration_fit_score
# ---------------------------------------------------------------------------

class TestDurationFitScore:
    def test_short_attraction(self):
        assert duration_fit_score(Decimal("1.5")) == 1.0

    def test_medium_attraction(self):
        result = duration_fit_score(Decimal("5.0"))
        assert result == 0.7

    def test_full_day_attraction(self):
        result = duration_fit_score(Decimal("10.0"))
        assert result == 0.3

    def test_none_duration(self):
        result = duration_fit_score(None)
        assert result == 0.5

    def test_exactly_four_hours(self):
        assert duration_fit_score(Decimal("4.0")) == 1.0


# ---------------------------------------------------------------------------
# photography_score_normalized
# ---------------------------------------------------------------------------

class TestPhotographyScoreNormalized:
    def test_with_photo_interest(self):
        result = photography_score_normalized(8, ["photography", "heritage"])
        assert abs(result - 0.8) < 0.001

    def test_without_photo_interest(self):
        result = photography_score_normalized(8, ["heritage"])
        # Only 30% weight when no photo interest
        assert abs(result - 0.24) < 0.01

    def test_none_score_returns_penalty(self):
        result = photography_score_normalized(None, ["photography"])
        assert result == 0.3

    def test_max_score(self):
        result = photography_score_normalized(10, ["photography"])
        assert abs(result - 1.0) < 0.001
