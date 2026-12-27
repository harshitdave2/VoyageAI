"""
TransportProvider — abstract base class for all transport data providers.

Design goals:
  - Every future provider (IRCTC, RedBus, Amadeus, Skyscanner, Google Transit)
    implements this interface.
  - TransportService and TransportRepository depend ONLY on this ABC.
  - Adding a new provider NEVER requires service-layer changes.
  - Providers may be synchronous (seed data) or async (HTTP APIs).
    All methods are declared async so the interface is uniform.

Provider registration:
  Providers are injected into TransportRepository as a list.
  The repository fans out search_routes() across all registered providers
  and merges results. get_route() routes to the correct provider by
  parsing the "{provider_name}:" prefix in the route_id.

Example future provider:
    class IRCTCProvider(TransportProvider):
        provider_name = "irctc"
        supported_modes = ["train"]

        async def search_routes(self, origin, destination, date, modes=None):
            response = await self._http_client.get(...)
            return [_parse_irctc_route(r) for r in response["trains"]]
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from decimal import Decimal
from typing import Optional

from services.transport.domain import TransportRoute


class TransportProvider(ABC):
    """
    Abstract interface for transport data providers.

    All methods that fetch live/dynamic data are async.
    Synchronous helpers (estimate_cost, estimate_duration) are allowed to be
    sync since they operate on in-memory lookup tables or formulas.
    """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """
        Unique machine-readable identifier for this provider.

        Used as the namespace prefix in route_ids:
            "{provider_name}:{internal_route_id}"
        Examples: "seed", "irctc", "redbus", "amadeus"
        """

    @property
    @abstractmethod
    def supported_modes(self) -> list[str]:
        """
        Transport modes this provider can supply routes for.

        Valid values: "train" | "bus" | "flight" | "ferry" | "taxi"
        """

    @abstractmethod
    async def search_routes(
        self,
        origin: str,
        destination: str,
        date: date,
        modes: Optional[list[str]] = None,
    ) -> list[TransportRoute]:
        """
        Search for available routes between two cities on a given date.

        Args:
            origin:      Origin city name (case-insensitive matching expected).
            destination: Destination city name.
            date:        Travel date (used for schedule and availability lookup).
            modes:       If supplied, only return routes using these modes.
                         e.g., ["train", "bus"] excludes flights.
                         None means all modes this provider supports.

        Returns:
            List of TransportRoute objects. May be empty if no routes found.
            The list is UNSORTED — scoring and ranking happen in TransportScorer.
        """

    @abstractmethod
    async def get_route(self, route_id: str) -> Optional[TransportRoute]:
        """
        Retrieve a specific route by its scoped route_id.

        Args:
            route_id: Full "{provider_name}:{internal_id}" string.

        Returns:
            TransportRoute if found, None otherwise.
        """

    @abstractmethod
    def estimate_cost(
        self,
        origin: str,
        destination: str,
        mode: str,
        vehicle_class: str = "economy",
    ) -> Optional[Decimal]:
        """
        Return a rough cost estimate for a route without a specific date.

        Used for budget feasibility checks before a full search.
        May return None if the provider doesn't support this origin/destination/mode.

        Args:
            origin, destination: City names.
            mode:               Transport mode.
            vehicle_class:      Seat/cabin class.

        Returns:
            Estimated per-person price in INR, or None.
        """

    @abstractmethod
    def estimate_duration(
        self,
        origin: str,
        destination: str,
        mode: str,
    ) -> Optional[int]:
        """
        Return a rough duration estimate in minutes for a route.

        Used for user-facing planning without a specific date.
        May return None if the origin/destination/mode is not covered.

        Args:
            origin, destination: City names.
            mode:               Transport mode.

        Returns:
            Estimated travel time in minutes, or None.
        """
