"""
Unit tests for trip_analysis_v1.j2 Jinja2 prompt template — Phase 6B / Phase 7B.5.

Covers:
  Template loads without error
  All 7 decision targets appear in rendered output
  Trip identity fields (origin, destination, dates, travelers) appear
  Budget and transport sections rendered
  Dietary and interests sections rendered
  Missing context key raises TemplateRenderError
  Template variable introspection via get_required_variables()
  Rendered output does not contain HTML escapes or markdown fences
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from services.ai.prompts.renderer import PromptRenderer, TemplateRenderError


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

TEMPLATE_NAME = "trip_analysis_v1.j2"


def _make_renderer() -> PromptRenderer:
    return PromptRenderer()


def _make_full_context(**overrides) -> dict:
    """A complete context dict for the trip_analysis_v1.j2 template."""
    base = {
        # Trip identity
        "trip_id": "trip-001",
        "origin_city": "Delhi",
        "destination_city": "Varanasi",
        "departure_date": "2026-12-15",
        "num_days": 4,
        "num_travelers": 2,
        "context_version": "1.0",
        # Summaries (from PlanningContext)
        "destination_summary": "Delhi → Varanasi, 4 days, 2 travelers",
        "budget_summary": "₹50000.00 total (INR)",
        "transport_summary": "train (feasible)",
        # Budget detail (optional but supported by template)
        "total_budget": "50000.00",
        "strategy_name": "mid_range",
        "budget_per_day": "12500.00",
        "is_feasible_budget": True,
        # Transport detail
        "selected_mode": "train",
        "transport_feasible": True,
        "has_fallback": False,
        # Preferences
        "dietary_restrictions": ["vegetarian"],
        "interests": ["heritage", "food"],
        "pace": "moderate",
        "accommodation_style": "mid_range",
        # Constraints
        "requires_wheelchair_access": False,
        "max_walking_minutes": None,
        "mobility_notes": "",
        "allowed_modes": ["train", "flight"],
        "preferred_modes": ["train"],
        "direct_only": False,
        "is_valid_constraints": True,
        "violation_count": 0,
        # Phase 7B.5 discovery keys — always present (safe empty defaults)
        "top_attractions": [],
        "must_see_attractions": [],
        "recommended_hotels": [],
        "selected_hotel_zone": "",
        "selected_hotel": {},
    }
    base.update(overrides)
    return base


# ---------------------------------------------------------------------------
# Template loading
# ---------------------------------------------------------------------------

class TestTemplateLoads:
    def test_template_file_exists(self):
        renderer = _make_renderer()
        templates = renderer.list_templates()
        assert TEMPLATE_NAME in templates

    def test_template_renders_without_error(self):
        renderer = _make_renderer()
        ctx = _make_full_context()
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert isinstance(result, str)
        assert len(result) > 200

    def test_renderer_default_template_dir_contains_v1(self):
        renderer = _make_renderer()
        path = renderer.templates_dir / TEMPLATE_NAME
        assert path.exists(), f"{TEMPLATE_NAME} not found at {path}"


# ---------------------------------------------------------------------------
# All 7 decision targets in output
# ---------------------------------------------------------------------------

class TestDecisionTargetsPresent:
    @pytest.mark.parametrize("decision_key", [
        "trip_style",
        "activity_density",
        "pacing",
        "hotel_zone_strategy",
        "transport_strategy",
        "food_strategy",
        "priority_categories",
    ])
    def test_decision_target_in_output(self, decision_key: str):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert decision_key in result, f"'{decision_key}' not found in rendered prompt"

    def test_value_confidence_reason_pattern_present(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "confidence" in result
        assert "reason" in result
        assert "value" in result


# ---------------------------------------------------------------------------
# Trip identity in output
# ---------------------------------------------------------------------------

class TestTripIdentityInOutput:
    def test_origin_city_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "Delhi" in result

    def test_destination_city_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "Varanasi" in result

    def test_departure_date_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "2026-12-15" in result

    def test_num_days_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "4" in result

    def test_num_travelers_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "2" in result

    def test_pace_in_output(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "moderate" in result

    def test_interests_in_output(self):
        renderer = _make_renderer()
        ctx = _make_full_context(interests=["heritage", "food"])
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert "heritage" in result
        assert "food" in result

    def test_dietary_restrictions_in_output(self):
        renderer = _make_renderer()
        ctx = _make_full_context(dietary_restrictions=["vegetarian"])
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert "vegetarian" in result

    def test_no_interests_shows_fallback(self):
        renderer = _make_renderer()
        ctx = _make_full_context(interests=[])
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert "general sightseeing" in result

    def test_no_dietary_shows_none(self):
        renderer = _make_renderer()
        ctx = _make_full_context(dietary_restrictions=[])
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert "none" in result.lower()


# ---------------------------------------------------------------------------
# Budget and transport sections
# ---------------------------------------------------------------------------

class TestBudgetTransportSections:
    def test_budget_section_present(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "BUDGET" in result

    def test_transport_section_present(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "TRANSPORT" in result

    def test_budget_summary_in_output(self):
        renderer = _make_renderer()
        ctx = _make_full_context(budget_summary="₹50000.00 total (INR)")
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert "₹50000.00" in result

    def test_transport_summary_in_output(self):
        renderer = _make_renderer()
        ctx = _make_full_context(transport_summary="train (feasible)")
        result = renderer.render(TEMPLATE_NAME, ctx)
        assert "train" in result


# ---------------------------------------------------------------------------
# Pluralization
# ---------------------------------------------------------------------------

class TestPluralization:
    def test_single_day_no_s(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_days=1))
        # With trim_blocks=True, 'day' is not pluralised for 1 day
        assert "1 day" in result
        assert "1 days" not in result

    def test_multiple_days_with_s(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_days=3))
        assert "3 days" in result

    def test_single_traveler_no_s(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_travelers=1))
        assert "1 person" in result

    def test_multiple_travelers_with_s(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context(num_travelers=4))
        assert "4 persons" in result


# ---------------------------------------------------------------------------
# Rendering instructions present
# ---------------------------------------------------------------------------

class TestInstructionsPresent:
    def test_instructions_section_present(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "INSTRUCTIONS" in result

    def test_json_only_instruction_present(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "JSON" in result

    def test_confidence_instruction_present(self):
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "0.0" in result or "[0" in result  # confidence range instruction

    def test_no_markdown_fences_in_instructions(self):
        """The prompt explicitly tells LLM NOT to use fences."""
        renderer = _make_renderer()
        result = renderer.render(TEMPLATE_NAME, _make_full_context())
        assert "no markdown" in result.lower() or "markdown fences" in result.lower()


# ---------------------------------------------------------------------------
# Missing variables raise TemplateRenderError
# ---------------------------------------------------------------------------

class TestMissingVariables:
    @pytest.mark.parametrize("missing_key", [
        "origin_city",
        "destination_city",
        "num_days",
        "num_travelers",
        "departure_date",
        "budget_summary",
        "transport_summary",
        "dietary_restrictions",
        "interests",
        "pace",
    ])
    def test_missing_required_key_raises(self, missing_key: str):
        renderer = _make_renderer()
        ctx = _make_full_context()
        del ctx[missing_key]
        with pytest.raises(TemplateRenderError):
            renderer.render(TEMPLATE_NAME, ctx)


# ---------------------------------------------------------------------------
# get_required_variables()
# ---------------------------------------------------------------------------

class TestGetRequiredVariables:
    def test_returns_set(self):
        renderer = _make_renderer()
        variables = renderer.get_required_variables(TEMPLATE_NAME)
        assert isinstance(variables, set)

    def test_includes_core_trip_keys(self):
        renderer = _make_renderer()
        variables = renderer.get_required_variables(TEMPLATE_NAME)
        for key in ["origin_city", "destination_city", "num_days", "pace"]:
            assert key in variables, f"'{key}' not in required variables"

    def test_includes_budget_summary(self):
        renderer = _make_renderer()
        variables = renderer.get_required_variables(TEMPLATE_NAME)
        assert "budget_summary" in variables

    def test_includes_transport_summary(self):
        renderer = _make_renderer()
        variables = renderer.get_required_variables(TEMPLATE_NAME)
        assert "transport_summary" in variables
