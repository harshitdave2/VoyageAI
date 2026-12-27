"""
PreferenceConstraintBuilder — Phase 5C.

Derives PreferenceConstraint and MobilityConstraint from TravelerPreferences.

Responsibilities:
  - Map dietary, interests, pace, seat_class directly.
  - Emit WARNING for contradictory dietary combinations (belt-and-suspenders;
    Pydantic already validates this, but the engine catches it in case
    preferences arrive from a non-Pydantic path).
  - Emit INFO when interests list is empty (AI uses generic ranking).
  - Parse mobility_notes free text into structured MobilityConstraint flags.
  - Emit WARNING when mobility_notes is present but unrecognised keywords found.

Keyword extraction for mobility is conservative — only well-known accessibility
terms produce structured flags. Unknown text is preserved in MobilityConstraint.notes.
"""

from __future__ import annotations

from typing import Optional

from services.constraints.domain import (
    ConstraintSeverity,
    ConstraintViolation,
    MobilityConstraint,
    PreferenceConstraint,
)

# -------------------------------------------------------------------------
# Mobility keyword → flag mappings (lowercase)
# -------------------------------------------------------------------------
_WHEELCHAIR_KEYWORDS: frozenset[str] = frozenset({
    "wheelchair", "wheelchair accessible", "wheelchair access",
    "disabled", "differently abled", "mobility impaired",
})
_ELEVATOR_KEYWORDS: frozenset[str] = frozenset({
    "elevator", "lift", "no stairs", "no steps",
})
_STAIRS_KEYWORDS: frozenset[str] = frozenset({
    "avoids stairs", "avoid stairs", "no staircase",
})
_GROUND_FLOOR_KEYWORDS: frozenset[str] = frozenset({
    "ground floor", "ground level",
})

# Dietary pairs that contradict each other
_INCOMPATIBLE_DIETARY_PAIRS: list[frozenset[str]] = [
    frozenset({"vegan", "non_vegetarian"}),
    frozenset({"jain", "non_vegetarian"}),
    frozenset({"vegetarian", "non_vegetarian"}),
]


def _parse_mobility_notes(notes: Optional[str]) -> dict:
    """
    Extract structured flags from free-text mobility notes.

    Returns a dict with keys:
      requires_wheelchair_access, requires_elevator, requires_ground_floor,
      avoids_stairs, max_walking_minutes (always None; not extractable from text)
    """
    flags = {
        "requires_wheelchair_access": False,
        "requires_elevator": False,
        "requires_ground_floor": False,
        "avoids_stairs": False,
        "max_walking_minutes": None,
    }
    if not notes:
        return flags

    lower = notes.lower()

    if any(kw in lower for kw in _WHEELCHAIR_KEYWORDS):
        flags["requires_wheelchair_access"] = True

    if any(kw in lower for kw in _ELEVATOR_KEYWORDS):
        flags["requires_elevator"] = True

    if any(kw in lower for kw in _STAIRS_KEYWORDS):
        flags["avoids_stairs"] = True

    if any(kw in lower for kw in _GROUND_FLOOR_KEYWORDS):
        flags["requires_ground_floor"] = True

    # Walking limit: look for "walk N min" or "N minute walk" or "N min walk"
    import re
    walk_match = re.search(r"(\d+)\s*(?:min(?:ute)?s?)?\s*walk(?:ing)?", lower)
    if not walk_match:
        walk_match = re.search(r"walk(?:ing)?\s+(\d+)\s*(?:min(?:ute)?s?)?", lower)
    if walk_match:
        flags["max_walking_minutes"] = int(walk_match.group(1))

    return flags


