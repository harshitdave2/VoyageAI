"""
Tests for BaseTransportScorer and TransportScorer.

Pure unit tests — no I/O, no database, no network.
All routes built as plain TransportRoute dataclass instances.
"""

from __future__ import annotations

from datetime import date, time
from decimal import Decimal

import pytest

from services.transport.domain import ArrivalWindow, DepartureWindow, TransportLeg, TransportRoute
from services.transport.scorer import (
    WEIGHTS,
    BaseTransportScorer,
    ScoredRoute,
    TransportScorer,
)


# ---------------------------------------------------------------------------
# Route factory
# ---------------------------------------------------------------------------

def make_leg(
    *,
    origin: str = "Delhi",
    destination: str = "Mumbai",
    mode: str = "train",
    departure_time: time = time(6, 0),
    arrival_time: time = time(22, 0),
    duration_minutes: int = 960,
    price: Decimal = Decimal("2000"),
) -> TransportLeg:
    return TransportLeg(
        origin=origin,
        destination=destination,
        mode=mode,
        departure_time=departure_time,
        arrival_time=arrival_time,
        duration_minutes=duration_minutes,
        operator="Indian Railways",
        service_number="12951",
        vehicle_class="3A",
        price=price,
    )


def make_route(
    *,
    route_id: str = "seed:train_DEL_MUM_001",
    origin: str = "Delhi",
    destination: str = "Mumbai",
    mode: str = "train",
    total_price: Decimal = Decimal("2000"),
    total_duration_minutes: int = 960,
    departure_time: time = time(6, 0),
    arrival_time: time = time(22, 0),
    comfort_score: float = 0.75,
    is_direct: bool = True,
    availability: str = "available",
    num_extra_legs: int = 0,
) -> TransportRoute:
    legs = [make_leg(
        origin=origin,
        destination=destination,
        departure_time=departure_time,
        arrival_time=arrival_time,
        duration_minutes=total_duration_minutes,
        price=total_price,
    )]
    for i in range(num_extra_legs):
        legs.append(make_leg())
    return TransportRoute(
        route_id=route_id,
        origin=origin,
        destination=destination,
        mode=mode,
        legs=legs,
        total_price=total_price,
        total_duration_minutes=total_duration_minutes,
        departure_time=departure_time,
        arrival_time=arrival_time,
        comfort_score=comfort_score,
        provider_name="seed",
        operator="Indian Railways",
        service_name="Rajdhani Express",
        service_number="12951",
        vehicle_class="3A",
        is_direct=is_direct,
        availability=availability,
    )


# ---------------------------------------------------------------------------
# WEIGHTS tests
# ---------------------------------------------------------------------------

class TestWeights:
    def test_weights_sum_to_one(self):
        assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9

    def test_all_weights_positive(self):
        for k, v in WEIGHTS.items():
            assert v > 0, f"Weight '{k}' must be > 0"

    def test_expected_keys_present(self):
        expected = {"cost", "duration", "comfort", "departure_time", "arrival_time", "directness"}
        assert set(WEIGHTS.keys()) == expected


# ---------------------------------------------------------------------------
# BaseTransportScorer primitive tests
# ---------------------------------------------------------------------------

class TestCostScore:
    def test_within_budget_returns_one(self):
        assert BaseTransportScorer.cost_score(Decimal("1500"), 2000.0) == 1.0

    def test_at_budget_returns_one(self):
        assert BaseTransportScorer.cost_score(Decimal("2000"), 2000.0) == 1.0

    def test_over_budget_tolerance_decays(self):
        score = BaseTransportScorer.cost_score(Decimal("2100"), 2000.0, tolerance=0.20)
        assert 0.0 < score < 1.0

    def test_far_over_budget_returns_zero(self):
        assert BaseTransportScorer.cost_score(Decimal("10000"), 2000.0) == 0.0

    def test_none_price_returns_neutral(self):
        assert BaseTransportScorer.cost_score(None, 2000.0) == 0.5

    def test_none_budget_returns_neutral(self):
        assert BaseTransportScorer.cost_score(Decimal("2000"), None) == 0.5

    def test_zero_budget_returns_neutral(self):
        assert BaseTransportScorer.cost_score(Decimal("2000"), 0.0) == 0.5


