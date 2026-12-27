"""
Unit tests for Jinja2 template discovery rendering — Phase 7B.5 Step 4E + 4F.

Covers the four required rendering scenarios for all three templates:
  A — No discovery results (empty lists / empty dict)
  B — Attractions only
  C — Hotels only
  D — Attractions + Hotels

Plus:
  4F — Regression: rendered output with empty discovery keys is
       functionally identical to the pre-7B.5 baseline.

All tests use PromptRenderer directly (no LLM, no service layer).
Templates rendered:
  trip_analysis_v1.j2
  day_strategy_v1.j2
  itinerary_gen_v1.j2
"""

from __future__ import annotations

import pytest

from services.ai.prompts.renderer import PromptRenderer, TemplateRenderError


# ---------------------------------------------------------------------------
# Renderer factory
# ---------------------------------------------------------------------------

def _renderer() -> PromptRenderer:
    return PromptRenderer()


# ---------------------------------------------------------------------------
# Discovery data fixtures
# ---------------------------------------------------------------------------

ATTRACTIONS_SAMPLE = [
    {
        "name": "Amber Fort",
        "category": "heritage",
        "is_must_see": True,
        "rating": 4.8,
        "best_time_of_day": "morning",
        "description": "A majestic hilltop fort with stunning views.",
        "rank": 1,
    },
    {
        "name": "City Palace",
        "category": "heritage",
        "is_must_see": True,
        "rating": 4.6,
        "best_time_of_day": "morning",
        "description": "Royal palace complex in the heart of Jaipur.",
        "rank": 2,
    },
    {
        "name": "Hawa Mahal",
        "category": "heritage",
        "is_must_see": False,
        "rating": 4.4,
        "best_time_of_day": "afternoon",
        "description": "The iconic Palace of Winds.",
        "rank": 3,
    },
]

MUST_SEE_SAMPLE = [
    {"name": "Amber Fort", "category": "heritage", "description": "A majestic hilltop fort."},
    {"name": "City Palace", "category": "heritage", "description": "Royal palace complex."},
]

HOTELS_SAMPLE = [
    {
        "name": "Hotel Diggi Palace",
        "style": "mid_range",
        "zone": "Diggi House",
        "rating": 4.3,
        "price_per_night": 3800.0,
        "rank": 1,
        "is_recommended": True,
    },
    {
        "name": "Alsisar Haveli",
        "style": "mid_range",
        "zone": "Old City",
        "rating": 4.2,
        "price_per_night": 4200.0,
        "rank": 2,
        "is_recommended": True,
    },
]

SELECTED_HOTEL_SAMPLE = {
    "name": "Hotel Diggi Palace",
    "style": "mid_range",
    "zone": "Diggi House",
    "rating": 4.3,
    "price_per_night": 3800.0,
    "rank": 1,
    "is_recommended": True,
}


# ---------------------------------------------------------------------------
# Full context factories — one per template
# (include the 5 new discovery keys in every context, following
#  to_template_context() contract — keys always present, defaults when absent)
# ---------------------------------------------------------------------------

def _trip_analysis_ctx(**overrides) -> dict:
    """Full context for trip_analysis_v1.j2 including the 5 new discovery keys."""
    base = {
        "trip_id": "trip-jaipur-01",
        "origin_city": "Delhi",
        "destination_city": "Jaipur",
        "departure_date": "2026-12-01",
        "num_days": 5,
        "num_travelers": 2,
        "context_version": "1.0",
        "destination_summary": "Delhi → Jaipur, 5 days, 2 travelers",
        "budget_summary": "₹80000.00 total (INR)",
        "transport_summary": "train (feasible)",
        "total_budget": "80000.00",
        "strategy_name": "mid_range",
        "budget_per_day": "16000.00",
        "is_feasible_budget": True,
        "selected_mode": "train",
        "transport_feasible": True,
        "has_fallback": False,
        "dietary_restrictions": ["vegetarian"],
        "interests": ["heritage", "culture"],
        "pace": "moderate",
        "accommodation_style": "mid_range",
        "requires_wheelchair_access": False,
        "max_walking_minutes": None,
        "mobility_notes": "",
        "allowed_modes": ["train"],
        "preferred_modes": ["train"],
        "direct_only": False,
        "is_valid_constraints": True,
        "violation_count": 0,
        # Phase 7B.5 discovery keys (safe defaults)
        "top_attractions": [],
        "must_see_attractions": [],
        "recommended_hotels": [],
        "selected_hotel_zone": "",
        "selected_hotel": {},
    }
    base.update(overrides)
    return base


