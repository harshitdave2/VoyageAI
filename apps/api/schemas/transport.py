"""
Transport domain schemas.

Models the full lifecycle of transport option resolution:
  SeatClassOption   — a specific class on a specific service
  TransportOption   — a single travel service (train / flight / bus)
  TransportDecision — the AI-selected option with justification
  TransportLeg      — a persisted segment in trip_transport_legs

Provider abstraction:
  Each mode (train / flight / bus) has different booking-code formats.
  The `provider_type` discriminator is stored separately from `mode` so
  the Transport Service can route to the correct adapter without
  parsing the `provider_code` string format.
  (This resolves the Phase 1 schema gap identified in the DB review.)
"""

from datetime import time
from decimal import Decimal
from typing import Annotated, Optional
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from schemas.base import APIBaseModel, MoneyAmount, PositiveMoney
from schemas.enums import AvailabilityIndicator, SeatClass, TransportMode


class SeatClassOption(APIBaseModel):
    """A single seat class available on a transport service."""

    name: SeatClass
    display_name: str = Field(description="Human-readable label, e.g. '3rd AC (3A)'.")
    cost_per_person: PositiveMoney
    availability: AvailabilityIndicator = AvailabilityIndicator.UNKNOWN

    @field_validator("display_name", mode="before")
    @classmethod
    def default_display_name(cls, v: Optional[str], info) -> str:
        if not v and "name" in (info.data or {}):
            return str(info.data["name"])
        return v or ""


class TransportOption(APIBaseModel):
    """
    A single transport service that can fulfil an origin → destination leg.

    `option_id` is a deterministic hash of (mode, provider_code, departure_time)
    so clients can deduplicate identical options across API calls.
    """

    option_id: str = Field(
        description="Stable identifier for deduplication. Not a DB primary key."
    )
    mode: TransportMode
    provider_name: str = Field(
        description="Human-readable service name, e.g. 'Rajdhani Express 12951'."
    )
    provider_code: str = Field(
        description="Mode-specific code: train number, flight number, bus service code."
    )
    provider_type: str = Field(
        description=(
            "Adapter routing key. Determines which provider client is called. "
            "Examples: 'irctc', 'indigo', 'redbus', 'static_dataset'."
        )
    )
    origin: str
    destination: str
    departure_time: time
    arrival_time: time
    duration_minutes: Annotated[int, Field(ge=1, description="Total journey time in minutes.")]
    is_overnight: bool = Field(
        description="True if the service crosses midnight. Affects hotel-night calculation."
    )
    seat_classes: list[SeatClassOption] = Field(
        min_length=1,
        description="All available seat classes for this service. Never empty.",
    )
    booking_url: Optional[str] = Field(
        default=None,
        description="Deep link to the provider booking page. None if unavailable.",
    )
    notes: Optional[str] = None

    @model_validator(mode="after")
    def validate_times(self) -> "TransportOption":
        """
        Overnight journeys are allowed to have arrival_time < departure_time
        (e.g. depart 23:00, arrive 06:00 next day). The is_overnight flag
        disambiguates this case.
        """
        if not self.is_overnight and self.arrival_time <= self.departure_time:
            raise ValueError(
                "arrival_time must be after departure_time for non-overnight journeys. "
                "Set is_overnight=True for services crossing midnight."
            )
        return self

    @property
    def cheapest_class(self) -> SeatClassOption:
        return min(self.seat_classes, key=lambda s: s.cost_per_person)

    @property
    def most_comfortable_class(self) -> SeatClassOption:
        return max(self.seat_classes, key=lambda s: s.cost_per_person)


class TransportDecision(APIBaseModel):
    """
    The AI-selected transport option with the chosen seat class.

    Produced by the AI Orchestrator's first LLM call (transport reasoning).
    Stored in itineraries.day_plans[0].transport and in trip_transport_legs.
    """

    selected_option: TransportOption
    selected_seat_class: SeatClassOption
    cost_per_person: PositiveMoney
    total_cost: PositiveMoney = Field(
        description="cost_per_person × num_travelers. Computed by the service layer."
    )
    reason: str = Field(
        description="AI-generated explanation of why this option was chosen.",
        min_length=10,
    )
    alternatives: list[TransportOption] = Field(
        default_factory=list,
        description="Other viable options shown to the user for comparison.",
    )

    @model_validator(mode="after")
    def seat_class_must_be_in_selected_option(self) -> "TransportDecision":
        valid_classes = {sc.name for sc in self.selected_option.seat_classes}
        if self.selected_seat_class.name not in valid_classes:
            raise ValueError(
                f"selected_seat_class '{self.selected_seat_class.name}' is not "
                f"available on '{self.selected_option.provider_name}'. "
                f"Available: {valid_classes}"
            )
        return self
