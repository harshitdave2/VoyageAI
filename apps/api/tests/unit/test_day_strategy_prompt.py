"""
Unit tests for day_strategy_v1.j2 prompt template — Phase 6C / Phase 7B.5.

Covers:
  Template loading and rendering
  Analysis decision fields present in output
  Budget weight section (not budget_target string)
  num_days pluralisation
  Required context key set
  Missing context key raises error
"""

from __future__ import annotations

import os

import pytest

from services.ai.prompts.renderer import PromptRenderer, TemplateRenderError

TEMPLATE_NAME = "day_strategy_v1.j2"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_renderer() -> PromptRenderer:
    return PromptRenderer()


def _make_full_context(
    num_days: int = 3,
    num_travelers: int = 2,
) -> dict:
    return {
        # Trip identity
        "origin_city":         "Mumbai",
        "destination_city":    "Goa",
        "departure_date":      "2026-12-01",
        "num_days":            num_days,
        "num_travelers":       num_travelers,
        "pace":                "moderate",
        "interests":           ["beaches", "heritage"],
        "dietary_restrictions": [],
        "accommodation_style": "mid_range",
        # Analysis decisions
        "trip_style":              "cultural",
        "activity_density":        "moderate",
        "activity_density_reason": "Balanced mix of sites.",
        "pacing":                  "balanced",
        "pacing_reason":           "Relaxed pace preferred.",
        "priority_categories":     "heritage, beaches, food",
        "hotel_zone_strategy":     "city-centre",
        "transport_strategy":      "auto-rickshaw",
        "food_strategy":           "mid-range restaurants",
        "analysis_confidence":     "87%",
        "analysis_notes":          "",
        # Budget context
        "activities_total":    "10000",
        "activities_daily_avg": "3333",
        # Constraints
        "requires_wheelchair_access": False,
        "direct_only":               False,
        "max_walking_minutes":        None,
        "mobility_notes":             "",
        # Phase 7B.5 discovery keys — always present (safe empty defaults)
        "top_attractions": [],
        "must_see_attractions": [],
        "recommended_hotels": [],
        "selected_hotel_zone": "",
        "selected_hotel": {},
    }


# ---------------------------------------------------------------------------
# Template loading
# ---------------------------------------------------------------------------

class TestTemplateLoads:
    def test_template_file_exists(self):
        renderer = _make_renderer()
        templates_dir = renderer._env.loader.searchpath[0]  # type: ignore
        template_path = os.path.join(templates_dir, TEMPLATE_NAME)
        assert os.path.isfile(template_path), f"Template not found: {template_path}"

    def test_template_renders_without_error(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert isinstance(result, str)
        assert len(result) > 200

    def test_renderer_default_template_dir_contains_v1(self):
        renderer = _make_renderer()
        templates_dir = renderer._env.loader.searchpath[0]  # type: ignore
        files = os.listdir(templates_dir)
        assert TEMPLATE_NAME in files


# ---------------------------------------------------------------------------
# Analysis decisions present
# ---------------------------------------------------------------------------

class TestAnalysisDecisionsPresent:
    @pytest.mark.parametrize("key", [
        "trip_style",
        "activity_density",
        "pacing",
        "priority_categories",
        "hotel_zone_strategy",
        "transport_strategy",
        "food_strategy",
    ])
    def test_analysis_key_value_in_output(self, key: str):
        renderer = _make_renderer()
        ctx = _make_full_context()
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert ctx[key] in result, f"Expected '{ctx[key]}' to appear in template output"

    def test_analysis_confidence_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "87%" in result


# ---------------------------------------------------------------------------
# Budget weight section
# ---------------------------------------------------------------------------

class TestBudgetWeightSection:
    def test_budget_weight_instruction_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "budget_weight" in result

    def test_activities_total_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "10000" in result

    def test_activities_daily_avg_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "3333" in result

    def test_no_budget_target_string_schema_in_output(self):
        """The old budget_target string field must not appear in the schema."""
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        # The schema section must have budget_weight, not budget_target
        assert '"budget_target"' not in result

    def test_weight_guide_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        # Weight guide values should appear
        assert "0.3" in result or "0.4" in result or "0.5" in result


# ---------------------------------------------------------------------------
# Trip identity in output
# ---------------------------------------------------------------------------

class TestTripIdentityInOutput:
    def test_destination_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "Goa" in result

    def test_origin_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "Mumbai" in result

    def test_departure_date_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "2026-12-01" in result

    def test_num_days_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_days=5))
        assert "5" in result

    def test_num_travelers_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_travelers=4))
        assert "4" in result

    def test_interests_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "beaches" in result or "heritage" in result

    def test_no_interests_shows_fallback(self):
        renderer = _make_renderer()
        ctx = _make_full_context()
        ctx["interests"] = []
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert "general sightseeing" in result

    def test_no_dietary_shows_none(self):
        renderer = _make_renderer()
        ctx = _make_full_context()
        ctx["dietary_restrictions"] = []
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert "none" in result