def _day_strategy_ctx(**overrides) -> dict:
    """Full context for day_strategy_v1.j2 including the 5 new discovery keys."""
    base = {
        "origin_city": "Delhi",
        "destination_city": "Jaipur",
        "departure_date": "2026-12-01",
        "num_days": 5,
        "num_travelers": 2,
        "pace": "moderate",
        "interests": ["heritage", "culture"],
        "dietary_restrictions": ["vegetarian"],
        "accommodation_style": "mid_range",
        "trip_style": "cultural",
        "activity_density": "moderate",
        "activity_density_reason": "Balanced heritage and leisure mix.",
        "pacing": "balanced",
        "pacing_reason": "Moderate exploration pace.",
        "priority_categories": "heritage, culture, food",
        "hotel_zone_strategy": "Old City heritage quarter",
        "transport_strategy": "auto-rickshaw + walking",
        "food_strategy": "vegetarian thali circuit",
        "analysis_confidence": "0.88",
        "analysis_notes": "",
        "activities_total": "30000",
        "activities_daily_avg": "6000",
        "requires_wheelchair_access": False,
        "direct_only": False,
        "max_walking_minutes": None,
        "mobility_notes": "",
        # Phase 7B.5 discovery keys (safe defaults)
        "top_attractions": [],
        "must_see_attractions": [],
        "recommended_hotels": [],
        "selected_hotel_zone": "",
        "selected_hotel": {},
    }
    base.update(overrides)
    return base


def _itinerary_ctx(**overrides) -> dict:
    """Full context for itinerary_gen_v1.j2 including the 5 new discovery keys."""
    base = {
        "destination_city": "Jaipur",
        "origin_city": "Delhi",
        "departure_date": "2026-12-01",
        "num_days": 5,
        "num_travelers": 2,
        "trip_style": "cultural",
        "pacing": "balanced",
        "priority_categories": "heritage, culture, food",
        "hotel_zone_strategy": "Old City heritage quarter",
        "transport_strategy": "auto-rickshaw + walking",
        "food_strategy": "vegetarian thali circuit",
        "dietary_restrictions": ["vegetarian"],
        "interests": ["heritage", "culture"],
        "requires_wheelchair_access": False,
        "day_plans": [
            {
                "day_number": 1,
                "theme": "arrival",
                "intensity": "light",
                "focus_categories": ["heritage"],
                "budget_label": "light",
            },
            {
                "day_number": 2,
                "theme": "exploration",
                "intensity": "moderate",
                "focus_categories": ["heritage", "culture"],
                "budget_label": "moderate",
            },
            {
                "day_number": 3,
                "theme": "deep_dive",
                "intensity": "full",
                "focus_categories": ["heritage"],
                "budget_label": "full",
            },
            {
                "day_number": 4,
                "theme": "relaxation",
                "intensity": "moderate",
                "focus_categories": ["food"],
                "budget_label": "moderate",
            },
            {
                "day_number": 5,
                "theme": "departure",
                "intensity": "light",
                "focus_categories": ["heritage"],
                "budget_label": "light",
            },
        ],
        # Phase 7B.5 discovery keys (safe defaults)
        "top_attractions": [],
        "must_see_attractions": [],
        "recommended_hotels": [],
        "selected_hotel_zone": "",
        "selected_hotel": {},
    }
    base.update(overrides)
    return base


