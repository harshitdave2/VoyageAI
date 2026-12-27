"""
Attraction Discovery exceptions — Phase 7A.

Exception hierarchy:
  AttractionDiscoveryError
  ├── AttractionNotFoundError  — city has no attractions in repository
  └── AttractionFilterError   — filter parameters are invalid or contradictory
"""

from __future__ import annotations


class AttractionDiscoveryError(Exception):
    """
    Base class for all Attraction Discovery errors.

    Attributes
    ----------
    message
        Human-readable error description.
    city
        Destination city, if available when the error occurred.
    """

    def __init__(
        self,
        message: str,
        *,
        city: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.city = city

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}("
            f"city={self.city!r}, "
            f"message={self.message!r})"
        )


class AttractionNotFoundError(AttractionDiscoveryError):
    """
    No attractions found for the given city.

    Raised by AttractionDiscoveryService.discover() when the repository
    returns an empty list and no fallback is possible.

    Attributes
    ----------
    city
        The city for which no attractions were found.
    """

    def __init__(
        self,
        message: str,
        *,
        city: str | None = None,
    ) -> None:
        super().__init__(message, city=city)


class AttractionFilterError(AttractionDiscoveryError):
    """
    Invalid or contradictory filter parameters were provided.

    Raised when filter parameters cannot be reconciled — e.g., a
    minimum rating above 5.0, or a negative max_entry_fee.

    Attributes
    ----------
    invalid_params
        List of parameter names that were invalid.
    """

    def __init__(
        self,
        message: str,
        *,
        city: str | None = None,
        invalid_params: list[str] | None = None,
    ) -> None:
        super().__init__(message, city=city)
        self.invalid_params = invalid_params or []
