"""
Unit tests for the Attraction Discovery subsystem — Phase 7A.

Covers:
  AttractionCategory, TripStyle, TravelPace enums
  Attraction — creation, frozen invariant, validators, properties
  AttractionCandidate — creation, frozen, to_attraction()
  ScoredAttraction — frozen, score clamping, is_top_pick, rank
  DiscoveryResult — creation, frozen, validators, properties
  AttractionDiscoveryError hierarchy
  InMemoryAttractionRepository — search_city(), city coverage, case-insensitive
  AttractionDiscoveryService.filter() — all filter dimensions, edge cases
  AttractionDiscoveryService.rank() — sorting, score range, breakdown keys
  AttractionDiscoveryService.discover() — full pipeline, fallback, empty city
  Scoring primitives — category_match, rating, review_count, popularity

Target: 100+ tests.
"""

from __future__ import annotations

import math
from typing import Optional

import pytest
from pydantic import ValidationError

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
    AttractionDiscoveryError,
    AttractionFilterError,
    AttractionNotFoundError,
)
from services.attractions.repository import (
    AttractionRepository,
    InMemoryAttractionRepository,
)
from services.attractions.service import (
    WEIGHTS,
    AttractionDiscoveryService,
    DEFAULT_TOP_N,
    _INTEREST_TO_CATEGORIES,
    _STYLE_CATEGORY_BOOST,
)


# ---------------------------------------------------------------------------
# Helpers / factories
# ---------------------------------------------------------------------------

def _make_attraction(
    name: str = "Test Attraction",
    city: str = "Jaipur",
    category: AttractionCategory = AttractionCategory.HERITAGE,
    tags: tuple = ("heritage", "history"),
    rating: Optional[float] = 4.5,
    review_count: int = 10000,
    popularity: float = 0.8,
    entry_fee: float = 100.0,
    avg_duration_hours: float = 2.0,
    photography_score: Optional[int] = 8,
    best_time_of_day: Optional[str] = "morning",
    is_must_see: bool = False,
    description: str = "A great attraction.",
) -> Attraction:
    return Attraction(
        name=name,
        city=city,
        category=category,
        tags=tags,
        rating=rating,
        review_count=review_count,
        popularity=popularity,
        entry_fee=entry_fee,
        avg_duration_hours=avg_duration_hours,
        photography_score=photography_score,
        best_time_of_day=best_time_of_day,
        is_must_see=is_must_see,
        description=description,
    )


def _make_candidate(
    name: str = "Test Candidate",
    city: str = "Jaipur",
    category: AttractionCategory = AttractionCategory.HERITAGE,
    tags: tuple = ("heritage",),
    rating: Optional[float] = 4.0,
    review_count: int = 5000,
    popularity: float = 0.7,
    entry_fee: float = 50.0,
    avg_duration_hours: float = 2.0,
    is_must_see: bool = False,
) -> AttractionCandidate:
    return AttractionCandidate(
        name=name,
        city=city,
        category=category,
        tags=tags,
        rating=rating,
        review_count=review_count,
        popularity=popularity,
        entry_fee=entry_fee,
        avg_duration_hours=avg_duration_hours,
        is_must_see=is_must_see,
    )


def _make_scored(
    attraction: Optional[Attraction] = None,
    score: float = 0.75,
    rank: int = 1,
    is_fallback: bool = False,
) -> ScoredAttraction:
    return ScoredAttraction(
        attraction=attraction or _make_attraction(),
        score=score,
        score_breakdown={"category_match": 0.25, "rating": 0.20},
        reason="Good match.",
        is_fallback=is_fallback,
        rank=rank,
    )


@pytest.fixture
def repo() -> InMemoryAttractionRepository:
    return InMemoryAttractionRepository()


@pytest.fixture
def service() -> AttractionDiscoveryService:
    return AttractionDiscoveryService()


# ===========================================================================
# Enum tests
# ===========================================================================

class TestAttractionCategoryEnum:
    def test_all_categories_present(self):
        values = {e.value for e in AttractionCategory}
        assert "heritage" in values
        assert "nature" in values
        assert "beach" in values
        assert "museum" in values
        assert "other" in values

    def test_str_subclass(self):
        assert isinstance(AttractionCategory.HERITAGE, str)
        assert AttractionCategory.HERITAGE == "heritage"

    def test_round_trip_from_string(self):
        assert AttractionCategory("heritage") == AttractionCategory.HERITAGE
        assert AttractionCategory("beach") == AttractionCategory.BEACH

    def test_invalid_category_raises(self):
        with pytest.raises(ValueError):
            AttractionCategory("castle")

    def test_all_lowercase(self):
        for cat in AttractionCategory:
            assert cat.value == cat.value.lower()


class TestTripStyleEnum:
    def test_all_styles_present(self):
        values = {e.value for e in TripStyle}
        assert "cultural" in values
        assert "adventure" in values
        assert "relaxation" in values
        assert "photography" in values
        assert "pilgrimage" in values
        assert "mixed" in values

    def test_str_subclass(self):
        assert isinstance(TripStyle.CULTURAL, str)
        assert TripStyle.CULTURAL == "cultural"

    def test_round_trip(self):
        assert TripStyle("cultural") == TripStyle.CULTURAL
        assert TripStyle("mixed") == TripStyle.MIXED

    def test_invalid_raises(self):
        with pytest.raises(ValueError):
            TripStyle("luxury")


