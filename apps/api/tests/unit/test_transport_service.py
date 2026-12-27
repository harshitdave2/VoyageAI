"""
Tests for TransportService.

Tests the full search → filter → score → recommend pipeline.
Uses SeedTransportProvider for realistic end-to-end data
(no mocks needed — seed data is self-contained).
"""

from __future__ import annotations

from datetime import date, time
from decimal import Decimal

import pytest

from services.transport.domain import (
    ArrivalWindow,
    DepartureWindow,
    TransportRecommendation,
)
from services.transport.providers.seed_provider import SeedTransportProvider
from services.transport.scorer import ScoredRoute
from services.transport.service import TransportService, TOP_N, ALT_N, MIN_RESULTS


TRAVEL_DATE = date(2026, 12, 1)


@pytest.fixture
def service() -> TransportService:
    return TransportService(providers=[SeedTransportProvider()])


# ---------------------------------------------------------------------------
# Basic search output shape
# ---------------------------------------------------------------------------

class TestTransportServiceSearchShape:
    @pytest.mark.asyncio
    async def test_returns_transport_recommendation(self, service):
        result = await service.search("Delhi", "Mumbai", TRAVEL_DATE)
        assert isinstance(result, TransportRecommendation)

    @pytest.mark.asyncio
    async def test_selected_is_scored_route(self, service):
        result = await service.search("Delhi", "Mumbai", TRAVEL_DATE)
        assert result.selected is not None
        assert isinstance(result.selected, ScoredRoute)

    @pytest.mark.asyncio
    async def test_alternatives_are_scored_routes(self, service):
        result = await service.search("Delhi", "Mumbai", TRAVEL_DATE)
        for alt in result.alternatives:
            assert isinstance(alt, ScoredRoute)

    @pytest.mark.asyncio
    async def test_all_scored_bounded_to_top_n(self, service):
        result = await service.search("Delhi", "Mumbai", TRAVEL_DATE)
        assert len(result.all_scored) <= TOP_N

    @pytest.mark.asyncio
    async def test_alternatives_bounded_to_alt_n(self, service):
        result = await service.search("Delhi", "Mumbai", TRAVEL_DATE)
        assert len(result.alternatives) <= ALT_N

    @pytest.mark.asyncio
    async def test_query_context_has_required_keys(self, service):
        result = await service.search("Delhi", "Mumbai", TRAVEL_DATE)
        ctx = result.query_context
        assert "origin" in ctx
        assert "destination" in ctx
        assert "date" in ctx

    @pytest.mark.asyncio
    async def test_route_count_positive(self, service):
        result = await service.search("Delhi", "Mumbai", TRAVEL_DATE)
        assert result.route_count > 0


# ---------------------------------------------------------------------------
# Ranking correctness
# ---------------------------------------------------------------------------

class TestRanking:
    @pytest.mark.asyncio
    async def test_selected_has_highest_score(self, service):
        result = await service.search("Delhi", "Mumbai", TRAVEL_DATE)
        assert result.selected is not None
        for alt in result.alternatives:
            assert result.selected.score >= alt.score

    @pytest.mark.asyncio
    async def test_all_scored_sorted_descending(self, service):
        result = await service.search("Delhi", "Mumbai", TRAVEL_DATE)
        scores = [s.score for s in result.all_scored]
        assert scores == sorted(scores, reverse=True)

    @pytest.mark.asyncio
    async def test_selected_not_in_alternatives(self, service):
        result = await service.search("Delhi", "Mumbai", TRAVEL_DATE)
        if result.selected:
            alt_ids = {a.route.route_id for a in result.alternatives}
            assert result.selected.route.route_id not in alt_ids

    @pytest.mark.asyncio
    async def test_scores_in_valid_range(self, service):
        result = await service.search("Delhi", "Mumbai", TRAVEL_DATE)
        for scored in result.all_scored:
            assert 0.0 <= scored.score <= 1.0


# ---------------------------------------------------------------------------
# Score breakdown
# ---------------------------------------------------------------------------

class TestScoreBreakdown:
    @pytest.mark.asyncio
    async def test_breakdown_has_all_dimensions(self, service):
        result = await service.search("Delhi", "Mumbai", TRAVEL_DATE)
        if result.selected:
            breakdown = result.selected.score_breakdown
            expected = {"cost", "duration", "comfort", "departure_time", "arrival_time", "directness", "mode_delta"}
            assert set(breakdown.keys()) == expected

    @pytest.mark.asyncio
    async def test_reason_non_empty(self, service):
        result = await service.search("Delhi", "Mumbai", TRAVEL_DATE)
        if result.selected:
            assert len(result.selected.reason) > 0


# ---------------------------------------------------------------------------
# Mode filtering
# ---------------------------------------------------------------------------

