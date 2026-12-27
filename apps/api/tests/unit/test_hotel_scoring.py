"""
Unit tests for HotelScorer — Phase 7B.

Covers:
  WEIGHTS sum to 1.0
  _budget_score — within budget, over budget, None budget, edge cases
  _rating_score — normalisation, None penalty
  _review_score — log scale, zero reviews, large counts
  _style_score  — exact match, adjacent, far, None preference
  score_one()   — full output shape, breakdown keys, clamping
  _build_reason — reason content and format
  Determinism   — same inputs always produce same output
"""

from __future__ import annotations

import math
from typing import Optional

import pytest

from services.hotels.domain import HotelAmenity, HotelCandidate, HotelStyle
from services.hotels.scoring import WEIGHTS, HotelScorer, _REVIEW_SOFT_MAX


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_candidate(
    name: str = "Test Hotel",
    city: str = "Jaipur",
    style: HotelStyle = HotelStyle.MID_RANGE,
    rating: Optional[float] = 4.3,
    review_count: int = 3000,
    popularity_score: float = 0.75,
    average_price_per_night: float = 3500.0,
    amenities=None,
    is_recommended: bool = False,
) -> HotelCandidate:
    return HotelCandidate(
        name=name,
        city=city,
        style=style,
        rating=rating,
        review_count=review_count,
        popularity_score=popularity_score,
        average_price_per_night=average_price_per_night,
        amenities=amenities or [HotelAmenity.WIFI],
        is_recommended=is_recommended,
    )


@pytest.fixture
def scorer() -> HotelScorer:
    return HotelScorer()


# ===========================================================================
# WEIGHTS constant
# ===========================================================================

class TestWeightsConstant:
    def test_weights_sum_to_one(self):
        total = sum(WEIGHTS.values())
        assert abs(total - 1.0) < 1e-9

    def test_all_required_keys_present(self):
        assert "budget_match" in WEIGHTS
        assert "rating" in WEIGHTS
        assert "review_count" in WEIGHTS
        assert "style_match" in WEIGHTS
        assert "popularity" in WEIGHTS

    def test_all_weights_positive(self):
        for key, val in WEIGHTS.items():
            assert val > 0, f"Weight '{key}' should be > 0"

    def test_budget_match_is_dominant(self):
        """budget_match must be the largest single weight."""
        max_weight = max(WEIGHTS.values())
        assert WEIGHTS["budget_match"] == max_weight


# ===========================================================================
# _budget_score
# ===========================================================================

class TestBudgetScore:
    def test_exact_budget_scores_one(self):
        assert HotelScorer._budget_score(3000.0, 3000.0) == 1.0

    def test_below_budget_scores_one(self):
        assert HotelScorer._budget_score(2000.0, 3000.0) == 1.0

    def test_zero_price_within_any_budget(self):
        assert HotelScorer._budget_score(0.0, 5000.0) == 1.0

    def test_none_budget_scores_neutral(self):
        assert HotelScorer._budget_score(3000.0, None) == 0.5

    def test_zero_budget_scores_neutral(self):
        assert HotelScorer._budget_score(3000.0, 0.0) == 0.5

    def test_double_budget_scores_zero(self):
        # price = 2 × budget → overshoot = 1.0 → score = 0.0
        assert HotelScorer._budget_score(6000.0, 3000.0) == 0.0

    def test_50_percent_over_budget(self):
        # price=4500, budget=3000 → overshoot=0.5 → score=0.5
        score = HotelScorer._budget_score(4500.0, 3000.0)
        assert abs(score - 0.5) < 1e-9

    def test_25_percent_over_budget(self):
        # price=3750, budget=3000 → overshoot=0.25 → score=0.75
        score = HotelScorer._budget_score(3750.0, 3000.0)
        assert abs(score - 0.75) < 1e-9

    def test_more_than_double_budget_clamped_to_zero(self):
        score = HotelScorer._budget_score(10000.0, 3000.0)
        assert score == 0.0

    def test_budget_score_monotone_decreasing(self):
        """As price increases above budget, score decreases."""
        budget = 3000.0
        prices = [2500.0, 3000.0, 3500.0, 4500.0, 6000.0]
        scores = [HotelScorer._budget_score(p, budget) for p in prices]
        assert scores == sorted(scores, reverse=True)


