"""
Unit tests for PromptVersion and PromptRegistry — Phase 6A.

Covers:
  PromptVersion:
    - parse() from string
    - str() representation
    - Full ordering (lt, le, gt, ge, eq)
    - Negative component raises
    - is_compatible_with()
    - Hashability (use in sets/dicts)

  PromptDefinition:
    - Construction and field access
    - version_string property

  PromptRegistry:
    - register() stores definition
    - get(name) returns latest version
    - get(name, version) returns exact match
    - latest_version() returns PromptVersion
    - Double register raises DuplicatePromptError
    - Unknown name raises PromptNotFoundError
    - Unknown version raises PromptNotFoundError
    - list_prompts() returns sorted list
    - list_versions() returns sorted versions
    - deregister() removes a definition
    - has_prompt() boolean check
    - prompt_count property
    - NOT a singleton — each instance is independent

  create_default_registry():
    - Returns a PromptRegistry (not a module-level singleton)
    - Pre-registers trip_analysis, day_strategy, narration
    - Each call returns a NEW, independent instance
"""

from __future__ import annotations

import pytest

from services.ai.prompts.registry import (
    DuplicatePromptError,
    PromptDefinition,
    PromptNotFoundError,
    PromptRegistry,
    create_default_registry,
)
from services.ai.prompts.version import PromptVersion


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_definition(
    name: str = "test_prompt",
    version: str = "1.0.0",
    template_file: str = "test.j2",
    description: str = "A test prompt.",
    required_keys: list[str] | None = None,
) -> PromptDefinition:
    return PromptDefinition(
        name=name,
        version=PromptVersion.parse(version),
        template_file=template_file,
        description=description,
        required_context_keys=required_keys or ["key1"],
    )


# ---------------------------------------------------------------------------
# PromptVersion
# ---------------------------------------------------------------------------

class TestPromptVersion:
    def test_parse_valid_string(self):
        v = PromptVersion.parse("1.2.3")
        assert v.major == 1
        assert v.minor == 2
        assert v.patch == 3

    def test_str_representation(self):
        v = PromptVersion(1, 2, 3)
        assert str(v) == "1.2.3"

    def test_repr_representation(self):
        v = PromptVersion(1, 2, 3)
        assert "1" in repr(v) and "2" in repr(v) and "3" in repr(v)

    def test_equality(self):
        assert PromptVersion(1, 0, 0) == PromptVersion(1, 0, 0)

    def test_less_than(self):
        assert PromptVersion(1, 0, 0) < PromptVersion(1, 0, 1)

    def test_less_than_minor(self):
        assert PromptVersion(1, 0, 9) < PromptVersion(1, 1, 0)

    def test_less_than_major(self):
        assert PromptVersion(0, 9, 9) < PromptVersion(1, 0, 0)

    def test_greater_than(self):
        assert PromptVersion(2, 0, 0) > PromptVersion(1, 9, 9)

    def test_le(self):
        assert PromptVersion(1, 0, 0) <= PromptVersion(1, 0, 0)
        assert PromptVersion(1, 0, 0) <= PromptVersion(1, 0, 1)

    def test_ge(self):
        assert PromptVersion(1, 0, 0) >= PromptVersion(1, 0, 0)
        assert PromptVersion(1, 0, 1) >= PromptVersion(1, 0, 0)

    def test_not_equal(self):
        assert PromptVersion(1, 0, 0) != PromptVersion(1, 0, 1)

    def test_negative_major_raises(self):
        with pytest.raises(ValueError):
            PromptVersion(-1, 0, 0)

    def test_negative_minor_raises(self):
        with pytest.raises(ValueError):
            PromptVersion(1, -1, 0)

    def test_negative_patch_raises(self):
        with pytest.raises(ValueError):
            PromptVersion(1, 0, -1)

    def test_parse_invalid_format_raises(self):
        with pytest.raises(ValueError):
            PromptVersion.parse("1.0")  # too few parts

    def test_parse_non_numeric_raises(self):
        with pytest.raises(ValueError):
            PromptVersion.parse("a.b.c")

    def test_hashable(self):
        v = PromptVersion(1, 0, 0)
        assert hash(v) is not None
        s = {v, PromptVersion(1, 0, 0), PromptVersion(2, 0, 0)}
        assert len(s) == 2

    def test_is_compatible_same_major(self):
        assert PromptVersion(1, 2, 3).is_compatible_with(PromptVersion(1, 0, 0))

    def test_is_incompatible_different_major(self):
        assert not PromptVersion(2, 0, 0).is_compatible_with(PromptVersion(1, 9, 9))

    def test_frozen(self):
        v = PromptVersion(1, 0, 0)
        with pytest.raises((AttributeError, TypeError)):
            v.major = 2  # type: ignore[misc]

    def test_zero_version_allowed(self):
        v = PromptVersion.parse("0.0.0")
        assert str(v) == "0.0.0"


