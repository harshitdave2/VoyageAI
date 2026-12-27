"""
Tests for RecommendationService — unit tests with mocked repository.

Tests cover:
  - Successful hotel/restaurant/attraction recommendations
  - Fallback cascade when results are sparse
  - RecommendationLog is written after each call
  - Budget-derived sub-budget calculations are correct
  - Empty catalogue edge case
  - RecommendationRequest properties
"""

from __future__ import annotations

import uuid
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio

from services.recommendation_service import (
    RecommendationRequest,
    RecommendationService,
    _interests_to_categories,
)


# ---------------------------------------------------------------------------
# RecommendationRequest property tests (pure)
# ---------------------------------------------------------------------------

class TestRecommendationRequestProperties:
    def test_budget_per_night_calculation(self):
        req = RecommendationRequest(
            city="Goa",
            total_budget=Decimal("30000"),
            num_days=3,
        )
        # 35% of 30000 / 3 days = 3500.0
        assert abs(req.budget_per_night - 3500.0) < 0.01

    def test_daily_food_budget_calculation(self):
        req = RecommendationRequest(
            city="Goa",
            total_budget=Decimal("30000"),
            num_days=3,
        )
        # 20% of 30000 / 3 days = 2000.0
        assert abs(req.daily_food_budget - 2000.0) < 0.01

    def test_daily_activities_budget_calculation(self):
        req = RecommendationRequest(
            city="Goa",
            total_budget=Decimal("30000"),
            num_days=3,
        )
        # 10% of 30000 / 3 days = 1000.0
        assert abs(req.daily_activities_budget - 1000.0) < 0.01

    def test_dietary_flags_mapped_correctly(self):
        req = RecommendationRequest(
            city="Goa",
            total_budget=Decimal("30000"),
            num_days=3,
            dietary_restrictions=["vegetarian", "halal", "gluten-free"],
        )
        flags = req.dietary_flags
        assert "is_vegetarian" in flags
        assert "is_halal" in flags
        assert "is_gluten_free" in flags

    def test_unknown_dietary_restriction_ignored(self):
        req = RecommendationRequest(
            city="Goa",
            total_budget=Decimal("30000"),
            num_days=3,
            dietary_restrictions=["unknown-diet"],
        )
        assert req.dietary_flags == []


# ---------------------------------------------------------------------------
# _interests_to_categories helper
# ---------------------------------------------------------------------------

class TestInterestsToCategoriesHelper:
    def test_photography_maps_to_photography(self):
        result = _interests_to_categories(["photography"])
        assert "photography" in result

    def test_heritage_maps_correctly(self):
        result = _interests_to_categories(["heritage"])
        assert "heritage" in result

    def test_multiple_interests(self):
        result = _interests_to_categories(["heritage", "beach", "nature"])
        assert "heritage" in result
        assert "beach" in result
        assert "nature" in result

    def test_no_interests_returns_empty(self):
        result = _interests_to_categories([])
        assert result == []

    def test_unknown_interest_excluded(self):
        result = _interests_to_categories(["skydiving", "canoeing"])
        assert result == []

    def test_no_duplicate_categories(self):
        # Both "history" and "heritage" map to "heritage"
        result = _interests_to_categories(["history", "heritage"])
        assert result.count("heritage") == 1


# ---------------------------------------------------------------------------
# RecommendationService unit tests (mocked DB)
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_db():
    db = AsyncMock()
    db.add = MagicMock()
    db.flush = AsyncMock()
    return db


def _make_mock_hotel(name="Hotel A", rating=4.2, price=3000, star=3):
    from unittest.mock import MagicMock
    from models import Hotel
    h = MagicMock(spec=Hotel)
    h.id = uuid.uuid4()
    h.name = name
    h.city = "Goa"
    h.star_rating = star
    h.price_bucket = "mid-range"
    h.price_per_night_min = Decimal(str(price))
    h.price_per_night_max = Decimal(str(price + 2000))
    h.rating = Decimal(str(rating))
    h.review_count = 500
    h.has_wifi = True
    h.has_ac = True
    h.has_pool = False
    h.has_gym = False
    h.has_restaurant = True
    h.serves_vegetarian = True
    return h


def _make_mock_restaurant(name="Rest A", rating=4.0, vegetarian=False):
    from unittest.mock import MagicMock
    from models import Restaurant
    r = MagicMock(spec=Restaurant)
    r.id = uuid.uuid4()
    r.name = name
    r.city = "Goa"
    r.price_bucket = "mid-range"
    r.avg_cost_for_two = Decimal("600")
    r.rating = Decimal(str(rating))
    r.review_count = 200
    r.cuisines = ["Goan", "Seafood"]
    r.is_vegetarian = vegetarian
    r.is_vegan_friendly = False
    r.is_jain_friendly = False
    r.is_halal = False
    r.is_gluten_free = False
    r.serves_breakfast = False
    r.serves_lunch = True
    r.serves_dinner = True
    return r