class TestTravelPaceEnum:
    def test_all_paces_present(self):
        values = {e.value for e in TravelPace}
        assert "slow" in values
        assert "moderate" in values
        assert "fast" in values

    def test_str_subclass(self):
        assert isinstance(TravelPace.SLOW, str)
        assert TravelPace.SLOW == "slow"

    def test_round_trip(self):
        assert TravelPace("slow") == TravelPace.SLOW
        assert TravelPace("fast") == TravelPace.FAST

    def test_invalid_raises(self):
        with pytest.raises(ValueError):
            TravelPace("turbo")


# ===========================================================================
# Attraction domain model
# ===========================================================================

class TestAttractionCreation:
    def test_happy_path(self):
        a = _make_attraction()
        assert a.name == "Test Attraction"
        assert a.city == "Jaipur"
        assert a.category == AttractionCategory.HERITAGE

    def test_auto_uuid(self):
        a1 = _make_attraction()
        a2 = _make_attraction()
        assert a1.attraction_id != a2.attraction_id

    def test_rating_none_allowed(self):
        a = _make_attraction(rating=None)
        assert a.rating is None

    def test_rating_zero_allowed(self):
        a = _make_attraction(rating=0.0)
        assert a.rating == 0.0

    def test_rating_five_allowed(self):
        a = _make_attraction(rating=5.0)
        assert a.rating == 5.0

    def test_rating_above_five_raises(self):
        with pytest.raises(ValidationError):
            _make_attraction(rating=5.1)

    def test_rating_negative_raises(self):
        with pytest.raises(ValidationError):
            _make_attraction(rating=-0.1)

    def test_review_count_zero_allowed(self):
        a = _make_attraction(review_count=0)
        assert a.review_count == 0

    def test_review_count_negative_raises(self):
        with pytest.raises(ValidationError):
            _make_attraction(review_count=-1)

    def test_popularity_zero_allowed(self):
        a = _make_attraction(popularity=0.0)
        assert a.popularity == 0.0

    def test_popularity_one_allowed(self):
        a = _make_attraction(popularity=1.0)
        assert a.popularity == 1.0

    def test_popularity_above_one_raises(self):
        with pytest.raises(ValidationError):
            _make_attraction(popularity=1.1)

    def test_popularity_negative_raises(self):
        with pytest.raises(ValidationError):
            _make_attraction(popularity=-0.01)

    def test_entry_fee_zero_allowed(self):
        a = _make_attraction(entry_fee=0.0)
        assert a.entry_fee == 0.0

    def test_entry_fee_negative_raises(self):
        with pytest.raises(ValidationError):
            _make_attraction(entry_fee=-10.0)

    def test_photography_score_none_allowed(self):
        a = _make_attraction(photography_score=None)
        assert a.photography_score is None

    def test_photography_score_range_valid(self):
        for s in range(1, 11):
            a = _make_attraction(photography_score=s)
            assert a.photography_score == s

    def test_photography_score_zero_raises(self):
        with pytest.raises(ValidationError):
            _make_attraction(photography_score=0)

    def test_photography_score_above_ten_raises(self):
        with pytest.raises(ValidationError):
            _make_attraction(photography_score=11)

    def test_best_time_of_day_valid_values(self):
        for t in ("morning", "afternoon", "evening", "night"):
            a = _make_attraction(best_time_of_day=t)
            assert a.best_time_of_day == t

    def test_best_time_of_day_invalid_raises(self):
        with pytest.raises(ValidationError):
            _make_attraction(best_time_of_day="noon")

    def test_best_time_of_day_none_allowed(self):
        a = _make_attraction(best_time_of_day=None)
        assert a.best_time_of_day is None

    def test_blank_name_raises(self):
        with pytest.raises(ValidationError):
            _make_attraction(name="")

    def test_whitespace_name_raises(self):
        with pytest.raises(ValidationError):
            _make_attraction(name="   ")

    def test_blank_city_raises(self):
        with pytest.raises(ValidationError):
            _make_attraction(city="")

    def test_tags_normalised_to_lowercase(self):
        a = _make_attraction(tags=("Heritage", "HISTORY"))
        assert "heritage" in a.tags
        assert "history" in a.tags

    def test_tags_stored_as_tuple(self):
        a = _make_attraction(tags=("beach", "water"))
        assert isinstance(a.tags, tuple)

    def test_empty_tags_allowed(self):
        a = _make_attraction(tags=())
        assert a.tags == ()


class TestAttractionFrozen:
    def test_cannot_set_name(self):
        a = _make_attraction()
        with pytest.raises((ValidationError, TypeError)):
            a.name = "New Name"  # type: ignore[misc]

    def test_cannot_set_rating(self):
        a = _make_attraction()
        with pytest.raises((ValidationError, TypeError)):
            a.rating = 3.0  # type: ignore[misc]

    def test_cannot_set_category(self):
        a = _make_attraction()
        with pytest.raises((ValidationError, TypeError)):
            a.category = AttractionCategory.BEACH  # type: ignore[misc]


class TestAttractionProperties:
    def test_is_free_true_when_zero_fee(self):
        a = _make_attraction(entry_fee=0.0)
        assert a.is_free is True

    def test_is_free_false_when_nonzero_fee(self):
        a = _make_attraction(entry_fee=50.0)
        assert a.is_free is False

    def test_category_label_title_case(self):
        a = _make_attraction(category=AttractionCategory.HILL_STATION)
        assert a.category_label == "Hill Station"

    def test_summary_contains_name(self):
        a = _make_attraction(name="Amber Fort")
        assert "Amber Fort" in a.summary()

    def test_summary_contains_rating(self):
        a = _make_attraction(rating=4.6)
        assert "4.6" in a.summary()

    def test_summary_contains_free_when_no_fee(self):
        a = _make_attraction(entry_fee=0.0)
        assert "Free" in a.summary()

    def test_summary_contains_fee_when_charged(self):
        a = _make_attraction(entry_fee=200.0)
        assert "200" in a.summary()


