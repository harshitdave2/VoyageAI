"""
SeedTransportProvider — static in-memory transport route provider.

Uses the pre-built seed dataset from db/seeds/transport_seed_data.py.
Supports reverse-direction lookup automatically (Delhi→Mumbai search
also matches Mumbai→Delhi seeds, returned with swapped origin/destination).

No network I/O. All results are deterministic and available without
any external API credentials — ideal for development and test environments.

Future providers (IRCTC, RedBus, Amadeus, Skyscanner) implement the same
TransportProvider ABC. Adding them requires zero changes to
TransportRepository, TransportService, or any API layer.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Optional

from db.seeds.transport_seed_data import (
    ALL_SEED_ROUTES,
    CITY_ALIASES,
    TransportRouteSeed,
)
from services.transport.domain import TransportLeg, TransportRoute
from services.transport.providers.base import TransportProvider


def _normalize_city(city: str) -> Optional[str]:
    """Return canonical city name, or None if not recognized."""
    return CITY_ALIASES.get(city.lower().strip())


def _seed_to_route(seed: TransportRouteSeed, provider_name: str) -> TransportRoute:
    """Convert a TransportRouteSeed into a TransportRoute domain object."""
    leg = TransportLeg(
        origin=seed.origin,
        destination=seed.destination,
        mode=seed.mode,
        departure_time=seed.departure_time,
        arrival_time=seed.arrival_time,
        duration_minutes=seed.duration_minutes,
        operator=seed.operator,
        service_number=seed.service_number,
        vehicle_class=seed.vehicle_class,
        price=seed.price,
    )
    return TransportRoute(
        route_id=f"{provider_name}:{seed.external_id}",
        origin=seed.origin,
        destination=seed.destination,
        mode=seed.mode,
        legs=[leg],
        total_price=seed.price,
        total_duration_minutes=seed.duration_minutes,
        departure_time=seed.departure_time,
        arrival_time=seed.arrival_time,
        comfort_score=seed.comfort_score,
        provider_name=provider_name,
        operator=seed.operator,
        service_name=seed.service_name,
        service_number=seed.service_number,
        vehicle_class=seed.vehicle_class,
        is_direct=seed.is_direct,
        availability=seed.availability,
        attributes=dict(seed.attributes),
    )


def _reverse_route(seed: TransportRouteSeed, provider_name: str) -> TransportRoute:
    """Build the reverse-direction route from a seed (e.g., Mumbai→Delhi from Delhi→Mumbai seed)."""
    # Reverse the seed fields for the return direction
    reversed_seed = TransportRouteSeed(
        external_id=f"rev_{seed.external_id}",
        origin=seed.destination,
        destination=seed.origin,
        mode=seed.mode,
        operator=seed.operator,
        service_name=seed.service_name,
        service_number=seed.service_number,
        vehicle_class=seed.vehicle_class,
        # Swap times for the reverse journey
        departure_time=seed.arrival_time,
        arrival_time=seed.departure_time,
        duration_minutes=seed.duration_minutes,
        price=seed.price,
        comfort_score=seed.comfort_score,
        availability=seed.availability,
        is_direct=seed.is_direct,
        attributes=dict(seed.attributes),
    )
    return _seed_to_route(reversed_seed, provider_name)


class SeedTransportProvider(TransportProvider):
    """
    In-memory transport provider backed by static seed data.

    Covers:
      Delhi ↔ Mumbai      (train × 2, flight × 3, bus × 1)
      Delhi ↔ Jaipur      (train × 2, bus × 2, flight × 1)
      Delhi ↔ Goa         (train × 1, flight × 3)
      Mumbai ↔ Goa        (train × 2, bus × 2, flight × 2)
      Jaipur ↔ Mumbai     (train × 1, flight × 2, bus × 1)
      Mumbai ↔ Munnar     (flight × 1, bus × 1)

    All routes available in both directions.
    The date parameter is accepted but ignored — seed routes are treated
    as available on any date. Real providers (IRCTC etc.) will honor it.
    """

    _PROVIDER_NAME = "seed"
    _SUPPORTED_MODES = ["train", "bus", "flight"]

    def __init__(self) -> None:
        # Build a lookup index at construction time: O(1) get_route
        self._routes_by_id: dict[str, TransportRoute] = {}
        # Build bidirectional route list
        self._all_routes: list[TransportRoute] = []
        self._build_index()

    def _build_index(self) -> None:
        """Construct forward and reverse routes from all seeds."""
        for seed in ALL_SEED_ROUTES:
            # Forward direction
            fwd = _seed_to_route(seed, self._PROVIDER_NAME)
            self._routes_by_id[fwd.route_id] = fwd
            self._all_routes.append(fwd)

            # Reverse direction (automatically derived)
            rev = _reverse_route(seed, self._PROVIDER_NAME)
            self._routes_by_id[rev.route_id] = rev
            self._all_routes.append(rev)

    # ---------------------------------------------------------------------------
    # ABC property implementations
    # ---------------------------------------------------------------------------

    @property
    def provider_name(self) -> str:
        return self._PROVIDER_NAME

    @property
    def supported_modes(self) -> list[str]:
        return list(self._SUPPORTED_MODES)

    # ---------------------------------------------------------------------------
    # ABC method implementations
    # ---------------------------------------------------------------------------

    async def search_routes(
        self,
        origin: str,
        destination: str,
        date: date,  # noqa: A002 — shadows builtin, matches ABC signature
        modes: Optional[list[str]] = None,
    ) -> list[TransportRoute]:
        """
        Return all seed routes matching origin, destination, and optional modes.

        City names are matched case-insensitively using CITY_ALIASES.
        If origin or destination is not in the supported city set, returns [].
        The date parameter is accepted but not used (seed data is date-agnostic).
        """
        norm_origin = _normalize_city(origin)
        norm_dest = _normalize_city(destination)

        if norm_origin is None or norm_dest is None:
            return []

        if norm_origin == norm_dest:
            return []

        norm_modes = {m.lower() for m in modes} if modes else None

        results = []
        for route in self._all_routes:
            if route.origin != norm_origin or route.destination != norm_dest:
                continue
            if norm_modes and route.mode.lower() not in norm_modes:
                continue
            results.append(route)

        return results

    async def get_route(self, route_id: str) -> Optional[TransportRoute]:
        """
        Retrieve a specific route by its full scoped ID.

        Expected format: "seed:{external_id}"
        """
        return self._routes_by_id.get(route_id)

    def estimate_cost(
        self,
        origin: str,
        destination: str,
        mode: str,
        vehicle_class: str = "economy",
    ) -> Optional[Decimal]:
        """
        Return the cheapest price for the given origin/destination/mode combination.

        Searches seed data without regard for vehicle_class (seed data has
        class-specific pricing but we return the cheapest available option).
        Returns None if the route/mode is not covered.
        """
        norm_origin = _normalize_city(origin)
        norm_dest = _normalize_city(destination)
        if not norm_origin or not norm_dest:
            return None

        prices = [
            r.total_price
            for r in self._all_routes
            if (
                r.origin == norm_origin
                and r.destination == norm_dest
                and r.mode.lower() == mode.lower()
            )
        ]
        return min(prices) if prices else None

    def estimate_duration(
        self,
        origin: str,
        destination: str,
        mode: str,
    ) -> Optional[int]:
        """
        Return the shortest duration (minutes) for origin/destination/mode.

        Returns None if the route/mode is not covered.
        """
        norm_origin = _normalize_city(origin)
        norm_dest = _normalize_city(destination)
        if not norm_origin or not norm_dest:
            return None

        durations = [
            r.total_duration_minutes
            for r in self._all_routes
            if (
                r.origin == norm_origin
                and r.destination == norm_dest
                and r.mode.lower() == mode.lower()
            )
        ]
        return min(durations) if durations else None
