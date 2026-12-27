"""
PlanningContext — Phase 6A / Phase 7B.5.

A unified, immutable bundle of all inputs required for AI-based itinerary
planning. PlanningContext is the single object passed to the AI orchestrator;
it aggregates trip identity, constraints, budget, transport, preferences,
and (Phase 7B.5) discovery results from AttractionDiscovery and HotelDiscovery.

Key design decisions:
  * Frozen dataclass — immutable after construction, safe to pass across layers.
  * `context_version` field — lets future code detect context schema changes.
  * `to_template_context()` — produces a flat dict suitable for Jinja2 rendering.
    All Decimal values are converted to str; dates are ISO strings.
  * Optional fields (budget_allocation, transport_recommendation,
    attraction_discovery_result, hotel_discovery_result) allow incremental
    construction — the context is still usable without a full planning pipeline.
  * Discovery result fields are typed `Any` to avoid circular imports, following
    the established pattern for budget_allocation and transport_recommendation.

Usage::

    ctx = PlanningContext(
        trip_id="trip-001",
        origin_city="Mumbai",
        destination_city="Goa",
        departure_date=date(2026, 12, 1),
        num_days=5,
        num_travelers=2,
        constraint_set=cs,
        budget_allocation=budget,
        transport_recommendation=transport,
        context_version="1.0",
    )
    jinja_vars = ctx.to_template_context()
"""

from __future__ import annotations

import types
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any, Optional

# Maximum number of ranked attractions exposed to Jinja2 templates.
# Agreed cap: 10 — covers trip_analysis, day_strategy, and itinerary_gen.
# Templates that need fewer can use Jinja2 slice syntax: {{ top_attractions[:8] }}.
_TOP_ATTRACTIONS_CAP: int = 10

