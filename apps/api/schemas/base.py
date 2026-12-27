"""
Base Pydantic model configuration and shared annotated field types.

All domain schemas inherit from APIBaseModel to get consistent:
  - JSON serialisation settings
  - Enum handling (values, not names)
  - Whitespace stripping
  - Decimal precision control

Shared Annotated types (MoneyAmount, Rating, etc.) enforce constraints
at the type level — they are reused across all domain schemas without
repeating the Field(...) arguments.
"""

from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from schemas.constants import (
    MAX_TOTAL_BUDGET,
    MIN_TOTAL_BUDGET,
    PHOTOGRAPHY_SCORE_MAX,
    PHOTOGRAPHY_SCORE_MIN,
    RATING_MAX,
    RATING_MIN,
)


class APIBaseModel(BaseModel):
    """
    Base class for every API request and response schema.

    Settings rationale:
    - populate_by_name:      Allow field aliases and field names interchangeably.
    - use_enum_values:       Serialise enums to their string value, not the
                             Python object. Required for JSON round-trips.
    - str_strip_whitespace:  Strip leading/trailing whitespace from string
                             inputs. Prevents "Mumbai " vs "Mumbai" mismatches.
    - validate_assignment:   Re-run validators when a field is assigned after
                             construction (important for model_validators).
    """

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
        str_strip_whitespace=True,
        validate_assignment=True,
    )


# ---------------------------------------------------------------------------
# Shared annotated field types
# ---------------------------------------------------------------------------

MoneyAmount = Annotated[
    Decimal,
    Field(
        ge=MIN_TOTAL_BUDGET,
        le=MAX_TOTAL_BUDGET,
        decimal_places=2,
        description="Monetary amount in INR. Two decimal places maximum.",
    ),
]
"""Non-negative monetary amount in INR. Range: ₹0.01 – ₹1,00,00,000."""

PositiveMoney = Annotated[
    Decimal,
    Field(
        gt=Decimal("0"),
        le=MAX_TOTAL_BUDGET,
        decimal_places=2,
        description="Strictly positive monetary amount in INR.",
    ),
]
"""Strictly positive monetary amount. Excludes zero."""

Rating = Annotated[
    float,
    Field(
        ge=RATING_MIN,
        le=RATING_MAX,
        description=f"Rating on a {RATING_MIN}–{RATING_MAX} scale.",
    ),
]
"""Content rating in the 0.0 – 5.0 range."""

PhotographyScore = Annotated[
    int,
    Field(
        ge=PHOTOGRAPHY_SCORE_MIN,
        le=PHOTOGRAPHY_SCORE_MAX,
        description=f"Photography interest score ({PHOTOGRAPHY_SCORE_MIN}–{PHOTOGRAPHY_SCORE_MAX}).",
    ),
]
"""How photogenic an attraction is, judged by AI on a 1–10 scale."""

DurationMinutes = Annotated[
    int,
    Field(ge=0, le=1440, description="Duration in minutes (max 24 hours)."),
]
"""Duration capped at one calendar day."""

DurationHours = Annotated[
    float,
    Field(ge=0.0, le=24.0, description="Duration in hours."),
]
"""Duration in fractional hours."""
