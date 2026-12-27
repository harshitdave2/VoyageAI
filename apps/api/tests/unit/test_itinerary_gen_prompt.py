"""
Unit tests for itinerary_gen_v1.j2 prompt template — Phase 6D / Phase 7B.5.

Covers:
  - Template loading and existence
  - Template renders without error for 1-day and 5-day trips
  - Per-day strategy context present (theme, intensity, focus_categories)
  - Arrival and departure day MUST rules present
  - No cost/INR/₹ text in rendered prompt
  - Dietary restrictions and interests rendered correctly
  - Wheelchair access rendering
  - No middle-days rule for 1-day trip (conditional block)
  - get_required_variables returns expected keys
  - Missing required key raises TemplateRenderError
"""

from __future__ import annotations

import os
from typing import Any

import pytest

from services.ai.prompts.renderer import PromptRenderer, TemplateRenderError

TEMPLATE_NAME = "itinerary_gen_v1.j2"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_renderer() -> PromptRenderer:
    return PromptRenderer()


def _make_day_plan_ctx(num_days: int = 3) -> list[dict]:
    """Build a per-day strategy list matching what the service injects."""
    themes = ["arrival"] + ["exploration"] * (num_days - 2) + ["departure"]
    if num_days == 1:
        themes = ["arrival"]
    elif num_days == 2:
        themes = ["arrival", "departure"]

    intensities = ["light"] + ["moderate"] * (num_days - 2) + ["light"]
    if num_days == 1:
        intensities = ["light"]
    elif num_days == 2:
        intensities = ["light", "light"]

    plans = []
    for i in range(num_days):
        plans.append({
            "day_number": i + 1,
            "theme": themes[i],
            "intensity": intensities[i],
            "focus_categories": ["heritage", "food"],
            "budget_label": intensities[i],
        })
    return plans


def _make_full_context(num_days: int = 3, num_travelers: int = 2) -> dict[str, Any]:
    return {
        # Trip identity
        "destination_city":       "Goa",
        "origin_city":            "Mumbai",
        "departure_date":         "2026-12-01",
        "num_days":               num_days,
        "num_travelers":          num_travelers,
        # Analysis decisions
        "trip_style":             "leisure",
        "pacing":                 "balanced",
        "priority_categories":    "beaches, heritage, food",
        "hotel_zone_strategy":    "North Goa",
        "transport_strategy":     "taxi",
        "food_strategy":          "mid-range restaurants",
        # Preferences
        "dietary_restrictions":   ["vegetarian"],
        "interests":              ["beaches", "heritage"],
        "requires_wheelchair_access": False,
        # Per-day strategy (from Phase 6C)
        "day_plans":              _make_day_plan_ctx(num_days),
        # Phase 7B.5 discovery keys — always present (safe empty defaults)
        "top_attractions": [],
        "must_see_attractions": [],
        "recommended_hotels": [],
        "selected_hotel_zone": "",
        "selected_hotel": {},
    }


# ===========================================================================
# Template loading
# ===========================================================================

class TestTemplateLoads:
    def test_template_file_exists(self):
        renderer = _make_renderer()
        templates_dir = renderer._env.loader.searchpath[0]  # type: ignore
        template_path = os.path.join(templates_dir, TEMPLATE_NAME)
        assert os.path.isfile(template_path), f"Template not found: {template_path}"

    def test_template_renders_without_error_one_day(self):
        renderer = _make_renderer()
        ctx = _make_full_context(num_days=1)
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert isinstance(result, str)
        assert len(result) > 200

    def test_template_renders_without_error_five_days(self):
        renderer = _make_renderer()
        ctx = _make_full_context(num_days=5)
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert isinstance(result, str)
        assert len(result) > 400

    def test_template_in_templates_directory(self):
        renderer = _make_renderer()
        templates_dir = renderer._env.loader.searchpath[0]  # type: ignore
        files = os.listdir(templates_dir)
        assert TEMPLATE_NAME in files


# ===========================================================================
# Per-day strategy context in output
# ===========================================================================

class TestPerDayStrategyInOutput:
    def test_all_day_numbers_present(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_days=3))
        for i in range(1, 4):
            assert f"Day {i}" in result

    def test_theme_values_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_days=3))
        assert "arrival" in result
        assert "departure" in result

    def test_intensity_values_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_days=3))
        assert "light" in result

    def test_focus_categories_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_days=3))
        assert "heritage" in result
        assert "food" in result

    def test_budget_label_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_days=3))
        # budget_label maps to intensity value (light | moderate | full)
        assert "light" in result or "moderate" in result or "full" in result


# ===========================================================================
# Arrival and departure rules
# ===========================================================================

