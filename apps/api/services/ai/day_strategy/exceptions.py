"""
Day Strategy exceptions — Phase 6C.

Exception hierarchy:
  DayStrategyError
  ├── DayStrategyValidationError  — LLM response invalid after all retries
  └── DayStrategyContextError     — required context fields missing or invalid
"""

from __future__ import annotations


class DayStrategyError(Exception):
    """
    Base class for all Day Strategy Agent errors.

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


class DayStrategyValidationError(DayStrategyError):
    """
    The LLM returned a response that could not be validated against
    DayStrategyResponse after all retry attempts were exhausted.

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


class DayStrategyContextError(DayStrategyError):
    """
    The TripAnalysis or PlanningContext provided to DayStrategyService
    was invalid or missing required fields.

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
