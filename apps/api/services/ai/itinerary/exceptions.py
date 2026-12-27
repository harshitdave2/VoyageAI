"""
Itinerary Generation exceptions — Phase 6D.

Exception hierarchy:
  ItineraryGenerationError
  ├── ItineraryGenerationValidationError  — LLM response did not match schema
  └── ItineraryContextError               — PlanningContext / inputs missing required fields
"""

from __future__ import annotations


class ItineraryGenerationError(Exception):
    """
    Base class for all Itinerary Generation Agent errors.

    Attributes
    ----------
    message
        Human-readable error description.
    trip_id
        Trip identifier, if available when the error occurred.
    """

    def __init__(
        self,
        message: str,
        *,
        trip_id: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.trip_id = trip_id

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}("
            f"trip_id={self.trip_id!r}, "
            f"message={self.message!r})"
        )


class ItineraryGenerationValidationError(ItineraryGenerationError):
    """
    The LLM returned a response that could not be validated against
    ItineraryLLMResponse after all retry attempts were exhausted,
    or the validated response failed service-level checks
    (e.g. wrong day count).

    Attributes
    ----------
    attempts
        Number of LLM calls made before giving up.
    raw_response
        The last raw string returned by the LLM (may be None if no
        response was received at all).
    """

    def __init__(
        self,
        message: str,
        *,
        trip_id: str | None = None,
        attempts: int = 1,
        raw_response: str | None = None,
    ) -> None:
        super().__init__(message, trip_id=trip_id)
        self.attempts = attempts
        self.raw_response = raw_response


class ItineraryContextError(ItineraryGenerationError):
    """
    The inputs provided to ItineraryGenerationService were invalid
    or missing required fields.

    Attributes
    ----------
    missing_fields
        List of field names that were absent or invalid.
    """

    def __init__(
        self,
        message: str,
        *,
        trip_id: str | None = None,
        missing_fields: list[str] | None = None,
    ) -> None:
        super().__init__(message, trip_id=trip_id)
        self.missing_fields = missing_fields or []
