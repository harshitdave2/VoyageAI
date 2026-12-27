"""
Hotel Recommendation exceptions — Phase 7B.

Exception hierarchy:
  HotelDiscoveryError
  └── HotelFilterError  — invalid filter parameters supplied to the service
"""

from __future__ import annotations


class HotelDiscoveryError(Exception):
    """
    Base class for all Hotel Discovery errors.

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


class HotelFilterError(HotelDiscoveryError):
    """
    Invalid filter parameters were provided to HotelDiscoveryService.

    Raised when parameters violate domain constraints — e.g. a negative
    budget_per_night or top_n of zero.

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
