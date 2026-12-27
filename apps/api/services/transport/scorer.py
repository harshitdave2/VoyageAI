"""
TransportScorer — scores TransportRoute objects against user search preferences.

Scoring weights (must sum to 1.0):
  cost            0.30  — price vs transport budget (most impactful constraint)
  duration        0.25  — journey time; shorter is better
  comfort         0.20  — provider-supplied comfort score [0,1]
  departure_time  0.10  — soft fit to preferred departure window
  arrival_time    0.10  — soft fit to preferred arrival window
  directness      0.05  — direct route > connecting route

Design mirrors HotelScorer / AttractionScorer:
  - Pure scoring primitives in BaseTransportScorer (no I/O, no side effects)
  - All raw component scores in [0.0, 1.0]
  - Additive weighted sum (not multiplicative — avoids zero-score cascade)
  - Bounded output: max(0.0, min(1.0, total + adjustments))
  - Deterministic: same inputs → same output always
  - ScoredRoute carries full breakdown + human-readable reason

Fallback:
  TransportService sets is_fallback=True on all ScoredRoute items when
  relaxed-filter results are returned. The scorer itself does not decide
  fallback; it only scores what it receives.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import time
from decimal import Decimal
from typing import Optional

from services.transport.domain import ArrivalWindow, DepartureWindow, TransportRoute


# ---------------------------------------------------------------------------
# Weights — must sum exactly to 1.0
# ---------------------------------------------------------------------------

WEIGHTS: dict[str, float] = {
    "cost": 0.30,
    "duration": 0.25,
    "comfort": 0.20,
    "departure_time": 0.10,
    "arrival_time": 0.10,
    "directness": 0.05,
}

assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9, (
    f"Transport scorer weights must sum to 1.0, got {sum(WEIGHTS.values())}"
)


# ---------------------------------------------------------------------------
# Output type
# ---------------------------------------------------------------------------

@dataclass
class ScoredRoute:
    """TransportRoute with ranking metadata.

    Mirrors ScoredHotel / ScoredAttraction so the service layer is uniform.
    """

    route: TransportRoute
    score: float                        # 0.0 – 1.0
    score_breakdown: dict[str, float]   # dimension → weighted contribution
    reason: str                         # human-readable explanation
    is_fallback: bool = False           # True if relaxed-filter result


# ---------------------------------------------------------------------------
# Base scorer — pure primitives (no side effects)
# ---------------------------------------------------------------------------

class BaseTransportScorer:
    """
    Pure scoring functions for transport route dimensions.

    All methods are static and return values in [0.0, 1.0].
    No I/O, no state, fully testable in isolation.
    """

    @staticmethod
    def cost_score(
        price: Optional[Decimal | float],
        budget: Optional[float],
        *,
        tolerance: float = 0.20,
    ) -> float:
        """
        Score how well a route's price fits within the transport budget.

        price ≤ budget                     → 1.0
        budget < price ≤ budget*(1+tol)    → linear decay to 0.0
        price > budget*(1+tol)             → 0.0
        price or budget is None            → 0.5 (unknown; neutral)
        budget == 0                        → 0.5
        """
        if price is None or budget is None or budget <= 0:
            return 0.5

        price_f = float(price)
        if price_f <= budget:
            return 1.0

        upper = budget * (1.0 + tolerance)
        if price_f >= upper:
            return 0.0

        return 1.0 - (price_f - budget) / (upper - budget)

    @staticmethod
    def duration_score(
        duration_minutes: int,
        *,
        max_minutes: int = 1440,
        sweet_spot_minutes: int = 120,
    ) -> float:
        """
        Score route duration using a soft decay.

        Routes at or under sweet_spot_minutes → 1.0
        Routes at max_minutes                 → 0.1
        Beyond max_minutes                    → decays further (capped at 0.0)

        Uses an exponential decay from sweet_spot to max so short-haul
        flights and trains both score well while very long bus journeys
        get appropriately penalized.
        """
        if duration_minutes <= sweet_spot_minutes:
            return 1.0

        # Exponential decay: score = exp(-k * excess)
        # k chosen so that at max_minutes the score is 0.1
        excess = duration_minutes - sweet_spot_minutes
        range_ = max_minutes - sweet_spot_minutes
        if range_ <= 0:
            return 0.1

        k = -math.log(0.1) / range_   # solve: 0.1 = exp(-k * range_)
        return max(0.0, math.exp(-k * excess))

    @staticmethod
    def comfort_score(comfort: Optional[float]) -> float:
        """
        Pass through the provider-supplied comfort score [0.0, 1.0].

        Providers normalize comfort to [0,1] before populating TransportRoute.
        None → 0.5 (unknown; neutral, like unrated hotels).
        """
        if comfort is None:
            return 0.5
        return max(0.0, min(1.0, float(comfort)))

    @staticmethod
    def _time_to_minutes(t: time) -> int:
        """Convert a time object to minutes since midnight."""
        return t.hour * 60 + t.minute

    @staticmethod
    def departure_time_score(
        departure: time,
        window: Optional[DepartureWindow],
    ) -> float:
        """
        Score how well the departure time fits the user's preferred window.

        Inside window        → 1.0
        Near window edge     → decay (proportional to distance outside)
        No window preference → 0.7 (mild bonus for any schedule)
        At preferred time    → slight bonus applied by TransportScorer
        """
        if window is None:
            return 0.7

        dep_m = BaseTransportScorer._time_to_minutes(departure)
        earliest_m = BaseTransportScorer._time_to_minutes(window.earliest)
        latest_m = BaseTransportScorer._time_to_minutes(window.latest)

        if earliest_m <= dep_m <= latest_m:
            return 1.0

        # Distance outside the window (in minutes)
        if dep_m < earliest_m:
            distance = earliest_m - dep_m
        else:
            distance = dep_m - latest_m

        # Score decays from 1.0 at edge to 0.0 at 3 hours outside
        decay_window = 180
        return max(0.0, 1.0 - distance / decay_window)

    @staticmethod
    def arrival_time_score(
        arrival: time,
        window: Optional[ArrivalWindow],
    ) -> float:
        """
        Score how well the arrival time fits the user's preferred window.

        Same logic as departure_time_score but applied to arrival.
        """
        if window is None:
            return 0.7

        arr_m = BaseTransportScorer._time_to_minutes(arrival)
        earliest_m = BaseTransportScorer._time_to_minutes(window.earliest)
        latest_m = BaseTransportScorer._time_to_minutes(window.latest)

        if earliest_m <= arr_m <= latest_m:
            return 1.0

        if arr_m < earliest_m:
            distance = earliest_m - arr_m
        else:
            distance = arr_m - latest_m

        decay_window = 180
        return max(0.0, 1.0 - distance / decay_window)

    @staticmethod
    def directness_score(is_direct: bool, num_legs: int) -> float:
        """
        Score route directness.

        Direct (1 leg)           → 1.0
        One connection (2 legs)  → 0.5
        Two+ connections         → 0.2
        """
        if is_direct or num_legs <= 1:
            return 1.0
        if num_legs == 2:
            return 0.5
        return 0.2


# ---------------------------------------------------------------------------
# TransportScorer
# ---------------------------------------------------------------------------

class TransportScorer:
    """
    Scores a list of TransportRoute objects against user search preferences.

    Usage:
        scorer = TransportScorer(
            budget=5000.0,
            max_duration_minutes=600,
            departure_window=DepartureWindow(earliest=time(6,0), latest=time(10,0)),
        )
        scored = scorer.score_all(routes)
        # scored is sorted descending by score
    """

    def __init__(
        self,
        budget: Optional[float] = None,
        max_duration_minutes: int = 1440,
        departure_window: Optional[DepartureWindow] = None,
        arrival_window: Optional[ArrivalWindow] = None,
        preferred_modes: Optional[list[str]] = None,
        avoid_overnight: bool = False,
    ) -> None:
        self.budget = budget
        self.max_duration_minutes = max_duration_minutes
        self.departure_window = departure_window
        self.arrival_window = arrival_window
        self.preferred_modes = [m.lower() for m in (preferred_modes or [])]
        self.avoid_overnight = avoid_overnight

    def score(self, route: TransportRoute) -> ScoredRoute:
        """Score a single TransportRoute. Returns a ScoredRoute dataclass."""

        # 1. Cost
        cost_raw = BaseTransportScorer.cost_score(route.total_price, self.budget)
        cost_contrib = WEIGHTS["cost"] * cost_raw

        # 2. Duration
        duration_raw = BaseTransportScorer.duration_score(
            route.total_duration_minutes,
            max_minutes=self.max_duration_minutes,
        )
        duration_contrib = WEIGHTS["duration"] * duration_raw

        # 3. Comfort
        comfort_raw = BaseTransportScorer.comfort_score(route.comfort_score)
        comfort_contrib = WEIGHTS["comfort"] * comfort_raw

        # 4. Departure time
        dep_raw = BaseTransportScorer.departure_time_score(
            route.departure_time, self.departure_window
        )
        dep_contrib = WEIGHTS["departure_time"] * dep_raw

        # 5. Arrival time
        arr_raw = BaseTransportScorer.arrival_time_score(
            route.arrival_time, self.arrival_window
        )
        arr_contrib = WEIGHTS["arrival_time"] * arr_raw

        # 6. Directness
        direct_raw = BaseTransportScorer.directness_score(
            route.is_direct, len(route.legs)
        )
        direct_contrib = WEIGHTS["directness"] * direct_raw

        total = (
            cost_contrib
            + duration_contrib
            + comfort_contrib
            + dep_contrib
            + arr_contrib
            + direct_contrib
        )

        # Mode preference bonus (soft, bounded ±0.05)
        mode_delta = 0.0
        if self.preferred_modes and route.mode.lower() in self.preferred_modes:
            mode_delta = 0.05

        final_score = max(0.0, min(1.0, total + mode_delta))

        breakdown = {
            "cost": round(cost_contrib, 4),
            "duration": round(duration_contrib, 4),
            "comfort": round(comfort_contrib, 4),
            "departure_time": round(dep_contrib, 4),
            "arrival_time": round(arr_contrib, 4),
            "directness": round(direct_contrib, 4),
            "mode_delta": round(mode_delta, 4),
        }

        reason = self._build_reason(route, cost_raw, duration_raw, comfort_raw, dep_raw)

        return ScoredRoute(
            route=route,
            score=round(final_score, 4),
            score_breakdown=breakdown,
            reason=reason,
        )

    def score_all(self, routes: list[TransportRoute]) -> list[ScoredRoute]:
        """Score and sort a list of routes descending by score."""
        scored = [self.score(r) for r in routes]
        return sorted(scored, key=lambda x: x.score, reverse=True)

    def _build_reason(
        self,
        route: TransportRoute,
        cost_raw: float,
        duration_raw: float,
        comfort_raw: float,
        dep_raw: float,
    ) -> str:
        """Build a human-readable explanation for why this route was chosen."""
        parts = []

        # Cost
        if cost_raw >= 0.9:
            parts.append(f"well within budget (₹{route.total_price:,.0f})")
        elif cost_raw >= 0.5:
            parts.append(f"within acceptable budget (₹{route.total_price:,.0f})")
        elif cost_raw < 0.3:
            parts.append(f"over budget (₹{route.total_price:,.0f})")

        # Duration
        hours = route.total_duration_minutes // 60
        mins = route.total_duration_minutes % 60
        duration_str = f"{hours}h {mins}m" if mins else f"{hours}h"
        if duration_raw >= 0.8:
            parts.append(f"fast journey ({duration_str})")
        elif duration_raw >= 0.5:
            parts.append(f"reasonable journey time ({duration_str})")
        else:
            parts.append(f"long journey ({duration_str})")

        # Comfort
        if comfort_raw >= 0.85:
            parts.append(f"premium comfort ({route.vehicle_class})")
        elif comfort_raw >= 0.70:
            parts.append(f"comfortable ({route.vehicle_class})")

        # Service name
        if route.service_name:
            parts.append(f"via {route.service_name}")

        # Direct
        if route.is_direct:
            parts.append("direct route")
        else:
            parts.append(f"{len(route.legs)}-leg connecting journey")

        # Departure time window fit
        if dep_raw >= 0.95 and self.departure_window:
            dep = route.departure_time
            parts.append(
                f"departs {dep.strftime('%H:%M')} (within preferred window)"
            )

        if not parts:
            return f"{route.mode.capitalize()} from {route.origin} to {route.destination}."

        return "; ".join(parts).capitalize() + "."
