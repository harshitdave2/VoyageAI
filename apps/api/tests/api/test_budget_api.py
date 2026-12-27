"""
API-level tests for budget endpoints — Phase 5B.

Endpoints tested:
  POST /api/v1/budget/allocate
  POST /api/v1/budget/reallocate
  POST /api/v1/budget/validate

Budget endpoints are stateless (no DB). We mock get_db/get_redis as they
may be required by auth middleware/other parts of the app.
"""

from __future__ import annotations

from decimal import Decimal
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from unittest.mock import AsyncMock, MagicMock

from dependencies import get_db, get_redis
from main import app


# ---------------------------------------------------------------------------
# Fixtures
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


BASE_ALLOCATE   = "/api/v1/budget/allocate"
BASE_REALLOCATE = "/api/v1/budget/reallocate"
BASE_VALIDATE   = "/api/v1/budget/validate"

MINIMAL_ALLOCATE = {
    "total_budget": 50000,
    "num_days": 5,
    "num_travelers": 2,
    "accommodation_style": "mid_range",
}

ALL_CATEGORIES_SUM = {
    "accommodation": 18000,
    "transport": 10000,
    "food":  8000,
    "activities": 5000,
    "local_travel": 3000,
    "shopping": 2000,
    "emergency": 2500,
    "misc": 1500,
}


# ---------------------------------------------------------------------------
# POST /budget/allocate — basic shape
# ---------------------------------------------------------------------------

class TestAllocateBasicShape:
    @pytest.mark.asyncio
    async def test_valid_request_returns_200(self, client):
        resp = await client.post(BASE_ALLOCATE, json=MINIMAL_ALLOCATE)
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_response_has_required_fields(self, client):
        resp = await client.post(BASE_ALLOCATE, json=MINIMAL_ALLOCATE)
        data = resp.json()
        required = [
            "strategy_name", "total_budget", "currency", "num_days",
            "num_travelers", "is_feasible", "details", "allocation_notes",
            "total_allocated", "daily_per_person", "fit_score", "fit_label",
        ]
        for field in required:
            assert field in data, f"Missing field: {field}"

    @pytest.mark.asyncio
    async def test_details_has_8_categories(self, client):
        resp = await client.post(BASE_ALLOCATE, json=MINIMAL_ALLOCATE)
        details = resp.json()["details"]
        assert len(details) == 8

    @pytest.mark.asyncio
    async def test_each_detail_has_required_fields(self, client):
        resp = await client.post(BASE_ALLOCATE, json=MINIMAL_ALLOCATE)
        for detail in resp.json()["details"]:
            assert "category" in detail
            assert "amount" in detail
            assert "fraction" in detail
            assert "reason" in detail

    @pytest.mark.asyncio
    async def test_total_allocated_matches_total_budget(self, client):
        resp = await client.post(BASE_ALLOCATE, json=MINIMAL_ALLOCATE)
        data = resp.json()
        assert Decimal(str(data["total_allocated"])) == Decimal(str(data["total_budget"]))

    @pytest.mark.asyncio
    async def test_strategy_name_correct_for_mid_range(self, client):
        resp = await client.post(BASE_ALLOCATE, json=MINIMAL_ALLOCATE)
        assert resp.json()["strategy_name"] == "mid_range"

    @pytest.mark.asyncio
    async def test_strategy_name_correct_for_backpacker(self, client):
        payload = {**MINIMAL_ALLOCATE, "accommodation_style": "backpacker"}
        resp = await client.post(BASE_ALLOCATE, json=payload)
        assert resp.json()["strategy_name"] == "backpacker"

    @pytest.mark.asyncio
    async def test_strategy_name_correct_for_luxury(self, client):
        payload = {**MINIMAL_ALLOCATE, "accommodation_style": "luxury", "total_budget": 100000}
        resp = await client.post(BASE_ALLOCATE, json=payload)
        assert resp.json()["strategy_name"] == "luxury"

    @pytest.mark.asyncio
    async def test_is_feasible_true_for_reasonable_budget(self, client):
        resp = await client.post(BASE_ALLOCATE, json=MINIMAL_ALLOCATE)
        assert resp.json()["is_feasible"] is True

    @pytest.mark.asyncio
    async def test_fit_score_in_range_0_1(self, client):
        resp = await client.post(BASE_ALLOCATE, json=MINIMAL_ALLOCATE)
        score = resp.json()["fit_score"]
        assert 0.0 <= score <= 1.0

    @pytest.mark.asyncio
    async def test_fit_label_is_valid(self, client):
        resp = await client.post(BASE_ALLOCATE, json=MINIMAL_ALLOCATE)
        label = resp.json()["fit_label"]
        assert label in ("very_tight", "tight", "comfortable", "generous")

    @pytest.mark.asyncio
    async def test_currency_defaults_to_inr(self, client):
        resp = await client.post(BASE_ALLOCATE, json=MINIMAL_ALLOCATE)
        assert resp.json()["currency"] == "INR"

    @pytest.mark.asyncio
    async def test_num_days_echoed_in_response(self, client):
        resp = await client.post(BASE_ALLOCATE, json=MINIMAL_ALLOCATE)
        assert resp.json()["num_days"] == MINIMAL_ALLOCATE["num_days"]

    @pytest.mark.asyncio
    async def test_num_travelers_echoed_in_response(self, client):
        resp = await client.post(BASE_ALLOCATE, json=MINIMAL_ALLOCATE)
        assert resp.json()["num_travelers"] == MINIMAL_ALLOCATE["num_travelers"]

    @pytest.mark.asyncio
    async def test_all_detail_amounts_non_negative(self, client):
        resp = await client.post(BASE_ALLOCATE, json=MINIMAL_ALLOCATE)
        for detail in resp.json()["details"]:
            assert Decimal(str(detail["amount"])) >= Decimal("0"), (
                f"{detail['category']} has negative amount"
            )


