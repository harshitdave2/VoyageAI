"""
Unit tests for StructuredResponseValidator — Phase 6A.

Covers all three JSON extraction strategies:
  1. Plain JSON        — full string is valid JSON
  2. Fenced JSON       — wrapped in ```json ... ``` or ``` ... ```
  3. Embedded JSON     — JSON inside prose text

Also covers:
  - validate() happy path → Pydantic model instance
  - validate() bad JSON → LLMValidationError
  - validate() valid JSON, wrong schema → LLMValidationError
  - try_validate() returns None on failure (no raise)
  - is_valid() returns bool
  - extract_json() for all three strategies
  - JSONExtractionError when nothing found
  - Nested JSON objects
  - JSON arrays
  - JSON with special characters in strings
"""

from __future__ import annotations

import pytest
from pydantic import BaseModel

from services.ai.provider.base import LLMValidationError
from services.ai.validation.validator import JSONExtractionError, StructuredResponseValidator


# ---------------------------------------------------------------------------
# Pydantic schemas for testing
# ---------------------------------------------------------------------------

class SimpleSchema(BaseModel):
    name: str
    value: int


class NestedSchema(BaseModel):
    destination: str
    days: int
    highlights: list[str]


class FeasibilitySchema(BaseModel):
    feasible: bool
    score: float


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def validator() -> StructuredResponseValidator:
    return StructuredResponseValidator()


# ---------------------------------------------------------------------------
# Strategy 1 — Plain JSON
# ---------------------------------------------------------------------------

class TestPlainJSON:
    def test_simple_json_object(self, validator):
        raw = '{"name": "Goa", "value": 42}'
        result = validator.validate(raw, SimpleSchema)
        assert result.name == "Goa"
        assert result.value == 42

    def test_plain_json_with_whitespace(self, validator):
        raw = '  { "name": "Mumbai", "value": 7 }  '
        result = validator.validate(raw, SimpleSchema)
        assert result.name == "Mumbai"

    def test_plain_json_array(self, validator):
        raw = '[{"name": "a", "value": 1}, {"name": "b", "value": 2}]'
        data = validator.extract_json(raw)
        assert isinstance(data, list)
        assert len(data) == 2

    def test_nested_json_object(self, validator):
        raw = '{"destination": "Goa", "days": 5, "highlights": ["beach", "fort"]}'
        result = validator.validate(raw, NestedSchema)
        assert result.destination == "Goa"
        assert result.days == 5
        assert "beach" in result.highlights

    def test_boolean_values(self, validator):
        raw = '{"feasible": true, "score": 0.85}'
        result = validator.validate(raw, FeasibilitySchema)
        assert result.feasible is True
        assert result.score == pytest.approx(0.85)


# ---------------------------------------------------------------------------
# Strategy 2 — Fenced JSON
# ---------------------------------------------------------------------------

class TestFencedJSON:
    def test_json_fenced_with_language_tag(self, validator):
        raw = '```json\n{"name": "Goa", "value": 5}\n```'
        result = validator.validate(raw, SimpleSchema)
        assert result.name == "Goa"

    def test_json_fenced_without_language_tag(self, validator):
        raw = '```\n{"name": "Mumbai", "value": 10}\n```'
        result = validator.validate(raw, SimpleSchema)
        assert result.name == "Mumbai"

    def test_json_fenced_uppercase_json_tag(self, validator):
        raw = '```JSON\n{"name": "Delhi", "value": 3}\n```'
        result = validator.validate(raw, SimpleSchema)
        assert result.name == "Delhi"

    def test_fenced_json_with_surrounding_text(self, validator):
        raw = (
            "Here is the analysis:\n"
            "```json\n"
            '{"name": "Jaipur", "value": 7}\n'
            "```\n"
            "Hope that helps!"
        )
        result = validator.validate(raw, SimpleSchema)
        assert result.name == "Jaipur"

    def test_fenced_nested_json(self, validator):
        raw = (
            "```json\n"
            '{"destination": "Goa", "days": 3, "highlights": ["beach", "fort"]}\n'
            "```"
        )
        result = validator.validate(raw, NestedSchema)
        assert len(result.highlights) == 2