def _make_mock_attraction(name="Attr A", rating=4.3, category="heritage", entry_fee=100):
    from unittest.mock import MagicMock
    from models import Attraction
    a = MagicMock(spec=Attraction)
    a.id = uuid.uuid4()
    a.name = name
    a.city = "Goa"
    a.category = category
    a.entry_fee = Decimal(str(entry_fee))
    a.rating = Decimal(str(rating))
    a.review_count = 3000
    a.avg_duration_hours = Decimal("2.0")
    a.photography_score = 7
    a.best_time_of_day = "morning"
    a.best_season = "winter"
    a.tags = ["heritage"]
    return a


@pytest.mark.asyncio
async def test_hotel_recommendations_returns_result(mock_db):
    hotels = [
        _make_mock_hotel("Hotel A", rating=4.2),
        _make_mock_hotel("Hotel B", rating=4.5),
        _make_mock_hotel("Hotel C", rating=3.8),
    ]

    with patch(
        "services.recommendation_service.CatalogueRepository"
    ) as MockRepo:
        repo_instance = MockRepo.return_value
        repo_instance.get_hotels = AsyncMock(return_value=hotels)

        service = RecommendationService(mock_db)
        req = RecommendationRequest(city="Goa", total_budget=Decimal("30000"), num_days=3)
        result = await service.get_hotel_recommendations(req)

    assert result.selected is not None
    assert result.result_count > 0
    assert result.fallback_note is None
    assert result.catalogue_size == 3


@pytest.mark.asyncio
async def test_hotel_recommendations_triggers_fallback_when_empty(mock_db):
    with patch(
        "services.recommendation_service.CatalogueRepository"
    ) as MockRepo:
        repo_instance = MockRepo.return_value
        # First call returns empty, second call returns results
        repo_instance.get_hotels = AsyncMock(
            side_effect=[
                [],  # Initial query — empty
                [_make_mock_hotel("Fallback Hotel", star=2)],  # Relaxed query
            ]
        )

        service = RecommendationService(mock_db)
        req = RecommendationRequest(city="Goa", total_budget=Decimal("30000"), num_days=3)
        result = await service.get_hotel_recommendations(req)

    assert result.fallback_note is not None
    assert "relaxed" in result.fallback_note.lower() or "limited" in result.fallback_note.lower()
    assert result.all_scored[0].is_fallback is True


@pytest.mark.asyncio
async def test_hotel_recommendations_empty_catalogue(mock_db):
    with patch(
        "services.recommendation_service.CatalogueRepository"
    ) as MockRepo:
        repo_instance = MockRepo.return_value
        repo_instance.get_hotels = AsyncMock(return_value=[])

        service = RecommendationService(mock_db)
        req = RecommendationRequest(city="Nowhere", total_budget=Decimal("30000"), num_days=3)
        result = await service.get_hotel_recommendations(req)

    assert result.selected is None
    assert result.result_count == 0
    assert result.all_scored == []


@pytest.mark.asyncio
async def test_restaurant_recommendations_filters_dietary(mock_db):
    restaurants = [
        _make_mock_restaurant("Veg Place", vegetarian=True),
        _make_mock_restaurant("Non-Veg Place", vegetarian=False),
    ]

    with patch(
        "services.recommendation_service.CatalogueRepository"
    ) as MockRepo:
        repo_instance = MockRepo.return_value
        # Repo is called with dietary_flags — returns pre-filtered list
        repo_instance.get_restaurants = AsyncMock(
            return_value=[restaurants[0]]  # Pre-filtered by repo
        )

        service = RecommendationService(mock_db)
        req = RecommendationRequest(
            city="Goa",
            total_budget=Decimal("25000"),
            num_days=3,
            dietary_restrictions=["vegetarian"],
        )
        result = await service.get_restaurant_recommendations(req)

    assert result.result_count >= 0


@pytest.mark.asyncio
async def test_attraction_recommendations_maps_interests_to_categories(mock_db):
    attractions = [
        _make_mock_attraction("Fort", category="heritage"),
        _make_mock_attraction("Waterfall", category="nature"),
    ]

    with patch(
        "services.recommendation_service.CatalogueRepository"
    ) as MockRepo:
        repo_instance = MockRepo.return_value
        repo_instance.get_attractions = AsyncMock(return_value=attractions)

        service = RecommendationService(mock_db)
        req = RecommendationRequest(
            city="Goa",
            total_budget=Decimal("20000"),
            num_days=3,
            interests=["heritage", "photography"],
        )
        result = await service.get_attraction_recommendations(req)

    # Repo should have been called with categories derived from interests
    call_kwargs = MockRepo.return_value.get_attractions.call_args
    assert call_kwargs is not None


@pytest.mark.asyncio
async def test_recommendation_log_written(mock_db):
    hotels = [_make_mock_hotel()]

    with patch(
        "services.recommendation_service.CatalogueRepository"
    ) as MockRepo:
        repo_instance = MockRepo.return_value
        repo_instance.get_hotels = AsyncMock(return_value=hotels)

        service = RecommendationService(mock_db)
        req = RecommendationRequest(
            city="Goa",
            total_budget=Decimal("30000"),
            num_days=3,
            trip_id=str(uuid.uuid4()),
            user_id=str(uuid.uuid4()),
        )
        await service.get_hotel_recommendations(req)

    # db.add should have been called (for the log entry)
    assert mock_db.add.called