# ---------------------------------------------------------------------------
# PromptDefinition
# ---------------------------------------------------------------------------

class TestPromptDefinition:
    def test_creation(self):
        d = _make_definition()
        assert d.name == "test_prompt"
        assert d.template_file == "test.j2"
        assert d.description == "A test prompt."

    def test_version_string_property(self):
        d = _make_definition(version="2.1.0")
        assert d.version_string == "2.1.0"

    def test_schema_class_defaults_to_none(self):
        d = _make_definition()
        assert d.schema_class is None

    def test_tags_default_to_empty_list(self):
        d = _make_definition()
        assert d.tags == []

    def test_tags_can_be_set(self):
        from pydantic import BaseModel
        d = PromptDefinition(
            name="x",
            version=PromptVersion(1, 0, 0),
            template_file="x.j2",
            description="x",
            required_context_keys=[],
            tags=["planning"],
        )
        assert "planning" in d.tags

    def test_repr_contains_name(self):
        d = _make_definition(name="my_prompt")
        assert "my_prompt" in repr(d)


# ---------------------------------------------------------------------------
# PromptRegistry
# ---------------------------------------------------------------------------

class TestPromptRegistry:
    @pytest.fixture
    def registry(self) -> PromptRegistry:
        return PromptRegistry()

    def test_register_stores_definition(self, registry):
        d = _make_definition()
        registry.register(d)
        assert registry.has_prompt("test_prompt")

    def test_get_by_name_returns_latest(self, registry):
        d1 = _make_definition(version="1.0.0")
        d2 = _make_definition(version="2.0.0")
        registry.register(d1)
        registry.register(d2)
        result = registry.get("test_prompt")
        assert result.version == PromptVersion(2, 0, 0)

    def test_get_with_exact_version(self, registry):
        d1 = _make_definition(version="1.0.0")
        d2 = _make_definition(version="2.0.0")
        registry.register(d1)
        registry.register(d2)
        result = registry.get("test_prompt", version="1.0.0")
        assert result.version == PromptVersion(1, 0, 0)

    def test_get_unknown_name_raises(self, registry):
        with pytest.raises(PromptNotFoundError) as exc_info:
            registry.get("ghost")
        assert "ghost" in str(exc_info.value)

    def test_get_unknown_version_raises(self, registry):
        registry.register(_make_definition(version="1.0.0"))
        with pytest.raises(PromptNotFoundError) as exc_info:
            registry.get("test_prompt", version="9.9.9")
        assert "9.9.9" in str(exc_info.value)

    def test_duplicate_registration_raises(self, registry):
        d = _make_definition()
        registry.register(d)
        with pytest.raises(DuplicatePromptError) as exc_info:
            registry.register(d)
        assert "test_prompt" in str(exc_info.value)

    def test_latest_version_returns_prompt_version(self, registry):
        registry.register(_make_definition(version="1.0.0"))
        registry.register(_make_definition(version="1.1.0"))
        latest = registry.latest_version("test_prompt")
        assert isinstance(latest, PromptVersion)
        assert latest == PromptVersion(1, 1, 0)

    def test_latest_version_unknown_raises(self, registry):
        with pytest.raises(PromptNotFoundError):
            registry.latest_version("unknown")

    def test_list_prompts_returns_all(self, registry):
        d1 = _make_definition(name="a", version="1.0.0")
        d2 = _make_definition(name="b", version="1.0.0")
        registry.register(d1)
        registry.register(d2)
        prompts = registry.list_prompts()
        assert len(prompts) == 2

    def test_list_prompts_sorted_by_name_then_version(self, registry):
        registry.register(_make_definition(name="b", version="1.0.0"))
        registry.register(_make_definition(name="a", version="1.0.0"))
        registry.register(_make_definition(name="a", version="2.0.0"))
        names = [d.name for d in registry.list_prompts()]
        assert names == sorted(names)

    def test_list_versions_returns_sorted(self, registry):
        registry.register(_make_definition(version="1.2.0"))
        registry.register(_make_definition(version="1.0.0"))
        registry.register(_make_definition(version="2.0.0"))
        versions = registry.list_versions("test_prompt")
        assert versions == sorted(versions)

    def test_list_versions_unknown_name_returns_empty(self, registry):
        assert registry.list_versions("ghost") == []

    def test_has_prompt_true_when_registered(self, registry):
        registry.register(_make_definition())
        assert registry.has_prompt("test_prompt") is True

    def test_has_prompt_false_when_not_registered(self, registry):
        assert registry.has_prompt("ghost") is False

    def test_has_prompt_with_exact_version(self, registry):
        registry.register(_make_definition(version="1.0.0"))
        assert registry.has_prompt("test_prompt", version="1.0.0") is True
        assert registry.has_prompt("test_prompt", version="2.0.0") is False

    def test_deregister_removes_definition(self, registry):
        registry.register(_make_definition(version="1.0.0"))
        registry.deregister("test_prompt", "1.0.0")
        assert not registry.has_prompt("test_prompt")

    def test_deregister_unknown_raises(self, registry):
        with pytest.raises(PromptNotFoundError):
            registry.deregister("ghost", "1.0.0")

    def test_prompt_count_property(self, registry):
        assert registry.prompt_count == 0
        registry.register(_make_definition(name="a"))
        registry.register(_make_definition(name="b"))
        assert registry.prompt_count == 2

    def test_registry_is_not_a_singleton(self):
        """Each PromptRegistry instance must be fully independent."""
        r1 = PromptRegistry()
        r2 = PromptRegistry()
        r1.register(_make_definition())
        assert not r2.has_prompt("test_prompt")

    def test_error_name_attribute(self):
        try:
            r = PromptRegistry()
            r.get("missing")
        except PromptNotFoundError as e:
            assert e.name == "missing"
            assert e.version is None

    def test_duplicate_error_attributes(self):
        r = PromptRegistry()
        d = _make_definition()
        r.register(d)
        try:
            r.register(d)
        except DuplicatePromptError as e:
            assert e.name == "test_prompt"
            assert e.version == "1.0.0"