# ---------------------------------------------------------------------------
# POST /budget/allocate — validation errors
# ---------------------------------------------------------------------------

class TestAllocateValidationErrors:
    @pytest.mark.asyncio
    async def test_missing_total_budget_returns_422(self, client):
        payload = {k: v for k, v in MINIMAL_ALLOCATE.items() if k != "total_budget"}
        resp = await client.post(BASE_ALLOCATE, json=payload)
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_zero_total_budget_returns_422(self, client):
        resp = await client.post(BASE_ALLOCATE, json={**MINIMAL_ALLOCATE, "total_budget": 0})
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_missing_num_days_returns_422(self, client):
        payload = {k: v for k, v in MINIMAL_ALLOCATE.items() if k != "num_days"}
        resp = await client.post(BASE_ALLOCATE, json=payload)
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_zero_num_days_returns_422(self, client):
        resp = await client.post(BASE_ALLOCATE, json={**MINIMAL_ALLOCATE, "num_days": 0})
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_zero_num_travelers_returns_422(self, client):
        resp = await client.post(BASE_ALLOCATE, json={**MINIMAL_ALLOCATE, "num_travelers": 0})
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_invalid_accommodation_style_returns_422(self, client):
        payload = {**MINIMAL_ALLOCATE, "accommodation_style": "ultra_super_luxury"}
        resp = await client.post(BASE_ALLOCATE, json=payload)
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_num_days_exceeds_max_returns_422(self, client):
        resp = await client.post(BASE_ALLOCATE, json={**MINIMAL_ALLOCATE, "num_days": 31})
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_num_travelers_exceeds_max_returns_422(self, client):
        resp = await client.post(BASE_ALLOCATE, json={**MINIMAL_ALLOCATE, "num_travelers": 13})
        assert resp.status_code == 422


# ---------------------------------------------------------------------------
# POST /budget/allocate — with constraints
# ---------------------------------------------------------------------------

class TestAllocateWithConstraints:
    @pytest.mark.asyncio
    async def test_fixed_accommodation_honored(self, client):
        payload = {
            **MINIMAL_ALLOCATE,
            "constraints": [{
                "category": "accommodation",
                "fixed_amount": 20000,
                "reason": "Hotel booked",
            }],
        }
        resp = await client.post(BASE_ALLOCATE, json=payload)
        assert resp.status_code == 200
        details = {d["category"]: d for d in resp.json()["details"]}
        assert Decimal(str(details["accommodation"]["amount"])) == Decimal("20000")

    @pytest.mark.asyncio
    async def test_known_transport_cost_honored(self, client):
        payload = {**MINIMAL_ALLOCATE, "known_transport_cost": 12000}
        resp = await client.post(BASE_ALLOCATE, json=payload)
        assert resp.status_code == 200
        details = {d["category"]: d for d in resp.json()["details"]}
        assert Decimal(str(details["transport"]["amount"])) == Decimal("12000")

    @pytest.mark.asyncio
    async def test_invalid_constraint_category_returns_422(self, client):
        payload = {
            **MINIMAL_ALLOCATE,
            "constraints": [{"category": "luxuries", "fixed_amount": 5000}],
        }
        resp = await client.post(BASE_ALLOCATE, json=payload)
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_allocation_notes_present_with_constraint(self, client):
        payload = {
            **MINIMAL_ALLOCATE,
            "constraints": [{
                "category": "accommodation",
                "fixed_amount": 20000,
                "reason": "Hotel booked",
            }],
        }
        resp = await client.post(BASE_ALLOCATE, json=payload)
        assert len(resp.json()["allocation_notes"]) > 0


