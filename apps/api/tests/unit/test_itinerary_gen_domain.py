"""
Tests for Phase 6D domain models.

Covers:
  - ActivityType enum
  - DayCosts dataclass (total property)
  - GeneratedActivity (construction, validators, frozen, summary)
  - GeneratedDay (construction, cost total property, ordering, frozen, summary)
  - GeneratedItinerary (grand_total_cost, num_days invariant, ordering, frozen, summary)
  - ItineraryGenerationLog (from_itinerary classmethod, fields)
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from services.ai.itinerary.domain import (
    ActivityType,
    DayCosts,
    GeneratedActivity,
    GeneratedDay,
    GeneratedItinerary,
    ItineraryGenerationLog,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_activity(
    *,
    sequence: int = 1,
    activity_type: ActivityType = ActivityType.ATTRACTION,
    title: str = "Taj Mahal",
    description: str = "Visit the iconic white marble mausoleum.",
    time: str | None = "09:00",
    duration_minutes: int | None = 120,
    location_name: str | None = "Agra",
    catalogue_ref: str | None = "taj_mahal",
) -> GeneratedActivity:
    return GeneratedActivity(
        sequence=sequence,
        activity_type=activity_type,
        title=title,
        description=description,
        time=time,
        duration_minutes=duration_minutes,
        location_name=location_name,
        catalogue_ref=catalogue_ref,
    )


def make_day(
    *,
    day_number: int = 1,
    date_: date = date(2026, 12, 1),
    title: str = "Arrival in Goa",
    theme: str = "arrival",
    intensity: str = "light",
    activities: tuple[GeneratedActivity, ...] | None = None,
    daily_cost_activities: Decimal = Decimal("500.00"),
    daily_cost_hotel: Decimal = Decimal("1000.00"),
    daily_cost_food: Decimal = Decimal("300.00"),
) -> GeneratedDay:
    if activities is None:
        activities = (
            make_activity(sequence=1, activity_type=ActivityType.TRANSPORT_ARRIVE),
            make_activity(sequence=2, activity_type=ActivityType.HOTEL_CHECKIN, title="Check in"),
        )
    return GeneratedDay(
        day_number=day_number,
        date=date_,
        title=title,
        theme=theme,
        intensity=intensity,
        activities=activities,
        daily_cost_activities=daily_cost_activities,
        daily_cost_hotel=daily_cost_hotel,
        daily_cost_food=daily_cost_food,
    )


def make_itinerary(
    *,
    num_days: int = 1,
    days: tuple[GeneratedDay, ...] | None = None,
    overall_confidence: float = 0.88,
    total_cost_activities: Decimal = Decimal("500.00"),
    total_cost_hotel: Decimal = Decimal("1000.00"),
    total_cost_food: Decimal = Decimal("300.00"),
    total_cost_transport: Decimal = Decimal("800.00"),
    total_cost_misc: Decimal = Decimal("200.00"),
) -> GeneratedItinerary:
    if days is None:
        days = tuple(
            make_day(day_number=i, date_=date(2026, 12, i))
            for i in range(1, num_days + 1)
        )
    return GeneratedItinerary(
        trip_id="trip-001",
        destination_city="Goa",
        origin_city="Mumbai",
        num_days=num_days,
        days=days,
        overall_confidence=overall_confidence,
        total_cost_activities=total_cost_activities,
        total_cost_hotel=total_cost_hotel,
        total_cost_food=total_cost_food,
        total_cost_transport=total_cost_transport,
        total_cost_misc=total_cost_misc,
    )


# ===========================================================================
# ActivityType enum
# ===========================================================================

class TestActivityType:
    def test_all_values_are_strings(self):
        for at in ActivityType:
            assert isinstance(at.value, str)

    def test_known_values(self):
        assert ActivityType.TRANSPORT_ARRIVE.value == "transport_arrive"
        assert ActivityType.HOTEL_CHECKIN.value == "hotel_checkin"
        assert ActivityType.ATTRACTION.value == "attraction"
        assert ActivityType.MEAL.value == "meal"
        assert ActivityType.FREE_TIME.value == "free_time"
        assert ActivityType.REST.value == "rest"
        assert ActivityType.TRANSPORT_DEPART.value == "transport_depart"
        assert ActivityType.HOTEL_CHECKOUT.value == "hotel_checkout"

    def test_coercion_by_value(self):
        assert ActivityType("attraction") == ActivityType.ATTRACTION

    def test_invalid_value_raises(self):
        with pytest.raises(ValueError):
            ActivityType("nonexistent")


# ===========================================================================
# DayCosts
# ===========================================================================

class TestDayCosts:
    def test_total_is_sum_of_three(self):
        dc = DayCosts(
            activities=Decimal("500"),
            hotel=Decimal("1000"),
            food=Decimal("300"),
        )
        assert dc.total == Decimal("1800")

    def test_total_with_zeros(self):
        dc = DayCosts(Decimal("0"), Decimal("0"), Decimal("0"))
        assert dc.total == Decimal("0")

    def test_frozen_cannot_mutate(self):
        dc = DayCosts(Decimal("100"), Decimal("200"), Decimal("300"))
        with pytest.raises((AttributeError, TypeError)):
            dc.activities = Decimal("999")  # type: ignore[misc]


# ===========================================================================
# GeneratedActivity
# ===========================================================================

class TestGeneratedActivity:
    def test_valid_construction(self):
        act = make_activity()
        assert act.sequence == 1
        assert act.activity_type == ActivityType.ATTRACTION
        assert act.cost == Decimal("0")

    def test_cost_is_always_zero_default(self):
        act = make_activity()
        assert act.cost == Decimal("0")

    def test_cost_cannot_be_negative(self):
        with pytest.raises(ValidationError, match="greater_than_equal|negative"):
            GeneratedActivity(
                sequence=1,
                activity_type=ActivityType.ATTRACTION,
                title="Test",
                description="Test description.",
                cost=Decimal("-1"),
            )

    def test_valid_time_format(self):
        act = make_activity(time="09:30")
        assert act.time == "09:30"

    def test_invalid_time_format_rejected(self):
        with pytest.raises(ValidationError):
            GeneratedActivity(
                sequence=1,
                activity_type=ActivityType.ATTRACTION,
                title="Test",
                description="Test description.",
                time="9:30",    # missing leading zero
            )

    def test_time_none_allowed(self):
        act = make_activity(time=None)
        assert act.time is None

    def test_title_too_long_rejected(self):
        with pytest.raises(ValidationError):
            GeneratedActivity(
                sequence=1,
                activity_type=ActivityType.ATTRACTION,
                title="x" * 201,
                description="Valid description.",
            )

    def test_description_too_long_rejected(self):
        with pytest.raises(ValidationError):
            GeneratedActivity(
                sequence=1,
                activity_type=ActivityType.ATTRACTION,
                title="Valid title",
                description="x" * 501,
            )

    def test_sequence_must_be_ge_1(self):
        with pytest.raises(ValidationError):
            GeneratedActivity(
                sequence=0,
                activity_type=ActivityType.MEAL,
                title="Lunch",
                description="Local lunch.",
            )

    def test_frozen_cannot_mutate(self):
        act = make_activity()
        with pytest.raises((ValidationError, TypeError)):
            act.title = "New title"  # type: ignore[misc]

    def test_catalogue_ref_optional(self):
        act = make_activity(catalogue_ref=None)
        assert act.catalogue_ref is None
        act2 = make_activity(catalogue_ref="taj_mahal")
        assert act2.catalogue_ref == "taj_mahal"

    def test_summary_format(self):
        act = make_activity(sequence=2, time="10:00", title="India Gate")
        summary = act.summary()
        assert "2" in summary
        assert "10:00" in summary
        assert "India Gate" in summary

    def test_summary_without_time(self):
        act = make_activity(sequence=1, time=None, title="Free time")
        summary = act.summary()
        assert "Free time" in summary


# ===========================================================================
# GeneratedDay
# ===========================================================================

class TestGeneratedDay:
    def test_valid_construction(self):
        day = make_day()
        assert day.day_number == 1
        assert day.theme == "arrival"
        assert len(day.activities) == 2

    def test_daily_cost_total_is_sum(self):
        day = make_day(
            daily_cost_activities=Decimal("500"),
            daily_cost_hotel=Decimal("1000"),
            daily_cost_food=Decimal("300"),
        )
        assert day.daily_cost_total == Decimal("1800")

    def test_daily_cost_total_zero(self):
        day = make_day(
            daily_cost_activities=Decimal("0"),
            daily_cost_hotel=Decimal("0"),
            daily_cost_food=Decimal("0"),
        )
        assert day.daily_cost_total == Decimal("0")

    def test_activities_must_be_sorted(self):
        act1 = make_activity(sequence=1)
        act3 = make_activity(sequence=3, title="Third")
        act2 = make_activity(sequence=2, title="Second")
        with pytest.raises(ValidationError, match="sequence"):
            GeneratedDay(
                day_number=1,
                date=date(2026, 12, 1),
                title="Test Day",
                theme="exploration",
                intensity="moderate",
                activities=(act1, act3, act2),   # out of order
            )

    def test_activities_in_order_accepted(self):
        act1 = make_activity(sequence=1)
        act2 = make_activity(sequence=2, title="Second")
        day = GeneratedDay(
            day_number=1,
            date=date(2026, 12, 1),
            title="Test Day",
            theme="exploration",
            intensity="moderate",
            activities=(act1, act2),
        )
        assert day.activities[0].sequence == 1
        assert day.activities[1].sequence == 2

    def test_frozen_cannot_mutate(self):
        day = make_day()
        with pytest.raises((ValidationError, TypeError)):
            day.title = "New title"  # type: ignore[misc]

    def test_summary_contains_key_info(self):
        day = make_day(day_number=2, title="Exploration Day")
        s = day.summary()
        assert "Day 2" in s
        assert "Exploration Day" in s

    def test_hotel_name_optional(self):
        day = make_day()
        assert day.hotel_name is None
        day2 = GeneratedDay(
            day_number=1,
            date=date(2026, 12, 1),
            title="Day with hotel",
            theme="arrival",
            intensity="light",
            hotel_name="Taj Fort Aguada",
        )
        assert day2.hotel_name == "Taj Fort Aguada"

    def test_empty_activities_allowed(self):
        """GeneratedDay allows empty activities (non-scheduled free day)."""
        day = GeneratedDay(
            day_number=1,
            date=date(2026, 12, 1),
            title="Free Day",
            theme="relaxation",
            intensity="light",
            activities=(),
        )
        assert len(day.activities) == 0


# ===========================================================================
# GeneratedItinerary
# ===========================================================================

class TestGeneratedItinerary:
    def test_valid_single_day(self):
        itin = make_itinerary(num_days=1)
        assert itin.num_days == 1
        assert len(itin.days) == 1

    def test_valid_five_days(self):
        itin = make_itinerary(num_days=5)
        assert itin.num_days == 5
        assert len(itin.days) == 5

    def test_grand_total_is_sum_of_five_categories(self):
        itin = make_itinerary(
            total_cost_activities=Decimal("500"),
            total_cost_hotel=Decimal("1000"),
            total_cost_food=Decimal("300"),
            total_cost_transport=Decimal("800"),
            total_cost_misc=Decimal("200"),
        )
        assert itin.grand_total_cost == Decimal("2800")

    def test_grand_total_zero(self):
        itin = make_itinerary(
            total_cost_activities=Decimal("0"),
            total_cost_hotel=Decimal("0"),
            total_cost_food=Decimal("0"),
            total_cost_transport=Decimal("0"),
            total_cost_misc=Decimal("0"),
        )
        assert itin.grand_total_cost == Decimal("0")

    def test_days_must_match_num_days(self):
        days = (make_day(day_number=1),)   # 1 day but num_days=3
        with pytest.raises(ValidationError, match="num_days"):
            GeneratedItinerary(
                destination_city="Goa",
                origin_city="Mumbai",
                num_days=3,
                days=days,
                overall_confidence=0.8,
            )

    def test_days_must_be_ordered(self):
        day1 = make_day(day_number=1, date_=date(2026, 12, 1))
        day3 = make_day(day_number=3, date_=date(2026, 12, 3), theme="exploration", intensity="moderate")
        day2 = make_day(day_number=2, date_=date(2026, 12, 2), theme="exploration", intensity="moderate")
        with pytest.raises(ValidationError, match="day_number"):
            GeneratedItinerary(
                destination_city="Goa",
                origin_city="Mumbai",
                num_days=3,
                days=(day1, day3, day2),   # out of order
                overall_confidence=0.8,
                total_cost_activities=Decimal("0"),
                total_cost_hotel=Decimal("0"),
                total_cost_food=Decimal("0"),
                total_cost_transport=Decimal("0"),
                total_cost_misc=Decimal("0"),
            )

    def test_is_complete(self):
        itin = make_itinerary(num_days=3)
        assert itin.is_complete is True

    def test_get_day_returns_correct_day(self):
        itin = make_itinerary(num_days=3)
        day2 = itin.get_day(2)
        assert day2 is not None
        assert day2.day_number == 2

    def test_get_day_returns_none_for_missing(self):
        itin = make_itinerary(num_days=1)
        assert itin.get_day(99) is None

    def test_itinerary_id_is_uuid(self):
        itin = make_itinerary()
        assert isinstance(itin.itinerary_id, UUID)

    def test_frozen_cannot_mutate(self):
        itin = make_itinerary()
        with pytest.raises((ValidationError, TypeError)):
            itin.destination_city = "Delhi"  # type: ignore[misc]

    def test_overall_confidence_bounds(self):
        with pytest.raises(ValidationError):
            make_itinerary(overall_confidence=1.5)
        with pytest.raises(ValidationError):
            make_itinerary(overall_confidence=-0.1)

    def test_summary_contains_key_info(self):
        itin = make_itinerary(num_days=3)
        s = itin.summary()
        assert "Goa" in s
        assert "3-day" in s

    def test_metadata_stored(self):
        itin = GeneratedItinerary(
            destination_city="Goa",
            origin_city="Mumbai",
            num_days=1,
            days=(make_day(),),
            overall_confidence=0.9,
            metadata={"prompt_name": "itinerary_gen", "plan_id": "abc"},
        )
        assert itin.metadata["prompt_name"] == "itinerary_gen"

    def test_planning_notes_optional(self):
        itin = make_itinerary()
        assert itin.planning_notes is None


# ===========================================================================
# ItineraryGenerationLog
# ===========================================================================

class TestItineraryGenerationLog:
    def test_from_itinerary_populates_fields(self):
        itin = make_itinerary()
        log = ItineraryGenerationLog.from_itinerary(
            itin,
            retry_count=1,
            llm_model="gpt-4o-mini",
            latency_ms=1200.5,
            prompt_tokens=800,
            completion_tokens=1500,
            prompt_version="itinerary_gen_v1",
        )
        assert log.itinerary_id == itin.itinerary_id
        assert log.trip_id == "trip-001"
        assert log.overall_confidence == itin.overall_confidence
        assert log.retry_count == 1
        assert log.llm_model == "gpt-4o-mini"
        assert log.latency_ms == pytest.approx(1200.5)
        assert log.prompt_tokens == 800
        assert log.completion_tokens == 1500
        assert log.prompt_version == "itinerary_gen_v1"

    def test_from_itinerary_defaults(self):
        itin = make_itinerary()
        log = ItineraryGenerationLog.from_itinerary(itin)
        assert log.retry_count == 0
        assert log.llm_model is None
        assert log.latency_ms is None
        assert log.prompt_tokens is None
        assert log.completion_tokens is None

    def test_log_id_is_uuid(self):
        itin = make_itinerary()
        log = ItineraryGenerationLog.from_itinerary(itin)
        assert isinstance(log.log_id, UUID)

    def test_log_is_frozen(self):
        itin = make_itinerary()
        log = ItineraryGenerationLog.from_itinerary(itin)
        with pytest.raises((ValidationError, TypeError)):
            log.retry_count = 99  # type: ignore[misc]

    def test_created_at_is_utc(self):
        itin = make_itinerary()
        log = ItineraryGenerationLog.from_itinerary(itin)
        assert log.created_at.tzinfo is not None
