"""
TransportConstraintBuilder — Phase 5C.

Derives a TravelConstraint from TravelerPreferences and an optional
summary of the TransportRecommendation.

Responsibilities:
  - Extract allowed_modes from preferences.transport_modes.
  - Emit BLOCKER if no allowed modes are configured.
  - Emit ERROR if transport_feasible=False (no route exists).
  - Emit WARNING if the recommendation used a fallback (mode unavailable).
  - Emit WARNING if the selected route cost exceeds the transport budget.
  - Emit INFO if only one mode is available (zero choice).
  - Determine preferred_modes from recommendation if available.
  - Set direct_only based on preferences or route availability.

The builder is stateless.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Optional

from services.constraints.domain import (
    ConstraintSeverity,
    ConstraintViolation,
    TravelConstraint,
)


class TransportConstraintBuilder:
    """
    Builds a TravelConstraint from preferences + optional transport summary.

    Usage:
        builder = TransportConstraintBuilder()
        constraint, violations = builder.build(
            transport_modes=["train", "bus"],
            transport_feasible=True,
            has_fallback=False,
            selected_mode="train",
            selected_route_cost=Decimal("1500"),
            transport_budget=Decimal("10000"),
        )
    """

    def build(
        self,
        transport_modes: list[str],
        transport_feasible: bool = True,
        has_fallback: bool = False,
        selected_mode: Optional[str] = None,
        selected_route_cost: Optional[Decimal] = None,
        transport_budget: Optional[Decimal] = None,
        direct_only: bool = False,
        max_connections: Optional[int] = None,
    ) -> tuple[TravelConstraint, list[ConstraintViolation]]:
        """
        Build TravelConstraint + collect violations.

        Args:
            transport_modes:     Modes from TravelerPreferences.transport_modes.
            transport_feasible:  False if no route was found at all.
            has_fallback:        True if the recommendation relaxed mode restrictions.
            selected_mode:       Primary mode of the best-scored route.
            selected_route_cost: Total cost of selected route (per person, INR).
            transport_budget:    Available transport budget (total all travelers).
            direct_only:         Force direct-only constraint.
            max_connections:     Override max connections (None = unlimited).

        Returns:
            (TravelConstraint, list[ConstraintViolation])
        """
        violations: list[ConstraintViolation] = []

        # Deduplicate and normalise modes
        seen: set[str] = set()
        allowed: list[str] = []
        for m in transport_modes:
            key = m.lower().strip()
            if key not in seen:
                seen.add(key)
                allowed.append(key)

        # BLOCKER: no modes configured at all
        if not allowed:
            violations.append(ConstraintViolation(
                constraint_type="TravelConstraint",
                field="allowed_modes",
                message=(
                    "No transport modes are configured. "
                    "At least one mode (train, flight, bus, etc.) must be selected."
                ),
                severity=ConstraintSeverity.BLOCKER,
                value=[],
                expected="At least one mode",
            ))

        # ERROR: transport is infeasible (no route found, even with fallback)
        if not transport_feasible:
            violations.append(ConstraintViolation(
                constraint_type="TravelConstraint",
                field="transport_feasible",
                message=(
                    "No transport route found between the origin and destination "
                    "for the requested date and modes. "
                    "Consider broadening transport modes or changing dates."
                ),
                severity=ConstraintSeverity.ERROR,
                value=False,
                expected=True,
            ))

        # WARNING: fallback was used (requested modes had no routes)
        if has_fallback and transport_feasible:
            fallback_mode = selected_mode or "alternative mode"
            violations.append(ConstraintViolation(
                constraint_type="TravelConstraint",
                field="has_fallback",
                message=(
                    f"No routes available for the requested transport mode(s). "
                    f"Falling back to {fallback_mode}. "
                    "The itinerary may use a different mode than preferred."
                ),
                severity=ConstraintSeverity.WARNING,
                value=True,
                expected=False,
            ))

        # WARNING: selected route cost exceeds transport budget
        if (
            selected_route_cost is not None
            and transport_budget is not None
            and selected_route_cost > transport_budget
        ):
            violations.append(ConstraintViolation(
                constraint_type="TravelConstraint",
                field="selected_route_cost",
                message=(
                    f"Selected route costs ₹{selected_route_cost:,.2f} but "
                    f"transport budget is only ₹{transport_budget:,.2f}. "
                    "Consider a cheaper transport option or increasing transport allocation."
                ),
                severity=ConstraintSeverity.WARNING,
                value=str(selected_route_cost),
                expected=f"<= {transport_budget:,.2f}",
            ))

        # INFO: only one mode available (no choice)
        if len(allowed) == 1 and transport_feasible:
            violations.append(ConstraintViolation(
                constraint_type="TravelConstraint",
                field="allowed_modes",
                message=(
                    f"Only one transport mode is enabled: '{allowed[0]}'. "
                    "Adding more modes improves route selection flexibility."
                ),
                severity=ConstraintSeverity.INFO,
                value=allowed,
            ))

        # Build preferred_modes:
        # If we have a selected_mode from the recommendation, put it first.
        preferred: list[str] = []
        if selected_mode and selected_mode in allowed:
            preferred.append(selected_mode)
        preferred.extend(m for m in allowed if m not in preferred)

        constraint = TravelConstraint(
            allowed_modes=tuple(allowed),
            preferred_modes=tuple(preferred),
            direct_only=direct_only,
            max_connections=max_connections,
        )

        return constraint, violations
