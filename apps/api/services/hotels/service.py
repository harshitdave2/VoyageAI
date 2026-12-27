"""
HotelDiscoveryService — orchestrates hotel discovery, scoring, and ranking.

Phase 7B — no external APIs. Backed by InMemoryHotelRepository.

Flow:
  1. Validate filter parameters (raises HotelFilterError on invalid input).
  2. Fetch all HotelCandidate objects for the city from HotelRepository.
  3. Score every candidate via HotelScorer.score_one().
  4. Sort descending by score; assign 1-indexed ranks.
  5. Cap to top_n.
  6. Return HotelDiscoveryResult.

Fallback:
  If all candidates score below _FALLBACK_SCORE_THRESHOLD, the result is
  returned with fallback_note set — no exceptions raised.
  For unknown cities, an empty HotelDiscoveryResult is returned immediately.

Design mirrors AttractionDiscoveryService:
  - Stateless
  - Injectable repository (testable without side effects)
  - Structured logging via structlog
  - HotelDiscoveryResult mirrors DiscoveryResult[T] shape
"""

from __future__ import annotations

import time as _time
from typing import Optional

import structlog

from services.hotels.domain import (
    HotelCandidate,
    HotelDiscoveryResult,
    HotelStyle,
    RankedHotel,
)
from services.hotels.exceptions import HotelFilterError
from services.hotels.repository import HotelRepository, InMemoryHotelRepository
from services.hotels.scoring import WEIGHTS, HotelScorer

logger = structlog.get_logger(__name__)

# Hotels scoring below this threshold trigger a fallback note
_FALLBACK_SCORE_THRESHOLD: float = 0.30

# Default top-N to return
DEFAULT_TOP_N: int = 5


class HotelDiscoveryService:
    """
    Orchestrates hotel discovery, scoring, and ranking.

    Default repository: InMemoryHotelRepository
    Default scorer: HotelScorer
    Inject custom implementations for tests or future live data.

    Usage::

        service = HotelDiscoveryService()
        result = service.discover(
            city="Jaipur",
            budget_per_night=4000.0,
            accommodation_style=HotelStyle.MID_RANGE,
            top_n=5,
        )
        for h in result.ranked_hotels:
            print(h.summary())
    """

    def __init__(
        self,
        repository: Optional[HotelRepository] = None,
        scorer: Optional[HotelScorer] = None,
    ) -> None:
        self._repo   = repository or InMemoryHotelRepository()
        self._scorer = scorer or HotelScorer()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def discover(
        self,
        city: str,
        *,
        budget_per_night: Optional[float] = None,
        accommodation_style: Optional[HotelStyle | str] = None,
        top_n: int = DEFAULT_TOP_N,
    ) -> HotelDiscoveryResult:
        """
        Discover, score, and rank hotels for a destination city.

        Args:
            city:                Destination city name (case-insensitive).
            budget_per_night:    User's nightly budget in INR (None = unconstrained).
            accommodation_style: Preferred HotelStyle (or its string value).
            top_n:               Maximum number of ranked results to return.

        Returns:
            HotelDiscoveryResult with ranked_hotels sorted by score desc.
            Returns an empty result (is_empty=True) for unknown cities.
            Never raises for unknown cities.

        Raises:
            HotelFilterError: If budget_per_night < 0 or top_n < 1.
        """
        start = _time.monotonic()

        # Coerce string → HotelStyle
        style: Optional[HotelStyle] = None
        if accommodation_style is not None:
            if isinstance(accommodation_style, str):
                style = HotelStyle(accommodation_style)
            else:
                style = accommodation_style

        # Validate
        self._validate(budget_per_night, top_n, city)

        log = logger.bind(
            city=city,
            budget_per_night=budget_per_night,
            accommodation_style=style.value if style else None,
            top_n=top_n,
        )
        log.info("hotel_discovery_started")

        # Step 1: Fetch
        candidates = self._repo.search_city(city)
        total_candidates = len(candidates)

        if total_candidates == 0:
            elapsed_ms = int((_time.monotonic() - start) * 1000)
            log.info(
                "hotel_discovery_complete",
                total_candidates=0,
                ranked_count=0,
                fallback=False,
                duration_ms=elapsed_ms,
            )
            return HotelDiscoveryResult(
                city=city,
                budget_per_night=budget_per_night,
                accommodation_style=style,
                ranked_hotels=(),
                total_candidates=0,
                metadata={"weights": WEIGHTS, "top_n": top_n, "duration_ms": elapsed_ms},
            )

        # Step 2: Score all candidates
        scored_list: list[tuple[float, dict, str, HotelCandidate]] = []
        for candidate in candidates:
            score, breakdown, reason = self._scorer.score_one(
                candidate,
                budget_per_night=budget_per_night,
                accommodation_style=style,
            )
            scored_list.append((score, breakdown, reason, candidate))

        # Step 3: Sort descending by score
        scored_list.sort(key=lambda x: x[0], reverse=True)

        # Step 4: Build RankedHotel objects with 1-indexed ranks
        ranked: list[RankedHotel] = []
        for idx, (score, breakdown, reason, candidate) in enumerate(scored_list, start=1):
            ranked.append(
                RankedHotel(
                    hotel=candidate,
                    score=score,
                    score_breakdown=breakdown,
                    reason=reason,
                    rank=idx,
                )
            )

        # Step 5: Fallback note if top result scores poorly
        fallback_note: Optional[str] = None
        if ranked and ranked[0].score < _FALLBACK_SCORE_THRESHOLD:
            parts = []
            if budget_per_night is not None:
                parts.append(f"budget of ₹{budget_per_night:.0f}/night")
            if style is not None:
                parts.append(f"{style.value} style")
            constraints = " and ".join(parts) or "given constraints"
            fallback_note = (
                f"No hotels closely match your {constraints} in {city}. "
                f"Showing best available options."
            )
            ranked = [
                RankedHotel(
                    hotel=h.hotel,
                    score=h.score,
                    score_breakdown=h.score_breakdown,
                    reason=h.reason,
                    is_fallback=True,
                    rank=h.rank,
                )
                for h in ranked
            ]

        # Step 6: Cap to top_n
        top = ranked[:max(1, top_n)]

        elapsed_ms = int((_time.monotonic() - start) * 1000)
        log.info(
            "hotel_discovery_complete",
            total_candidates=total_candidates,
            ranked_count=len(top),
            fallback=fallback_note is not None,
            duration_ms=elapsed_ms,
        )

        return HotelDiscoveryResult(
            city=city,
            budget_per_night=budget_per_night,
            accommodation_style=style,
            ranked_hotels=tuple(top),
            total_candidates=total_candidates,
            fallback_note=fallback_note,
            metadata={
                "weights": WEIGHTS,
                "top_n": top_n,
                "duration_ms": elapsed_ms,
            },
        )

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    @staticmethod
    def _validate(
        budget_per_night: Optional[float],
        top_n: int,
        city: str,
    ) -> None:
        """Raise HotelFilterError if parameters violate domain constraints."""
        invalid: list[str] = []
        if budget_per_night is not None and budget_per_night < 0:
            invalid.append("budget_per_night")
        if top_n < 1:
            invalid.append("top_n")
        if invalid:
            raise HotelFilterError(
                f"Invalid parameters: {invalid}. "
                f"budget_per_night must be ≥ 0; top_n must be ≥ 1.",
                city=city,
                invalid_params=invalid,
            )