class PreferenceConstraintBuilder:
    """
    Builds PreferenceConstraint + MobilityConstraint from TravelerPreferences-like input.

    Usage:
        builder = PreferenceConstraintBuilder()
        pref_constraint, mobility_constraint, violations = builder.build(
            dietary=["vegan"],
            interests=["heritage", "food"],
            pace="moderate",
            seat_class="economy",
            mobility_notes="Wheelchair accessible hotels only",
        )
    """

    def build(
        self,
        dietary: list[str],
        interests: list[str],
        pace: str,
        seat_class: Optional[str] = None,
        mobility_notes: Optional[str] = None,
    ) -> tuple[PreferenceConstraint, MobilityConstraint, list[ConstraintViolation]]:
        """
        Build both preference and mobility constraints.

        Args:
            dietary:        List of dietary restriction strings.
            interests:      List of travel interest strings.
            pace:           "relaxed" | "moderate" | "packed"
            seat_class:     Optional seat/cabin class preference.
            mobility_notes: Free-text accessibility requirements.

        Returns:
            (PreferenceConstraint, MobilityConstraint, list[ConstraintViolation])
        """
        violations: list[ConstraintViolation] = []
        diet_set = frozenset(d.lower() for d in dietary)

        # WARNING: contradictory dietary preferences
        for pair in _INCOMPATIBLE_DIETARY_PAIRS:
            if pair.issubset(diet_set):
                values = " + ".join(sorted(pair))
                violations.append(ConstraintViolation(
                    constraint_type="PreferenceConstraint",
                    field="dietary_restrictions",
                    message=(
                        f"Contradictory dietary preferences: {values}. "
                        "These cannot both apply — no restaurants will match."
                    ),
                    severity=ConstraintSeverity.WARNING,
                    value=list(pair),
                ))

        # INFO: empty interests (AI uses generic ranking)
        if not interests:
            violations.append(ConstraintViolation(
                constraint_type="PreferenceConstraint",
                field="interests",
                message=(
                    "No travel interests specified. "
                    "The itinerary engine will use generic popularity ranking."
                ),
                severity=ConstraintSeverity.INFO,
                value=[],
            ))

        # WARNING: unrecognised pace value
        valid_paces = {"relaxed", "moderate", "packed"}
        if pace not in valid_paces:
            violations.append(ConstraintViolation(
                constraint_type="PreferenceConstraint",
                field="pace",
                message=(
                    f"Unknown pace value '{pace}'. "
                    f"Valid values: {sorted(valid_paces)}. Defaulting to 'moderate'."
                ),
                severity=ConstraintSeverity.WARNING,
                value=pace,
                expected=sorted(valid_paces),
            ))
            pace = "moderate"

        # ----------------------------------------------------------------
        # Mobility parsing
        # ----------------------------------------------------------------
        mobility_flags = _parse_mobility_notes(mobility_notes)

        # WARNING: mobility notes present but no structured flags extracted
        if mobility_notes and not any([
            mobility_flags["requires_wheelchair_access"],
            mobility_flags["requires_elevator"],
            mobility_flags["requires_ground_floor"],
            mobility_flags["avoids_stairs"],
            mobility_flags["max_walking_minutes"] is not None,
        ]):
            violations.append(ConstraintViolation(
                constraint_type="MobilityConstraint",
                field="notes",
                message=(
                    f"Mobility notes provided ('{mobility_notes[:60]}...') but no "
                    "structured accessibility flags could be extracted. "
                    "The notes are preserved but may not filter results automatically."
                ),
                severity=ConstraintSeverity.WARNING,
                value=mobility_notes,
            ))

        preference_constraint = PreferenceConstraint(
            dietary_restrictions=tuple(sorted(diet_set)),
            interests=tuple(interests),
            pace=pace,
            seat_class_preference=seat_class,
        )

        mobility_constraint = MobilityConstraint(
            requires_wheelchair_access=mobility_flags["requires_wheelchair_access"],
            requires_elevator=mobility_flags["requires_elevator"],
            requires_ground_floor=mobility_flags["requires_ground_floor"],
            avoids_stairs=mobility_flags["avoids_stairs"],
            max_walking_minutes=mobility_flags["max_walking_minutes"],
            notes=mobility_notes,
        )

        return preference_constraint, mobility_constraint, violations