# ---------------------------------------------------------------------------
# Strategy 3 — JSON embedded in text
# ---------------------------------------------------------------------------

class TestEmbeddedJSON:
    def test_json_embedded_after_text(self, validator):
        raw = 'Here is the result: {"name": "Agra", "value": 99} and that is all.'
        result = validator.validate(raw, SimpleSchema)
        assert result.name == "Agra"

    def test_json_embedded_before_text(self, validator):
        raw = '{"name": "Pune", "value": 2} — that covers the summary.'
        result = validator.validate(raw, SimpleSchema)
        assert result.name == "Pune"

    def test_json_embedded_multiline_prose(self, validator):
        raw = (
            "I analysed the trip carefully.\n"
            "Based on my analysis:\n"
            '{"feasible": true, "score": 0.9}\n'
            "Please review."
        )
        result = validator.validate(raw, FeasibilitySchema)
        assert result.feasible is True

    def test_json_with_nested_structure_embedded(self, validator):
        raw = (
            "Trip plan follows:\n"
            '{"destination": "Rishikesh", "days": 4, "highlights": ["rafting", "yoga"]}'
        )
        result = validator.validate(raw, NestedSchema)
        assert result.destination == "Rishikesh"


# ---------------------------------------------------------------------------
# extract_json()
# ---------------------------------------------------------------------------

class TestExtractJson:
    def test_returns_dict_for_object(self, validator):
        result = validator.extract_json('{"key": "value"}')
        assert isinstance(result, dict)
        assert result["key"] == "value"

    def test_returns_list_for_array(self, validator):
        result = validator.extract_json('[1, 2, 3]')
        assert isinstance(result, list)
        assert result == [1, 2, 3]

    def test_strips_fence(self, validator):
        result = validator.extract_json('```json\n{"x": 1}\n```')
        assert result == {"x": 1}

    def test_no_json_raises_extraction_error(self, validator):
        with pytest.raises(JSONExtractionError):
            validator.extract_json("no json here at all")

    def test_extraction_error_has_raw(self, validator):
        try:
            validator.extract_json("just text")
        except JSONExtractionError as e:
            assert e.raw == "just text"

    def test_empty_string_raises(self, validator):
        with pytest.raises(JSONExtractionError):
            validator.extract_json("")

    def test_incomplete_json_raises(self, validator):
        with pytest.raises(JSONExtractionError):
            validator.extract_json('{"key": ')


# ---------------------------------------------------------------------------
# validate()
# ---------------------------------------------------------------------------

class TestValidate:
    def test_valid_json_valid_schema_returns_model(self, validator):
        raw = '{"name": "Goa", "value": 5}'
        result = validator.validate(raw, SimpleSchema)
        assert isinstance(result, SimpleSchema)

    def test_valid_json_wrong_schema_raises_llm_validation_error(self, validator):
        raw = '{"wrong_key": "value"}'
        with pytest.raises(LLMValidationError) as exc_info:
            validator.validate(raw, SimpleSchema)
        assert exc_info.value.schema_name == "SimpleSchema"

    def test_bad_json_raises_llm_validation_error(self, validator):
        with pytest.raises(LLMValidationError) as exc_info:
            validator.validate("not json", SimpleSchema)
        assert exc_info.value.schema_name == "SimpleSchema"

    def test_validation_error_has_raw_content(self, validator):
        with pytest.raises(LLMValidationError) as exc_info:
            validator.validate("not json", SimpleSchema)
        assert exc_info.value.raw_content == "not json"

    def test_type_coercion_via_pydantic(self, validator):
        """Pydantic should coerce "42" → 42 for int fields."""
        raw = '{"name": "Goa", "value": "42"}'
        result = validator.validate(raw, SimpleSchema)
        assert result.value == 42


# ---------------------------------------------------------------------------
# try_validate()
# ---------------------------------------------------------------------------