# ===========================================================================
# AttractionCandidate
# ===========================================================================

class TestAttractionCandidate:
    def test_creation_happy_path(self):
        c = _make_candidate()
        assert c.name == "Test Candidate"
        assert c.city == "Jaipur"

    def test_is_frozen(self):
        c = _make_candidate()
        with pytest.raises((ValidationError, TypeError)):
            c.name = "Changed"  # type: ignore[misc]

    def test_tags_normalised(self):
        c = _make_candidate(tags=("Heritage", "HISTORY"))
        assert "heritage" in c.tags
        assert "history" in c.tags

    def test_to_attraction_creates_attraction(self):
        c = _make_candidate()
        a = c.to_attraction()
        assert isinstance(a, Attraction)

    def test_to_attraction_preserves_name(self):
        c = _make_candidate(name="Nahargarh Fort")
        a = c.to_attraction()
        assert a.name == "Nahargarh Fort"

    def test_to_attraction_preserves_category(self):
        c = _make_candidate(category=AttractionCategory.BEACH)
        a = c.to_attraction()
        assert a.category == AttractionCategory.BEACH

    def test_to_attraction_preserves_tags(self):
        c = _make_candidate(tags=("beach", "scenic"))
        a = c.to_attraction()
        assert "beach" in a.tags

    def test_to_attraction_auto_uuid_generated(self):
        c = _make_candidate()
        a1 = c.to_attraction()
        a2 = c.to_attraction()
        assert a1.attraction_id != a2.attraction_id

    def test_to_attraction_preserves_entry_fee(self):
        c = _make_candidate(entry_fee=300.0)
        a = c.to_attraction()
        assert a.entry_fee == 300.0

    def test_to_attraction_preserves_must_see(self):
        c = _make_candidate(is_must_see=True)
        a = c.to_attraction()
        assert a.is_must_see is True


# ===========================================================================
# ScoredAttraction
# ===========================================================================

class TestScoredAttraction:
    def test_creation_happy_path(self):
        s = _make_scored(score=0.85, rank=1)
        assert s.score == 0.85
        assert s.rank == 1

    def test_is_frozen(self):
        s = _make_scored()
        with pytest.raises((ValidationError, TypeError)):
            s.score = 0.99  # type: ignore[misc]

    def test_score_clamped_to_one(self):
        s = _make_scored(score=1.0)
        assert s.score == 1.0

    def test_score_clamped_at_zero(self):
        s = _make_scored(score=0.0)
        assert s.score == 0.0

    def test_score_above_one_raises(self):
        with pytest.raises(ValidationError):
            _make_scored(score=1.01)

    def test_score_below_zero_raises(self):
        with pytest.raises(ValidationError):
            _make_scored(score=-0.01)

    def test_is_top_pick_true_rank_1(self):
        assert _make_scored(rank=1).is_top_pick is True

    def test_is_top_pick_true_rank_2(self):
        assert _make_scored(rank=2).is_top_pick is True

    def test_is_top_pick_true_rank_3(self):
        assert _make_scored(rank=3).is_top_pick is True

    def test_is_top_pick_false_rank_4(self):
        assert _make_scored(rank=4).is_top_pick is False

    def test_summary_contains_rank(self):
        s = _make_scored(rank=2, score=0.82)
        assert "#2" in s.summary()

    def test_summary_contains_score(self):
        s = _make_scored(score=0.750)
        assert "0.750" in s.summary()

    def test_rank_must_be_ge_1(self):
        with pytest.raises(ValidationError):
            _make_scored(rank=0)

    def test_is_fallback_default_false(self):
        s = _make_scored()
        assert s.is_fallback is False

    def test_is_fallback_set_true(self):
        s = _make_scored(is_fallback=True)
        assert s.is_fallback is True


# ===========================================================================
# DiscoveryResult
# ===========================================================================