# ---------------------------------------------------------------------------
# create_default_registry()
# ---------------------------------------------------------------------------

class TestCreateDefaultRegistry:
    def test_returns_prompt_registry(self):
        r = create_default_registry()
        assert isinstance(r, PromptRegistry)

    def test_trip_analysis_registered(self):
        r = create_default_registry()
        # The latest trip_analysis is now v1.1.0 (Phase 6B: trip_analysis_v1.j2)
        defn = r.get("trip_analysis")
        assert defn.template_file == "trip_analysis_v1.j2"

    def test_trip_analysis_v1_0_0_still_registered(self):
        r = create_default_registry()
        # The original v1.0.0 entry (trip_analysis.j2) must still be accessible
        defn = r.get("trip_analysis", version="1.0.0")
        assert defn.template_file == "trip_analysis.j2"

    def test_day_strategy_registered(self):
        r = create_default_registry()
        # Phase 6C bumped day_strategy to v1.1.0 (day_strategy_v1.j2)
        defn = r.get("day_strategy")
        assert defn.template_file == "day_strategy_v1.j2"

    def test_day_strategy_v1_0_0_still_registered(self):
        r = create_default_registry()
        # The original v1.0.0 (day_strategy.j2) must still be accessible
        defn = r.get("day_strategy", version="1.0.0")
        assert defn.template_file == "day_strategy.j2"

    def test_narration_registered(self):
        r = create_default_registry()
        defn = r.get("narration")
        assert defn.template_file == "narration.j2"

    def test_each_call_returns_independent_instance(self):
        """create_default_registry must NOT return a singleton."""
        r1 = create_default_registry()
        r2 = create_default_registry()
        assert r1 is not r2

    def test_modification_does_not_affect_other_instance(self):
        r1 = create_default_registry()
        r2 = create_default_registry()
        r1.register(_make_definition(name="exclusive"))
        assert not r2.has_prompt("exclusive")

    def test_default_prompts_have_required_context_keys(self):
        r = create_default_registry()
        for name in ("trip_analysis", "day_strategy", "narration"):
            defn = r.get(name)
            assert len(defn.required_context_keys) > 0

    def test_default_prompts_have_descriptions(self):
        r = create_default_registry()
        for name in ("trip_analysis", "day_strategy", "narration"):
            defn = r.get(name)
            assert defn.description.strip() != ""

    def test_default_version_is_1_0_0(self):
        r = create_default_registry()
        # narration is still on v1.0.0
        assert r.latest_version("narration") == PromptVersion(1, 0, 0)
        # trip_analysis was bumped to v1.1.0 in Phase 6B
        assert r.latest_version("trip_analysis") == PromptVersion(1, 1, 0)
        # day_strategy was bumped to v1.1.0 in Phase 6C
        assert r.latest_version("day_strategy") == PromptVersion(1, 1, 0)

    def test_default_registry_has_six_prompts(self):
        """Phase 6D added itinerary_gen v1.1.0, making 6 total registrations."""
        r = create_default_registry()
        assert r.prompt_count == 6

    def test_itinerary_gen_registered(self):
        r = create_default_registry()
        # Phase 6D: itinerary_gen v1.1.0 (itinerary_gen_v1.j2)
        defn = r.get("itinerary_gen")
        assert defn.template_file == "itinerary_gen_v1.j2"
        assert r.latest_version("itinerary_gen") == PromptVersion(1, 1, 0)
