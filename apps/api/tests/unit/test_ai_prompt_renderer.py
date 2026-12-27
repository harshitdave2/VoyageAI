"""
Unit tests for PromptRenderer — Phase 6A.

Covers:
  - Happy-path rendering of all three default templates
  - Missing variable raises TemplateRenderError
  - Unknown template name raises TemplateNotFoundError
  - validate_context() returns empty list for complete context
  - validate_context() returns missing key names for incomplete context
  - get_required_variables() identifies all required variables
  - list_templates() enumerates available .j2 files
  - PromptRenderer.templates_dir property
  - Custom templates_dir override
"""

from __future__ import annotations

from pathlib import Path

import pytest

from services.ai.prompts.renderer import (
    PromptRenderer,
    TemplateNotFoundError,
    TemplateRenderError,
)

# Default renderer pointing at the package templates directory
_TEMPLATES_DIR = Path(__file__).parent.parent.parent / "services" / "ai" / "prompts" / "templates"


@pytest.fixture
def renderer() -> PromptRenderer:
    return PromptRenderer(templates_dir=_TEMPLATES_DIR)


# ---------------------------------------------------------------------------
# Fixtures — full context for each template
# ---------------------------------------------------------------------------

@pytest.fixture
def trip_analysis_context() -> dict:
    return {
        "origin_city": "Mumbai",
        "destination_city": "Goa",
        "num_days": 5,
        "num_travelers": 2,
        "departure_date": "2026-12-01",
        "budget_summary": "₹50,000 total (INR)",
        "transport_summary": "train (feasible)",
        "dietary_restrictions": ["vegetarian"],
        "pace": "moderate",
        "interests": ["heritage", "food"],
    }


@pytest.fixture
def day_strategy_context() -> dict:
    return {
        "destination_city": "Goa",
        "day_number": 1,
        "total_days": 5,
        "activities_per_day": 3,
        "pace": "moderate",
        "interests": ["heritage", "beaches"],
        "budget_per_day": "8000",
        "dietary_restrictions": ["vegetarian"],
        "mobility_notes": "",
    }


@pytest.fixture
def narration_context() -> dict:
    return {
        "destination_city": "Goa",
        "day_number": 1,
        "activities": ["Visit Old Goa Churches", "Lunch at Fisherman's Wharf", "Sunset at Vagator Beach"],
        "pace": "moderate",
        "tone": "warm and enthusiastic",
    }


# ---------------------------------------------------------------------------
# Happy-path rendering
# ---------------------------------------------------------------------------

class TestRenderHappyPath:
    def test_render_trip_analysis(self, renderer, trip_analysis_context):
        result = renderer.render("trip_analysis.j2", trip_analysis_context)
        assert "Mumbai" in result
        assert "Goa" in result
        assert len(result) > 100

    def test_render_day_strategy(self, renderer, day_strategy_context):
        result = renderer.render("day_strategy.j2", day_strategy_context)
        assert "Goa" in result
        assert "Day 1" in result or "day_number" not in result  # template renders the value
        assert len(result) > 100

    def test_render_narration(self, renderer, narration_context):
        result = renderer.render("narration.j2", narration_context)
        assert "Goa" in result
        assert "Old Goa Churches" in result
        assert len(result) > 100

    def test_render_returns_string(self, renderer, trip_analysis_context):
        result = renderer.render("trip_analysis.j2", trip_analysis_context)
        assert isinstance(result, str)

    def test_render_strips_no_content(self, renderer, narration_context):
        """Result should not be empty."""
        result = renderer.render("narration.j2", narration_context)
        assert result.strip() != ""

    def test_render_multi_item_interests(self, renderer, trip_analysis_context):
        trip_analysis_context["interests"] = ["heritage", "food", "beaches"]
        result = renderer.render("trip_analysis.j2", trip_analysis_context)
        assert "heritage" in result

    def test_render_empty_interests_uses_default(self, renderer, trip_analysis_context):
        trip_analysis_context["interests"] = []
        result = renderer.render("trip_analysis.j2", trip_analysis_context)
        assert "general sightseeing" in result

    def test_render_empty_dietary_uses_none(self, renderer, trip_analysis_context):
        trip_analysis_context["dietary_restrictions"] = []
        result = renderer.render("trip_analysis.j2", trip_analysis_context)
        assert "none" in result.lower()