# ===========================================================================
# SCENARIO A — No discovery results (empty defaults from to_template_context)
# ===========================================================================

class TestScenarioA_NoDiscovery:
    """
    All 5 new keys present as safe defaults: [], [], [], '', {}.
    Templates must render successfully.
    Discovery sections must be completely absent from output.
    All existing content must still appear.
    """

    def test_trip_analysis_renders_without_error(self):
        r = _renderer()
        result = r.render("trip_analysis_v1.j2", _trip_analysis_ctx())
        assert isinstance(result, str)
        assert len(result) > 200

    def test_day_strategy_renders_without_error(self):
        r = _renderer()
        result = r.render("day_strategy_v1.j2", _day_strategy_ctx())
        assert isinstance(result, str)
        assert len(result) > 200

    def test_itinerary_gen_renders_without_error(self):
        r = _renderer()
        result = r.render("itinerary_gen_v1.j2", _itinerary_ctx())
        assert isinstance(result, str)
        assert len(result) > 200

    def test_trip_analysis_no_discovery_section(self):
        """KNOWN ATTRACTIONS section must be absent when no discovery data."""
        r = _renderer()
        result = r.render("trip_analysis_v1.j2", _trip_analysis_ctx())
        assert "KNOWN ATTRACTIONS" not in result
        assert "KNOWN HOTELS" not in result

    def test_day_strategy_no_discovery_section(self):
        r = _renderer()
        result = r.render("day_strategy_v1.j2", _day_strategy_ctx())
        assert "KNOWN ATTRACTIONS" not in result
        assert "BOOKED HOTEL" not in result
        assert "KNOWN HOTELS" not in result

    def test_itinerary_gen_no_discovery_section(self):
        r = _renderer()
        result = r.render("itinerary_gen_v1.j2", _itinerary_ctx())
        assert "AVAILABLE ATTRACTIONS" not in result
        assert "ACCOMMODATION" not in result

    def test_trip_analysis_existing_content_still_present(self):
        r = _renderer()
        result = r.render("trip_analysis_v1.j2", _trip_analysis_ctx())
        for section in ("TRIP DETAILS", "BUDGET", "TRANSPORT", "CONSTRAINTS", "INSTRUCTIONS"):
            assert section in result

    def test_day_strategy_existing_content_still_present(self):
        r = _renderer()
        result = r.render("day_strategy_v1.j2", _day_strategy_ctx())
        for section in ("TRIP ANALYSIS", "TRIP DETAILS", "BUDGET CONTEXT", "CONSTRAINTS", "RULES"):
            assert section in result

    def test_itinerary_gen_existing_content_still_present(self):
        r = _renderer()
        result = r.render("itinerary_gen_v1.j2", _itinerary_ctx())
        for section in ("TRIP OVERVIEW", "PER-DAY STRATEGY", "MANDATORY RULES", "REQUIRED JSON SCHEMA"):
            assert section in result

    def test_trip_analysis_destination_still_present(self):
        r = _renderer()
        result = r.render("trip_analysis_v1.j2", _trip_analysis_ctx())
        assert "Jaipur" in result
        assert "Delhi" in result


# ===========================================================================
# SCENARIO B — Attractions only (hotels empty)
# ===========================================================================

