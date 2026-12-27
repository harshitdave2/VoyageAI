"""
Unit tests for PlanningContext — Phase 7B.5: Discovery Integration.

Covers the four required scenarios:
  A — no discovery results (both None)
  B — attractions only
  C — hotels only
  D — attractions + hotels

Plus edge-case tests for:
  - top_attractions cap (_TOP_ATTRACTIONS_CAP = 10)
  - must_see_attractions correctly filtered
  - selected_hotel_zone extraction
  - selected_hotel extraction (rank-1 primitive dict)
  - amenities (frozenset) NOT exposed in template
  - empty ranked lists
  - malformed / partial discovery objects (defensive getattr)
  - new fields default to None (backward compatibility)
  - existing template keys are still present after adding discovery results
  - JSON serialisability of all new keys
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, Optional

import pytest

from services.ai.context import PlanningContext, _TOP_ATTRACTIONS_CAP


# ---------------------------------------------------------------------------
# Reuse the stub ConstraintSet from test_ai_context.py (inline duplicate OK
# for isolation — tests must not depend on other test modules).
# ---------------------------------------------------------------------------

@dataclass
class _StubBudgetConstraint:
    total_budget: Any = 50_000
    currency: str = "INR"


@dataclass
class _StubPreferenceConstraint:
    dietary_restrictions: tuple = ("vegetarian",)
    interests: tuple = ("heritage", "food")
    pace: str = "moderate"


@dataclass
class _StubMobilityConstraint:
    requires_wheelchair_access: bool = False
    max_walking_minutes: Optional[int] = None
    notes: Optional[str] = None


@dataclass
class _StubTravelConstraint:
    allowed_modes: tuple = ("train", "bus")
    preferred_modes: tuple = ("train",)
    direct_only: bool = False


@dataclass
class _StubAccommodationConstraint:
    style: str = "mid_range"


@dataclass
class _StubConstraintSet:
    budget_constraint: Any = None
    preference_constraint: Any = None
    mobility_constraint: Any = None
    travel_constraint: Any = None
    accommodation_constraint: Any = None
    is_valid: bool = True
    violation_count: int = 0

    def __post_init__(self) -> None:
        if self.budget_constraint is None:
            self.budget_constraint = _StubBudgetConstraint()
        if self.preference_constraint is None:
            self.preference_constraint = _StubPreferenceConstraint()
        if self.mobility_constraint is None:
            self.mobility_constraint = _StubMobilityConstraint()
        if self.travel_constraint is None:
            self.travel_constraint = _StubTravelConstraint()
        if self.accommodation_constraint is None:
            self.accommodation_constraint = _StubAccommodationConstraint()


FUTURE_DATE = date(2026, 12, 1)


def _cs() -> _StubConstraintSet:
    return _StubConstraintSet()


def _ctx(**kwargs) -> PlanningContext:
    defaults: dict[str, Any] = {
        "trip_id": "trip-jaipur-01",
        "origin_city": "Delhi",
        "destination_city": "Jaipur",
        "departure_date": FUTURE_DATE,
        "num_days": 5,
        "num_travelers": 2,
        "constraint_set": _cs(),
    }
    defaults.update(kwargs)
    return PlanningContext(**defaults)


# ---------------------------------------------------------------------------
# Stub discovery objects (minimal — only the fields the extractor reads)
# ---------------------------------------------------------------------------

class _StubAttractionCategory:
    """Mimics an enum with .value."""
    def __init__(self, value: str) -> None:
        self.value = value


class _StubAttraction:
    def __init__(
        self,
        name: str,
        category: str = "heritage",
        is_must_see: bool = False,
        rating: Optional[float] = 4.5,
        best_time_of_day: Optional[str] = "morning",
        description: str = "A great place.",
    ) -> None:
        self.name = name
        self.category = _StubAttractionCategory(category)
        self.is_must_see = is_must_see
        self.rating = rating
        self.best_time_of_day = best_time_of_day
        self.description = description


class _StubScoredAttraction:
    def __init__(self, attraction: _StubAttraction, rank: int = 1) -> None:
        self.attraction = attraction
        self.rank = rank


class _StubDiscoveryResult:
    def __init__(self, ranked_attractions: tuple = ()) -> None:
        self.ranked_attractions = ranked_attractions

    @property
    def top_attraction(self):
        return self.ranked_attractions[0] if self.ranked_attractions else None

    @property
    def must_see_attractions(self):
        return tuple(s for s in self.ranked_attractions if s.attraction.is_must_see)


class _StubHotelStyle:
    def __init__(self, value: str) -> None:
        self.value = value


class _StubHotelCandidate:
    def __init__(
        self,
        name: str,
        zone: str = "Old City",
        style: str = "mid_range",
        rating: Optional[float] = 4.2,
        average_price_per_night: float = 3500.0,
        is_recommended: bool = True,
    ) -> None:
        self.name = name
        self.zone = zone
        self.style = _StubHotelStyle(style)
        self.rating = rating
        self.average_price_per_night = average_price_per_night
        self.is_recommended = is_recommended


class _StubRankedHotel:
    def __init__(self, hotel: _StubHotelCandidate, rank: int = 1) -> None:
        self.hotel = hotel
        self.rank = rank


class _StubHotelDiscoveryResult:
    def __init__(self, ranked_hotels: tuple = ()) -> None:
        self.ranked_hotels = ranked_hotels

    @property
    def top_hotel(self):
        return self.ranked_hotels[0] if self.ranked_hotels else None

    @property
    def recommended_hotels(self):
        return tuple(h for h in self.ranked_hotels if h.hotel.is_recommended)


# ---------------------------------------------------------------------------
# Helper factories
# ---------------------------------------------------------------------------

def _make_discovery_result(n: int = 3, must_see_indices: tuple = ()) -> _StubDiscoveryResult:
    """Build a DiscoveryResult with `n` ranked attractions."""
    scored = tuple(
        _StubScoredAttraction(
            attraction=_StubAttraction(
                name=f"Attraction {i+1}",
                category="heritage" if i % 2 == 0 else "nature",
                is_must_see=(i in must_see_indices),
                rating=4.0 + (i * 0.1),
                best_time_of_day="morning",
                description=f"Description {i+1}",
            ),
            rank=i + 1,
        )
        for i in range(n)
    )
    return _StubDiscoveryResult(ranked_attractions=scored)


def _make_hotel_result(n: int = 2, zone: str = "Old City") -> _StubHotelDiscoveryResult:
    """Build a HotelDiscoveryResult with `n` ranked hotels."""
    ranked = tuple(
        _StubRankedHotel(
            hotel=_StubHotelCandidate(
                name=f"Hotel {i+1}",
                zone=zone,
                style="mid_range",
                rating=4.0 + (i * 0.1),
                average_price_per_night=3500.0 + (i * 500),
                is_recommended=True,
            ),
            rank=i + 1,
        )
        for i in range(n)
    )
    return _StubHotelDiscoveryResult(ranked_hotels=ranked)


# ===========================================================================
# SCENARIO A — No discovery results (both None)
# ===========================================================================

class TestScenarioA_NoDiscovery:
    """
    Both attraction_discovery_result and hotel_discovery_result are None (default).
    All five new keys must be present with safe empty defaults.
    All existing keys must still be present and unchanged.
    """

    def test_attraction_result_defaults_to_none(self):
        ctx = _ctx()
        assert ctx.attraction_discovery_result is None

    def test_hotel_result_defaults_to_none(self):
        ctx = _ctx()
        assert ctx.hotel_discovery_result is None

    def test_top_attractions_is_empty_list(self):
        result = _ctx().to_template_context()
        assert result["top_attractions"] == []

    def test_must_see_attractions_is_empty_list(self):
        result = _ctx().to_template_context()
        assert result["must_see_attractions"] == []

    def test_recommended_hotels_is_empty_list(self):
        result = _ctx().to_template_context()
        assert result["recommended_hotels"] == []

    def test_selected_hotel_zone_is_empty_string(self):
        result = _ctx().to_template_context()
        assert result["selected_hotel_zone"] == ""

    def test_existing_keys_still_present(self):
        result = _ctx().to_template_context()
        for key in (
            "origin_city", "destination_city", "num_days", "num_travelers",
            "departure_date", "budget_summary", "transport_summary",
            "dietary_restrictions", "interests", "pace",
        ):
            assert key in result, f"Missing pre-existing key: {key!r}"

    def test_selected_hotel_is_empty_dict(self):
        result = _ctx().to_template_context()
        assert result["selected_hotel"] == {}

    def test_all_five_new_keys_present(self):
        result = _ctx().to_template_context()
        for key in ("top_attractions", "must_see_attractions",
                    "recommended_hotels", "selected_hotel_zone",
                    "selected_hotel"):
            assert key in result, f"Missing new discovery key: {key!r}"

    def test_json_serialisable_with_no_discovery(self):
        import json
        result = _ctx().to_template_context()
        json.dumps(result)  # must not raise


# ===========================================================================
# SCENARIO B — Attractions only (hotel_discovery_result=None)
# ===========================================================================

class TestScenarioB_AttractionsOnly:
    """
    attraction_discovery_result is populated; hotel_discovery_result is None.
    """

    def _make(self, **kwargs) -> PlanningContext:
        return _ctx(
            attraction_discovery_result=_make_discovery_result(3, must_see_indices=(0, 2)),
            **kwargs,
        )

    def test_top_attractions_is_populated(self):
        result = self._make().to_template_context()
        assert len(result["top_attractions"]) == 3

    def test_top_attractions_has_correct_keys(self):
        result = self._make().to_template_context()
        item = result["top_attractions"][0]
        for key in ("name", "category", "is_must_see", "rating",
                    "best_time_of_day", "description", "rank"):
            assert key in item, f"Missing key in top_attractions entry: {key!r}"

    def test_top_attractions_name_values(self):
        result = self._make().to_template_context()
        names = [a["name"] for a in result["top_attractions"]]
        assert names == ["Attraction 1", "Attraction 2", "Attraction 3"]

    def test_top_attractions_category_is_string(self):
        result = self._make().to_template_context()
        for a in result["top_attractions"]:
            assert isinstance(a["category"], str)

    def test_top_attractions_rank_values(self):
        result = self._make().to_template_context()
        ranks = [a["rank"] for a in result["top_attractions"]]
        assert ranks == [1, 2, 3]

    def test_must_see_attractions_filtered_correctly(self):
        """must_see_indices=(0, 2) → Attraction 1 and Attraction 3 are must-see."""
        result = self._make().to_template_context()
        must_see_names = [a["name"] for a in result["must_see_attractions"]]
        assert "Attraction 1" in must_see_names
        assert "Attraction 3" in must_see_names
        assert "Attraction 2" not in must_see_names

    def test_must_see_attractions_keys(self):
        result = self._make().to_template_context()
        if result["must_see_attractions"]:
            item = result["must_see_attractions"][0]
            for key in ("name", "category", "description"):
                assert key in item

    def test_hotel_keys_still_have_safe_defaults(self):
        result = self._make().to_template_context()
        assert result["recommended_hotels"] == []
        assert result["selected_hotel_zone"] == ""
        assert result["selected_hotel"] == {}

    def test_json_serialisable_with_attractions(self):
        import json
        result = self._make().to_template_context()
        json.dumps(result)  # must not raise


# ===========================================================================
# SCENARIO C — Hotels only (attraction_discovery_result=None)
# ===========================================================================

class TestScenarioC_HotelsOnly:
    """
    hotel_discovery_result is populated; attraction_discovery_result is None.
    """

    def _make(self, zone: str = "Old City", n: int = 2) -> PlanningContext:
        return _ctx(hotel_discovery_result=_make_hotel_result(n=n, zone=zone))

    def test_recommended_hotels_is_populated(self):
        result = self._make().to_template_context()
        assert len(result["recommended_hotels"]) == 2

    def test_recommended_hotels_has_correct_keys(self):
        result = self._make().to_template_context()
        item = result["recommended_hotels"][0]
        for key in ("name", "style", "zone", "rating",
                    "price_per_night", "rank", "is_recommended"):
            assert key in item, f"Missing key in recommended_hotels entry: {key!r}"

    def test_amenities_not_in_hotel_dict(self):
        """frozenset amenities must never appear in template context."""
        result = self._make().to_template_context()
        for h in result["recommended_hotels"]:
            assert "amenities" not in h

    def test_recommended_hotels_name_values(self):
        result = self._make().to_template_context()
        names = [h["name"] for h in result["recommended_hotels"]]
        assert names == ["Hotel 1", "Hotel 2"]

    def test_selected_hotel_zone_from_top_hotel(self):
        result = self._make(zone="Bani Park").to_template_context()
        assert result["selected_hotel_zone"] == "Bani Park"

    def test_selected_hotel_zone_is_string(self):
        result = self._make().to_template_context()
        assert isinstance(result["selected_hotel_zone"], str)

    def test_hotel_rank_values(self):
        result = self._make(n=3).to_template_context()
        ranks = [h["rank"] for h in result["recommended_hotels"]]
        assert ranks == [1, 2, 3]

    def test_hotel_style_is_string(self):
        result = self._make().to_template_context()
        for h in result["recommended_hotels"]:
            assert isinstance(h["style"], str)

    def test_attraction_keys_still_have_safe_defaults(self):
        result = self._make().to_template_context()
        assert result["top_attractions"] == []
        assert result["must_see_attractions"] == []

    def test_selected_hotel_is_populated(self):
        result = self._make().to_template_context()
        assert result["selected_hotel"] != {}

    def test_selected_hotel_has_correct_keys(self):
        result = self._make().to_template_context()
        sh = result["selected_hotel"]
        for key in ("name", "style", "zone", "rating",
                    "price_per_night", "rank", "is_recommended"):
            assert key in sh, f"Missing key in selected_hotel: {key!r}"

    def test_selected_hotel_name_is_rank_1(self):
        result = self._make().to_template_context()
        assert result["selected_hotel"]["name"] == "Hotel 1"

    def test_selected_hotel_rank_is_1(self):
        result = self._make().to_template_context()
        assert result["selected_hotel"]["rank"] == 1

    def test_selected_hotel_zone_matches_selected_hotel_zone_key(self):
        result = self._make(zone="Bani Park").to_template_context()
        assert result["selected_hotel"]["zone"] == result["selected_hotel_zone"]

    def test_selected_hotel_amenities_not_in_selected_hotel(self):
        result = self._make().to_template_context()
        assert "amenities" not in result["selected_hotel"]

    def test_selected_hotel_style_is_string(self):
        result = self._make().to_template_context()
        assert isinstance(result["selected_hotel"]["style"], str)

    def test_json_serialisable_with_hotels(self):
        import json
        result = self._make().to_template_context()
        json.dumps(result)  # must not raise


# ===========================================================================
# SCENARIO D — Both attractions and hotels present
# ===========================================================================

class TestScenarioD_BothPresent:
    """
    Both attraction_discovery_result and hotel_discovery_result are populated.
    All four new keys must be populated and consistent.
    All existing keys must still be present.
    """

    def _make(self) -> PlanningContext:
        return _ctx(
            attraction_discovery_result=_make_discovery_result(5, must_see_indices=(0, 1)),
            hotel_discovery_result=_make_hotel_result(n=3, zone="City Palace Area"),
        )

    def test_all_five_new_keys_populated(self):
        result = self._make().to_template_context()
        assert len(result["top_attractions"]) == 5
        assert len(result["must_see_attractions"]) == 2
        assert len(result["recommended_hotels"]) == 3
        assert result["selected_hotel_zone"] == "City Palace Area"
        assert result["selected_hotel"] != {}

    def test_existing_keys_unchanged(self):
        result = self._make().to_template_context()
        assert result["origin_city"] == "Delhi"
        assert result["destination_city"] == "Jaipur"
        assert result["num_days"] == 5
        assert result["num_travelers"] == 2

    def test_must_see_count_matches_must_see_indices(self):
        result = self._make().to_template_context()
        # must_see_indices=(0, 1) → 2 must-see entries
        assert len(result["must_see_attractions"]) == 2

    def test_must_see_is_subset_of_top_attractions(self):
        result = self._make().to_template_context()
        top_names = {a["name"] for a in result["top_attractions"]}
        for ms in result["must_see_attractions"]:
            assert ms["name"] in top_names

    def test_selected_zone_matches_top_hotel_zone(self):
        result = self._make().to_template_context()
        top_hotel_zone = result["recommended_hotels"][0]["zone"]
        assert result["selected_hotel_zone"] == top_hotel_zone

    def test_selected_hotel_matches_rank_1_recommended_hotel(self):
        result = self._make().to_template_context()
        assert result["selected_hotel"]["name"] == result["recommended_hotels"][0]["name"]
        assert result["selected_hotel"]["zone"] == result["recommended_hotels"][0]["zone"]

    def test_json_serialisable_with_both(self):
        import json
        result = self._make().to_template_context()
        json.dumps(result)  # must not raise

    def test_is_frozen_with_both_results(self):
        ctx = self._make()
        with pytest.raises((AttributeError, TypeError)):
            ctx.attraction_discovery_result = None  # type: ignore[misc]


# ===========================================================================
# Edge cases
# ===========================================================================

class TestTopAttractionsCap:
    """top_attractions must never exceed _TOP_ATTRACTIONS_CAP (10) entries."""

    def test_cap_is_enforced_when_more_than_cap_available(self):
        # Create 20 attractions — only 10 should appear (cap = _TOP_ATTRACTIONS_CAP)
        discovery = _make_discovery_result(n=20)
        ctx = _ctx(attraction_discovery_result=discovery)
        result = ctx.to_template_context()
        assert len(result["top_attractions"]) == _TOP_ATTRACTIONS_CAP

    def test_cap_constant_is_10(self):
        assert _TOP_ATTRACTIONS_CAP == 10

    def test_fewer_than_cap_returns_all(self):
        discovery = _make_discovery_result(n=7)
        ctx = _ctx(attraction_discovery_result=discovery)
        result = ctx.to_template_context()
        assert len(result["top_attractions"]) == 7


class TestEmptyDiscoveryResults:
    """Populated discovery objects with zero results must still work."""

    def test_empty_ranked_attractions(self):
        discovery = _StubDiscoveryResult(ranked_attractions=())
        ctx = _ctx(attraction_discovery_result=discovery)
        result = ctx.to_template_context()
        assert result["top_attractions"] == []
        assert result["must_see_attractions"] == []

    def test_empty_ranked_hotels(self):
        hotel_result = _StubHotelDiscoveryResult(ranked_hotels=())
        ctx = _ctx(hotel_discovery_result=hotel_result)
        result = ctx.to_template_context()
        assert result["recommended_hotels"] == []
        assert result["selected_hotel_zone"] == ""
        assert result["selected_hotel"] == {}

    def test_no_must_see_when_none_marked(self):
        discovery = _make_discovery_result(n=5, must_see_indices=())
        ctx = _ctx(attraction_discovery_result=discovery)
        result = ctx.to_template_context()
        assert result["must_see_attractions"] == []


class TestMalformedDiscoveryObjects:
    """Defensive getattr must prevent any AttributeError from malformed objects."""

    def test_attraction_result_with_no_ranked_attractions_attr(self):
        class _Bare:
            pass

        ctx = _ctx(attraction_discovery_result=_Bare())
        result = ctx.to_template_context()
        assert result["top_attractions"] == []
        assert result["must_see_attractions"] == []

    def test_hotel_result_with_no_ranked_hotels_attr(self):
        class _Bare:
            pass

        ctx = _ctx(hotel_discovery_result=_Bare())
        result = ctx.to_template_context()
        assert result["recommended_hotels"] == []
        assert result["selected_hotel_zone"] == ""

    def test_scored_attraction_without_attraction_attr(self):
        """If a scored item has no .attraction, extractor must not crash."""
        class _BareScored:
            rank = 1
            # No .attraction attribute

        class _Discovery:
            ranked_attractions = (_BareScored(),)

        ctx = _ctx(attraction_discovery_result=_Discovery())
        result = ctx.to_template_context()
        # Should not raise; entry may be empty-string defaults
        assert len(result["top_attractions"]) == 1

    def test_hotel_without_top_hotel_property(self):
        """If discovery has no .top_hotel, selected_hotel_zone and selected_hotel must be safe defaults."""
        class _DiscoveryNoTop:
            ranked_hotels = ()
            # No top_hotel property

        ctx = _ctx(hotel_discovery_result=_DiscoveryNoTop())
        result = ctx.to_template_context()
        assert result["selected_hotel_zone"] == ""
        assert result["selected_hotel"] == {}

    def test_hotel_top_hotel_zone_none_becomes_empty_string(self):
        """top_hotel.hotel.zone = None must produce '' not None."""
        class _HotelNoZone:
            zone = None
            name = "No-zone Hotel"
            style = _StubHotelStyle("mid_range")
            rating = 4.0
            average_price_per_night = 2000.0
            is_recommended = True

        class _RankedNoZone:
            hotel = _HotelNoZone()
            rank = 1

        class _ResultNoZone:
            ranked_hotels = (_RankedNoZone(),)

            @property
            def top_hotel(self):
                return self.ranked_hotels[0]

        ctx = _ctx(hotel_discovery_result=_ResultNoZone())
        result = ctx.to_template_context()
        assert result["selected_hotel_zone"] == ""


class TestBackwardCompatibility:
    """Ensures all pre-7B.5 callers continue to work without any changes."""

    def test_construction_without_discovery_fields_succeeds(self):
        """Old-style callers that do not pass discovery fields must still work."""
        ctx = PlanningContext(
            trip_id="old-trip",
            origin_city="Mumbai",
            destination_city="Goa",
            departure_date=FUTURE_DATE,
            num_days=3,
            num_travelers=1,
            constraint_set=_cs(),
        )
        assert ctx.attraction_discovery_result is None
        assert ctx.hotel_discovery_result is None

    def test_to_template_context_still_has_all_original_keys(self):
        ctx = _ctx()
        result = ctx.to_template_context()
        original_keys = [
            "trip_id", "origin_city", "destination_city", "departure_date",
            "num_days", "num_travelers", "context_version",
            "destination_summary", "budget_summary", "transport_summary",
            "dietary_restrictions", "interests", "pace",
            "allowed_modes", "preferred_modes", "direct_only",
            "requires_wheelchair_access", "max_walking_minutes",
            "mobility_notes", "accommodation_style",
            "is_valid_constraints", "violation_count",
            "budget_per_day", "total_budget", "strategy_name",
            "selected_mode", "transport_feasible",
        ]
        for key in original_keys:
            assert key in result, f"Pre-existing key missing after 7B.5 changes: {key!r}"

    def test_new_keys_always_present_even_without_discovery(self):
        """All five new keys must be in the template dict even when discovery is absent."""
        result = _ctx().to_template_context()
        for key in ("top_attractions", "must_see_attractions",
                    "recommended_hotels", "selected_hotel_zone",
                    "selected_hotel"):
            assert key in result
