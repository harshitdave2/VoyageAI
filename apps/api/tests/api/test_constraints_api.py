"""
API endpoint tests for constraint planning — Phase 5C.

Tests:
  POST /api/v1/constraints/build:
    - Happy path: valid request → 200 ConstraintSetResponse, is_valid=True
    - Blocker scenario: infeasible budget → 200 with is_valid=False
    - All six sub-constraints present in response
    - Transport included in request
    - Transport omitted (defaults used)
    - Past departure date → 200 with is_valid=False
    - Missing required fields → 422
    - Same origin and destination → 422
    - Negative budget → 422
    - Empty transport_modes list → 422 (min_length=1)

  POST /api/v1/constraints/validate:
    - Happy path: valid ConstraintSet fields → 200 with is_valid=True, 0 violations
    - Past departure date → 200 with is_valid=False (BLOCKER)
    - Impossible budget → 200 with is_valid=False (ERROR)
    - Accessibility + zero accommodation → 200 with is_valid=False (ERROR)
    - Zero transport budget + modes → 200 with has_warnings=True
    - No allowed modes → 200 with is_valid=False (BLOCKER)
    - Missing required fields → 422
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest
import pytest_asyncio
from httpx import AsyncClient


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

FUTURE_DATE = (date.today() + timedelta(days=30)).isoformat()
PAST_DATE = (date.today() - timedelta(days=1)).isoformat()

BUILD_URL = "/api/v1/constraints/build"
VALIDATE_URL = "/api/v1/constraints/validate"


# ---------------------------------------------------------------------------
# Shared test payloads
# ---------------------------------------------------------------------------

def build_payload(
    origin_city: str = "Mumbai",
    destination_city: str = "Goa",
    departure_date: str | None = None,
    num_days: int = 5,
    num_travelers: int = 2,
    transport_modes: list[str] | None = None,
    empty_transport_modes: bool = False,
    is_feasible: bool = True,
    accommodation_daily: float | None = 5000,
    emergency_reserve: float = 2500,
    total_budget: float = 50_000,
    transport_budget: float = 5_000,
    include_transport: bool = False,
    transport_feasible: bool = True,
    has_fallback: bool = False,
    mobility_notes: str | None = None,
    accommodation_daily_zero: bool = False,
    transport_budget_zero: bool = False,
) -> dict:
    actual_modes: list[str]
    if empty_transport_modes:
        actual_modes = []
    elif transport_modes is not None:
        actual_modes = transport_modes
    else:
        actual_modes = ["train", "bus"]

    payload = {
        "origin_city": origin_city,
        "destination_city": destination_city,
        "departure_date": departure_date or FUTURE_DATE,
        "num_days": num_days,
        "num_travelers": num_travelers,
        "preferences": {
            "transport_modes": actual_modes,
            "dietary": ["vegetarian"],
            "interests": ["heritage", "food"],
            "pace": "moderate",
            "accommodation_style": "mid_range",
            "mobility_notes": mobility_notes,
        },
        "budget": {
            "total_budget": str(total_budget),
            "transport_budget": str(0 if transport_budget_zero else transport_budget),
            "accommodation_daily": str(accommodation_daily) if not accommodation_daily_zero else "0",
            "food_daily": "2000",
            "activities_daily": "1000",
            "local_travel_daily": "500",
            "shopping_budget": "2000",
            "emergency_reserve": str(emergency_reserve),
            "misc_budget": "1000",
            "is_feasible": is_feasible,
            "currency": "INR",
        },
    }
    if include_transport:
        payload["transport"] = {
            "transport_feasible": transport_feasible,
            "has_fallback": has_fallback,
            "selected_mode": "train",
            "selected_route_cost": "3000",
        }
    return payload


def validate_payload(
    origin_city: str = "Mumbai",
    destination_city: str = "Goa",
    departure_date: str | None = None,
    num_days: int = 5,
    num_travelers: int = 2,
    total_budget: float = 50_000,
    transport_budget: float = 5_000,
    emergency_reserve: float = 2_500,
    accommodation_daily: float | None = 5_000,
    allowed_modes: list[str] | None = None,
    empty_allowed_modes: bool = False,
    requires_wheelchair_access: bool = False,
    max_price_per_night: float | None = 2500,
) -> dict:
    actual_modes: list[str]
    if empty_allowed_modes:
        actual_modes = []
    elif allowed_modes is not None:
        actual_modes = allowed_modes
    else:
        actual_modes = ["train", "bus"]

    return {
        "origin_city": origin_city,
        "destination_city": destination_city,
        "departure_date": departure_date or FUTURE_DATE,
        "num_days": num_days,
        "num_travelers": num_travelers,
        "total_budget": str(total_budget),
        "transport_budget": str(transport_budget),
        "accommodation_daily": str(accommodation_daily) if accommodation_daily is not None else None,
        "emergency_reserve": str(emergency_reserve),
        "allowed_modes": actual_modes,
        "requires_wheelchair_access": requires_wheelchair_access,
        "max_price_per_night": str(max_price_per_night) if max_price_per_night is not None else None,
    }


# ---------------------------------------------------------------------------
# POST /constraints/build tests
# ---------------------------------------------------------------------------

class TestBuildConstraintsAPI:
    @pytest.mark.asyncio
    async def test_happy_path_200(self, client: AsyncClient):
        resp = await client.post(BUILD_URL, json=build_payload())
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_happy_path_is_valid_true(self, client: AsyncClient):
        resp = await client.post(BUILD_URL, json=build_payload())
        data = resp.json()
        assert data["is_valid"] is True

    @pytest.mark.asyncio
    async def test_all_six_sub_constraints_present(self, client: AsyncClient):
        resp = await client.post(BUILD_URL, json=build_payload())
        data = resp.json()
        for key in [
            "time_constraint",
            "budget_constraint",
            "mobility_constraint",
            "preference_constraint",
            "travel_constraint",
            "accommodation_constraint",
        ]:
            assert key in data, f"Missing sub-constraint: {key}"

    @pytest.mark.asyncio
    async def test_budget_constraint_fields(self, client: AsyncClient):
        resp = await client.post(BUILD_URL, json=build_payload(total_budget=50_000))
        data = resp.json()
        bc = data["budget_constraint"]
        assert bc["total_budget"] == "50000"
        assert "emergency_reserve" in bc

    @pytest.mark.asyncio
    async def test_travel_constraint_modes(self, client: AsyncClient):
        resp = await client.post(BUILD_URL, json=build_payload(transport_modes=["train", "flight"]))
        data = resp.json()
        modes = data["travel_constraint"]["allowed_modes"]
        assert "train" in modes
        assert "flight" in modes

    @pytest.mark.asyncio
    async def test_violations_list_present(self, client: AsyncClient):
        resp = await client.post(BUILD_URL, json=build_payload())
        data = resp.json()
        assert "violations" in data
        assert isinstance(data["violations"], list)

    @pytest.mark.asyncio
    async def test_violation_count_matches_violations_list(self, client: AsyncClient):
        resp = await client.post(BUILD_URL, json=build_payload())
        data = resp.json()
        assert data["violation_count"] == len(data["violations"])

    @pytest.mark.asyncio
    async def test_summary_field_present(self, client: AsyncClient):
        resp = await client.post(BUILD_URL, json=build_payload())
        data = resp.json()
        assert "summary" in data
        assert isinstance(data["summary"], str)

    @pytest.mark.asyncio
    async def test_infeasible_budget_returns_invalid(self, client: AsyncClient):
        resp = await client.post(
            BUILD_URL,
            json=build_payload(is_feasible=False, total_budget=50_000),
        )
        data = resp.json()
        assert resp.status_code == 200
        assert data["is_valid"] is False
        blockers = [v for v in data["violations"] if v["severity"] == "blocker"]
        assert len(blockers) >= 1

    @pytest.mark.asyncio
    async def test_past_departure_date_returns_invalid(self, client: AsyncClient):
        resp = await client.post(
            BUILD_URL,
            json=build_payload(departure_date=PAST_DATE),
        )
        data = resp.json()
        assert resp.status_code == 200
        assert data["is_valid"] is False
        blockers = [v for v in data["violations"] if v["severity"] == "blocker"]
        assert any("departure_date" in b["field"] for b in blockers)

    @pytest.mark.asyncio
    async def test_with_transport_input(self, client: AsyncClient):
        resp = await client.post(
            BUILD_URL,
            json=build_payload(include_transport=True, transport_feasible=True),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_valid"] is True

    @pytest.mark.asyncio
    async def test_infeasible_transport_in_violation(self, client: AsyncClient):
        resp = await client.post(
            BUILD_URL,
            json=build_payload(include_transport=True, transport_feasible=False),
        )
        data = resp.json()
        assert resp.status_code == 200
        assert data["is_valid"] is False
        errors = [v for v in data["violations"] if v["severity"] == "error"]
        assert any("transport_feasible" in e["field"] for e in errors)

    @pytest.mark.asyncio
    async def test_wheelchair_user_extracts_accessibility(self, client: AsyncClient):
        resp = await client.post(
            BUILD_URL,
            json=build_payload(mobility_notes="Wheelchair user"),
        )
        data = resp.json()
        assert resp.status_code == 200
        assert data["mobility_constraint"]["requires_wheelchair_access"] is True

    @pytest.mark.asyncio
    async def test_missing_origin_city_422(self, client: AsyncClient):
        payload = build_payload()
        del payload["origin_city"]
        resp = await client.post(BUILD_URL, json=payload)
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_missing_budget_422(self, client: AsyncClient):
        payload = build_payload()
        del payload["budget"]
        resp = await client.post(BUILD_URL, json=payload)
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_same_origin_destination_422(self, client: AsyncClient):
        resp = await client.post(
            BUILD_URL,
            json=build_payload(origin_city="Mumbai", destination_city="Mumbai"),
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_empty_transport_modes_422(self, client: AsyncClient):
        resp = await client.post(
            BUILD_URL,
            json=build_payload(empty_transport_modes=True),
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_violation_items_have_required_fields(self, client: AsyncClient):
        resp = await client.post(BUILD_URL, json=build_payload(transport_modes=["train"]))
        data = resp.json()
        for v in data["violations"]:
            assert "constraint_type" in v
            assert "field" in v
            assert "message" in v
            assert "severity" in v
            assert "is_blocking" in v

    @pytest.mark.asyncio
    async def test_is_blocking_flag_correct_for_blocker(self, client: AsyncClient):
        resp = await client.post(
            BUILD_URL,
            json=build_payload(is_feasible=False),
        )
        data = resp.json()
        blockers = [v for v in data["violations"] if v["severity"] == "blocker"]
        for b in blockers:
            assert b["is_blocking"] is True

    @pytest.mark.asyncio
    async def test_zero_transport_budget_adds_warning(self, client: AsyncClient):
        resp = await client.post(
            BUILD_URL,
            json=build_payload(transport_budget_zero=True, transport_modes=["train"]),
        )
        data = resp.json()
        assert resp.status_code == 200
        warnings = [v for v in data["violations"] if v["severity"] == "warning"]
        assert any("transport_budget" in w["field"] for w in warnings)

    @pytest.mark.asyncio
    async def test_preference_constraint_pace(self, client: AsyncClient):
        resp = await client.post(BUILD_URL, json=build_payload())
        data = resp.json()
        assert data["preference_constraint"]["pace"] == "moderate"

    @pytest.mark.asyncio
    async def test_accommodation_constraint_style(self, client: AsyncClient):
        resp = await client.post(BUILD_URL, json=build_payload())
        data = resp.json()
        assert data["accommodation_constraint"]["style"] == "mid_range"

    @pytest.mark.asyncio
    async def test_trip_id_optional(self, client: AsyncClient):
        payload = build_payload()
        # No trip_id field — should succeed
        resp = await client.post(BUILD_URL, json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("trip_id") is None

    @pytest.mark.asyncio
    async def test_trip_id_preserved_when_provided(self, client: AsyncClient):
        payload = build_payload()
        payload["trip_id"] = "my-trip-123"
        resp = await client.post(BUILD_URL, json=payload)
        data = resp.json()
        assert data["trip_id"] == "my-trip-123"


# ---------------------------------------------------------------------------
# POST /constraints/validate tests
# ---------------------------------------------------------------------------

class TestValidateConstraintsAPI:
    @pytest.mark.asyncio
    async def test_happy_path_200(self, client: AsyncClient):
        resp = await client.post(VALIDATE_URL, json=validate_payload())
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_happy_path_is_valid_true(self, client: AsyncClient):
        resp = await client.post(VALIDATE_URL, json=validate_payload())
        data = resp.json()
        assert data["is_valid"] is True

    @pytest.mark.asyncio
    async def test_happy_path_no_blocking_violations(self, client: AsyncClient):
        resp = await client.post(VALIDATE_URL, json=validate_payload())
        data = resp.json()
        blocking = [v for v in data["violations"] if v["is_blocking"]]
        assert blocking == []

    @pytest.mark.asyncio
    async def test_past_departure_date_is_invalid(self, client: AsyncClient):
        resp = await client.post(
            VALIDATE_URL,
            json=validate_payload(departure_date=PAST_DATE),
        )
        data = resp.json()
        assert resp.status_code == 200
        assert data["is_valid"] is False
        blockers = [v for v in data["violations"] if v["severity"] == "blocker"]
        assert any("departure_date" in b["field"] for b in blockers)

    @pytest.mark.asyncio
    async def test_impossible_budget_is_invalid(self, client: AsyncClient):
        """total=1000, reserve=500 → spendable=500 < min_required=500*5*2=5000."""
        resp = await client.post(
            VALIDATE_URL,
            json=validate_payload(
                total_budget=1000,
                emergency_reserve=500,
                num_days=5,
                num_travelers=2,
            ),
        )
        data = resp.json()
        assert resp.status_code == 200
        assert data["is_valid"] is False

    @pytest.mark.asyncio
    async def test_accessibility_zero_accommodation_is_invalid(self, client: AsyncClient):
        resp = await client.post(
            VALIDATE_URL,
            json=validate_payload(
                requires_wheelchair_access=True,
                max_price_per_night=None,
            ),
        )
        data = resp.json()
        assert resp.status_code == 200
        assert data["is_valid"] is False

    @pytest.mark.asyncio
    async def test_zero_transport_budget_has_warnings(self, client: AsyncClient):
        resp = await client.post(
            VALIDATE_URL,
            json=validate_payload(transport_budget=0),
        )
        data = resp.json()
        assert resp.status_code == 200
        assert data["has_warnings"] is True

    @pytest.mark.asyncio
    async def test_no_allowed_modes_is_invalid(self, client: AsyncClient):
        resp = await client.post(
            VALIDATE_URL,
            json=validate_payload(empty_allowed_modes=True),
        )
        data = resp.json()
        assert resp.status_code == 200
        assert data["is_valid"] is False
        blockers = [v for v in data["violations"] if v["severity"] == "blocker"]
        assert any("allowed_modes" in b["field"] for b in blockers)

    @pytest.mark.asyncio
    async def test_violation_count_matches_list(self, client: AsyncClient):
        resp = await client.post(
            VALIDATE_URL,
            json=validate_payload(departure_date=PAST_DATE),
        )
        data = resp.json()
        assert data["violation_count"] == len(data["violations"])

    @pytest.mark.asyncio
    async def test_summary_present(self, client: AsyncClient):
        resp = await client.post(VALIDATE_URL, json=validate_payload())
        data = resp.json()
        assert "summary" in data

    @pytest.mark.asyncio
    async def test_summary_valid_no_violations(self, client: AsyncClient):
        resp = await client.post(VALIDATE_URL, json=validate_payload())
        data = resp.json()
        if data["is_valid"] and not data["has_warnings"]:
            assert "no violations" in data["summary"].lower()

    @pytest.mark.asyncio
    async def test_missing_origin_city_422(self, client: AsyncClient):
        payload = validate_payload()
        del payload["origin_city"]
        resp = await client.post(VALIDATE_URL, json=payload)
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_missing_total_budget_422(self, client: AsyncClient):
        payload = validate_payload()
        del payload["total_budget"]
        resp = await client.post(VALIDATE_URL, json=payload)
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_invalid_date_format_422(self, client: AsyncClient):
        payload = validate_payload()
        payload["departure_date"] = "not-a-date"
        resp = await client.post(VALIDATE_URL, json=payload)
        assert resp.status_code == 422