class TestScenarioB_AttractionsOnly:
    """
    top_attractions and must_see_attractions populated.
    recommended_hotels=[], selected_hotel={}, selected_hotel_zone="".
    Discovery section for attractions must appear.
    Hotel section must be absent.
    """

    def _ta_ctx(self) -> dict:
        return _trip_analysis_ctx(
            top_attractions=ATTRACTIONS_SAMPLE,
            must_see_attractions=MUST_SEE_SAMPLE,
        )

    def _ds_ctx(self) -> dict:
        return _day_strategy_ctx(
            top_attractions=ATTRACTIONS_SAMPLE,
            must_see_attractions=MUST_SEE_SAMPLE,
        )

    def _it_ctx(self) -> dict:
        return _itinerary_ctx(
            top_attractions=ATTRACTIONS_SAMPLE,
            must_see_attractions=MUST_SEE_SAMPLE,
        )

    # trip_analysis
    def test_trip_analysis_renders_with_attractions(self):
        result = _renderer().render("trip_analysis_v1.j2", self._ta_ctx())
        assert "KNOWN ATTRACTIONS" in result

    def test_trip_analysis_attraction_names_appear(self):
        result = _renderer().render("trip_analysis_v1.j2", self._ta_ctx())
        assert "Amber Fort" in result
        assert "City Palace" in result
        assert "Hawa Mahal" in result

    def test_trip_analysis_must_see_marker_appears(self):
        result = _renderer().render("trip_analysis_v1.j2", self._ta_ctx())
        assert "must-see" in result

    def test_trip_analysis_must_see_highlights_appear(self):
        result = _renderer().render("trip_analysis_v1.j2", self._ta_ctx())
        assert "Must-see highlights" in result

    def test_trip_analysis_hotel_section_absent(self):
        result = _renderer().render("trip_analysis_v1.j2", self._ta_ctx())
        assert "KNOWN HOTELS" not in result

    def test_trip_analysis_ratings_appear(self):
        result = _renderer().render("trip_analysis_v1.j2", self._ta_ctx())
        assert "4.8" in result

    # day_strategy
    def test_day_strategy_renders_with_attractions(self):
        result = _renderer().render("day_strategy_v1.j2", self._ds_ctx())
        assert "KNOWN ATTRACTIONS" in result

    def test_day_strategy_attraction_names_appear(self):
        result = _renderer().render("day_strategy_v1.j2", self._ds_ctx())
        assert "Amber Fort" in result

    def test_day_strategy_best_time_appears(self):
        result = _renderer().render("day_strategy_v1.j2", self._ds_ctx())
        assert "morning" in result

    def test_day_strategy_hotel_section_absent(self):
        result = _renderer().render("day_strategy_v1.j2", self._ds_ctx())
        assert "BOOKED HOTEL" not in result
        assert "KNOWN HOTELS" not in result

    # itinerary_gen
    def test_itinerary_gen_renders_with_attractions(self):
        result = _renderer().render("itinerary_gen_v1.j2", self._it_ctx())
        assert "AVAILABLE ATTRACTIONS" in result

    def test_itinerary_gen_attraction_names_appear(self):
        result = _renderer().render("itinerary_gen_v1.j2", self._it_ctx())
        assert "Amber Fort" in result
        assert "City Palace" in result

    def test_itinerary_gen_descriptions_appear(self):
        result = _renderer().render("itinerary_gen_v1.j2", self._it_ctx())
        assert "hilltop fort" in result

    def test_itinerary_gen_hotel_section_absent(self):
        result = _renderer().render("itinerary_gen_v1.j2", self._it_ctx())
        assert "ACCOMMODATION" not in result


# ===========================================================================
# SCENARIO C — Hotels only (attractions empty)
# ===========================================================================