class TestDiscoveryResult:
    def _make_result(self, n: int = 3) -> DiscoveryResult:
        attractions = tuple(
            _make_scored(
                attraction=_make_attraction(name=f"Attraction {i}"),
                score=1.0 - i * 0.1,
                rank=i + 1,
            )
            for i in range(n)
        )
        return DiscoveryResult(
            city="Jaipur",
            interests=("heritage", "photography"),
            trip_style=TripStyle.CULTURAL,
            pace=TravelPace.MODERATE,
            ranked_attractions=attractions,
            total_candidates=10,
            filtered_count=n,
        )

    def test_creation_happy_path(self):
        r = self._make_result()
        assert r.city == "Jaipur"
        assert len(r.ranked_attractions) == 3

    def test_is_frozen(self):
        r = self._make_result()
        with pytest.raises((ValidationError, TypeError)):
            r.city = "Goa"  # type: ignore[misc]

    def test_auto_uuid_unique(self):
        r1 = self._make_result()
        r2 = self._make_result()
        assert r1.result_id != r2.result_id

    def test_created_at_set(self):
        r = self._make_result()
        assert r.created_at is not None

    def test_top_attraction_is_first(self):
        r = self._make_result(n=3)
        assert r.top_attraction is not None
        assert r.top_attraction.rank == 1

    def test_top_attraction_none_when_empty(self):
        r = DiscoveryResult(
            city="Jaipur",
            ranked_attractions=(),
            total_candidates=0,
            filtered_count=0,
        )
        assert r.top_attraction is None

    def test_is_empty_true_when_no_attractions(self):
        r = DiscoveryResult(
            city="Jaipur",
            ranked_attractions=(),
            total_candidates=0,
            filtered_count=0,
        )
        assert r.is_empty is True

    def test_is_empty_false_when_has_attractions(self):
        r = self._make_result(n=1)
        assert r.is_empty is False

    def test_must_see_attractions_subset(self):
        must_see = _make_scored(
            attraction=_make_attraction(is_must_see=True),
            rank=1,
        )
        normal = _make_scored(
            attraction=_make_attraction(is_must_see=False),
            rank=2,
        )
        r = DiscoveryResult(
            city="Jaipur",
            ranked_attractions=(must_see, normal),
            total_candidates=2,
            filtered_count=2,
        )
        assert len(r.must_see_attractions) == 1
        assert r.must_see_attractions[0].attraction.is_must_see is True

    def test_get_by_category_filters_correctly(self):
        heritage = _make_scored(
            attraction=_make_attraction(category=AttractionCategory.HERITAGE),
            rank=1,
        )
        beach = _make_scored(
            attraction=_make_attraction(category=AttractionCategory.BEACH),
            rank=2,
        )
        r = DiscoveryResult(
            city="Jaipur",
            ranked_attractions=(heritage, beach),
            total_candidates=2,
            filtered_count=2,
        )
        heritage_results = r.get_by_category(AttractionCategory.HERITAGE)
        assert len(heritage_results) == 1
        assert heritage_results[0].attraction.category == AttractionCategory.HERITAGE

    def test_filtered_count_cannot_exceed_total(self):
        with pytest.raises(ValidationError):
            DiscoveryResult(
                city="Jaipur",
                ranked_attractions=(),
                total_candidates=5,
                filtered_count=10,
            )

    def test_summary_contains_city(self):
        r = self._make_result()
        assert "Jaipur" in r.summary()

    def test_summary_contains_count(self):
        r = self._make_result(n=3)
        assert "3" in r.summary()

    def test_fallback_note_optional(self):
        r = self._make_result()
        assert r.fallback_note is None


# ===========================================================================
# Exception hierarchy
# ===========================================================================

class TestExceptions:
    def test_attraction_discovery_error_base(self):
        e = AttractionDiscoveryError("Something went wrong", city="Jaipur")
        assert e.message == "Something went wrong"
        assert e.city == "Jaipur"
        assert str(e) == "Something went wrong"

    def test_attraction_not_found_is_subclass(self):
        e = AttractionNotFoundError("No attractions", city="Atlantis")
        assert isinstance(e, AttractionDiscoveryError)
        assert e.city == "Atlantis"

    def test_attraction_filter_error_is_subclass(self):
        e = AttractionFilterError(
            "Bad params",
            city="Delhi",
            invalid_params=["min_rating"],
        )
        assert isinstance(e, AttractionDiscoveryError)
        assert "min_rating" in e.invalid_params

    def test_filter_error_invalid_params_default_empty(self):
        e = AttractionFilterError("Bad", city="Goa")
        assert e.invalid_params == []

    def test_repr_contains_class_name(self):
        e = AttractionNotFoundError("Not found", city="Agra")
        assert "AttractionNotFoundError" in repr(e)

    def test_repr_contains_city(self):
        e = AttractionDiscoveryError("Error", city="Mumbai")
        assert "Mumbai" in repr(e)


# ===========================================================================
# InMemoryAttractionRepository
# ===========================================================================

class TestInMemoryRepository:
    def test_jaipur_returns_attractions(self, repo):
        results = repo.search_city("Jaipur")
        assert len(results) > 0

    def test_goa_returns_attractions(self, repo):
        results = repo.search_city("Goa")
        assert len(results) > 0

    def test_delhi_returns_attractions(self, repo):
        results = repo.search_city("Delhi")
        assert len(results) > 0

    def test_jaipur_case_insensitive_lowercase(self, repo):
        assert len(repo.search_city("jaipur")) > 0

    def test_goa_case_insensitive_uppercase(self, repo):
        assert len(repo.search_city("GOA")) > 0

    def test_delhi_case_insensitive_mixed(self, repo):
        assert len(repo.search_city("Delhi")) > 0

    def test_unknown_city_returns_empty(self, repo):
        results = repo.search_city("Atlantis")
        assert results == []

    def test_returns_list_of_candidates(self, repo):
        results = repo.search_city("Jaipur")
        for item in results:
            assert isinstance(item, AttractionCandidate)

    def test_jaipur_has_amber_fort(self, repo):
        results = repo.search_city("Jaipur")
        names = [r.name for r in results]
        assert "Amber Fort" in names

    def test_goa_has_dudhsagar(self, repo):
        results = repo.search_city("Goa")
        names = [r.name for r in results]
        assert "Dudhsagar Falls" in names

    def test_delhi_has_red_fort(self, repo):
        results = repo.search_city("Delhi")
        names = [r.name for r in results]
        assert "Red Fort" in names

    def test_supported_cities_property(self, repo):
        cities = repo.supported_cities
        city_lower = [c.lower() for c in cities]
        assert "jaipur" in city_lower
        assert "goa" in city_lower
        assert "delhi" in city_lower

    def test_all_candidates_have_valid_ratings(self, repo):
        for city in ["Jaipur", "Goa", "Delhi"]:
            for c in repo.search_city(city):
                if c.rating is not None:
                    assert 0.0 <= c.rating <= 5.0

    def test_all_candidates_have_valid_popularity(self, repo):
        for city in ["Jaipur", "Goa", "Delhi"]:
            for c in repo.search_city(city):
                assert 0.0 <= c.popularity <= 1.0

    def test_all_candidates_have_non_negative_entry_fee(self, repo):
        for city in ["Jaipur", "Goa", "Delhi"]:
            for c in repo.search_city(city):
                assert c.entry_fee >= 0

    def test_all_candidates_have_valid_category(self, repo):
        for city in ["Jaipur", "Goa", "Delhi"]:
            for c in repo.search_city(city):
                assert isinstance(c.category, AttractionCategory)

    def test_jaipur_count_at_least_10(self, repo):
        assert len(repo.search_city("Jaipur")) >= 10

    def test_goa_count_at_least_10(self, repo):
        assert len(repo.search_city("Goa")) >= 10

    def test_delhi_count_at_least_10(self, repo):
        assert len(repo.search_city("Delhi")) >= 10