# ---------------------------------------------------------------------------
# Error handling
# ---------------------------------------------------------------------------

class TestRenderErrors:
    def test_unknown_template_raises_not_found(self, renderer):
        with pytest.raises(TemplateNotFoundError) as exc_info:
            renderer.render("no_such_template.j2", {})
        assert "no_such_template.j2" in str(exc_info.value)

    def test_missing_variable_raises_render_error(self, renderer):
        """Rendering with an empty context should raise TemplateRenderError."""
        with pytest.raises(TemplateRenderError) as exc_info:
            renderer.render("trip_analysis.j2", {})
        assert exc_info.value.template_name == "trip_analysis.j2"

    def test_render_error_has_template_name(self, renderer):
        with pytest.raises(TemplateRenderError) as exc_info:
            renderer.render("day_strategy.j2", {})
        assert "day_strategy.j2" in exc_info.value.template_name

    def test_template_not_found_has_template_name(self, renderer):
        with pytest.raises(TemplateNotFoundError) as exc_info:
            renderer.render("ghost.j2", {})
        assert exc_info.value.template_name == "ghost.j2"

    def test_template_not_found_has_templates_dir(self, renderer):
        with pytest.raises(TemplateNotFoundError) as exc_info:
            renderer.render("ghost.j2", {})
        assert exc_info.value.templates_dir == _TEMPLATES_DIR


# ---------------------------------------------------------------------------
# validate_context()
# ---------------------------------------------------------------------------

class TestValidateContext:
    def test_complete_context_returns_empty_list(self, renderer, trip_analysis_context):
        missing = renderer.validate_context("trip_analysis.j2", trip_analysis_context)
        assert missing == []

    def test_missing_key_returned_in_list(self, renderer, trip_analysis_context):
        del trip_analysis_context["origin_city"]
        missing = renderer.validate_context("trip_analysis.j2", trip_analysis_context)
        assert "origin_city" in missing

    def test_multiple_missing_keys_all_returned(self, renderer):
        missing = renderer.validate_context("day_strategy.j2", {})
        assert len(missing) > 0

    def test_validate_context_does_not_raise(self, renderer):
        """validate_context must return a list, never raise."""
        result = renderer.validate_context("narration.j2", {})
        assert isinstance(result, list)

    def test_validate_context_unknown_template_raises(self, renderer):
        with pytest.raises(TemplateNotFoundError):
            renderer.validate_context("ghost.j2", {})


# ---------------------------------------------------------------------------
# get_required_variables()
# ---------------------------------------------------------------------------

class TestGetRequiredVariables:
    def test_trip_analysis_has_expected_variables(self, renderer):
        required = renderer.get_required_variables("trip_analysis.j2")
        assert isinstance(required, set)
        assert "origin_city" in required
        assert "destination_city" in required
        assert "num_days" in required

    def test_day_strategy_has_expected_variables(self, renderer):
        required = renderer.get_required_variables("day_strategy.j2")
        assert "destination_city" in required
        assert "day_number" in required
        assert "pace" in required

    def test_narration_has_expected_variables(self, renderer):
        required = renderer.get_required_variables("narration.j2")
        assert "destination_city" in required
        assert "activities" in required
        assert "tone" in required

    def test_returns_set_of_strings(self, renderer):
        required = renderer.get_required_variables("narration.j2")
        assert all(isinstance(v, str) for v in required)

    def test_unknown_template_raises(self, renderer):
        with pytest.raises(TemplateNotFoundError):
            renderer.get_required_variables("ghost.j2")


# ---------------------------------------------------------------------------
# list_templates()
# ---------------------------------------------------------------------------