class TestDurationScore:
    def test_short_route_returns_one(self):
        assert BaseTransportScorer.duration_score(60) == 1.0

    def test_at_sweet_spot_returns_one(self):
        assert BaseTransportScorer.duration_score(120) == 1.0

    def test_long_route_decays(self):
        score = BaseTransportScorer.duration_score(600)
        assert 0.0 < score < 1.0

    def test_very_long_route_near_zero(self):
        score = BaseTransportScorer.duration_score(1440)
        assert score <= 0.15

    def test_score_never_negative(self):
        assert BaseTransportScorer.duration_score(9999) >= 0.0


class TestComfortScore:
    def test_high_comfort_passthrough(self):
        assert BaseTransportScorer.comfort_score(0.9) == 0.9

    def test_none_returns_neutral(self):
        assert BaseTransportScorer.comfort_score(None) == 0.5

    def test_clamped_above_one(self):
        assert BaseTransportScorer.comfort_score(1.5) == 1.0

    def test_clamped_below_zero(self):
        assert BaseTransportScorer.comfort_score(-0.1) == 0.0


class TestDepartureTimeScore:
    def test_inside_window_returns_one(self):
        window = DepartureWindow(earliest=time(6, 0), latest=time(10, 0))
        assert BaseTransportScorer.departure_time_score(time(8, 0), window) == 1.0

    def test_at_window_boundary_returns_one(self):
        window = DepartureWindow(earliest=time(6, 0), latest=time(10, 0))
        assert BaseTransportScorer.departure_time_score(time(6, 0), window) == 1.0
        assert BaseTransportScorer.departure_time_score(time(10, 0), window) == 1.0

    def test_outside_window_decays(self):
        window = DepartureWindow(earliest=time(6, 0), latest=time(10, 0))
        score = BaseTransportScorer.departure_time_score(time(12, 0), window)
        assert 0.0 < score < 1.0

    def test_no_window_returns_default(self):
        score = BaseTransportScorer.departure_time_score(time(14, 0), None)
        assert score == 0.7


class TestArrivalTimeScore:
    def test_inside_window_returns_one(self):
        window = ArrivalWindow(earliest=time(14, 0), latest=time(20, 0))
        assert BaseTransportScorer.arrival_time_score(time(16, 0), window) == 1.0

    def test_no_window_returns_default(self):
        score = BaseTransportScorer.arrival_time_score(time(8, 0), None)
        assert score == 0.7


class TestDirectnessScore:
    def test_direct_returns_one(self):
        assert BaseTransportScorer.directness_score(True, 1) == 1.0

    def test_one_leg_also_direct(self):
        assert BaseTransportScorer.directness_score(False, 1) == 1.0

    def test_two_leg_returns_half(self):
        assert BaseTransportScorer.directness_score(False, 2) == 0.5

    def test_three_plus_legs_low(self):
        assert BaseTransportScorer.directness_score(False, 3) == 0.2


# ---------------------------------------------------------------------------
# TransportScorer integration tests
# ---------------------------------------------------------------------------

class TestTransportScorerBasic:
    def test_score_returns_float_in_range(self):
        scorer = TransportScorer(budget=5000.0)
        route = make_route()
        result = scorer.score(route)
        assert isinstance(result, ScoredRoute)
        assert 0.0 <= result.score <= 1.0

    def test_score_breakdown_has_all_keys(self):
        scorer = TransportScorer(budget=5000.0)
        route = make_route()
        result = scorer.score(route)
        expected_keys = {"cost", "duration", "comfort", "departure_time", "arrival_time", "directness", "mode_delta"}
        assert set(result.score_breakdown.keys()) == expected_keys

    def test_reason_non_empty(self):
        scorer = TransportScorer(budget=5000.0)
        route = make_route()
        result = scorer.score(route)
        assert isinstance(result.reason, str)
        assert len(result.reason) > 0

    def test_is_fallback_default_false(self):
        scorer = TransportScorer(budget=5000.0)
        route = make_route()
        result = scorer.score(route)
        assert result.is_fallback is False

    def test_score_never_below_zero(self):
        scorer = TransportScorer(budget=100.0)  # tiny budget
        route = make_route(total_price=Decimal("50000"), comfort_score=0.1)
        result = scorer.score(route)
        assert result.score >= 0.0

    def test_score_never_above_one(self):
        scorer = TransportScorer(budget=100000.0)  # massive budget
        route = make_route(total_price=Decimal("100"), comfort_score=1.0, total_duration_minutes=60)
        result = scorer.score(route)
        assert result.score <= 1.0