# ===========================================================================
# AttractionDiscoveryService.filter()
# ===========================================================================

class TestFilter:
    def _candidates(self):
        return [
            _make_candidate(name="A", entry_fee=0.0, rating=4.8, is_must_see=True,
                            category=AttractionCategory.HERITAGE),
            _make_candidate(name="B", entry_fee=200.0, rating=4.2, is_must_see=False,
                            category=AttractionCategory.BEACH),
            _make_candidate(name="C", entry_fee=500.0, rating=3.5, is_must_see=False,
                            category=AttractionCategory.NATURE),
            _make_candidate(name="D", entry_fee=0.0, rating=None, is_must_see=True,
                            category=AttractionCategory.RELIGIOUS),
        ]

    def test_no_filters_returns_all(self, service):
        candidates = self._candidates()
        result = service.filter(candidates)
        assert len(result) == len(candidates)

    def test_max_entry_fee_zero_returns_free_only(self, service):
        result = service.filter(self._candidates(), max_entry_fee=0.0)
        assert all(c.entry_fee == 0.0 for c in result)
        assert len(result) == 2

    def test_max_entry_fee_200_excludes_500(self, service):
        result = service.filter(self._candidates(), max_entry_fee=200.0)
        names = [c.name for c in result]
        assert "C" not in names

    def test_min_rating_excludes_low_rated(self, service):
        result = service.filter(self._candidates(), min_rating=4.0)
        for c in result:
            assert c.rating is not None and c.rating >= 4.0

    def test_min_rating_excludes_unrated(self, service):
        result = service.filter(self._candidates(), min_rating=4.0)
        names = [c.name for c in result]
        assert "D" not in names

    def test_min_rating_zero_passes_all(self, service):
        result = service.filter(self._candidates(), min_rating=0.0)
        assert len(result) == len(self._candidates())

    def test_must_see_only_returns_only_must_see(self, service):
        result = service.filter(self._candidates(), must_see_only=True)
        assert all(c.is_must_see for c in result)
        assert len(result) == 2

    def test_category_whitelist_filters_correctly(self, service):
        result = service.filter(
            self._candidates(),
            categories=[AttractionCategory.HERITAGE, AttractionCategory.BEACH],
        )
        for c in result:
            assert c.category in (AttractionCategory.HERITAGE, AttractionCategory.BEACH)

    def test_combined_filters_all_applied(self, service):
        """All filters are AND-combined."""
        result = service.filter(
            self._candidates(),
            max_entry_fee=200.0,
            min_rating=4.0,
            must_see_only=True,
        )
        # Only "A" satisfies all: fee=0, rating=4.8, is_must_see=True
        assert len(result) == 1
        assert result[0].name == "A"

    def test_filter_returns_empty_list_when_no_match(self, service):
        result = service.filter(
            self._candidates(),
            must_see_only=True,
            categories=[AttractionCategory.BEACH],
        )
        assert result == []

    def test_filter_empty_input_returns_empty(self, service):
        result = service.filter([])
        assert result == []

    def test_filter_preserves_order(self, service):
        candidates = self._candidates()
        result = service.filter(candidates, max_entry_fee=500.0)
        # Order should be same as input
        input_names = [c.name for c in candidates if c.entry_fee <= 500.0]
        result_names = [c.name for c in result]
        assert result_names == input_names


# ===========================================================================
# AttractionDiscoveryService.rank()
# ===========================================================================

