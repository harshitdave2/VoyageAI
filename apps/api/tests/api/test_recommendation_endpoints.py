"""
API-level integration tests for recommendation and search endpoints.

These tests use the FastAPI test client with mocked database sessions.
They verify:
  - HTTP status codes and response shapes
  - Query parameter validation
  - 422 on missing required params
  - 200 with correct structure on valid requests
  - Search endpoint behaviour
  - City summary endpoint
"""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from main import app
from dependencies import get_db, get_redis


# ---------------------------------------------------------------------------
# Mock setup
# ---------------------------------------------------------------------------

async def _mock_db() -> AsyncGenerator[AsyncSession, None]:
    session = AsyncMock(spec=AsyncSession)
    session.execute = AsyncMock(return_value=MagicMock())
    session.rollback = AsyncMock()
    session.close = AsyncMock()
    session.commit = AsyncMock()
    session.flush = AsyncMock()
    session.add = MagicMock()
    yield session


async def _mock_redis():
    client = AsyncMock()
    client.ping = AsyncMock(return_value=True)
    client.aclose = AsyncMock()
    yield client


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    app.dependency_overrides[get_db] = _mock_db
    app.dependency_overrides[get_redis] = _mock_redis

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Helper: build mock scored items
# ---------------------------------------------------------------------------

def _make_scored_hotel():
    from services.ranking.hotel_scorer import ScoredHotel
    from models import Hotel

    hotel = MagicMock(spec=Hotel)
    hotel.id = uuid.uuid4()
    hotel.name = "Test Hotel"
    hotel.city = "Goa"
    hotel.star_rating = 4
    hotel.price_bucket = "mid-range"
    hotel.price_per_night_min = Decimal("3500")
    hotel.price_per_night_max = Decimal("6000")
    hotel.rating = Decimal("4.3")
    hotel.review_count = 450
    hotel.description = "A great hotel."
    hotel.address = "Calangute, Goa"
    hotel.latitude = Decimal("15.51")
    hotel.longitude = Decimal("73.83")
    hotel.has_wifi = True
    hotel.has_ac = True
    hotel.has_pool = True
    hotel.has_gym = False
    hotel.has_restaurant = True
    hotel.serves_vegetarian = True
    hotel.tags = ["beach", "pool"]
    hotel.thumbnail_url = None

    return ScoredHotel(
        hotel=hotel,
        score=0.82,
        score_breakdown={
            "rating": 0.258, "budget_fit": 0.25, "style_match": 0.18,
            "star_rating": 0.15, "review_volume": 0.09, "amenity_delta": 0.0,
        },
        reason="Highly rated; well within budget; 4-star property.",
        is_fallback=False,
    )


def _make_recommendation_result(scored_items=None):
    from services.recommendation_service import RecommendationResult
    if scored_items is None:
        scored_items = [_make_scored_hotel()]
    return RecommendationResult(
        selected=scored_items[0] if scored_items else None,
        alternatives=scored_items[1:4],
        all_scored=scored_items,
        fallback_note=None,
        query_context={"budget_per_night": 3500.0},
        catalogue_size=5,
        result_count=len(scored_items),
    )


# ---------------------------------------------------------------------------
# Hotel recommendation endpoint tests
# ---------------------------------------------------------------------------