@dataclass(frozen=True)
class PlanningContext:
    """
    Immutable planning input bundle consumed by the AI orchestrator.

    Fields
    ------
    trip_id
        Unique identifier for the trip (may be None for anonymous planning).
    origin_city
        Departure city name.
    destination_city
        Destination city name.
    departure_date
        First day of travel.
    num_days
        Total length of the trip in days.
    num_travelers
        Number of people traveling.
    constraint_set
        Fully built ConstraintSet (from Phase 5C). Required.
    context_version
        Schema version of this context object. Increment when fields change.
        Used by orchestrators to detect stale contexts.
    budget_allocation
        Optional BudgetAllocation from Phase 5B.
    transport_recommendation
        Optional TransportRecommendation from Phase 5A.
    attraction_discovery_result
        Optional DiscoveryResult from Phase 7A AttractionDiscoveryService.
        When present, `to_template_context()` exposes `top_attractions` and
        `must_see_attractions` for prompt injection.
    hotel_discovery_result
        Optional HotelDiscoveryResult from Phase 7B HotelDiscoveryService.
        When present, `to_template_context()` exposes `recommended_hotels` and
        `selected_hotel_zone` for prompt injection.
    metadata
        Arbitrary key/value pairs for caller-specific annotations.
    """

    trip_id: Optional[str]
    origin_city: str
    destination_city: str
    departure_date: date
    num_days: int
    num_travelers: int
    constraint_set: Any          # ConstraintSet — typed loosely to avoid circular import
    context_version: str = "1.0"
    budget_allocation: Any = None        # BudgetAllocation | None
    transport_recommendation: Any = None  # TransportRecommendation | None
    attraction_discovery_result: Any = None  # DiscoveryResult | None  (Phase 7B.5)
    hotel_discovery_result: Any = None       # HotelDiscoveryResult | None  (Phase 7B.5)
    metadata: dict = field(default_factory=dict, compare=False, hash=False)

    def __post_init__(self) -> None:
        if self.num_days < 1:
            raise ValueError(f"num_days must be ≥ 1; got {self.num_days}.")
        if self.num_travelers < 1:
            raise ValueError(f"num_travelers must be ≥ 1; got {self.num_travelers}.")
        if not self.origin_city.strip():
            raise ValueError("origin_city cannot be blank.")
        if not self.destination_city.strip():
            raise ValueError("destination_city cannot be blank.")
        # Coerce metadata to a read-only mapping so the frozen guarantee is complete.
        # The field type annotation stays dict for constructor ergonomics, but the
        # stored value is a MappingProxyType that rejects any mutation attempt.
        object.__setattr__(self, "metadata", types.MappingProxyType(self.metadata))

    # ------------------------------------------------------------------
    # Template context (Jinja2 rendering)
    # ------------------------------------------------------------------

    def to_template_context(self) -> dict[str, Any]:
        """
        Produce a flat dictionary suitable for Jinja2 prompt rendering.

        Converts:
          - Decimal → str (2 decimal places)
          - date    → ISO format string ("YYYY-MM-DD")
          - None    → empty string (so templates don't crash on absent fields)

        Returns
        -------
        dict[str, Any]
            Flat dict of all template variables.
        """
        ctx: dict[str, Any] = {
            # Trip identity
            "trip_id": self.trip_id or "",
            "origin_city": self.origin_city,
            "destination_city": self.destination_city,
            "route": self.metadata.get("route", []),
            "departure_date": self.departure_date.isoformat(),
            "num_days": self.num_days,
            "num_travelers": self.num_travelers,
            "context_version": self.context_version,
            # Derived summaries
            "destination_summary": self.destination_summary,
            "budget_summary": self.budget_summary,
            "transport_summary": self.transport_summary,
        }

        # Constraint-set fields (always present)
        cs = self.constraint_set
        ctx.update(self._extract_constraint_context(cs))

        # Budget fields (optional)
        if self.budget_allocation is not None:
            ctx.update(self._extract_budget_context(self.budget_allocation))
        else:
            ctx.update({
                "budget_per_day": "",
                "total_budget": "",
                "strategy_name": "",
            })

        # Transport fields (optional)
        if self.transport_recommendation is not None:
            ctx.update(self._extract_transport_context(self.transport_recommendation))
        else:
            ctx.update({
                "selected_mode": "",
                "transport_feasible": False,
            })

        # Attraction discovery fields (optional — Phase 7B.5)
        if self.attraction_discovery_result is not None:
            ctx.update(self._extract_attraction_context(self.attraction_discovery_result))
        else:
            ctx.update({
                "top_attractions": [],
                "must_see_attractions": [],
            })

        # Hotel discovery fields (optional — Phase 7B.5)
        if self.hotel_discovery_result is not None:
            ctx.update(self._extract_hotel_context(self.hotel_discovery_result))
        else:
            ctx.update({
                "recommended_hotels": [],
                "selected_hotel_zone": "",
                "selected_hotel": {},
            })

        return ctx

    # ------------------------------------------------------------------
    # Summary properties
    # ------------------------------------------------------------------

    @property
    def destination_summary(self) -> str:
        """
        One-line trip identity string.
        Example: "Mumbai → Goa, 5 days, 2 travelers"
        """
        return (
            f"{self.origin_city} → {self.destination_city}, "
            f"{self.num_days} day{'s' if self.num_days != 1 else ''}, "
            f"{self.num_travelers} traveler{'s' if self.num_travelers != 1 else ''}"
        )

    @property
    def budget_summary(self) -> str:
        """
        Human-readable budget summary.
        Falls back to constraint-set budget when allocation is absent.
        """
        cs = self.constraint_set
        budget = cs.budget_constraint
        total = _decimal_str(budget.total_budget)
        return f"₹{total} total ({budget.currency})"

    @property
    def transport_summary(self) -> str:
        """
        Human-readable transport summary.
        Falls back to constraint allowed_modes when recommendation is absent.
        """
        if self.transport_recommendation is not None:
            tr = self.transport_recommendation
            mode = getattr(tr, "selected_mode", None) or ""
            feasible = getattr(tr, "is_feasible", True)
            status = "feasible" if feasible else "infeasible"
            return f"{mode} ({status})" if mode else status
        cs = self.constraint_set
        modes = getattr(cs.travel_constraint, "allowed_modes", ())
        return ", ".join(modes) if modes else "no modes configured"

    # ------------------------------------------------------------------
    # Private extraction helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _extract_constraint_context(cs: Any) -> dict[str, Any]:
        """Extract a flat context dict from a ConstraintSet."""
        pref = cs.preference_constraint
        mob = cs.mobility_constraint
        travel = cs.travel_constraint
        budget = cs.budget_constraint

        dietary: tuple = getattr(pref, "dietary_restrictions", ())
        interests: tuple = getattr(pref, "interests", ())
        pace: str = getattr(pref, "pace", "moderate")
        allowed_modes: tuple = getattr(travel, "allowed_modes", ())
        preferred_modes: tuple = getattr(travel, "preferred_modes", ())
        direct_only: bool = getattr(travel, "direct_only", False)
        wheelchair: bool = getattr(mob, "requires_wheelchair_access", False)
        max_walk: int | None = getattr(mob, "max_walking_minutes", None)

        return {
            "dietary_restrictions": list(dietary),
            "interests": list(interests),
            "pace": pace,
            "allowed_modes": list(allowed_modes),
            "preferred_modes": list(preferred_modes),
            "direct_only": direct_only,
            "requires_wheelchair_access": wheelchair,
            "max_walking_minutes": max_walk if max_walk is not None else "",
            "mobility_notes": getattr(mob, "notes", "") or "",
            "accommodation_style": getattr(cs.accommodation_constraint, "style", ""),
            "is_valid_constraints": cs.is_valid,
            "violation_count": cs.violation_count,
        }

    @staticmethod
    def _extract_budget_context(ba: Any) -> dict[str, Any]:
        """Extract a flat context dict from a BudgetAllocation."""
        total = getattr(ba, "total_budget", None)
        strategy = getattr(ba, "strategy_name", "")
        daily = None

        # Try to get per-person-per-day estimate
        try:
            from services.budget.domain import BudgetCategory
            daily_amount = ba.daily_amount(BudgetCategory.FOOD)
            if daily_amount is not None:
                daily = _decimal_str(daily_amount)
        except Exception:
            pass

        return {
            "total_budget": _decimal_str(total) if total is not None else "",
            "strategy_name": strategy,
            "budget_per_day": daily or "",
            "is_feasible_budget": getattr(ba, "is_feasible", True),
        }

    @staticmethod
    def _extract_transport_context(tr: Any) -> dict[str, Any]:
        """Extract a flat context dict from a TransportRecommendation.

        Extraction is fully defensive: no AttributeError can propagate regardless
        of how the transport object is structured.

        Priority for selected_mode:
          1. Direct ``selected_mode`` attribute on the recommendation object.
          2. ``selected.route.legs[0].mode`` traversal (Phase 5A ScoredRoute).
          3. Empty string fallback.
        """
        # Prefer a direct selected_mode attribute (e.g. set by transport_summary stub)
        direct_mode = getattr(tr, "selected_mode", None)
        if direct_mode is not None:
            return {
                "selected_mode": str(direct_mode),
                "transport_feasible": getattr(tr, "is_feasible", True),
                "has_fallback": getattr(tr, "has_fallback", False),
            }

        # Fall back to selected.route.legs traversal
        selected = getattr(tr, "selected", None)
        mode = ""
        if selected is not None:
            route = getattr(selected, "route", None)
            if route is not None:
                legs = getattr(route, "legs", [])
                if legs:
                    mode = getattr(legs[0], "mode", "") or ""

        return {
            "selected_mode": mode,
            "transport_feasible": getattr(tr, "is_feasible", True),
            "has_fallback": getattr(tr, "has_fallback", False),
        }

    @staticmethod
    def _extract_attraction_context(discovery: Any) -> dict[str, Any]:
        """
        Extract flat template keys from a DiscoveryResult (Phase 7A).

        Exposes:
          top_attractions      — list of dicts for the top N ranked attractions.
                                 Capped at _TOP_ATTRACTIONS_CAP (15).
          must_see_attractions — subset of top_attractions where is_must_see=True.

        Fully defensive: uses getattr throughout — safe against any object shape.
        """
        ranked = getattr(discovery, "ranked_attractions", ()) or ()
        top = list(ranked)[:_TOP_ATTRACTIONS_CAP]

        top_list: list[dict[str, Any]] = []
        for sa in top:
            attraction = getattr(sa, "attraction", None) or sa
            category = getattr(attraction, "category", None)
            category_val = (
                getattr(category, "value", str(category))
                if category is not None else ""
            )
            top_list.append({
                "name":            getattr(attraction, "name", ""),
                "category":        category_val,
                "is_must_see":     getattr(attraction, "is_must_see", False),
                "rating":          getattr(attraction, "rating", None),
                "best_time_of_day": getattr(attraction, "best_time_of_day", None),
                "description":     getattr(attraction, "description", ""),
                "rank":            getattr(sa, "rank", 0),
            })

        must_see = [
            {
                "name":        item["name"],
                "category":    item["category"],
                "description": item["description"],
            }
            for item in top_list
            if item["is_must_see"]
        ]

        return {
            "top_attractions":      top_list,
            "must_see_attractions": must_see,
        }

    @staticmethod
    def _extract_hotel_context(discovery: Any) -> dict[str, Any]:
        """
        Extract flat template keys from a HotelDiscoveryResult (Phase 7B).

        Exposes:
          recommended_hotels  — list of dicts for all ranked hotels.
                                Amenities (frozenset) are excluded.
          selected_hotel_zone — zone string of the top-ranked hotel, or "".
          selected_hotel      — prompt-safe primitive dict for the rank-1 hotel,
                                containing only JSON-serialisable primitives.
                                {} when no hotels are available.

        Fully defensive: uses getattr throughout — safe against any object shape.
        """
        ranked = getattr(discovery, "ranked_hotels", ()) or ()

        hotel_list: list[dict[str, Any]] = []
        for rh in ranked:
            hotel = getattr(rh, "hotel", None) or rh
            style = getattr(hotel, "style", None)
            style_val = (
                getattr(style, "value", str(style))
                if style is not None else ""
            )
            hotel_list.append({
                "name":            getattr(hotel, "name", ""),
                "style":           style_val,
                "zone":            getattr(hotel, "zone", ""),
                "rating":          getattr(hotel, "rating", None),
                "price_per_night": getattr(hotel, "average_price_per_night", 0.0),
                "rank":            getattr(rh, "rank", 0),
                "is_recommended":  getattr(hotel, "is_recommended", False),
            })

        # selected_hotel_zone and selected_hotel — derived from the top-ranked hotel
        top_hotel = getattr(discovery, "top_hotel", None)
        selected_zone = ""
        selected_hotel: dict[str, Any] = {}
        if top_hotel is not None:
            top_h = getattr(top_hotel, "hotel", top_hotel)
            selected_zone = getattr(top_h, "zone", "") or ""
            style = getattr(top_h, "style", None)
            style_val = (
                getattr(style, "value", str(style))
                if style is not None else ""
            )
            selected_hotel = {
                "name":            getattr(top_h, "name", ""),
                "style":           style_val,
                "zone":            selected_zone,
                "rating":          getattr(top_h, "rating", None),
                "price_per_night": getattr(top_h, "average_price_per_night", 0.0),
                "rank":            getattr(top_hotel, "rank", 1),
                "is_recommended":  getattr(top_h, "is_recommended", False),
            }

        return {
            "recommended_hotels":  hotel_list,
            "selected_hotel_zone": selected_zone,
            "selected_hotel":      selected_hotel,
        }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _decimal_str(value: Any) -> str:
    """Convert a Decimal or numeric value to a 2-decimal string."""
    if value is None:
        return ""
    try:
        return f"{Decimal(str(value)):.2f}"
    except Exception:
        return str(value)