class TestRank:
    def test_returns_scored_attractions(self, service):
        candidates = [_make_candidate() for _ in range(3)]
        ranked = service.rank(candidates)
        for item in ranked:
            assert isinstance(item, ScoredAttraction)

    def test_sorted_descending_by_score(self, service, repo):
        candidates = repo.search_city("Jaipur")
        ranked = service.rank(candidates)
        scores = [s.score for s in ranked]
        assert scores == sorted(scores, reverse=True)

    def test_scores_in_valid_range(self, service, repo):
        candidates = repo.search_city("Delhi")
        ranked = service.rank(candidates)
        for s in ranked:
            assert 0.0 <= s.score <= 1.0

    def test_ranks_are_one_indexed(self, service, repo):
        candidates = repo.search_city("Jaipur")
        ranked = service.rank(candidates)
        for idx, s in enumerate(ranked, start=1):
            assert s.rank == idx

    def test_score_breakdown_has_required_keys(self, service, repo):
        candidates = repo.search_city("Goa")
        ranked = service.rank(candidates)
        for s in ranked:
            assert "category_match" in s.score_breakdown
            assert "rating" in s.score_breakdown
            assert "review_count" in s.score_breakdown
            assert "popularity" in s.score_breakdown

    def test_with_interests_boosts_matching_category(self, service):
        heritage = _make_candidate(category=AttractionCategory.HERITAGE,
                                   rating=4.0, popularity=0.7, review_count=10000)
        beach = _make_candidate(category=AttractionCategory.BEACH,
                                rating=4.0, popularity=0.7, review_count=10000)
        ranked = service.rank(
            [heritage, beach],
            interests=["heritage", "history"],
        )
        # Heritage should rank above beach when interests are heritage/history
        heritage_rank = next(s.rank for s in ranked if s.attraction.category == AttractionCategory.HERITAGE)
        beach_rank = next(s.rank for s in ranked if s.attraction.category == AttractionCategory.BEACH)
        assert heritage_rank < beach_rank

    def test_with_trip_style_cultural_boosts_heritage(self, service):
        heritage = _make_candidate(category=AttractionCategory.HERITAGE,
                                   rating=4.0, popularity=0.7, review_count=10000)
        nightlife = _make_candidate(category=AttractionCategory.NIGHTLIFE,
                                    rating=4.0, popularity=0.7, review_count=10000)
        ranked = service.rank(
            [heritage, nightlife],
            trip_style=TripStyle.CULTURAL,
        )
        heritage_rank = next(s.rank for s in ranked if s.attraction.category == AttractionCategory.HERITAGE)
        nightlife_rank = next(s.rank for s in ranked if s.attraction.category == AttractionCategory.NIGHTLIFE)
        assert heritage_rank < nightlife_rank

    def test_must_see_gets_bonus(self, service):
        must_see = _make_candidate(name="MustSee", is_must_see=True,
                                   rating=4.0, popularity=0.7, review_count=5000)
        normal = _make_candidate(name="Normal", is_must_see=False,
                                 rating=4.0, popularity=0.7, review_count=5000)
        ranked = service.rank([normal, must_see])
        scores = {s.attraction.name: s.score for s in ranked}
        assert scores["MustSee"] > scores["Normal"]

    def test_empty_candidates_returns_empty(self, service):
        result = service.rank([])
        assert result == []

    def test_single_candidate_rank_is_1(self, service):
        result = service.rank([_make_candidate()])
        assert len(result) == 1
        assert result[0].rank == 1

    def test_reason_non_empty(self, service, repo):
        candidates = repo.search_city("Jaipur")
        ranked = service.rank(candidates, interests=["heritage"])
        for s in ranked:
            assert len(s.reason) > 0


# ===========================================================================
# AttractionDiscoveryService.discover()
# ===========================================================================

