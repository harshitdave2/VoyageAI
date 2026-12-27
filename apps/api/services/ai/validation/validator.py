"""
StructuredResponseValidator — Phase 6A.

Extracts and validates JSON from raw LLM output.

Supports three input formats:
  1. Plain JSON          — {"key": "value"}
  2. Fenced JSON         — ```json\\n{"key": "value"}\\n```
  3. JSON embedded in text — "Here is the result: {"key": "value"} done."

Extraction priority:
  1. Try fenced JSON block (```json ... ``` or ``` ... ```)
  2. Try plain JSON parse of the full string
  3. Scan for the earliest balanced { or [ in the text (position-ordered)

Usage::

    validator = StructuredResponseValidator()

    # Validate against a Pydantic schema
    model = validator.validate(raw_text, MySchema)

    # Check without raising
    if validator.is_valid(raw_text, MySchema):
        model = validator.try_validate(raw_text, MySchema)

    # Just extract the JSON dict/list
    data = validator.extract_json(raw_text)
"""

from __future__ import annotations

import json
import re
from typing import Any, TypeVar

import structlog

logger = structlog.get_logger(__name__)

T = TypeVar("T")

# Regex for fenced code blocks: ```json ... ``` or ``` ... ```
_FENCE_RE = re.compile(
    r"```(?:json)?\s*\n?(.*?)\n?\s*```",
    re.DOTALL | re.IGNORECASE,
)


class JSONExtractionError(Exception):
    """Raised when no valid JSON can be extracted from the raw string."""

    def __init__(self, raw: str) -> None:
        self.raw = raw
        preview = raw[:120] + "..." if len(raw) > 120 else raw
        super().__init__(f"Could not extract JSON from: {preview!r}")


class StructuredResponseValidator:
    """
    Extract and validate JSON from LLM output strings.

    The validator is stateless — instantiate once and reuse.
    All methods are synchronous (validation is CPU-bound, not I/O-bound).
    """

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def validate(self, raw: str, schema: type[T]) -> T:
        """
        Extract JSON from `raw` and validate against `schema`.

        Parameters
        ----------
        raw
            Raw LLM output string (may be plain JSON, fenced, or embedded).
        schema
            Pydantic model class to validate against.

        Returns
        -------
        T
            Validated instance of `schema`.

        Raises
        ------
        LLMValidationError
            JSON could not be extracted, or the extracted JSON does not
            conform to `schema`.
        """
        from services.ai.provider.base import LLMValidationError

        try:
            data = self.extract_json(raw)
        except JSONExtractionError as exc:
            raise LLMValidationError(
                f"Cannot extract JSON from LLM response: {exc}",
                raw_content=raw,
                schema_name=schema.__name__,
            ) from exc

        try:
            return schema.model_validate(data)  # type: ignore[attr-defined]
        except Exception as exc:
            raise LLMValidationError(
                f"LLM response does not match {schema.__name__}: {exc}",
                raw_content=raw,
                schema_name=schema.__name__,
            ) from exc

    def try_validate(self, raw: str, schema: type[T]) -> T | None:
        """
        Like validate(), but returns None on any failure instead of raising.

        Useful when the caller wants to handle the bad-response case itself.
        """
        try:
            return self.validate(raw, schema)
        except Exception:
            return None

    def is_valid(self, raw: str, schema: type[T]) -> bool:
        """Return True if raw can be extracted and validated against schema."""
        return self.try_validate(raw, schema) is not None

    def extract_json(self, raw: str) -> Any:
        """
        Extract a JSON value (dict or list) from `raw`.

        Tries three strategies in order:
          1. Fenced block (``` or ```json)
          2. Full-string JSON parse
          3. Embedded balanced-brace scan

        Returns
        -------
        Any
            Parsed Python object (typically dict or list).

        Raises
        ------
        JSONExtractionError
            No valid JSON could be found.
        """
        raw = raw.strip()

        # Strategy 1 — fenced JSON block
        result = self._extract_fenced(raw)
        if result is not None:
            return result

        # Strategy 2 — full string is JSON
        result = self._try_parse(raw)
        if result is not None:
            return result

        # Strategy 3 — scan for embedded JSON object or array
        result = self._extract_embedded(raw)
        if result is not None:
            return result

        raise JSONExtractionError(raw)

    # ------------------------------------------------------------------
    # Private extraction strategies
    # ------------------------------------------------------------------

    def _extract_fenced(self, raw: str) -> Any | None:
        """Extract JSON from a markdown fenced code block."""
        match = _FENCE_RE.search(raw)
        if not match:
            return None
        return self._try_parse(match.group(1).strip())

    @staticmethod
    def _try_parse(text: str) -> Any | None:
        """Attempt a straight json.loads(); return None on failure."""
        try:
            return json.loads(text)
        except (json.JSONDecodeError, ValueError):
            return None

    def _extract_embedded(self, raw: str) -> Any | None:
        """
        Scan `raw` for the earliest balanced JSON object or array.

        Finds all candidate start positions (both '{' and '[') and tries them
        in ascending order so the fragment that appears earliest in the string
        wins, regardless of whether it is an object or an array.
        """
        # Collect (position, open_char, close_char) for every candidate start.
        candidates: list[tuple[int, str, str]] = []
        for open_char, close_char in [('{', '}'), ('[', ']')]:
            idx = raw.find(open_char)
            if idx != -1:
                candidates.append((idx, open_char, close_char))

        # Sort by position so the earliest fragment is tried first.
        candidates.sort(key=lambda t: t[0])

        for idx, open_char, close_char in candidates:
            extracted = self._extract_balanced(raw, idx, open_char, close_char)
            if extracted is not None:
                result = self._try_parse(extracted)
                if result is not None:
                    return result
        return None

    @staticmethod
    def _extract_balanced(
        text: str,
        start: int,
        open_char: str,
        close_char: str,
    ) -> str | None:
        """
        Extract a balanced substring starting at `text[start]`.

        Returns the extracted substring or None if brackets are unbalanced.
        """
        depth = 0
        in_string = False
        escape_next = False

        for i in range(start, len(text)):
            ch = text[i]

            if escape_next:
                escape_next = False
                continue

            if ch == '\\' and in_string:
                escape_next = True
                continue

            if ch == '"':
                in_string = not in_string
                continue

            if in_string:
                continue

            if ch == open_char:
                depth += 1
            elif ch == close_char:
                depth -= 1
                if depth == 0:
                    return text[start:i + 1]

        return None  # unbalanced
