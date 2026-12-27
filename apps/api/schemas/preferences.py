"""
Traveler preferences schema.

TravelerPreferences is a value object: it captures all preference dimensions
for a single trip at request time. It is a snapshot — not a live profile.
The live profile (user_profiles table) is the source; this is the copy
embedded in the trip record.

Validation rules:
  - At least one transport_modes entry (cannot be empty list)
  - dietary can be empty (means no restriction)
  - interests can be empty (means AI picks popular attractions)
  - Conflicting dietary flags raise a validation warning (not an error)
  - pace defaults to MODERATE if not provided
"""

from typing import Annotated, Optional

from pydantic import Field, field_validator, model_validator

from schemas.base import APIBaseModel
from schemas.enums import (
    AccommodationStyle,
    DietaryPreference,
    SeatClass,
    TransportMode,
    TravelInterest,
    TravelerPace,
)


# ---------------------------------------------------------------------------
# Dietary conflict detection
# Vegan is stricter than vegetarian; Jain is stricter than both.
# VEGAN and NON_VEGETARIAN together is a contradiction.
# ---------------------------------------------------------------------------

_INCOMPATIBLE_PAIRS: frozenset[frozenset[str]] = frozenset(
    {
        frozenset({"vegan", "non_vegetarian"}),
        frozenset({"jain", "non_vegetarian"}),
        frozenset({"vegetarian", "non_vegetarian"}),
    }
)


class TravelerPreferences(APIBaseModel):
    """
    Snapshot of traveler preferences for a specific trip.

    These are embedded as JSONB in the trips table (trips.raw_request)
    and drive filtering in RecommendationService and BudgetPlanner.
    """

    # Transport
    transport_modes: Annotated[
        list[TransportMode],
        Field(
            min_length=1,
            description="At least one transport mode must be selected.",
        ),
    ]
    preferred_seat_class: Optional[SeatClass] = Field(
        default=None,
        description=(
            "Preferred seat class when multiple classes are available. "
            "None means cheapest available."
        ),
    )

    # Accommodation
    accommodation_style: AccommodationStyle = Field(
        default=AccommodationStyle.MID_RANGE,
        description="Preferred accommodation tier.",
    )

    # Dietary
    dietary: list[DietaryPreference] = Field(
        default_factory=list,
        description=(
            "Dietary restrictions. Empty list means no restrictions. "
            "Filters are applied to restaurant recommendations."
        ),
    )

    # Interests
    interests: list[TravelInterest] = Field(
        default_factory=list,
        description=(
            "Travel interests that influence attraction scoring. "
            "Empty list means the AI uses generic popularity ranking."
        ),
    )

    # Pace
    pace: TravelerPace = Field(
        default=TravelerPace.MODERATE,
        description="How densely the traveler wants activities scheduled per day.",
    )

    # Mobility (Phase 2+: accessibility filtering)
    mobility_notes: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Free-text accessibility requirements (e.g. 'wheelchair accessible').",
    )

    @field_validator("transport_modes")
    @classmethod
    def deduplicate_modes(cls, modes: list[TransportMode]) -> list[TransportMode]:
        """Remove duplicates while preserving order."""
        seen: set[str] = set()
        result = []
        for m in modes:
            key = str(m)
            if key not in seen:
                seen.add(key)
                result.append(m)
        return result

    @field_validator("dietary")
    @classmethod
    def deduplicate_dietary(cls, prefs: list[DietaryPreference]) -> list[DietaryPreference]:
        seen: set[str] = set()
        return [p for p in prefs if not seen.add(str(p)) and str(p) not in seen or True]  # type: ignore[func-returns-value]

    @model_validator(mode="after")
    def warn_incompatible_dietary(self) -> "TravelerPreferences":
        """
        Detect logically contradictory dietary combinations.
        We raise a ValueError because contradictions produce nonsensical
        recommendations (e.g. filtering for both vegan and non-vegetarian
        returns nothing).
        """
        diet_set = frozenset(str(d) for d in self.dietary)
        for pair in _INCOMPATIBLE_PAIRS:
            if pair.issubset(diet_set):
                values = " + ".join(sorted(pair))
                raise ValueError(
                    f"Contradictory dietary preferences: {values}. "
                    "These cannot both apply to the same traveler."
                )
        return self

    @property
    def is_vegetarian_only(self) -> bool:
        """True if ALL meals must be vegetarian or stricter."""
        veg_flags = {
            DietaryPreference.VEGETARIAN,
            DietaryPreference.VEGAN,
            DietaryPreference.JAIN,
        }
        diet_set = set(self.dietary)
        return bool(diet_set & veg_flags) and DietaryPreference.NON_VEGETARIAN not in diet_set

    @property
    def requires_halal(self) -> bool:
        return DietaryPreference.HALAL in self.dietary