class TestScenarioC_HotelsOnly:
    """
    recommended_hotels and selected_hotel populated.
    top_attractions=[], must_see_attractions=[].
    Hotel section must appear; attraction section must be absent.
    """

    def _ta_ctx(self) -> dict:
        return _trip_analysis_ctx(
            recommended_hotels=HOTELS_SAMPLE,
            selected_hotel=SELECTED_HOTEL_SAMPLE,
            selected_hotel_zone="Diggi House",
        )

    def _ds_ctx(self) -> dict:
        return _day_strategy_ctx(
            recommended_hotels=HOTELS_SAMPLE,
            selected_hotel=SELECTED_HOTEL_SAMPLE,
            selected_hotel_zone="Diggi House",
        )

    def _it_ctx(self) -> dict:
        return _itinerary_ctx(
            recommended_hotels=HOTELS_SAMPLE,
            selected_hotel=SELECTED_HOTEL_SAMPLE,
            selected_hotel_zone="Diggi House",
        )

    # trip_analysis
    def test_trip_analysis_hotel_section_appears(self):
        result = _renderer().render("trip_analysis_v1.j2", self._ta_ctx())
        assert "KNOWN HOTELS" in result

    def test_trip_analysis_hotel_names_appear(self):
        result = _renderer().render("trip_analysis_v1.j2", self._ta_ctx())
        assert "Hotel Diggi Palace" in result
        assert "Alsisar Haveli" in result

    def test_trip_analysis_attraction_section_absent(self):
        result = _renderer().render("trip_analysis_v1.j2", self._ta_ctx())
        assert "KNOWN ATTRACTIONS" not in result

    def test_trip_analysis_hotel_zone_in_hotel_line(self):
        result = _renderer().render("trip_analysis_v1.j2", self._ta_ctx())
        assert "Diggi House" in result

    # day_strategy — selected_hotel branch takes priority
    def test_day_strategy_booked_hotel_section_appears(self):
        result = _renderer().render("day_strategy_v1.j2", self._ds_ctx())
        assert "BOOKED HOTEL" in result

    def test_day_strategy_selected_hotel_name_appears(self):
        result = _renderer().render("day_strategy_v1.j2", self._ds_ctx())
        assert "Hotel Diggi Palace" in result

    def test_day_strategy_selected_hotel_zone_appears(self):
        result = _renderer().render("day_strategy_v1.j2", self._ds_ctx())
        assert "Diggi House" in result

    def test_day_strategy_attraction_section_absent(self):
        result = _renderer().render("day_strategy_v1.j2", self._ds_ctx())
        assert "KNOWN ATTRACTIONS" not in result

    def test_day_strategy_ranked_hotels_hidden_when_selected_hotel_present(self):
        """When selected_hotel is set, the KNOWN HOTELS list must not also appear."""
        result = _renderer().render("day_strategy_v1.j2", self._ds_ctx())
        assert "KNOWN HOTELS" not in result

    # day_strategy fallback — no selected_hotel, only recommended_hotels
    def test_day_strategy_known_hotels_when_no_selected_hotel(self):
        ctx = _day_strategy_ctx(
            recommended_hotels=HOTELS_SAMPLE,
            selected_hotel={},   # empty → falsy in Jinja2
            selected_hotel_zone="Old City",
        )
        result = _renderer().render("day_strategy_v1.j2", ctx)
        assert "KNOWN HOTELS" in result
        assert "Preferred hotel zone" in result

    # itinerary_gen
    def test_itinerary_gen_accommodation_section_appears(self):
        result = _renderer().render("itinerary_gen_v1.j2", self._it_ctx())
        assert "ACCOMMODATION" in result

    def test_itinerary_gen_selected_hotel_name_appears(self):
        result = _renderer().render("itinerary_gen_v1.j2", self._it_ctx())
        assert "Hotel Diggi Palace" in result

    def test_itinerary_gen_selected_hotel_zone_appears(self):
        result = _renderer().render("itinerary_gen_v1.j2", self._it_ctx())
        assert "Diggi House" in result

    def test_itinerary_gen_attraction_section_absent(self):
        result = _renderer().render("itinerary_gen_v1.j2", self._it_ctx())
        assert "AVAILABLE ATTRACTIONS" not in result

    def test_itinerary_gen_hotel_zone_fallback_when_no_selected_hotel(self):
        """When selected_hotel={}, the zone-only fallback should appear."""
        ctx = _itinerary_ctx(
            selected_hotel={},
            selected_hotel_zone="Old City",
        )
        result = _renderer().render("itinerary_gen_v1.j2", ctx)
        assert "HOTEL ZONE" in result
        assert "Old City" in result


# ===========================================================================
# SCENARIO D — Attractions + Hotels (both present)
# ===========================================================================

