"""
HotelRepository — repository abstraction for hotel discovery.

Public interface:
  HotelRepository (ABC)
    search_city(city: str) -> list[HotelCandidate]

Implementations:
  InMemoryHotelRepository — backed by seed_data.SEED_HOTELS.
    Suitable for Phase 7B (no external APIs).

Design notes:
  - Returns HotelCandidate (un-scored raw data).
  - Scoring and ranking happen in HotelDiscoveryService.
  - City lookup is case-insensitive.
  - Unknown cities return [] (not an exception).
"""

from __future__ import annotations

import abc

from services.hotels.domain import HotelCandidate
from services.hotels.seed_data import SEED_HOTELS


# ---------------------------------------------------------------------------
# Abstract base
# ---------------------------------------------------------------------------

class HotelRepository(abc.ABC):
    """
    Abstract repository for hotel data.

    Implementations can back this with an in-memory store, a database,
    or an external API (Booking.com, Expedia, etc.) without changing
    the service layer.
    """

    @abc.abstractmethod
    def search_city(self, city: str) -> list[HotelCandidate]:
        """
        Return all HotelCandidate objects for the given city.

        Args:
            city: Destination city name (case-insensitive).

        Returns:
            List of HotelCandidate for the city, or [] if unknown.
        """


# ---------------------------------------------------------------------------
# In-memory implementation
# ---------------------------------------------------------------------------

class InMemoryHotelRepository(HotelRepository):
    """
    In-memory repository backed by seed_data.SEED_HOTELS.

    Suitable for Phase 7B. Returns HotelCandidate objects.
    City lookup is case-insensitive. Unknown cities return [].

    Supported cities:
      - Jaipur     (7 hotels)
      - Delhi      (8 hotels)
      - Mumbai     (8 hotels)
      - Goa        (7 hotels)
      - Mussoorie  (6 hotels)
    """

    def search_city(self, city: str) -> list[HotelCandidate]:
        """
        Return HotelCandidate list for the given city.

        Args:
            city: Destination city name (case-insensitive).

        Returns:
            List of HotelCandidate, or [] if city is not in the catalogue.
        """
        raw_list = SEED_HOTELS.get(city.strip().lower(), [])
        return [HotelCandidate(**item) for item in raw_list]

    @property
    def supported_cities(self) -> list[str]:
        """List of supported city names (title-cased for display)."""
        return [c.title() for c in SEED_HOTELS]
