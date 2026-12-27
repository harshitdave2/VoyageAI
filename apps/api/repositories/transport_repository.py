"""
TransportRepository — aggregates routes from all registered providers.

Responsibilities:
  - Fan out search_routes() calls to all providers whose supported_modes
    overlap with the requested mode filter
  - Merge and deduplicate results by route_id
  - Route get_route() to the correct provider by parsing the
    "{provider_name}:{internal_id}" prefix in the route_id
  - Provide sync utility filters for mode and budget

Adding a new provider (IRCTC, RedBus, Amadeus, etc.) requires only:
  1. Implementing TransportProvider ABC
  2. Adding the instance to the providers list at construction time

Zero changes required to TransportService or the API layer.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Optional

import structlog

from services.transport.domain import TransportRoute
from services.transport.providers.base import TransportProvider

logger = structlog.get_logger(__name__)


class TransportRepository:
    """
    Aggregates transport route data from multiple provider backends.

    Usage:
        repo = TransportRepository(providers=[SeedTransportProvider()])
        routes = await repo.search_routes("Delhi", "Mumbai", date.today())
    """

    def __init__(self, providers: list[TransportProvider]) -> None:
        self._providers = providers
        # Build a fast provider lookup by name for get_route()
        self._provider_by_name: dict[str, TransportProvider] = {
            p.provider_name: p for p in providers
        }

    # ---------------------------------------------------------------------------
    # Route search (async, fan-out)
    # ---------------------------------------------------------------------------

    async def search_routes(
        self,
        origin: str,
        destination: str,
        travel_date: date,
        modes: Optional[list[str]] = None,
    ) -> list[TransportRoute]:
        """
        Fan out to all registered providers and merge results.

        Only providers that support at least one of the requested modes are
        queried. If modes is None, all providers are queried.

        Results are deduplicated by route_id (first occurrence wins — providers
        are queried in registration order, which is meaningful for priority).

        Args:
            origin:       Origin city name (case-insensitive).
            destination:  Destination city name (case-insensitive).
            travel_date:  Travel date (passed through to providers).
            modes:        Optional list of transport modes to filter.

        Returns:
            Merged, deduplicated list of TransportRoute objects. Unsorted —
            sorting and ranking happen in TransportScorer.
        """
        norm_modes = {m.lower() for m in modes} if modes else None

        all_routes: dict[str, TransportRoute] = {}  # route_id → route (dedup)

        for provider in self._providers:
            # Skip provider if none of its modes match the request
            if norm_modes:
                provider_modes = {m.lower() for m in provider.supported_modes}
                if not provider_modes.intersection(norm_modes):
                    logger.debug(
                        "transport_provider_skipped",
                        provider=provider.provider_name,
                        reason="no_mode_overlap",
                        requested_modes=list(norm_modes),
                    )
                    continue

            try:
                routes = await provider.search_routes(
                    origin, destination, travel_date, modes
                )
                new_count = 0
                for route in routes:
                    if route.route_id not in all_routes:
                        all_routes[route.route_id] = route
                        new_count += 1

                logger.debug(
                    "transport_provider_results",
                    provider=provider.provider_name,
                    new_routes=new_count,
                    total_routes=len(all_routes),
                )

            except Exception as exc:
                # One provider failing must never break the response
                logger.warning(
                    "transport_provider_error",
                    provider=provider.provider_name,
                    error=str(exc),
                    origin=origin,
                    destination=destination,
                )

        return list(all_routes.values())

    # ---------------------------------------------------------------------------
    # Single route lookup (async, routed by provider prefix)
    # ---------------------------------------------------------------------------

    async def get_route(self, route_id: str) -> Optional[TransportRoute]:
        """
        Retrieve a specific route by its full scoped route_id.

        The route_id encodes the provider name as a prefix:
            "{provider_name}:{internal_id}"
            e.g., "seed:train_DEL_MUM_001"

        Returns None if the provider is not registered or the route is not found.
        """
        if ":" not in route_id:
            logger.warning("transport_invalid_route_id", route_id=route_id)
            return None

        provider_name, _ = route_id.split(":", 1)
        provider = self._provider_by_name.get(provider_name)

        if provider is None:
            logger.warning(
                "transport_provider_not_found",
                provider_name=provider_name,
                route_id=route_id,
            )
            return None

        return await provider.get_route(route_id)

    # ---------------------------------------------------------------------------
    # Synchronous utility filters (operate on in-memory lists)
    # ---------------------------------------------------------------------------

    @staticmethod
    def filter_by_mode(
        routes: list[TransportRoute],
        modes: list[str],
    ) -> list[TransportRoute]:
        """Return only routes whose primary mode is in the given list."""
        norm = {m.lower() for m in modes}
        return [r for r in routes if r.mode.lower() in norm]

    @staticmethod
    def filter_by_budget(
        routes: list[TransportRoute],
        max_price: Decimal,
    ) -> list[TransportRoute]:
        """Return only routes whose total_price is at or below max_price."""
        return [r for r in routes if r.total_price <= max_price]

    @staticmethod
    def filter_overnight(
        routes: list[TransportRoute],
        *,
        exclude: bool = True,
    ) -> list[TransportRoute]:
        """
        Filter out (or select only) overnight routes.

        Overnight detection: arrival_time < departure_time (naive comparison).
        This is correct for direct Indian routes where overnight journeys
        commonly depart in the evening and arrive the next morning.

        Args:
            routes:  List of routes to filter.
            exclude: If True (default), remove overnight routes.
                     If False, return ONLY overnight routes.
        """
        def _is_overnight(r: TransportRoute) -> bool:
            return r.arrival_time < r.departure_time

        if exclude:
            return [r for r in routes if not _is_overnight(r)]
        else:
            return [r for r in routes if _is_overnight(r)]