class TestScenarioD_BothPresent:
    """
    All 5 discovery keys populated.
    All discovery sections must appear in rendered output.
    All existing sections must still appear.
    """

    def _ta_ctx(self) -> dict:
        return _trip_analysis_ctx(
            top_attractions=ATTRACTIONS_SAMPLE,
            must_see_attractions=MUST_SEE_SAMPLE,
            recommended_hotels=HOTELS_SAMPLE,
            selected_hotel=SELECTED_HOTEL_SAMPLE,
            selected_hotel_zone="Diggi House",
        )

    def _ds_ctx(self) -> dict:
        return _day_strategy_ctx(
            top_attractions=ATTRACTIONS_SAMPLE,
            must_see_attractions=MUST_SEE_SAMPLE,
            recommended_hotels=HOTELS_SAMPLE,
            selected_hotel=SELECTED_HOTEL_SAMPLE,
            selected_hotel_zone="Diggi House",
        )

    def _it_ctx(self) -> dict:
        return _itinerary_ctx(
            top_attractions=ATTRACTIONS_SAMPLE,
            must_see_attractions=MUST_SEE_SAMPLE,
            recommended_hotels=HOTELS_SAMPLE,
            selected_hotel=SELECTED_HOTEL_SAMPLE,
            selected_hotel_zone="Diggi House",
        )

    # trip_analysis
    def test_trip_analysis_renders_with_both(self):
        result = _renderer().render("trip_analysis_v1.j2", self._ta_ctx())
        assert "KNOWN ATTRACTIONS" in result
        assert "KNOWN HOTELS" in result

    def test_trip_analysis_attraction_and_hotel_names_present(self):
        result = _renderer().render("trip_analysis_v1.j2", self._ta_ctx())
        assert "Amber Fort" in result
        assert "Hotel Diggi Palace" in result

    def test_trip_analysis_existing_sections_still_present_with_both(self):
        result = _renderer().render("trip_analysis_v1.j2", self._ta_ctx())
        for section in ("TRIP DETAILS", "BUDGET", "TRANSPORT", "CONSTRAINTS", "INSTRUCTIONS"):
            assert section in result

    # day_strategy
    def test_day_strategy_renders_with_both(self):
        result = _renderer().render("day_strategy_v1.j2", self._ds_ctx())
        assert "KNOWN ATTRACTIONS" in result
        assert "BOOKED HOTEL" in result

    def test_day_strategy_selected_hotel_name_present(self):
        result = _renderer().render("day_strategy_v1.j2", self._ds_ctx())
        assert "Hotel Diggi Palace" in result

    def test_day_strategy_all_existing_rules_still_present(self):
        result = _renderer().render("day_strategy_v1.j2", self._ds_ctx())
        assert "Day 1 MUST have theme" in result
        assert "INSTRUCTIONS" in result

    # itinerary_gen
    def test_itinerary_gen_renders_with_both(self):
        result = _renderer().render("itinerary_gen_v1.j2", self._it_ctx())
        assert "AVAILABLE ATTRACTIONS" in result
        assert "ACCOMMODATION" in result

    def test_itinerary_gen_avoid_inventing_instruction_present(self):
        result = _renderer().render("itinerary_gen_v1.j2", self._it_ctx())
        assert "avoid inventing names" in result

    def test_itinerary_gen_use_for_hotel_fields_instruction_present(self):
        result = _renderer().render("itinerary_gen_v1.j2", self._it_ctx())
        assert "hotel_name" in result
        assert "hotel_zone" in result

    def test_itinerary_gen_all_mandatory_rules_still_present(self):
        result = _renderer().render("itinerary_gen_v1.j2", self._it_ctx())
        assert "MANDATORY RULES" in result
        assert "transport_arrive" in result


# ===========================================================================
# Step 4E — Discovery section visibility guard tests
# ===========================================================================