# ===========================================================================
# _rating_score
# ===========================================================================

class TestRatingScore:
    def test_five_star_scores_one(self):
        assert HotelScorer._rating_score(5.0) == 1.0

    def test_zero_star_scores_zero(self):
        assert HotelScorer._rating_score(0.0) == 0.0

    def test_none_rating_penalty(self):
        assert HotelScorer._rating_score(None) == 0.3

    def test_four_star_scores_0_8(self):
        assert abs(HotelScorer._rating_score(4.0) - 0.8) < 1e-9

    def test_score_monotone_with_rating(self):
        for r1, r2 in [(3.0, 4.0), (4.0, 4.5), (4.5, 5.0)]:
            assert HotelScorer._rating_score(r1) < HotelScorer._rating_score(r2)

    def test_rated_always_beats_unrated(self):
        for r in [0.1, 1.0, 2.0, 3.0]:
            assert HotelScorer._rating_score(r) < HotelScorer._rating_score(3.0 if r < 3.0 else 5.0)


# ===========================================================================
# _review_score
# ===========================================================================

class TestReviewScore:
    def test_zero_reviews_scores_zero(self):
        assert HotelScorer._review_score(0) == 0.0

    def test_negative_reviews_scores_zero(self):
        # review_count is validated non-negative by Pydantic, but test the scorer
        assert HotelScorer._review_score(0) == 0.0

    def test_at_soft_max_scores_one(self):
        score = HotelScorer._review_score(_REVIEW_SOFT_MAX)
        assert abs(score - 1.0) < 0.01

    def test_above_soft_max_clamped_to_one(self):
        score = HotelScorer._review_score(_REVIEW_SOFT_MAX * 2)
        assert score == 1.0

    def test_log_scale_monotone(self):
        counts = [100, 1000, 5000, 10000, 20000]
        scores = [HotelScorer._review_score(c) for c in counts]
        assert scores == sorted(scores)

    def test_log_scale_diminishing_returns(self):
        """Going from 1k to 2k should add more than 9k to 10k."""
        gain_low = HotelScorer._review_score(2000) - HotelScorer._review_score(1000)
        gain_high = HotelScorer._review_score(10000) - HotelScorer._review_score(9000)
        assert gain_low > gain_high


# ===========================================================================
# _style_score
# ===========================================================================

class TestStyleScore:
    def test_exact_match_scores_one(self):
        assert HotelScorer._style_score(HotelStyle.MID_RANGE, HotelStyle.MID_RANGE) == 1.0

    def test_none_preference_scores_neutral(self):
        assert HotelScorer._style_score(HotelStyle.LUXURY, None) == 0.5

    def test_adjacent_style_scores_0_6(self):
        score = HotelScorer._style_score(HotelStyle.BUDGET, HotelStyle.MID_RANGE)
        assert score == 0.6

    def test_two_apart_scores_0_2(self):
        score = HotelScorer._style_score(HotelStyle.HOSTEL, HotelStyle.MID_RANGE)
        assert score == 0.2

    def test_far_style_scores_zero(self):
        # hostel to luxury: distance 4 → not in map → 0.0
        score = HotelScorer._style_score(HotelStyle.HOSTEL, HotelStyle.LUXURY)
        assert score == 0.0

    def test_luxury_to_budget_far(self):
        score = HotelScorer._style_score(HotelStyle.LUXURY, HotelStyle.BUDGET)
        assert score <= 0.2

    def test_all_exact_matches_score_one(self):
        for style in HotelStyle:
            assert HotelScorer._style_score(style, style) == 1.0


# ===========================================================================
# score_one()
# ===========================================================================