# ---------------------------------------------------------------------------
# Pluralisation
# ---------------------------------------------------------------------------

class TestPluralization:
    def test_single_day_no_s(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_days=1))
        # The TRIP DETAILS Duration line should say '1 day' not '1 days'
        assert "Duration      : 1 day" in result

    def test_multiple_days_with_s(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_days=5))
        assert "Duration      : 5 days" in result

    def test_single_traveler_no_s(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_travelers=1))
        assert "Travelers     : 1 person" in result

    def test_multiple_travelers_with_s(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_travelers=3))
        assert "Travelers     : 3 persons" in result


# ---------------------------------------------------------------------------
# Rules section
# ---------------------------------------------------------------------------

class TestRulesSection:
    def test_arrival_day_rule_present(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "arrival" in result
        assert "Day 1" in result

    def test_departure_day_rule_present(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_days=3))
        assert "departure" in result
        assert "Day 3" in result

    def test_no_middle_days_rule_for_single_day(self):
        """For 1-day trips, the middle-days conditional block should be skipped."""
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_days=1))
        # The middle-days section is inside {% if num_days > 2 %}
        assert "Middle days" not in result

    def test_middle_days_rule_present_for_multiday(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_days=5))
        assert "Middle days" in result


# ---------------------------------------------------------------------------
# Missing context key
# ---------------------------------------------------------------------------

class TestMissingVariables:
    @pytest.mark.parametrize("key", [
        "destination_city",
        "origin_city",
        "num_days",
        "num_travelers",
        "departure_date",
        "trip_style",
        "activity_density",
        "pacing",
        "priority_categories",
        "activities_total",
        "activities_daily_avg",
    ])
    def test_missing_required_key_raises(self, key: str):
        renderer = _make_renderer()
        ctx = _make_full_context()
        del ctx[key]
        with pytest.raises((TemplateRenderError, Exception)):
            renderer.render(TEMPLATE_NAME, ctx)


# ---------------------------------------------------------------------------
# get_required_variables
# ---------------------------------------------------------------------------

class TestGetRequiredVariables:
    def test_returns_set(self):
        renderer = _make_renderer()
        result = renderer.get_required_variables(TEMPLATE_NAME)
        assert isinstance(result, set)

    def test_includes_core_trip_keys(self):
        renderer = _make_renderer()
        result = renderer.get_required_variables(TEMPLATE_NAME)
        for key in ("destination_city", "num_days", "departure_date"):
            assert key in result

    def test_includes_analysis_keys(self):
        renderer = _make_renderer()
        result = renderer.get_required_variables(TEMPLATE_NAME)
        assert "trip_style" in result
        assert "activity_density" in result
        assert "pacing" in result

    def test_includes_budget_weight_keys(self):
        renderer = _make_renderer()
        result = renderer.get_required_variables(TEMPLATE_NAME)
        assert "activities_total" in result
        assert "activities_daily_avg" in result