class TestDiscoverySectionVisibilityGuards:
    """
    Verify that discovery sections appear ONLY when discovery data is present
    and disappear when it is absent — across all three templates.
    """

    @pytest.mark.parametrize("template_name,ctx_factory,section_header", [
        ("trip_analysis_v1.j2", lambda: _trip_analysis_ctx(top_attractions=[]), "KNOWN ATTRACTIONS"),
        ("day_strategy_v1.j2", lambda: _day_strategy_ctx(top_attractions=[]), "KNOWN ATTRACTIONS"),
        ("itinerary_gen_v1.j2", lambda: _itinerary_ctx(top_attractions=[]), "AVAILABLE ATTRACTIONS"),
    ])
    def test_attraction_section_absent_when_empty(self, template_name, ctx_factory, section_header):
        result = _renderer().render(template_name, ctx_factory())
        assert section_header not in result

    @pytest.mark.parametrize("template_name,ctx_factory,section_header", [
        (
            "trip_analysis_v1.j2",
            lambda: _trip_analysis_ctx(top_attractions=ATTRACTIONS_SAMPLE),
            "KNOWN ATTRACTIONS",
        ),
        (
            "day_strategy_v1.j2",
            lambda: _day_strategy_ctx(top_attractions=ATTRACTIONS_SAMPLE),
            "KNOWN ATTRACTIONS",
        ),
        (
            "itinerary_gen_v1.j2",
            lambda: _itinerary_ctx(top_attractions=ATTRACTIONS_SAMPLE),
            "AVAILABLE ATTRACTIONS",
        ),
    ])
    def test_attraction_section_present_when_populated(self, template_name, ctx_factory, section_header):
        result = _renderer().render(template_name, ctx_factory())
        assert section_header in result

    def test_must_see_highlights_only_in_trip_analysis_when_present(self):
        ctx = _trip_analysis_ctx(
            top_attractions=ATTRACTIONS_SAMPLE,
            must_see_attractions=MUST_SEE_SAMPLE,
        )
        result = _renderer().render("trip_analysis_v1.j2", ctx)
        assert "Must-see highlights" in result

    def test_must_see_highlights_absent_when_no_must_see(self):
        """must_see_attractions=[] must suppress Must-see highlights line."""
        ctx = _trip_analysis_ctx(
            top_attractions=ATTRACTIONS_SAMPLE,
            must_see_attractions=[],
        )
        result = _renderer().render("trip_analysis_v1.j2", ctx)
        assert "Must-see highlights" not in result


# ===========================================================================
# Step 4F — REGRESSION: No-discovery output identical to pre-7B.5 baseline
# ===========================================================================