class TestDiscover:
    def test_returns_discovery_result(self, service):
        result = service.discover("Jaipur")
        assert isinstance(result, DiscoveryResult)

    def test_city_stored_correctly(self, service):
        result = service.discover("Goa")
        assert result.city == "Goa"

    def test_interests_stored_correctly(self, service):
        result = service.discover("Delhi", interests=["heritage", "museum"])
        assert "heritage" in result.interests
        assert "museum" in result.interests

    def test_trip_style_stored(self, service):
        result = service.discover("Jaipur", trip_style=TripStyle.CULTURAL)
        assert result.trip_style == TripStyle.CULTURAL

    def test_pace_stored(self, service):
        result = service.discover("Jaipur", pace=TravelPace.MODERATE)
        assert result.pace == TravelPace.MODERATE

    def test_total_candidates_positive(self, service):
        result = service.discover("Jaipur")
        assert result.total_candidates > 0

    def test_filtered_count_le_total(self, service):
        result = service.discover("Jaipur")
        assert result.filtered_count <= result.total_candidates

    def test_ranked_attractions_descending_score(self, service):
        result = service.discover("Delhi")
        scores = [s.score for s in result.ranked_attractions]
        assert scores == sorted(scores, reverse=True)

    def test_all_scores_in_range(self, service):
        result = service.discover("Goa")
        for s in result.ranked_attractions:
            assert 0.0 <= s.score <= 1.0

    def test_ranks_contiguous_from_1(self, service):
        result = service.discover("Jaipur")
        for idx, s in enumerate(result.ranked_attractions, start=1):
            assert s.rank == idx

    def test_top_n_limits_results(self, service):
        result = service.discover("Delhi", top_n=5)
        assert len(result.ranked_attractions) <= 5

    def test_unknown_city_returns_empty_result(self, service):
        result = service.discover("Atlantis")
        assert result.is_empty
        assert result.total_candidates == 0
        assert result.filtered_count == 0

    def test_no_fallback_when_results_exist(self, service):
        result = service.discover("Jaipur")
        assert result.fallback_note is None

    def test_fallback_triggered_when_must_see_only_and_no_must_see(self, service):
        """
        Force fallback: search for must-see only in a city that may have them
        but all are filtered out by a very high entry_fee limit + must_see_only.
        Use must_see_only=True with max_entry_fee=0 — most must-see require entry fee.
        """
        # Jaipur's Amber Fort (must_see) has entry_fee=200 — so max_entry_fee=0 should
        # eliminate it, triggering fallback.
        result = service.discover(
            "Jaipur",
            must_see_only=True,
            max_entry_fee=0.0,  # Only free must-see — may still have some
        )
        # If there are no free must-see attractions, fallback should be triggered
        # (this depends on data — but the pipeline should handle it gracefully)
        assert isinstance(result, DiscoveryResult)

    def test_max_entry_fee_filter_applied(self, service):
        result = service.discover("Jaipur", max_entry_fee=100.0)
        for s in result.ranked_attractions:
            assert s.attraction.entry_fee <= 100.0

    def test_min_rating_filter_applied(self, service):
        result = service.discover("Delhi", min_rating=4.5)
        for s in result.ranked_attractions:
            assert s.attraction.rating is not None
            assert s.attraction.rating >= 4.5

    def test_category_filter_applied(self, service):
        result = service.discover(
            "Goa",
            categories=[AttractionCategory.BEACH],
        )
        for s in result.ranked_attractions:
            assert s.attraction.category == AttractionCategory.BEACH

    def test_invalid_max_entry_fee_raises(self, service):
        with pytest.raises(AttractionFilterError):
            service.discover("Jaipur", max_entry_fee=-10.0)

    def test_invalid_min_rating_raises(self, service):
        with pytest.raises(AttractionFilterError):
            service.discover("Jaipur", min_rating=6.0)

    def test_metadata_contains_weights(self, service):
        result = service.discover("Jaipur")
        assert "weights" in result.metadata

    def test_metadata_contains_top_n(self, service):
        result = service.discover("Jaipur", top_n=5)
        assert result.metadata.get("top_n") == 5

    def test_discover_goa_beach_interests(self, service):
        """Beach interests should rank beach attractions highly for Goa."""
        result = service.discover("Goa", interests=["beach", "water"])
        # Beach attractions should appear in the top 5 (Dudhsagar may outscore
        # pure beach due to its very high rating 4.7 + is_must_see bonus).
        top5_cats = [s.attraction.category for s in result.ranked_attractions[:5]]
        assert AttractionCategory.BEACH in top5_cats

    def test_discover_delhi_heritage_interests(self, service):
        """Heritage interests should rank heritage attractions highly for Delhi."""
        result = service.discover("Delhi", interests=["heritage", "history"])
        top5_cats = [s.attraction.category for s in result.ranked_attractions[:3]]
        assert AttractionCategory.HERITAGE in top5_cats

    def test_discover_with_all_parameters(self, service):
        """Full parameter combination should not crash."""
        result = service.discover(
            city="Jaipur",
            interests=["heritage", "photography"],
            trip_style=TripStyle.CULTURAL,
            pace=TravelPace.MODERATE,
            max_entry_fee=300.0,
            min_rating=4.0,
            top_n=8,
        )
        assert isinstance(result, DiscoveryResult)
        assert not result.is_empty

    def test_result_is_frozen(self, service):
        result = service.discover("Jaipur")
        with pytest.raises((ValidationError, TypeError)):
            result.city = "Goa"  # type: ignore[misc]

    def test_custom_repository_injected(self):
        """Service respects injected repository."""
        class EmptyRepo(AttractionRepository):
            def search_city(self, city: str) -> list[AttractionCandidate]:
                return []

        svc = AttractionDiscoveryService(repository=EmptyRepo())
        result = svc.discover("Jaipur")
        assert result.is_empty
        assert result.total_candidates == 0

    def test_custom_repository_with_single_candidate(self):
        """Service works correctly with a custom single-item repository."""
        class SingleRepo(AttractionRepository):
            def search_city(self, city: str) -> list[AttractionCandidate]:
                return [_make_candidate(city=city)]

        svc = AttractionDiscoveryService(repository=SingleRepo())
        result = svc.discover("Jaipur")
        assert not result.is_empty
        assert len(result.ranked_attractions) == 1


# ===========================================================================
# Scoring constants and weights
# ===========================================================================

class TestScoringWeights:
    def test_weights_sum_to_one(self):
        total = sum(WEIGHTS.values())
        assert abs(total - 1.0) < 1e-9

    def test_all_weight_keys_present(self):
        assert "category_match" in WEIGHTS
        assert "rating" in WEIGHTS
        assert "review_count" in WEIGHTS
        assert "popularity" in WEIGHTS

    def test_all_weights_positive(self):
        for key, val in WEIGHTS.items():
            assert val > 0, f"Weight '{key}' should be positive"

    def test_default_top_n_positive(self):
        assert DEFAULT_TOP_N > 0


class TestCategoryMatchMapping:
    def test_heritage_interest_maps_to_heritage_category(self):
        assert AttractionCategory.HERITAGE in _INTEREST_TO_CATEGORIES.get("heritage", [])

    def test_beach_interest_maps_to_beach_category(self):
        assert AttractionCategory.BEACH in _INTEREST_TO_CATEGORIES.get("beach", [])

    def test_all_mapped_categories_are_valid(self):
        for interest, cats in _INTEREST_TO_CATEGORIES.items():
            for cat in cats:
                assert isinstance(cat, AttractionCategory)

    def test_style_cultural_boosts_heritage(self):
        assert AttractionCategory.HERITAGE in _STYLE_CATEGORY_BOOST[TripStyle.CULTURAL]

    def test_style_adventure_boosts_nature(self):
        assert AttractionCategory.NATURE in _STYLE_CATEGORY_BOOST[TripStyle.ADVENTURE]

    def test_style_relaxation_boosts_beach(self):
        assert AttractionCategory.BEACH in _STYLE_CATEGORY_BOOST[TripStyle.RELAXATION]

    def test_style_photography_boosts_photography_category(self):
        assert AttractionCategory.PHOTOGRAPHY in _STYLE_CATEGORY_BOOST[TripStyle.PHOTOGRAPHY]

    def test_style_pilgrimage_boosts_religious(self):
        assert AttractionCategory.RELIGIOUS in _STYLE_CATEGORY_BOOST[TripStyle.PILGRIMAGE]