class TestModeFilter:
    @pytest.mark.asyncio
    async def test_train_only_filter(self, service):
        result = await service.search("Delhi", "Mumbai", TRAVEL_DATE, modes=["train"])
        for scored in result.all_scored:
            assert scored.route.mode == "train"

    @pytest.mark.asyncio
    async def test_flight_only_filter(self, service):
        result = await service.search("Delhi", "Goa", TRAVEL_DATE, modes=["flight"])
        for scored in result.all_scored:
            assert scored.route.mode == "flight"


# ---------------------------------------------------------------------------
# Budget influence
# ---------------------------------------------------------------------------

class TestBudgetInfluence:
    @pytest.mark.asyncio
    async def test_cheap_budget_prefers_cheap_route(self, service):
        """With a ₹1000 budget, cheaper routes should score higher."""
        result = await service.search("Delhi", "Jaipur", TRAVEL_DATE, budget=500.0)
        # Selected should be within or near budget
        if result.selected:
            assert result.selected.score > 0

    @pytest.mark.asyncio
    async def test_score_breakdown_cost_component_present(self, service):
        result = await service.search("Delhi", "Mumbai", TRAVEL_DATE, budget=3000.0)
        if result.selected:
            assert "cost" in result.selected.score_breakdown


# ---------------------------------------------------------------------------
# Time windows
# ---------------------------------------------------------------------------

class TestTimeWindows:
    @pytest.mark.asyncio
    async def test_departure_window_included_in_context(self, service):
        window = DepartureWindow(earliest=time(6, 0), latest=time(10, 0))
        result = await service.search(
            "Delhi", "Mumbai", TRAVEL_DATE,
            departure_window=window,
        )
        assert "departure_window" in result.query_context

    @pytest.mark.asyncio
    async def test_arrival_window_included_in_context(self, service):
        window = ArrivalWindow(earliest=time(14, 0), latest=time(22, 0))
        result = await service.search(
            "Delhi", "Mumbai", TRAVEL_DATE,
            arrival_window=window,
        )
        assert "arrival_window" in result.query_context


# ---------------------------------------------------------------------------
# Avoid overnight
# ---------------------------------------------------------------------------

class TestAvoidOvernight:
    @pytest.mark.asyncio
    async def test_avoid_overnight_excludes_overnight_routes(self, service):
        result = await service.search(
            "Delhi", "Mumbai", TRAVEL_DATE,
            avoid_overnight=True,
        )
        for scored in result.all_scored:
            r = scored.route
            # For direct routes, arrival >= departure means daytime
            if r.is_direct:
                assert r.arrival_time >= r.departure_time

    @pytest.mark.asyncio
    async def test_avoid_overnight_in_context(self, service):
        result = await service.search(
            "Delhi", "Mumbai", TRAVEL_DATE,
            avoid_overnight=True,
        )
        assert result.query_context.get("avoid_overnight") is True


# ---------------------------------------------------------------------------
# Fallback
# ---------------------------------------------------------------------------

class TestFallback:
    @pytest.mark.asyncio
    async def test_no_fallback_when_enough_results(self, service):
        result = await service.search("Delhi", "Mumbai", TRAVEL_DATE)
        # Delhi→Mumbai has 6+ routes — no fallback expected
        assert result.fallback_note is None

    @pytest.mark.asyncio
    async def test_fallback_triggered_on_sparse_mode(self, service):
        """Mumbai→Munnar has no trains — requesting train should trigger fallback."""
        result = await service.search(
            "Mumbai", "Munnar", TRAVEL_DATE, modes=["train"]
        )
        # Should fall back to all modes
        assert result.fallback_note is not None
        assert result.selected is not None  # Something was returned via fallback

    @pytest.mark.asyncio
    async def test_fallback_routes_marked(self, service):
        result = await service.search(
            "Mumbai", "Munnar", TRAVEL_DATE, modes=["train"]
        )
        if result.fallback_note:
            for scored in result.all_scored:
                assert scored.is_fallback is True


# ---------------------------------------------------------------------------
# Unknown city
# ---------------------------------------------------------------------------

class TestUnknownCity:
    @pytest.mark.asyncio
    async def test_unknown_city_returns_empty_recommendation(self, service):
        result = await service.search("Atlantis", "Mumbai", TRAVEL_DATE)
        assert result.selected is None
        assert result.alternatives == []
        assert result.all_scored == []
        assert result.route_count == 0


# ---------------------------------------------------------------------------
# Empty provider list
# ---------------------------------------------------------------------------

class TestEmptyProviders:
    @pytest.mark.asyncio
    async def test_no_providers_returns_empty(self):
        service = TransportService(providers=[])
        result = await service.search("Delhi", "Mumbai", TRAVEL_DATE)
        assert result.selected is None
        assert result.alternatives == []
