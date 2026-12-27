"""
services/constraints package.

Exports the primary public API for constraint planning:
  ConstraintEngine  — build / validate / merge constraint sets
  ConstraintSet     — the unified output object
  All domain types  — for type annotations in callers
"""

from services.constraints.domain import (
    AccommodationConstraint,
    BudgetConstraint,
    ConstraintSet,
    ConstraintSeverity,
    ConstraintViolation,
    MobilityConstraint,
    PreferenceConstraint,
    TimeConstraint,
    TravelConstraint,
    build_constraint_set,
)
from services.constraints.engine import (
    BudgetInput,
    ConstraintEngine,
    PreferenceInput,
    TransportInput,
    TripInput,
)

__all__ = [
    "AccommodationConstraint",
    "BudgetConstraint",
    "BudgetInput",
    "ConstraintEngine",
    "ConstraintSet",
    "ConstraintSeverity",
    "ConstraintViolation",
    "MobilityConstraint",
    "PreferenceConstraint",
    "PreferenceInput",
    "TimeConstraint",
    "TransportInput",
    "TravelConstraint",
    "TripInput",
    "build_constraint_set",
]