# ---------------------------------------------------------------------------
# POST /budget/allocate — feasibility
# ---------------------------------------------------------------------------

class TestAllocateFeasibility:
    @pytest.mark.asyncio
    async def test_tiny_budget_luxury_is_infeasible(self, client):
        """₹2000 for luxury is ₹1000/person/day < ₹6000 minimum."""
        payload = {
            "total_budget": 2000,
            "num_days": 1,
            "num_travelers": 2,
            "accommodation_style": "luxury",
        }
        resp = await client.post(BASE_ALLOCATE, json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_feasible"] is False
        assert data["feasibility_message"] is not None

    @pytest.mark.asyncio
    async def test_adequate_budget_is_feasible(self, client):
        resp = await client.post(BASE_ALLOCATE, json=MINIMAL_ALLOCATE)
        assert resp.json()["is_feasible"] is True


# ---------------------------------------------------------------------------
# POST /budget/reallocate — basic
# ---------------------------------------------------------------------------

class TestReallocate:
    @pytest.mark.asyncio
    async def test_valid_reallocate_returns_200(self, client):
        payload = {
            **MINIMAL_ALLOCATE,
            "strategy": "mid_range",
            "overrides": {"accommodation": 20000},
        }
        resp = await client.post(BASE_REALLOCATE, json=payload)
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_override_amount_honored(self, client):
        payload = {
            **MINIMAL_ALLOCATE,
            "strategy": "mid_range",
            "overrides": {"accommodation": 20000},
        }
        resp = await client.post(BASE_REALLOCATE, json=payload)
        data = resp.json()
        details = {d["category"]: d for d in data["details"]}
        assert Decimal(str(details["accommodation"]["amount"])) == Decimal("20000")

    @pytest.mark.asyncio
    async def test_total_allocated_preserved_after_reallocate(self, client):
        payload = {
            **MINIMAL_ALLOCATE,
            "strategy": "mid_range",
            "overrides": {"accommodation": 25000},
        }
        resp = await client.post(BASE_REALLOCATE, json=payload)
        data = resp.json()
        assert Decimal(str(data["total_allocated"])) == Decimal(str(data["total_budget"]))

    @pytest.mark.asyncio
    async def test_missing_overrides_returns_422(self, client):
        payload = {**MINIMAL_ALLOCATE, "strategy": "mid_range"}
        resp = await client.post(BASE_REALLOCATE, json=payload)
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_invalid_override_category_returns_422(self, client):
        payload = {
            **MINIMAL_ALLOCATE,
            "strategy": "mid_range",
            "overrides": {"invalid_category": 5000},
        }
        resp = await client.post(BASE_REALLOCATE, json=payload)
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_override_sum_exceeding_budget_returns_422(self, client):
        payload = {
            **MINIMAL_ALLOCATE,
            "strategy": "mid_range",
            "overrides": {
                "accommodation": 40000,
                "transport": 20000,
            },
        }
        resp = await client.post(BASE_REALLOCATE, json=payload)
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_backpacker_strategy_reallocate(self, client):
        payload = {
            "total_budget": 20000,
            "num_days": 5,
            "num_travelers": 1,
            "accommodation_style": "backpacker",
            "strategy": "backpacker",
            "overrides": {"food": 5000},
        }
        resp = await client.post(BASE_REALLOCATE, json=payload)
        assert resp.status_code == 200
        assert resp.json()["strategy_name"] == "backpacker"

    @pytest.mark.asyncio
    async def test_multiple_overrides_both_honored(self, client):
        payload = {
            **MINIMAL_ALLOCATE,
            "strategy": "mid_range",
            "overrides": {
                "accommodation": 15000,
                "transport": 8000,
            },
        }
        resp = await client.post(BASE_REALLOCATE, json=payload)
        assert resp.status_code == 200
        details = {d["category"]: d for d in resp.json()["details"]}
        assert Decimal(str(details["accommodation"]["amount"])) == Decimal("15000")
        assert Decimal(str(details["transport"]["amount"])) == Decimal("8000")


# ---------------------------------------------------------------------------
# POST /budget/validate — basic
# ---------------------------------------------------------------------------

class TestValidate:
    @pytest.mark.asyncio
    async def test_valid_allocation_returns_200(self, client):
        payload = {
            "total_budget": 50000,
            "num_days": 5,
            "num_travelers": 2,
            "accommodation_style": "mid_range",
            "allocation": ALL_CATEGORIES_SUM,
        }
        resp = await client.post(BASE_VALIDATE, json=payload)
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_valid_allocation_is_valid(self, client):
        payload = {
            "total_budget": 50000,
            "num_days": 5,
            "num_travelers": 2,
            "accommodation_style": "mid_range",
            "allocation": ALL_CATEGORIES_SUM,
        }
        resp = await client.post(BASE_VALIDATE, json=payload)
        data = resp.json()
        assert data["is_valid"] is True
        assert data["errors"] == []

    @pytest.mark.asyncio
    async def test_sum_mismatch_detected(self, client):
        """Allocation sums to 48500, not 50000 → should catch mismatch."""
        allocation = {**ALL_CATEGORIES_SUM, "misc": 0}  # Remove 1500
        payload = {
            "total_budget": 50000,
            "num_days": 5,
            "num_travelers": 2,
            "accommodation_style": "mid_range",
            "allocation": allocation,
        }
        resp = await client.post(BASE_VALIDATE, json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_valid"] is False
        assert len(data["errors"]) > 0

    @pytest.mark.asyncio
    async def test_emergency_below_floor_detected(self, client):
        """Emergency reserve below ₹500 → invalid."""
        allocation = {**ALL_CATEGORIES_SUM, "emergency": 100, "misc": 1900}
        payload = {
            "total_budget": 50000,
            "num_days": 5,
            "num_travelers": 2,
            "accommodation_style": "mid_range",
            "allocation": allocation,
        }
        resp = await client.post(BASE_VALIDATE, json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_valid"] is False

    @pytest.mark.asyncio
    async def test_response_has_required_fields(self, client):
        payload = {
            "total_budget": 50000,
            "num_days": 5,
            "num_travelers": 2,
            "accommodation_style": "mid_range",
            "allocation": ALL_CATEGORIES_SUM,
        }
        resp = await client.post(BASE_VALIDATE, json=payload)
        data = resp.json()
        assert "is_valid" in data
        assert "errors" in data
        assert "total_budget" in data
        assert "total_allocated" in data
        assert "unallocated" in data

    @pytest.mark.asyncio
    async def test_unallocated_correct_for_valid_allocation(self, client):
        payload = {
            "total_budget": 50000,
            "num_days": 5,
            "num_travelers": 2,
            "accommodation_style": "mid_range",
            "allocation": ALL_CATEGORIES_SUM,
        }
        resp = await client.post(BASE_VALIDATE, json=payload)
        data = resp.json()
        assert Decimal(str(data["unallocated"])) == Decimal("0")

    @pytest.mark.asyncio
    async def test_missing_allocation_returns_422(self, client):
        payload = {
            "total_budget": 50000,
            "num_days": 5,
            "num_travelers": 2,
            "accommodation_style": "mid_range",
        }
        resp = await client.post(BASE_VALIDATE, json=payload)
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_invalid_category_in_allocation_returns_422(self, client):
        payload = {
            "total_budget": 50000,
            "num_days": 5,
            "num_travelers": 2,
            "accommodation_style": "mid_range",
            "allocation": {**ALL_CATEGORIES_SUM, "luxuries": 1000},
        }
        resp = await client.post(BASE_VALIDATE, json=payload)
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_constraint_violation_detected(self, client):
        """Provide a min constraint that the given allocation violates."""
        payload = {
            "total_budget": 50000,
            "num_days": 5,
            "num_travelers": 2,
            "accommodation_style": "mid_range",
            "constraints": [{
                "category": "activities",
                "min_amount": 15000,
            }],
            "allocation": ALL_CATEGORIES_SUM,  # activities=5000 < 15000
        }
        resp = await client.post(BASE_VALIDATE, json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_valid"] is False

    @pytest.mark.asyncio
    async def test_partial_allocation_shows_unallocated(self, client):
        """Allocation only covers 30000 out of 50000."""
        partial = {cat: 3750 for cat in ALL_CATEGORIES_SUM.keys()}  # 30000 total
        payload = {
            "total_budget": 50000,
            "num_days": 5,
            "num_travelers": 2,
            "accommodation_style": "mid_range",
            "allocation": partial,
        }
        resp = await client.post(BASE_VALIDATE, json=payload)
        data = resp.json()
        assert Decimal(str(data["unallocated"])) > Decimal("0")
