"""
AccommodationConstraintBuilder — Phase 5C.

Derives AccommodationConstraint from TravelerPreferences + BudgetAllocation.

Responsibilities:
  - Map accommodation_style to tier name, min_rating, and price ceiling.
  - Derive max_price_per_night from accommodation_daily / num_travelers.
  - Propagate accessibility requirements from MobilityConstraint.
  - Emit ERROR if accommodation_daily is None or zero (cannot book anything).
  - Emit WARNING if max_price_per_night is extremely low for the chosen tier.
  - Emit INFO if accommodation_style maps to an unknown tier (fallback used).

Style → Strategy mapping mirrors BudgetAllocator._STYLE_TO_STRATEGY.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Optional

from services.constraints.domain import (
    AccommodationConstraint,
    ConstraintSeverity,
    ConstraintViolation,
    MobilityConstraint,
)

# ---------------------------------------------------------------------------
# Tier configuration
# ---------------------------------------------------------------------------

# style → (strategy_name, min_rating, tier_min_price_per_night)
# min_rating is the floor for hotel/guesthouse star equivalence
# tier_min_price_per_night is used to emit a WARNING if the budget is too low
_STYLE_CONFIG: dict[str, tuple[str, float, Decimal]] = {
    # backpacker tier
    "hostel":      ("backpacker", 0.0, Decimal("200")),
    "budget":      ("backpacker", 0.0, Decimal("200")),
    "backpacker":  ("backpacker", 0.0, Decimal("200")),
    # mid_range tier
    "mid_range":   ("mid_range",  2.5, Decimal("1500")),
    "midrange":    ("mid_range",  2.5, Decimal("1500")),
    "boutique":    ("mid_range",  3.0, Decimal("2000")),
    # luxury tier
    "luxury":      ("luxury",     4.0, Decimal("5000")),
    "premium":     ("luxury",     4.0, Decimal("5000")),
}

_DEFAULT_STRATEGY = "mid_range"
_DEFAULT_MIN_RATING = 2.5
_DEFAULT_TIER_MIN_PRICE = Decimal("1500")


def _resolve_style(style: str) -> tuple[str, float, Decimal]:
    """Return (strategy_name, min_rating, tier_min_price) for the given style."""
    return _STYLE_CONFIG.get(style.lower(), (
        _DEFAULT_STRATEGY,
        _DEFAULT_MIN_RATING,
        _DEFAULT_TIER_MIN_PRICE,
    ))


class AccommodationConstraintBuilder:
    """
    Builds AccommodationConstraint from style + budget + optional mobility.

    Usage:
        builder = AccommodationConstraintBuilder()
        constraint, violations = builder.build(
            accommodation_style="mid_range",
            accommodation_daily=Decimal("3500"),
            num_travelers=2,
            mobility=mobility_constraint,
        )
    """

    def build(
        self,
        accommodation_style: str,
        accommodation_daily: Optional[Decimal],
        num_travelers: int,
        mobility: Optional[MobilityConstraint] = None,
    ) -> tuple[AccommodationConstraint, list[ConstraintViolation]]:
        """
        Build AccommodationConstraint + collect violations.

        Args:
            accommodation_style: Raw style string from preferences.
            accommodation_daily: Total daily accommodation budget (all travelers).
            num_travelers:       Number of travelers (for per-person calculation).
            mobility:            MobilityConstraint (to propagate accessibility flag).

        Returns:
            (AccommodationConstraint, list[ConstraintViolation])
        """
        violations: list[ConstraintViolation] = []

        strategy_name, min_rating, tier_min = _resolve_style(accommodation_style)

        # INFO: unknown style was mapped to fallback
        normalised = accommodation_style.lower()
        if normalised not in _STYLE_CONFIG:
            violations.append(ConstraintViolation(
                constraint_type="AccommodationConstraint",
                field="style",
                message=(
                    f"Unknown accommodation style '{accommodation_style}'. "
                    f"Defaulting to '{strategy_name}' tier."
                ),
                severity=ConstraintSeverity.INFO,
                value=accommodation_style,
                expected=list(_STYLE_CONFIG.keys()),
            ))

        # ERROR: accommodation_daily is None or zero — cannot book accommodation
        if accommodation_daily is None or accommodation_daily <= Decimal("0"):
            violations.append(ConstraintViolation(
                constraint_type="AccommodationConstraint",
                field="accommodation_daily",
                message=(
                    "Daily accommodation budget is ₹0 or not allocated. "
                    "Accommodation cannot be included in the itinerary."
                ),
                severity=ConstraintSeverity.ERROR,
                value=str(accommodation_daily) if accommodation_daily is not None else "None",
                expected="> 0",
            ))
            max_price_per_night: Optional[Decimal] = None
        else:
            # Per-room-per-night: for shared accommodation (hostels) this is the
            # total room cost; for hotels, it's the room rate (for num_travelers).
            travelers = max(num_travelers, 1)
            max_price_per_night = (accommodation_daily / Decimal(travelers)).quantize(
                Decimal("0.01")
            )

            # WARNING: max_price_per_night is below the tier's typical minimum
            if max_price_per_night < tier_min:
                violations.append(ConstraintViolation(
                    constraint_type="AccommodationConstraint",
                    field="max_price_per_night",
                    message=(
                        f"Per-person accommodation budget ₹{max_price_per_night:,.2f}/night "
                        f"is below the typical minimum for '{strategy_name}' tier "
                        f"(≥ ₹{tier_min:,.2f}/night). "
                        "Options may be very limited or require a lower tier."
                    ),
                    severity=ConstraintSeverity.WARNING,
                    value=str(max_price_per_night),
                    expected=f">= {tier_min:,.2f}",
                ))

        # Accessibility: propagate from MobilityConstraint
        requires_accessibility = False
        if mobility is not None and mobility.has_mobility_restrictions:
            requires_accessibility = True

        constraint = AccommodationConstraint(
            style=strategy_name,
            min_rating=min_rating,
            max_price_per_night=max_price_per_night,
            requires_accessibility=requires_accessibility,
        )

        return constraint, violations
