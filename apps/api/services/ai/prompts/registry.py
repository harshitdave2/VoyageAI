"""
PromptRegistry — Phase 6A.

A versioned, non-singleton registry for PromptDefinitions.

Each registry instance is independent — no global state. Callers create
a registry, register prompts, and pass it to components that need it.
A default pre-populated registry is provided via `create_default_registry()`.

Design:
  * PromptDefinition is a dataclass holding all metadata about a prompt.
  * PromptRegistry stores definitions keyed by (name, version_string).
  * get(name) without version returns the highest registered version.
  * get(name, version) returns exact match or raises PromptNotFoundError.
  * register() raises DuplicatePromptError if (name, version) already exists.

This module also defines the three default prompts and their required keys.
No prompt strings live here — only metadata and template file names.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from services.ai.prompts.version import PromptVersion


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

class PromptNotFoundError(Exception):
    """Raised when a prompt name (optionally with version) is not registered."""

    def __init__(self, name: str, version: str | None = None) -> None:
        self.name = name
        self.version = version
        version_part = f" version {version!r}" if version else ""
        super().__init__(f"Prompt {name!r}{version_part} is not registered.")


class DuplicatePromptError(Exception):
    """Raised when the same (name, version) pair is registered twice."""

    def __init__(self, name: str, version: str) -> None:
        self.name = name
        self.version = version
        super().__init__(
            f"Prompt {name!r} version {version!r} is already registered. "
            "Use a different version string or deregister first."
        )


# ---------------------------------------------------------------------------
# PromptDefinition
# ---------------------------------------------------------------------------

@dataclass
class PromptDefinition:
    """
    Complete metadata record for a versioned prompt.

    Attributes
    ----------
    name
        Unique logical name (e.g., "trip_analysis").
    version
        Semantic version of this definition.
    template_file
        Filename of the Jinja2 template (relative to templates dir).
    description
        Human-readable purpose of this prompt.
    required_context_keys
        Keys that MUST be present in the Jinja2 render context.
    schema_class
        Optional Pydantic model class for structured output validation.
        None = the prompt produces plain text.
    tags
        Free-form labels for filtering / discovery.
    """
    name: str
    version: PromptVersion
    template_file: str
    description: str
    required_context_keys: list[str]
    schema_class: Optional[type] = None
    tags: list[str] = field(default_factory=list)

    @property
    def version_string(self) -> str:
        return str(self.version)

    def __repr__(self) -> str:
        return (
            f"PromptDefinition(name={self.name!r}, "
            f"version={self.version_string!r}, "
            f"template={self.template_file!r})"
        )


# ---------------------------------------------------------------------------
# PromptRegistry
# ---------------------------------------------------------------------------

class PromptRegistry:
    """
    Non-singleton, instance-based registry for PromptDefinitions.

    Each instance is independent — no shared global state.
    Create a registry, register your prompts, inject where needed.

    Example::

        registry = PromptRegistry()
        registry.register(
            PromptDefinition(
                name="trip_analysis",
                version=PromptVersion(1, 0, 0),
                template_file="trip_analysis.j2",
                description="Analyze trip feasibility.",
                required_context_keys=["origin_city", "destination_city"],
            )
        )
        defn = registry.get("trip_analysis")
        defn = registry.get("trip_analysis", version="1.0.0")
    """

    def __init__(self) -> None:
        # Key: (name, version_string)
        self._store: dict[tuple[str, str], PromptDefinition] = {}

    # ------------------------------------------------------------------
    # Write operations
    # ------------------------------------------------------------------

    def register(self, definition: PromptDefinition) -> None:
        """
        Register a PromptDefinition.

        Raises DuplicatePromptError if (name, version) already registered.
        """
        key = (definition.name, definition.version_string)
        if key in self._store:
            raise DuplicatePromptError(definition.name, definition.version_string)
        self._store[key] = definition

    def deregister(self, name: str, version: str) -> None:
        """
        Remove a registered prompt.

        Raises PromptNotFoundError if not registered.
        """
        key = (name, version)
        if key not in self._store:
            raise PromptNotFoundError(name, version)
        del self._store[key]

    # ------------------------------------------------------------------
    # Read operations
    # ------------------------------------------------------------------

    def get(
        self,
        name: str,
        version: str | None = None,
    ) -> PromptDefinition:
        """
        Look up a PromptDefinition.

        Parameters
        ----------
        name
            Logical prompt name.
        version
            Exact version string (e.g., "1.0.0"). If None, returns the
            highest registered version for this name.

        Raises PromptNotFoundError if no matching definition exists.
        """
        if version is not None:
            key = (name, version)
            if key not in self._store:
                raise PromptNotFoundError(name, version)
            return self._store[key]

        # Return latest version
        candidates = [v for (n, _), v in self._store.items() if n == name]
        if not candidates:
            raise PromptNotFoundError(name)
        return max(candidates, key=lambda d: d.version)

    def has_prompt(self, name: str, version: str | None = None) -> bool:
        """True if the named prompt (optionally at exact version) is registered."""
        try:
            self.get(name, version)
            return True
        except PromptNotFoundError:
            return False

    def latest_version(self, name: str) -> PromptVersion:
        """
        Return the PromptVersion of the highest registered version.

        Raises PromptNotFoundError if `name` is not registered at all.
        """
        return self.get(name).version

    def list_prompts(self) -> list[PromptDefinition]:
        """Return all registered definitions, sorted by (name, version)."""
        return sorted(
            self._store.values(),
            key=lambda d: (d.name, d.version),
        )

    def list_versions(self, name: str) -> list[PromptVersion]:
        """
        Return all registered versions for `name`, sorted ascending.

        Returns an empty list (not an error) if no versions are registered.
        """
        return sorted(
            d.version
            for (n, _), d in self._store.items()
            if n == name
        )

    @property
    def prompt_count(self) -> int:
        """Total number of registered (name, version) pairs."""
        return len(self._store)


# ---------------------------------------------------------------------------
# Default registry factory
# ---------------------------------------------------------------------------

def create_default_registry() -> PromptRegistry:
    """
    Build a PromptRegistry pre-populated with the three default prompts.

    Returns a new, independent instance each time — not a singleton.
    Callers may register additional prompts on the returned instance.
    """
    registry = PromptRegistry()

    registry.register(PromptDefinition(
        name="trip_analysis",
        version=PromptVersion(1, 0, 0),
        template_file="trip_analysis.j2",
        description=(
            "Analyze trip feasibility, identify destination highlights, "
            "and assess budget and transport alignment."
        ),
        required_context_keys=[
            "origin_city",
            "destination_city",
            "num_days",
            "num_travelers",
            "departure_date",
            "budget_summary",
            "transport_summary",
            "dietary_restrictions",
            "pace",
            "interests",
        ],
        tags=["planning", "analysis"],
    ))

    # Phase 6B: v1.1.0 — full 7-decision strategic prompt with schema validation
    from schemas.analysis import TripAnalysisResponse  # noqa: PLC0415
    registry.register(PromptDefinition(
        name="trip_analysis",
        version=PromptVersion(1, 1, 0),
        template_file="trip_analysis_v1.j2",
        description=(
            "Strategic trip analysis: determine trip_style, activity_density, "
            "pacing, hotel_zone_strategy, transport_strategy, food_strategy, "
            "and priority_categories. Returns structured TripAnalysisResponse."
        ),
        required_context_keys=[
            "origin_city",
            "destination_city",
            "num_days",
            "num_travelers",
            "departure_date",
            "budget_summary",
            "transport_summary",
            "dietary_restrictions",
            "pace",
            "interests",
            "accommodation_style",
            "requires_wheelchair_access",
            "direct_only",
            "violation_count",
            "is_valid_constraints",
        ],
        schema_class=TripAnalysisResponse,
        tags=["planning", "analysis", "structured", "v1"],
    ))

    registry.register(PromptDefinition(
        name="day_strategy",
        version=PromptVersion(1, 0, 0),
        template_file="day_strategy.j2",
        description=(
            "Plan a single day's activity strategy: timing blocks, "
            "activity types, meal considerations, and pacing."
        ),
        required_context_keys=[
            "destination_city",
            "day_number",
            "total_days",
            "activities_per_day",
            "pace",
            "interests",
            "budget_per_day",
            "dietary_restrictions",
        ],
        tags=["planning", "day"],
    ))

    # Phase 6C: v1.1.0 — full multi-day strategic prompt (single LLM call)
    from schemas.day_strategy import DayStrategyResponse  # noqa: PLC0415
    registry.register(PromptDefinition(
        name="day_strategy",
        version=PromptVersion(1, 1, 0),
        template_file="day_strategy_v1.j2",
        description=(
            "Multi-day strategic day planning: determine theme, intensity, "
            "focus_categories, and budget_weight for every day of the trip "
            "in a single LLM call. Budget amounts are computed by the backend "
            "from budget_weight values. Returns structured DayStrategyResponse."
        ),
        required_context_keys=[
            # Trip identity
            "origin_city",
            "destination_city",
            "num_days",
            "num_travelers",
            "departure_date",
            "pace",
            "interests",
            "dietary_restrictions",
            "accommodation_style",
            # Trip analysis decisions (from Phase 6B)
            "trip_style",
            "activity_density",
            "activity_density_reason",
            "pacing",
            "pacing_reason",
            "priority_categories",
            "hotel_zone_strategy",
            "transport_strategy",
            "food_strategy",
            "analysis_confidence",
            # Budget context (reference only — LLM provides weights, not amounts)
            "activities_total",
            "activities_daily_avg",
            # Constraints
            "requires_wheelchair_access",
            "direct_only",
        ],
        schema_class=DayStrategyResponse,
        tags=["planning", "day", "structured", "v1", "multi-day"],
    ))

    registry.register(PromptDefinition(
        name="narration",
        version=PromptVersion(1, 0, 0),
        template_file="narration.j2",
        description=(
            "Narrate a day plan in natural, engaging language "
            "for display to the traveler."
        ),
        required_context_keys=[
            "destination_city",
            "day_number",
            "activities",
            "pace",
            "tone",
        ],
        tags=["narration", "output"],
    ))

    # Phase 6D: v1.1.0 — full day-by-day itinerary generation (single LLM call)
    from schemas.itinerary_gen import ItineraryLLMResponse  # noqa: PLC0415
    registry.register(PromptDefinition(
        name="itinerary_gen",
        version=PromptVersion(1, 1, 0),
        template_file="itinerary_gen_v1.j2",
        description=(
            "Full day-by-day itinerary generation: activity timelines, hotel zones, "
            "meal summaries, and day titles for an entire trip in a single LLM call. "
            "All costs are computed by the backend from BudgetAllocation and TripDayPlan. "
            "The LLM produces no cost values."
        ),
        required_context_keys=[
            # Trip identity
            "destination_city",
            "origin_city",
            "num_days",
            "num_travelers",
            "departure_date",
            # Trip analysis decisions (from Phase 6B)
            "trip_style",
            "pacing",
            "priority_categories",
            "hotel_zone_strategy",
            "transport_strategy",
            "food_strategy",
            # User preferences
            "dietary_restrictions",
            "interests",
            "requires_wheelchair_access",
            # Per-day strategy list (from Phase 6C)
            "day_plans",
        ],
        schema_class=ItineraryLLMResponse,
        tags=["planning", "itinerary", "structured", "v1", "multi-day"],
    ))

    return registry