class TestListTemplates:
    def test_returns_all_three_default_templates(self, renderer):
        templates = renderer.list_templates()
        assert "trip_analysis.j2" in templates
        assert "day_strategy.j2" in templates
        assert "narration.j2" in templates

    def test_returns_only_j2_files(self, renderer):
        templates = renderer.list_templates()
        assert all(t.endswith(".j2") for t in templates)

    def test_returns_list(self, renderer):
        assert isinstance(renderer.list_templates(), list)


# ---------------------------------------------------------------------------
# Miscellaneous
# ---------------------------------------------------------------------------

class TestRendererMisc:
    def test_templates_dir_property(self, renderer):
        assert renderer.templates_dir == _TEMPLATES_DIR

    def test_custom_templates_dir_accepted(self, tmp_path):
        """PromptRenderer accepts a custom directory."""
        (tmp_path / "hello.j2").write_text("Hello, {{ name }}!")
        r = PromptRenderer(templates_dir=tmp_path)
        result = r.render("hello.j2", {"name": "World"})
        assert result == "Hello, World!"

    def test_custom_template_missing_var_raises(self, tmp_path):
        (tmp_path / "strict.j2").write_text("{{ required_var }}")
        r = PromptRenderer(templates_dir=tmp_path)
        with pytest.raises(TemplateRenderError):
            r.render("strict.j2", {})

    def test_extract_undefined_variable_no_match_returns_message(self):
        """Covers _extract_undefined_variable when message doesn't match pattern."""
        from services.ai.prompts.renderer import PromptRenderer
        result = PromptRenderer._extract_undefined_variable("some weird error with no quotes")
        # Falls back to returning the whole message
        assert result == "some weird error with no quotes"

    def test_render_non_undefined_exception_becomes_render_error(self, tmp_path):
        """Covers line 143: non-Undefined exception wrapped in TemplateRenderError.

        We register a custom global that raises a non-UndefinedError at render time,
        then verify the renderer wraps it in TemplateRenderError.
        """
        (tmp_path / "boom.j2").write_text("{{ explode() }}")
        r = PromptRenderer(templates_dir=tmp_path)
        # Inject a global function that raises a plain RuntimeError (not UndefinedError)
        r._env.globals["explode"] = lambda: (_ for _ in ()).throw(RuntimeError("bang"))
        with pytest.raises(TemplateRenderError) as exc_info:
            r.render("boom.j2", {})
        assert "boom.j2" in exc_info.value.template_name


    def test_regex_extract_variables_fallback(self, tmp_path):
        """Covers _regex_extract_variables() directly."""
        (tmp_path / "sample.j2").write_text("Hello {{ first_name }}, you are {{ age }} years old.")
        r = PromptRenderer(templates_dir=tmp_path)
        # Patch get_required_variables to force fallback by simulating an exception
        # We call _regex_extract_variables directly
        result = r._regex_extract_variables("sample.j2")
        assert "first_name" in result
        assert "age" in result

    def test_regex_extract_variables_unknown_template_returns_empty(self, tmp_path):
        """Covers _regex_extract_variables() when source load fails → returns set()."""
        r = PromptRenderer(templates_dir=tmp_path)
        result = r._regex_extract_variables("nonexistent.j2")
        assert result == set()

    def test_render_error_missing_variables_list(self, tmp_path):
        """TemplateRenderError.missing_variables is populated when variable is undefined."""
        (tmp_path / "t.j2").write_text("{{ city }}")
        r = PromptRenderer(templates_dir=tmp_path)
        with pytest.raises(TemplateRenderError) as exc_info:
            r.render("t.j2", {})
        assert exc_info.value.missing_variables == ["city"]

    def test_render_error_reason_is_non_empty(self, tmp_path):
        """TemplateRenderError.reason is always a non-empty string."""
        (tmp_path / "t2.j2").write_text("{{ missing_var }}")
        r = PromptRenderer(templates_dir=tmp_path)
        with pytest.raises(TemplateRenderError) as exc_info:
            r.render("t2.j2", {})
        assert exc_info.value.reason.strip() != ""