class TestTryValidate:
    def test_returns_model_on_success(self, validator):
        raw = '{"name": "Goa", "value": 5}'
        result = validator.try_validate(raw, SimpleSchema)
        assert isinstance(result, SimpleSchema)

    def test_returns_none_on_bad_json(self, validator):
        result = validator.try_validate("not json", SimpleSchema)
        assert result is None

    def test_returns_none_on_schema_mismatch(self, validator):
        result = validator.try_validate('{"wrong": 1}', SimpleSchema)
        assert result is None

    def test_does_not_raise(self, validator):
        # Should never raise, regardless of input
        result = validator.try_validate("", SimpleSchema)
        assert result is None


# ---------------------------------------------------------------------------
# is_valid()
# ---------------------------------------------------------------------------

class TestIsValid:
    def test_true_for_valid_input(self, validator):
        raw = '{"name": "Delhi", "value": 3}'
        assert validator.is_valid(raw, SimpleSchema) is True

    def test_false_for_bad_json(self, validator):
        assert validator.is_valid("garbage", SimpleSchema) is False

    def test_false_for_schema_mismatch(self, validator):
        assert validator.is_valid('{"unrelated": "x"}', SimpleSchema) is False

    def test_true_for_fenced_json(self, validator):
        raw = '```json\n{"name": "Chennai", "value": 1}\n```'
        assert validator.is_valid(raw, SimpleSchema) is True

    def test_true_for_embedded_json(self, validator):
        raw = 'Some text {"name": "Kolkata", "value": 9} more text'
        assert validator.is_valid(raw, SimpleSchema) is True


# ---------------------------------------------------------------------------
# PATCH GROUP 4 — Embedded JSON ordering: earliest fragment wins
# ---------------------------------------------------------------------------

class TestEmbeddedJSONOrdering:
    """
    Verify that _extract_embedded() returns the JSON fragment that starts
    earliest in the string, regardless of whether it is an object or array.
    """

    def test_array_before_object_returns_array(self, validator):
        """Text before [1,2,3] then later {"x":1} → array extracted."""
        raw = 'Here is a list [1, 2, 3] and later an object {"x": 1}'
        result = validator.extract_json(raw)
        assert isinstance(result, list)
        assert result == [1, 2, 3]

    def test_object_before_array_returns_object(self, validator):
        """Text before {"x":1} then later [1,2,3] → object extracted."""
        raw = 'Here is an object {"x": 1} and later a list [1, 2, 3]'
        result = validator.extract_json(raw)
        assert isinstance(result, dict)
        assert result == {"x": 1}

    def test_array_at_start_object_later(self, validator):
        """[true, false] appears at position 0; object appears later."""
        raw = '[true, false] then {"ok": true}'
        result = validator.extract_json(raw)
        assert isinstance(result, list)
        assert result == [True, False]

    def test_object_at_start_array_later(self, validator):
        """{"a": 1} appears at position 0; array appears later."""
        raw = '{"a": 1} then [1, 2]'
        result = validator.extract_json(raw)
        assert isinstance(result, dict)
        assert result == {"a": 1}

    def test_array_only_in_text(self, validator):
        """No object, only array — must be extracted."""
        raw = 'Result: [10, 20, 30]'
        result = validator.extract_json(raw)
        assert result == [10, 20, 30]

    def test_object_only_in_text(self, validator):
        """No array, only object — must be extracted."""
        raw = 'Result: {"score": 0.9}'
        result = validator.extract_json(raw)
        assert result == {"score": 0.9}

    def test_nested_array_at_end_not_confused_with_earlier_object(self, validator):
        """Object contains a nested array; still returns the outer object."""
        raw = 'See: {"items": [1, 2, 3]} later'
        result = validator.extract_json(raw)
        assert isinstance(result, dict)
        assert result["items"] == [1, 2, 3]

    def test_two_arrays_first_wins(self, validator):
        """When two arrays are present, the earliest one is returned."""
        raw = 'first: [1, 2] second: [3, 4]'
        result = validator.extract_json(raw)
        assert result == [1, 2]

    def test_two_objects_first_wins(self, validator):
        """When two objects are present, the earliest one is returned."""
        raw = 'first: {"a": 1} second: {"b": 2}'
        result = validator.extract_json(raw)
        assert result == {"a": 1}