class TestHotelRecommendationEndpoint:
    @pytest.mark.asyncio
    async def test_success_returns_200(self, client):
        result = _make_recommendation_result()
        with patch(
            "api.v1.recommendations.RecommendationService"
        ) as MockService:
            MockService.return_value.get_hotel_recommendations = AsyncMock(return_value=result)
            resp = await client.get(
                "/api/v1/recommendations/hotels",
                params={"city": "Goa", "total_budget": 30000, "num_days": 3},
            )
        assert resp.status_code == 200
        data = resp.json()
        assert "selected" in data
        assert "all_recommendations" in data
        assert "catalogue_size" in data

    @pytest.mark.asyncio
    async def test_missing_city_returns_422(self, client):
        resp = await client.get(
            "/api/v1/recommendations/hotels",
            params={"total_budget": 30000, "num_days": 3},
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_missing_budget_returns_422(self, client):
        resp = await client.get(
            "/api/v1/recommendations/hotels",
            params={"city": "Goa", "num_days": 3},
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_zero_budget_returns_422(self, client):
        resp = await client.get(
            "/api/v1/recommendations/hotels",
            params={"city": "Goa", "total_budget": 0, "num_days": 3},
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_empty_catalogue_returns_200_with_null_selected(self, client):
        empty_result = _make_recommendation_result(scored_items=[])
        with patch(
            "api.v1.recommendations.RecommendationService"
        ) as MockService:
            MockService.return_value.get_hotel_recommendations = AsyncMock(return_value=empty_result)
            resp = await client.get(
                "/api/v1/recommendations/hotels",
                params={"city": "Nowhere", "total_budget": 10000, "num_days": 2},
            )
        assert resp.status_code == 200
        assert resp.json()["selected"] is None

    @pytest.mark.asyncio
    async def test_dietary_param_parsed_as_list(self, client):
        result = _make_recommendation_result()
        captured_req = {}

        async def capture(req):
            captured_req["req"] = req
            return result

        with patch(
            "api.v1.recommendations.RecommendationService"
        ) as MockService:
            MockService.return_value.get_hotel_recommendations = capture
            await client.get(
                "/api/v1/recommendations/hotels",
                params={
                    "city": "Goa",
                    "total_budget": 30000,
                    "num_days": 3,
                    "dietary": "vegetarian,halal",
                },
            )

        req = captured_req.get("req")
        assert req is not None
        assert "vegetarian" in req.dietary_restrictions
        assert "halal" in req.dietary_restrictions


# ---------------------------------------------------------------------------
# Restaurant recommendation endpoint tests
# ---------------------------------------------------------------------------

class TestRestaurantRecommendationEndpoint:
    @pytest.mark.asyncio
    async def test_success_returns_200(self, client):
        from services.ranking.restaurant_scorer import ScoredRestaurant
        from models import Restaurant

        rest = MagicMock(spec=Restaurant)
        rest.id = uuid.uuid4()
        rest.name = "Test Restaurant"
        rest.city = "Jaipur"
        rest.price_bucket = "budget"
        rest.avg_cost_for_two = Decimal("400")
        rest.rating = Decimal("4.1")
        rest.review_count = 300
        rest.cuisines = ["Rajasthani"]
        rest.description = "Good food."
        rest.address = "MI Road"
        rest.latitude = Decimal("26.92")
        rest.longitude = Decimal("75.82")
        rest.is_vegetarian = True
        rest.is_vegan_friendly = False
        rest.is_jain_friendly = True
        rest.is_halal = False
        rest.is_gluten_free = False
        rest.serves_breakfast = False
        rest.serves_lunch = True
        rest.serves_dinner = True
        rest.tags = ["rajasthani", "thali"]
        rest.thumbnail_url = None

        scored = ScoredRestaurant(
            restaurant=rest,
            score=0.78,
            score_breakdown={
                "dietary_fit": 0.35, "rating": 0.205, "price_fit": 0.2,
                "cuisine_match": 0.075, "meal_service": 0.05,
            },
            reason="Fully vegetarian; serves Rajasthani cuisine; well within food budget.",
            passes_dietary_filter=True,
            is_fallback=False,
        )
        from services.recommendation_service import RecommendationResult
        result = RecommendationResult(
            selected=scored,
            alternatives=[],
            all_scored=[scored],
            fallback_note=None,
            query_context={},
            catalogue_size=8,
            result_count=1,
        )

        with patch("api.v1.recommendations.RecommendationService") as MockService:
            MockService.return_value.get_restaurant_recommendations = AsyncMock(return_value=result)
            resp = await client.get(
                "/api/v1/recommendations/restaurants",
                params={"city": "Jaipur", "total_budget": 25000, "num_days": 3, "meal_type": "lunch"},
            )

        assert resp.status_code == 200
        data = resp.json()
        assert data["meal_type"] == "lunch"
        assert data["selected"]["name"] == "Test Restaurant"

    @pytest.mark.asyncio
    async def test_missing_required_params_returns_422(self, client):
        resp = await client.get("/api/v1/recommendations/restaurants")
        assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Attraction endpoint test
# ---------------------------------------------------------------------------

class TestAttractionRecommendationEndpoint:
    @pytest.mark.asyncio
    async def test_success_returns_200(self, client):
        from services.ranking.attraction_scorer import ScoredAttraction
        from models import Attraction
        from services.recommendation_service import RecommendationResult

        attr = MagicMock(spec=Attraction)
        attr.id = uuid.uuid4()
        attr.name = "Amer Fort"
        attr.city = "Jaipur"
        attr.category = "heritage"
        attr.entry_fee = Decimal("200")
        attr.rating = Decimal("4.6")
        attr.review_count = 35000
        attr.avg_duration_hours = Decimal("3.0")
        attr.description = "Magnificent fort."
        attr.address = "Amer, Jaipur"
        attr.latitude = Decimal("26.98")
        attr.longitude = Decimal("75.85")
        attr.photography_score = 10
        attr.best_time_of_day = "morning"
        attr.best_season = "winter"
        attr.is_wheelchair_accessible = False
        attr.requires_booking = True
        attr.tags = ["heritage", "fort"]
        attr.opening_hours = "8:00 AM - 5:30 PM"
        attr.thumbnail_url = None

        scored = ScoredAttraction(
            attraction=attr,
            score=0.91,
            score_breakdown={
                "interest_match": 0.35, "rating": 0.23, "budget_fit": 0.2,
                "photography": 0.15, "duration_fit": 0.035, "crowd_delta": 0.0,
            },
            reason="Matches your interest in heritage; excellent photography spot.",
        )
        result = RecommendationResult(
            selected=scored, alternatives=[], all_scored=[scored],
            fallback_note=None, query_context={}, catalogue_size=5, result_count=1
        )

        with patch("api.v1.recommendations.RecommendationService") as MockService:
            MockService.return_value.get_attraction_recommendations = AsyncMock(return_value=result)
            resp = await client.get(
                "/api/v1/recommendations/attractions",
                params={"city": "Jaipur", "total_budget": 20000, "num_days": 3, "interests": "heritage,photography"},
            )

        assert resp.status_code == 200
        assert resp.json()["selected"]["name"] == "Amer Fort"
        assert resp.json()["selected"]["score"] == 0.91


# ---------------------------------------------------------------------------
# Search endpoint tests
# ---------------------------------------------------------------------------

class TestCitySearchEndpoint:
    @pytest.mark.asyncio
    async def test_city_search_returns_results(self, client):
        resp = await client.get("/api/v1/search/cities", params={"q": "goa"})
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        # "Goa" should be in the static city catalogue
        names = [c["name"].lower() for c in data]
        assert "goa" in names

    @pytest.mark.asyncio
    async def test_city_search_empty_query_returns_422(self, client):
        resp = await client.get("/api/v1/search/cities", params={"q": ""})
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_city_search_prefix_match(self, client):
        resp = await client.get("/api/v1/search/cities", params={"q": "jai"})
        assert resp.status_code == 200
        data = resp.json()
        assert any("jaipur" in c["name"].lower() for c in data)

    @pytest.mark.asyncio
    async def test_city_search_no_match_returns_empty_list(self, client):
        resp = await client.get("/api/v1/search/cities", params={"q": "xyznotacity"})
        assert resp.status_code == 200
        assert resp.json() == []


class TestCatalogueSearchEndpoint:
    @pytest.mark.asyncio
    async def test_catalogue_search_returns_200(self, client):
        with patch("api.v1.search.SearchService") as MockService:
            MockService.return_value.search_catalogue = AsyncMock(return_value=[])
            resp = await client.get(
                "/api/v1/search/catalogue",
                params={"q": "fort"},
            )
        assert resp.status_code == 200
        data = resp.json()
        assert "query" in data
        assert data["query"] == "fort"

    @pytest.mark.asyncio
    async def test_catalogue_search_missing_query_returns_422(self, client):
        resp = await client.get("/api/v1/search/catalogue")
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_catalogue_search_with_type_filter(self, client):
        with patch("api.v1.search.SearchService") as MockService:
            MockService.return_value.search_catalogue = AsyncMock(return_value=[])
            resp = await client.get(
                "/api/v1/search/catalogue",
                params={"q": "resort", "type": "hotel"},
            )
        assert resp.status_code == 200
        assert resp.json()["type_filter"] == "hotel"


class TestCitySummaryEndpoint:
    @pytest.mark.asyncio
    async def test_city_summary_returns_200(self, client):
        from services.search_service import CitySummary
        summary = CitySummary(
            city="Goa", hotels=4, restaurants=5, attractions=5, is_seeded=True
        )
        with patch("api.v1.search.SearchService") as MockService:
            MockService.return_value.get_city_summary = AsyncMock(return_value=summary)
            resp = await client.get("/api/v1/search/cities/Goa/summary")

        assert resp.status_code == 200
        data = resp.json()
        assert data["city"] == "Goa"
        assert data["hotels"] == 4
        assert data["total"] == 14
        assert data["is_seeded"] is True