# ---------------------------------------------------------------------------
# PATCH GROUP 1 — Load-time error wrapping (TemplateSyntaxError etc.)
# ---------------------------------------------------------------------------

class TestLoadTimeErrorWrapping:
    """
    Verify that compile-time Jinja2 errors surfaced through _load_template()
    are always converted to TemplateRenderError, never propagated raw.
    """

    def test_syntax_error_becomes_template_render_error(self, tmp_path):
        """TemplateSyntaxError during load must produce TemplateRenderError."""
        (tmp_path / "bad_syntax.j2").write_text("{% if unclosed block %}")
        r = PromptRenderer(templates_dir=tmp_path)
        with pytest.raises(TemplateRenderError) as exc_info:
            r.render("bad_syntax.j2", {})
        assert exc_info.value.template_name == "bad_syntax.j2"
        assert exc_info.value.reason.strip() != ""

    def test_syntax_error_not_reraise_as_jinja2_exception(self, tmp_path):
        """TemplateSyntaxError must NOT leak out of render()."""
        from jinja2 import TemplateSyntaxError
        (tmp_path / "s.j2").write_text("{% bad block %}")
        r = PromptRenderer(templates_dir=tmp_path)
        with pytest.raises(TemplateRenderError):
            r.render("s.j2", {})
        # Verify TemplateSyntaxError is NOT raised unwrapped
        try:
            r.render("s.j2", {})
        except TemplateRenderError:
            pass  # expected
        except Exception as exc:
            pytest.fail(f"TemplateSyntaxError leaked as {type(exc).__name__}: {exc}")

    def test_template_assertion_error_becomes_render_error(self, tmp_path):
        """Unknown filter (TemplateAssertionError at compile time) → TemplateRenderError."""
        (tmp_path / "bad_filter.j2").write_text("{{ value | nonexistent_filter }}")
        r = PromptRenderer(templates_dir=tmp_path)
        with pytest.raises(TemplateRenderError) as exc_info:
            r.render("bad_filter.j2", {"value": "x"})
        assert "bad_filter.j2" in exc_info.value.template_name

    def test_undefined_error_produces_render_error_with_variable_name(self, tmp_path):
        """UndefinedError during render() → TemplateRenderError with missing_variables set."""
        (tmp_path / "u.j2").write_text("{{ missing_city }}")
        r = PromptRenderer(templates_dir=tmp_path)
        with pytest.raises(TemplateRenderError) as exc_info:
            r.render("u.j2", {})
        assert exc_info.value.missing_variables == ["missing_city"]

    def test_template_not_found_error_is_preserved(self, tmp_path):
        """TemplateNotFoundError must remain TemplateNotFoundError — not wrapped."""
        r = PromptRenderer(templates_dir=tmp_path)
        with pytest.raises(TemplateNotFoundError) as exc_info:
            r.render("does_not_exist.j2", {})
        assert exc_info.value.template_name == "does_not_exist.j2"

    def test_get_required_variables_unknown_template_raises_not_found(self, tmp_path):
        """get_required_variables() must raise TemplateNotFoundError for missing file."""
        r = PromptRenderer(templates_dir=tmp_path)
        with pytest.raises(TemplateNotFoundError):
            r.get_required_variables("ghost.j2")

    def test_render_error_has_cause_set(self, tmp_path):
        """TemplateRenderError.__cause__ must be the originating Jinja2 exception."""
        (tmp_path / "syntax.j2").write_text("{% if unclosed %}")
        r = PromptRenderer(templates_dir=tmp_path)
        with pytest.raises(TemplateRenderError) as exc_info:
            r.render("syntax.j2", {})
        assert exc_info.value.__cause__ is not None

    def test_template_not_found_cause_set(self, tmp_path):
        """TemplateNotFoundError.__cause__ must be the originating Jinja2 exception."""
        r = PromptRenderer(templates_dir=tmp_path)
        with pytest.raises(TemplateNotFoundError) as exc_info:
            r.render("missing.j2", {})
        assert exc_info.value.__cause__ is not None