class TestTransportScorerRanking:
    def test_cheaper_beats_expensive(self):
        scorer = TransportScorer(budget=3000.0)
        cheap = make_route(total_price=Decimal("1500"), route_id="seed:cheap")
        expensive = make_route(total_price=Decimal("15000"), route_id="seed:expensive")
        assert scorer.score(cheap).score > scorer.score(expensive).score

    def test_faster_beats_slower(self):
        scorer = TransportScorer()
        fast = make_route(total_duration_minutes=120, route_id="seed:fast",
                          arrival_time=time(8, 0))
        slow = make_route(total_duration_minutes=1200, route_id="seed:slow",
                          arrival_time=time(22, 0))
        assert scorer.score(fast).score > scorer.score(slow).score

    def test_direct_beats_connecting(self):
        scorer = TransportScorer()
        direct = make_route(is_direct=True, route_id="seed:direct")
        connecting = make_route(is_direct=False, num_extra_legs=2, route_id="seed:connecting")
        assert scorer.score(direct).score > scorer.score(connecting).score

    def test_in_departure_window_beats_outside(self):
        window = DepartureWindow(earliest=time(6, 0), latest=time(10, 0))
        scorer = TransportScorer(departure_window=window)
        in_window = make_route(departure_time=time(7, 0), route_id="seed:in_window",
                               arrival_time=time(20, 0))
        out_window = make_route(departure_time=time(23, 0), route_id="seed:out_window",
                                arrival_time=time(20, 0))
        assert scorer.score(in_window).score > scorer.score(out_window).score

    def test_higher_comfort_beats_lower(self):
        scorer = TransportScorer()
        comfy = make_route(comfort_score=0.95, route_id="seed:comfy")
        basic = make_route(comfort_score=0.30, route_id="seed:basic")
        assert scorer.score(comfy).score > scorer.score(basic).score

    def test_score_all_sorted_descending(self):
        scorer = TransportScorer(budget=5000.0)
        routes = [
            make_route(total_price=Decimal("500"), route_id="seed:r1"),
            make_route(total_price=Decimal("5000"), route_id="seed:r2"),
            make_route(total_price=Decimal("2000"), route_id="seed:r3"),
        ]
        scored = scorer.score_all(routes)
        scores = [s.score for s in scored]
        assert scores == sorted(scores, reverse=True)


class TestTransportScorerEdgeCases:
    def test_empty_routes_list(self):
        scorer = TransportScorer(budget=5000.0)
        assert scorer.score_all([]) == []

    def test_no_budget_still_scores(self):
        scorer = TransportScorer()  # budget=None
        route = make_route()
        result = scorer.score(route)
        assert 0.0 <= result.score <= 1.0
        assert result.score_breakdown["cost"] == WEIGHTS["cost"] * 0.5

    def test_preferred_mode_bonus(self):
        scorer_pref = TransportScorer(preferred_modes=["train"])
        scorer_plain = TransportScorer()
        route = make_route(mode="train")
        score_pref = scorer_pref.score(route).score
        score_plain = scorer_plain.score(route).score
        assert score_pref >= score_plain

    def test_deterministic_same_input_same_output(self):
        scorer = TransportScorer(budget=3000.0)
        route = make_route()
        result1 = scorer.score(route)
        result2 = scorer.score(route)
        assert result1.score == result2.score
        assert result1.score_breakdown == result2.score_breakdown