class TestRegressionNoDiscovery:
    """
    Step 4F — Mandatory regression test.

    Given: PlanningContext with NO discovery results (all 5 keys at safe defaults).
    Verify: Rendered template output is functionally identical to the pre-7B.5
            baseline — i.e., no discovery sections appear, all original sections
            and their content are intact.

    These tests capture the exact behaviour that must be preserved.
    """

    # --- trip_analysis_v1.j2 ---

    def test_trip_analysis_regression_all_original_sections_present(self):
        r = _renderer()
        result = r.render("trip_analysis_v1.j2", _trip_analysis_ctx())
        for section in (
            "TRIP DETAILS", "BUDGET", "TRANSPORT", "CONSTRAINTS", "INSTRUCTIONS",
        ):
            assert section in result, f"Regression: section '{section}' missing"

    def test_trip_analysis_regression_all_decision_keys_present(self):
        r = _renderer()
        result = r.render("trip_analysis_v1.j2", _trip_analysis_ctx())
        for key in (
            "trip_style", "activity_density", "pacing",
            "hotel_zone_strategy", "transport_strategy",
            "food_strategy", "priority_categories", "overall_confidence",
        ):
            assert key in result, f"Regression: decision key '{key}' missing"

    def test_trip_analysis_regression_no_discovery_sections(self):
        r = _renderer()
        result = r.render("trip_analysis_v1.j2", _trip_analysis_ctx())
        assert "KNOWN ATTRACTIONS" not in result
        assert "KNOWN HOTELS" not in result
        assert "Must-see highlights" not in result

    def test_trip_analysis_regression_json_schema_intact(self):
        r = _renderer()
        result = r.render("trip_analysis_v1.j2", _trip_analysis_ctx())
        assert '"trip_style"' in result
        assert '"confidence"' in result
        assert '"reason"' in result
        assert '"planning_notes"' in result

    def test_trip_analysis_regression_output_is_not_empty(self):
        r = _renderer()
        result = r.render("trip_analysis_v1.j2", _trip_analysis_ctx())
        assert len(result) > 1000  # full prompt, not truncated

    # --- day_strategy_v1.j2 ---

    def test_day_strategy_regression_all_original_sections_present(self):
        r = _renderer()
        result = r.render("day_strategy_v1.j2", _day_strategy_ctx())
        for section in (
            "TRIP ANALYSIS", "TRIP DETAILS", "BUDGET CONTEXT", "CONSTRAINTS",
            "RULES", "INSTRUCTIONS",
        ):
            assert section in result, f"Regression: section '{section}' missing"

    def test_day_strategy_regression_no_discovery_sections(self):
        r = _renderer()
        result = r.render("day_strategy_v1.j2", _day_strategy_ctx())
        assert "KNOWN ATTRACTIONS" not in result
        assert "BOOKED HOTEL" not in result
        assert "KNOWN HOTELS" not in result

    def test_day_strategy_regression_budget_weight_instruction_present(self):
        r = _renderer()
        result = r.render("day_strategy_v1.j2", _day_strategy_ctx())
        assert "budget_weight" in result
        assert "Do NOT include any currency" in result

    def test_day_strategy_regression_json_schema_intact(self):
        r = _renderer()
        result = r.render("day_strategy_v1.j2", _day_strategy_ctx())
        assert '"day_number"' in result
        assert '"theme"' in result
        assert '"intensity"' in result
        assert '"focus_categories"' in result
        assert '"budget_weight"' in result

    # --- itinerary_gen_v1.j2 ---

    def test_itinerary_gen_regression_all_original_sections_present(self):
        r = _renderer()
        result = r.render("itinerary_gen_v1.j2", _itinerary_ctx())
        for section in (
            "TRIP OVERVIEW", "PER-DAY STRATEGY", "MANDATORY RULES", "REQUIRED JSON SCHEMA",
        ):
            assert section in result, f"Regression: section '{section}' missing"

    def test_itinerary_gen_regression_no_discovery_sections(self):
        r = _renderer()
        result = r.render("itinerary_gen_v1.j2", _itinerary_ctx())
        assert "AVAILABLE ATTRACTIONS" not in result
        assert "ACCOMMODATION" not in result
        assert "HOTEL ZONE:" not in result

    def test_itinerary_gen_regression_all_mandatory_rules_present(self):
        r = _renderer()
        result = r.render("itinerary_gen_v1.j2", _itinerary_ctx())
        assert "transport_arrive" in result
        assert "hotel_checkin" in result
        assert "hotel_checkout" in result
        assert "transport_depart" in result

    def test_itinerary_gen_regression_json_schema_intact(self):
        r = _renderer()
        result = r.render("itinerary_gen_v1.j2", _itinerary_ctx())
        assert '"day_number"' in result
        assert '"activities"' in result
        assert '"sequence"' in result
        assert '"activity_type"' in result
        assert '"location_name"' in result
        assert '"catalogue_ref"' in result

    def test_itinerary_gen_regression_day_plans_rendered(self):
        """Day strategy plans must still appear in rendered output."""
        r = _renderer()
        result = r.render("itinerary_gen_v1.j2", _itinerary_ctx())
        assert "Day 1" in result
        assert "Day 5" in result
        assert "arrival" in result
        assert "departure" in result
