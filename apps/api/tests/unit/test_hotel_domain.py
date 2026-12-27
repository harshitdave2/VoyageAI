"""
Unit tests for Hotel domain models — Phase 7B.

Covers:
  HotelStyle enum
  HotelAmenity enum
  style_distance()
  HotelCandidate — creation, frozen invariant, validators, coercions, properties
  RankedHotel    — frozen, score clamping, is_top_pick, summary
  HotelDiscoveryResult — creation, frozen, properties
"""

from __future__ import annotations

from typing import Optional

import pytest
from pydantic import ValidationError

from services.hotels.domain import (
    HotelAmenity,
    HotelCandidate,
    HotelDiscoveryResult,
    HotelStyle,
    RankedHotel,
    style_distance,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_candidate(
    name: str = "Test Hotel",
    city: str = "Jaipur",
    zone: str = "Old City",
    style: HotelStyle = HotelStyle.MID_RANGE,
    rating: Optional[float] = 4.3,
    review_count: int = 3000,
    popularity_score: float = 0.75,
    average_price_per_night: float = 3500.0,
    amenities=None,
    is_recommended: bool = False,
    description: str = "A nice hotel.",
) -> HotelCandidate:
    if amenities is None:
        amenities = [HotelAmenity.WIFI, HotelAmenity.AC]
    return HotelCandidate(
        name=name,
        city=city,
        zone=zone,
        style=style,
        rating=rating,
        review_count=review_count,
        popularity_score=popularity_score,
        average_price_per_night=average_price_per_night,
        amenities=amenities,
        is_recommended=is_recommended,
        description=description,
    )


def _make_ranked(
    hotel: Optional[HotelCandidate] = None,
    score: float = 0.75,
    rank: int = 1,
    is_fallback: bool = False,
) -> RankedHotel:
    return RankedHotel(
        hotel=hotel or _make_candidate(),
        score=score,
        score_breakdown={"budget_match": 0.25, "rating": 0.20},
        reason="Good match.",
        is_fallback=is_fallback,
        rank=rank,
    )


# ===========================================================================
# HotelStyle enum
# ===========================================================================

class TestHotelStyle:
    def test_all_styles_present(self):
        values = {e.value for e in HotelStyle}
        assert "hostel" in values
        assert "budget" in values
        assert "mid_range" in values
        assert "boutique" in values
        assert "luxury" in values

    def test_str_subclass(self):
        assert isinstance(HotelStyle.HOSTEL, str)
        assert HotelStyle.HOSTEL == "hostel"

    def test_round_trip_from_string(self):
        assert HotelStyle("mid_range") == HotelStyle.MID_RANGE
        assert HotelStyle("luxury") == HotelStyle.LUXURY

    def test_invalid_style_raises(self):
        with pytest.raises(ValueError):
            HotelStyle("castle")

    def test_all_values_lowercase(self):
        for style in HotelStyle:
            assert style.value == style.value.lower()


# ===========================================================================
# HotelAmenity enum
# ===========================================================================

class TestHotelAmenity:
    def test_common_amenities_present(self):
        values = {e.value for e in HotelAmenity}
        assert "wifi" in values
        assert "pool" in values
        assert "spa" in values
        assert "gym" in values
        assert "parking" in values

    def test_str_subclass(self):
        assert isinstance(HotelAmenity.WIFI, str)
        assert HotelAmenity.WIFI == "wifi"

    def test_round_trip(self):
        assert HotelAmenity("pool") == HotelAmenity.POOL

    def test_invalid_raises(self):
        with pytest.raises(ValueError):
            HotelAmenity("jacuzzi")


# ===========================================================================
# style_distance()
# ===========================================================================

class TestStyleDistance:
    def test_same_style_distance_zero(self):
        assert style_distance(HotelStyle.MID_RANGE, HotelStyle.MID_RANGE) == 0

    def test_adjacent_styles_distance_one(self):
        assert style_distance(HotelStyle.BUDGET, HotelStyle.MID_RANGE) == 1
        assert style_distance(HotelStyle.MID_RANGE, HotelStyle.BOUTIQUE) == 1

    def test_two_apart_distance_two(self):
        assert style_distance(HotelStyle.HOSTEL, HotelStyle.MID_RANGE) == 2
        assert style_distance(HotelStyle.BUDGET, HotelStyle.BOUTIQUE) == 2

    def test_hostel_to_luxury_distance_four(self):
        assert style_distance(HotelStyle.HOSTEL, HotelStyle.LUXURY) == 4

    def test_distance_is_symmetric(self):
        assert style_distance(HotelStyle.BUDGET, HotelStyle.LUXURY) == \
               style_distance(HotelStyle.LUXURY, HotelStyle.BUDGET)

    def test_all_styles_self_distance_zero(self):
        for style in HotelStyle:
            assert style_distance(style, style) == 0


# ===========================================================================
# HotelCandidate creation and validation
# ===========================================================================

class TestHotelCandidateCreation:
    def test_happy_path(self):
        h = _make_candidate()
        assert h.name == "Test Hotel"
        assert h.city == "Jaipur"
        assert h.style == HotelStyle.MID_RANGE

    def test_auto_uuid_generated(self):
        h1 = _make_candidate()
        h2 = _make_candidate()
        assert h1.hotel_id != h2.hotel_id

    def test_rating_none_allowed(self):
        h = _make_candidate(rating=None)
        assert h.rating is None

    def test_rating_zero_allowed(self):
        h = _make_candidate(rating=0.0)
        assert h.rating == 0.0

    def test_rating_five_allowed(self):
        h = _make_candidate(rating=5.0)
        assert h.rating == 5.0

    def test_rating_above_five_raises(self):
        with pytest.raises(ValidationError):
            _make_candidate(rating=5.1)

    def test_rating_negative_raises(self):
        with pytest.raises(ValidationError):
            _make_candidate(rating=-0.1)

    def test_review_count_zero_allowed(self):
        h = _make_candidate(review_count=0)
        assert h.review_count == 0

    def test_review_count_negative_raises(self):
        with pytest.raises(ValidationError):
            _make_candidate(review_count=-1)

    def test_popularity_zero_allowed(self):
        h = _make_candidate(popularity_score=0.0)
        assert h.popularity_score == 0.0

    def test_popularity_one_allowed(self):
        h = _make_candidate(popularity_score=1.0)
        assert h.popularity_score == 1.0

    def test_popularity_above_one_raises(self):
        with pytest.raises(ValidationError):
            _make_candidate(popularity_score=1.1)

    def test_popularity_negative_raises(self):
        with pytest.raises(ValidationError):
            _make_candidate(popularity_score=-0.01)

    def test_price_zero_allowed(self):
        h = _make_candidate(average_price_per_night=0.0)
        assert h.average_price_per_night == 0.0

    def test_price_negative_raises(self):
        with pytest.raises(ValidationError):
            _make_candidate(average_price_per_night=-100.0)

    def test_blank_name_raises(self):
        with pytest.raises(ValidationError):
            _make_candidate(name="")

    def test_whitespace_name_raises(self):
        with pytest.raises(ValidationError):
            _make_candidate(name="   ")

    def test_blank_city_raises(self):
        with pytest.raises(ValidationError):
            _make_candidate(city="")

    def test_amenities_coerced_from_list(self):
        h = _make_candidate(amenities=[HotelAmenity.WIFI, HotelAmenity.POOL])
        assert isinstance(h.amenities, frozenset)
        assert HotelAmenity.WIFI in h.amenities
        assert HotelAmenity.POOL in h.amenities

    def test_amenities_coerced_from_string_values(self):
        h = _make_candidate(amenities=["wifi", "pool"])
        assert HotelAmenity.WIFI in h.amenities
        assert HotelAmenity.POOL in h.amenities

    def test_amenities_none_becomes_frozenset(self):
        # Construct directly so the default amenities=[WIFI,AC] in helper is bypassed
        h = HotelCandidate(
            name="Test", city="Jaipur", style=HotelStyle.MID_RANGE, amenities=None
        )
        assert h.amenities == frozenset()
        assert isinstance(h.amenities, frozenset)

    def test_amenities_empty_list(self):
        h = _make_candidate(amenities=[])
        assert h.amenities == frozenset()

    def test_amenities_frozenset_input(self):
        h = _make_candidate(amenities=frozenset([HotelAmenity.SPA]))
        assert HotelAmenity.SPA in h.amenities

    def test_style_label_title_case(self):
        h = _make_candidate(style=HotelStyle.MID_RANGE)
        assert h.style_label == "Mid Range"

    def test_style_label_hostel(self):
        h = _make_candidate(style=HotelStyle.HOSTEL)
        assert h.style_label == "Hostel"

    def test_is_free_true_when_zero_price(self):
        h = _make_candidate(average_price_per_night=0.0)
        assert h.is_free is True

    def test_is_free_false_when_nonzero(self):
        h = _make_candidate(average_price_per_night=3500.0)
        assert h.is_free is False

    def test_summary_contains_name(self):
        h = _make_candidate(name="Rambagh Palace")
        assert "Rambagh Palace" in h.summary()

    def test_summary_contains_rating(self):
        h = _make_candidate(rating=4.5)
        assert "4.5" in h.summary()

    def test_summary_contains_price(self):
        h = _make_candidate(average_price_per_night=3500.0)
        assert "3500" in h.summary()

    def test_has_amenity_checker_true(self):
        h = _make_candidate(amenities=[HotelAmenity.POOL])
        assert h.has_amenity[HotelAmenity.POOL] is True

    def test_has_amenity_checker_false(self):
        h = _make_candidate(amenities=[HotelAmenity.WIFI])
        assert h.has_amenity[HotelAmenity.SPA] is False


# ===========================================================================
# HotelCandidate frozen invariant
# ===========================================================================

class TestHotelCandidateFrozen:
    def test_cannot_set_name(self):
        h = _make_candidate()
        with pytest.raises((ValidationError, TypeError)):
            h.name = "New Name"  # type: ignore[misc]

    def test_cannot_set_rating(self):
        h = _make_candidate()
        with pytest.raises((ValidationError, TypeError)):
            h.rating = 3.0  # type: ignore[misc]

    def test_cannot_set_style(self):
        h = _make_candidate()
        with pytest.raises((ValidationError, TypeError)):
            h.style = HotelStyle.LUXURY  # type: ignore[misc]

    def test_cannot_set_amenities(self):
        h = _make_candidate()
        with pytest.raises((ValidationError, TypeError)):
            h.amenities = frozenset()  # type: ignore[misc]


# ===========================================================================
# RankedHotel
# ===========================================================================

class TestRankedHotel:
    def test_creation_happy_path(self):
        r = _make_ranked(score=0.82, rank=1)
        assert r.score == 0.82
        assert r.rank == 1

    def test_is_frozen(self):
        r = _make_ranked()
        with pytest.raises((ValidationError, TypeError)):
            r.score = 0.99  # type: ignore[misc]

    def test_score_clamped_max(self):
        r = _make_ranked(score=1.0)
        assert r.score == 1.0

    def test_score_at_zero(self):
        r = _make_ranked(score=0.0)
        assert r.score == 0.0

    def test_score_above_one_raises(self):
        with pytest.raises(ValidationError):
            _make_ranked(score=1.01)

    def test_score_below_zero_raises(self):
        with pytest.raises(ValidationError):
            _make_ranked(score=-0.01)

    def test_is_top_pick_rank_1(self):
        assert _make_ranked(rank=1).is_top_pick is True

    def test_is_top_pick_rank_3(self):
        assert _make_ranked(rank=3).is_top_pick is True

    def test_not_top_pick_rank_4(self):
        assert _make_ranked(rank=4).is_top_pick is False

    def test_rank_must_be_ge_1(self):
        with pytest.raises(ValidationError):
            _make_ranked(rank=0)

    def test_price_per_night_property(self):
        h = _make_candidate(average_price_per_night=4500.0)
        r = _make_ranked(hotel=h)
        assert r.price_per_night == 4500.0

    def test_summary_contains_rank(self):
        r = _make_ranked(rank=2, score=0.78)
        assert "#2" in r.summary()

    def test_summary_contains_score(self):
        r = _make_ranked(score=0.7800)
        assert "0.7800" in r.summary()

    def test_is_fallback_default_false(self):
        assert _make_ranked().is_fallback is False

    def test_is_fallback_set_true(self):
        assert _make_ranked(is_fallback=True).is_fallback is True


# ===========================================================================
# HotelDiscoveryResult
# ===========================================================================

class TestHotelDiscoveryResult:
    def _make_result(self, n: int = 3) -> HotelDiscoveryResult:
        hotels = tuple(
            _make_ranked(
                hotel=_make_candidate(name=f"Hotel {i}", average_price_per_night=3000.0 + i * 500),
                score=1.0 - i * 0.1,
                rank=i + 1,
            )
            for i in range(n)
        )
        return HotelDiscoveryResult(
            city="Jaipur",
            budget_per_night=4000.0,
            accommodation_style=HotelStyle.MID_RANGE,
            ranked_hotels=hotels,
            total_candidates=10,
        )

    def test_creation_happy_path(self):
        r = self._make_result()
        assert r.city == "Jaipur"
        assert len(r.ranked_hotels) == 3

    def test_is_frozen(self):
        r = self._make_result()
        with pytest.raises((ValidationError, TypeError)):
            r.city = "Goa"  # type: ignore[misc]

    def test_auto_uuid_unique(self):
        r1 = self._make_result()
        r2 = self._make_result()
        assert r1.result_id != r2.result_id

    def test_created_at_is_set(self):
        r = self._make_result()
        assert r.created_at is not None

    def test_top_hotel_is_first(self):
        r = self._make_result(n=3)
        assert r.top_hotel is not None
        assert r.top_hotel.rank == 1

    def test_top_hotel_none_when_empty(self):
        r = HotelDiscoveryResult(city="Jaipur", total_candidates=0)
        assert r.top_hotel is None

    def test_is_empty_true(self):
        r = HotelDiscoveryResult(city="Jaipur", total_candidates=0)
        assert r.is_empty is True

    def test_is_empty_false(self):
        r = self._make_result(n=1)
        assert r.is_empty is False

    def test_recommended_hotels_subset(self):
        rec = _make_ranked(hotel=_make_candidate(is_recommended=True), rank=1)
        normal = _make_ranked(hotel=_make_candidate(is_recommended=False), rank=2)
        r = HotelDiscoveryResult(
            city="Jaipur",
            ranked_hotels=(rec, normal),
            total_candidates=2,
        )
        assert len(r.recommended_hotels) == 1
        assert r.recommended_hotels[0].hotel.is_recommended is True

    def test_get_by_style(self):
        mid = _make_ranked(hotel=_make_candidate(style=HotelStyle.MID_RANGE), rank=1)
        lux = _make_ranked(hotel=_make_candidate(style=HotelStyle.LUXURY), rank=2)
        r = HotelDiscoveryResult(
            city="Jaipur",
            ranked_hotels=(mid, lux),
            total_candidates=2,
        )
        assert len(r.get_by_style(HotelStyle.MID_RANGE)) == 1
        assert len(r.get_by_style(HotelStyle.LUXURY)) == 1
        assert len(r.get_by_style(HotelStyle.HOSTEL)) == 0

    def test_within_budget_filter(self):
        cheap = _make_ranked(hotel=_make_candidate(average_price_per_night=2000.0), rank=1)
        exp = _make_ranked(hotel=_make_candidate(average_price_per_night=8000.0), rank=2)
        r = HotelDiscoveryResult(
            city="Jaipur",
            ranked_hotels=(cheap, exp),
            total_candidates=2,
        )
        within = r.within_budget(3000.0)
        assert len(within) == 1
        assert within[0].hotel.average_price_per_night == 2000.0

    def test_summary_contains_city(self):
        r = self._make_result()
        assert "Jaipur" in r.summary()

    def test_fallback_note_optional(self):
        r = self._make_result()
        assert r.fallback_note is None

    def test_metadata_stored(self):
        r = HotelDiscoveryResult(
            city="Goa",
            total_candidates=5,
            metadata={"top_n": 3},
        )
        assert r.metadata["top_n"] == 3