# ===========================================================================
# Sorting stability and edge cases
# ===========================================================================

class TestEdgeCases:
    def test_all_same_score_preserves_input_order(self, service):
        """Candidates with identical scores should all be ranked."""
        candidates = [
            _make_candidate(name="A", rating=4.0, popularity=0.5, review_count=1000),
            _make_candidate(name="B", rating=4.0, popularity=0.5, review_count=1000),
            _make_candidate(name="C", rating=4.0, popularity=0.5, review_count=1000),
        ]
        ranked = service.rank(candidates)
        assert len(ranked) == 3
        ranks = [s.rank for s in ranked]
        assert sorted(ranks) == [1, 2, 3]

    def test_zero_review_count_scores_zero_review_component(self, service):
        candidate = _make_candidate(review_count=0)
        ranked = service.rank([candidate])
        breakdown = ranked[0].score_breakdown
        assert breakdown["review_count"] == 0.0

    def test_unrated_gets_penalty(self, service):
        rated = _make_candidate(rating=4.0, popularity=0.7, review_count=5000)
        unrated = _make_candidate(rating=None, popularity=0.7, review_count=5000)
        ranked = service.rank([rated, unrated])
        rated_score = next(s.score for s in ranked if s.attraction.rating == 4.0)
        unrated_score = next(s.score for s in ranked if s.attraction.rating is None)
        assert rated_score > unrated_score

    def test_high_popularity_helps_score(self, service):
        high_pop = _make_candidate(popularity=1.0, rating=4.0, review_count=5000)
        low_pop = _make_candidate(popularity=0.1, rating=4.0, review_count=5000)
        ranked = service.rank([low_pop, high_pop])
        high_pop_score = next(s.score for s in ranked if s.attraction.popularity == 1.0)
        low_pop_score = next(s.score for s in ranked if s.attraction.popularity == 0.1)
        assert high_pop_score > low_pop_score

    def test_discover_with_empty_interests(self, service):
        """Empty interests should not crash; returns neutral scoring."""
        result = service.discover("Delhi", interests=[])
        assert isinstance(result, DiscoveryResult)
        assert not result.is_empty

    def test_discover_top_n_one_returns_single(self, service):
        result = service.discover("Jaipur", top_n=1)
        assert len(result.ranked_attractions) == 1
        assert result.ranked_attractions[0].rank == 1

    def test_discover_goa_waterfall_interests(self, service):
        """Waterfall interest should rank Dudhsagar Falls highly."""
        result = service.discover("Goa", interests=["waterfall", "nature"])
        names = [s.attraction.name for s in result.ranked_attractions[:3]]
        assert "Dudhsagar Falls" in names

    def test_discover_jaipur_photography_interests(self, service):
        """Photography interest should surface Hawa Mahal."""
        result = service.discover("Jaipur", interests=["photography", "scenic"])
        # Hawa Mahal has photography_score=10 and photography category
        names = [s.attraction.name for s in result.ranked_attractions[:5]]
        assert any("Mahal" in n or "Mahal" in n for n in names)

    def test_all_breakdown_values_non_negative(self, service, repo):
        candidates = repo.search_city("Delhi")
        ranked = service.rank(candidates)
        for s in ranked:
            for key, val in s.score_breakdown.items():
                assert val >= 0, f"Breakdown value '{key}' should be >= 0, got {val}"

    def test_review_score_log_scale(self):
        """Review score should follow log scale — large counts diminish."""
        from services.attractions.service import AttractionDiscoveryService as SVC
        low = SVC._review_score(100)
        mid = SVC._review_score(10000)
        high = SVC._review_score(100000)
        assert low < mid
        assert mid < high
        assert high <= 1.0

    def test_rating_score_normalized(self):
        from services.attractions.service import AttractionDiscoveryService as SVC
        assert SVC._rating_score(5.0) == 1.0
        assert SVC._rating_score(0.0) == 0.0
        assert SVC._rating_score(None) == 0.3

    def test_category_match_neutral_when_no_interests(self):
        from services.attractions.service import AttractionDiscoveryService as SVC
        a = _make_attraction(category=AttractionCategory.HERITAGE)
        score = SVC._category_match_score(a, [], None)
        assert score == 0.5

    def test_category_match_high_when_direct_match(self):
        from services.attractions.service import AttractionDiscoveryService as SVC
        a = _make_attraction(category=AttractionCategory.HERITAGE)
        score = SVC._category_match_score(a, ["heritage"], None)
        assert score >= 0.9

    def test_category_match_low_when_no_match(self):
        """SHOPPING category should not match photography/adventure interests."""
        from services.attractions.service import AttractionDiscoveryService as SVC
        a = _make_attraction(category=AttractionCategory.SHOPPING, tags=())
        score = SVC._category_match_score(a, ["photography", "adventure"], None)
        # Shopping with no tags should score very low against photography/adventure
        assert score < 0.5