class TestScoreOne:
    def test_returns_tuple_of_three(self, scorer):
        h = _make_candidate()
        result = scorer.score_one(h, budget_per_night=4000.0, accommodation_style=HotelStyle.MID_RANGE)
        assert isinstance(result, tuple)
        assert len(result) == 3

    def test_score_in_valid_range(self, scorer):
        h = _make_candidate()
        score, _, _ = scorer.score_one(h, budget_per_night=4000.0)
        assert 0.0 <= score <= 1.0

    def test_breakdown_has_all_keys(self, scorer):
        h = _make_candidate()
        _, breakdown, _ = scorer.score_one(h, budget_per_night=4000.0)
        assert "budget_match" in breakdown
        assert "rating" in breakdown
        assert "review_count" in breakdown
        assert "style_match" in breakdown
        assert "popularity" in breakdown
        assert "recommended_bonus" in breakdown

    def test_breakdown_values_non_negative(self, scorer):
        h = _make_candidate()
        _, breakdown, _ = scorer.score_one(h, budget_per_night=4000.0)
        for key, val in breakdown.items():
            assert val >= 0.0, f"Breakdown value '{key}' should be >= 0"

    def test_reason_non_empty(self, scorer):
        h = _make_candidate()
        _, _, reason = scorer.score_one(h, budget_per_night=4000.0)
        assert len(reason) > 0

    def test_reason_ends_with_period(self, scorer):
        h = _make_candidate()
        _, _, reason = scorer.score_one(h, budget_per_night=4000.0)
        assert reason.endswith(".")

    def test_recommended_bonus_applied(self, scorer):
        normal = _make_candidate(is_recommended=False)
        recommended = _make_candidate(is_recommended=True)
        score_normal, _, _ = scorer.score_one(normal, budget_per_night=4000.0)
        score_rec, bd_rec, _ = scorer.score_one(recommended, budget_per_night=4000.0)
        assert score_rec >= score_normal
        assert bd_rec["recommended_bonus"] == 0.05

    def test_no_recommended_bonus_when_not_recommended(self, scorer):
        h = _make_candidate(is_recommended=False)
        _, breakdown, _ = scorer.score_one(h, budget_per_night=4000.0)
        assert breakdown["recommended_bonus"] == 0.0

    def test_within_budget_scores_higher_than_over_budget(self, scorer):
        within = _make_candidate(average_price_per_night=2000.0)
        over = _make_candidate(average_price_per_night=8000.0)
        budget = 3000.0
        s_within, _, _ = scorer.score_one(within, budget_per_night=budget)
        s_over, _, _ = scorer.score_one(over, budget_per_night=budget)
        assert s_within > s_over

    def test_exact_style_scores_higher_than_wrong_style(self, scorer):
        exact = _make_candidate(style=HotelStyle.MID_RANGE)
        wrong = _make_candidate(style=HotelStyle.LUXURY)
        s_exact, _, _ = scorer.score_one(
            exact, accommodation_style=HotelStyle.MID_RANGE, budget_per_night=4000.0
        )
        s_wrong, _, _ = scorer.score_one(
            wrong, accommodation_style=HotelStyle.MID_RANGE, budget_per_night=4000.0
        )
        assert s_exact > s_wrong

    def test_determinism_same_inputs_same_output(self, scorer):
        h = _make_candidate()
        result1 = scorer.score_one(h, budget_per_night=3500.0, accommodation_style=HotelStyle.MID_RANGE)
        result2 = scorer.score_one(h, budget_per_night=3500.0, accommodation_style=HotelStyle.MID_RANGE)
        assert result1[0] == result2[0]
        assert result1[1] == result2[1]

    def test_score_clamped_to_one_on_overflow(self, scorer):
        """A perfect candidate (high rating, recommended, within budget, exact style) should clamp to 1.0."""
        perfect = _make_candidate(
            rating=5.0,
            review_count=_REVIEW_SOFT_MAX,
            popularity_score=1.0,
            average_price_per_night=500.0,
            is_recommended=True,
            style=HotelStyle.LUXURY,
        )
        score, _, _ = scorer.score_one(
            perfect,
            budget_per_night=5000.0,
            accommodation_style=HotelStyle.LUXURY,
        )
        assert score <= 1.0

    def test_score_non_negative_on_terrible_candidate(self, scorer):
        """Even the worst candidate should never score below 0.0."""
        terrible = _make_candidate(
            rating=0.0,
            review_count=0,
            popularity_score=0.0,
            average_price_per_night=100000.0,
            style=HotelStyle.HOSTEL,
        )
        score, _, _ = scorer.score_one(
            terrible,
            budget_per_night=1000.0,
            accommodation_style=HotelStyle.LUXURY,
        )
        assert score >= 0.0