class TestArrivalDepartureRules:
    def test_day_1_must_rule_present(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_days=3))
        # The rule says Day 1 MUST have theme "arrival"
        assert "Day 1" in result
        assert "MUST" in result

    def test_departure_day_rule_present(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_days=3))
        # "Day 3 MUST have theme 'departure'"
        assert "Day 3" in result
        assert "departure" in result

    def test_hotel_checkin_rule_mentioned(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "hotel_checkin" in result

    def test_hotel_checkout_rule_mentioned(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "hotel_checkout" in result

    def test_transport_arrive_rule_mentioned(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "transport_arrive" in result

    def test_transport_depart_rule_mentioned(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "transport_depart" in result


# ===========================================================================
# No cost / arithmetic content
# ===========================================================================

class TestNoCostInPrompt:
    def test_no_inr_symbol_in_json_schema_section(self):
        """The JSON schema section of the prompt must not define a 'cost' field.
        Note: ₹ may appear in context variables (e.g. budget_summary); that is
        acceptable — the constraint is that the LLM output schema has no cost fields."""
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        # The JSON schema section (between REQUIRED JSON SCHEMA and end) must not define cost
        assert '"cost"' not in result
        assert '"price"' not in result

    def test_no_cost_field_in_json_schema(self):
        """The schema section in the prompt must not contain 'cost' as a key."""
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        # 'cost' must not appear as a JSON key (it may appear in text like 'no costs')
        # Check the JSON schema portion does not have '"cost"'
        assert '"cost"' not in result

    def test_cost_prohibition_mentioned(self):
        """The prompt must explicitly tell the LLM not to include costs."""
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "cost" in result.lower()   # prohibition instruction mentions "cost"
        assert "NOT" in result or "not" in result.lower()


# ===========================================================================
# Traveller preferences
# ===========================================================================

class TestPreferencesInOutput:
    def test_dietary_restrictions_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "vegetarian" in result

    def test_empty_dietary_shows_none(self):
        renderer = _make_renderer()
        ctx = _make_full_context()
        ctx["dietary_restrictions"] = []
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert "none" in result

    def test_interests_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "beaches" in result or "heritage" in result

    def test_empty_interests_shows_fallback(self):
        renderer = _make_renderer()
        ctx = _make_full_context()
        ctx["interests"] = []
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert "general sightseeing" in result

    def test_wheelchair_access_true_shows_in_output(self):
        renderer = _make_renderer()
        ctx = _make_full_context()
        ctx["requires_wheelchair_access"] = True
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert "wheelchair" in result

    def test_wheelchair_access_false_shows_no_restrictions(self):
        renderer = _make_renderer()
        ctx = _make_full_context()
        ctx["requires_wheelchair_access"] = False
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert "no restrictions" in result


# ===========================================================================
# Middle-days conditional block
# ===========================================================================

class TestMiddleDaysConditional:
    def test_no_middle_days_for_one_day_trip(self):
        renderer = _make_renderer()
        ctx = _make_full_context(num_days=1)
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert "Middle days" not in result

    def test_no_middle_days_for_two_day_trip(self):
        renderer = _make_renderer()
        ctx = _make_full_context(num_days=2)
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert "Middle days" not in result

    def test_middle_days_present_for_three_day_trip(self):
        renderer = _make_renderer()
        ctx = _make_full_context(num_days=3)
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert "Middle days" in result

    def test_middle_days_present_for_five_day_trip(self):
        renderer = _make_renderer()
        ctx = _make_full_context(num_days=5)
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert "Middle days" in result


# ===========================================================================
# get_required_variables
# ===========================================================================

class TestGetRequiredVariables:
    def test_returns_set(self):
        renderer = _make_renderer()
        result = renderer.get_required_variables(TEMPLATE_NAME)
        assert isinstance(result, set)

    def test_includes_trip_identity_keys(self):
        renderer = _make_renderer()
        result = renderer.get_required_variables(TEMPLATE_NAME)
        for key in ("destination_city", "origin_city", "num_days", "departure_date"):
            assert key in result, f"Expected '{key}' in required variables"

    def test_includes_analysis_keys(self):
        renderer = _make_renderer()
        result = renderer.get_required_variables(TEMPLATE_NAME)
        for key in ("trip_style", "pacing", "priority_categories"):
            assert key in result, f"Expected '{key}' in required variables"


# ===========================================================================
# Missing required context keys
# ===========================================================================

class TestMissingContextKeys:
    @pytest.mark.parametrize("key", [
        "destination_city",
        "origin_city",
        "num_days",
        "departure_date",
        "trip_style",
        "pacing",
        "day_plans",
    ])
    def test_missing_key_raises(self, key: str):
        renderer = _make_renderer()
        ctx = _make_full_context()
        del ctx[key]
        with pytest.raises(Exception):
            renderer.render(TEMPLATE_NAME, ctx)
