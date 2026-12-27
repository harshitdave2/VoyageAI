from datetime import date, timedelta
from types import SimpleNamespace
import pytest
from pydantic import ValidationError

from schemas.itinerary_gen import ItineraryLLMResponse
from schemas.trip import TripRequest
from services.ai.provider.route_samples import route_samples
from services.route_plan import route_plan


def trip(**changes):
    start = date.today() + timedelta(days=7)
    data = dict(
        origin_city=" Jaipur ",
        destination_city=" goa ",
        additional_destinations=["mumbai", "Bangalore"],
        departure_date=start + timedelta(days=(4 - start.weekday()) % 7),
        num_days=7,
        total_budget=80000,
        num_travelers=3,
        preferences={"transport_modes": ["train"]},
    )
    raw = TripRequest.model_validate({**data, **changes})
    return SimpleNamespace(**raw.model_dump(), raw_request=raw.model_dump(mode="json"))


@pytest.mark.parametrize(
    "bad",
    [
        {"additional_destinations": ["  "]},
        {"additional_destinations": ["Goa"]},
        {"additional_destinations": ["Mumbai", "Bombay"]},
        {"stop_days": [3, 3, 3]},
        {"stop_days": [7]},
        {"num_days": 2},
        {"preferred_departure": "24:30"},
        {"additional_destinations": ["Aaa", "Bbb"] * 5},
    ],
)
def test_invalid_routes(bad):
    with pytest.raises(ValidationError):
        trip(**bad)


def test_route_and_overnight():
    obj = trip()
    legs = route_plan(obj)
    assert [l["days"] for l in legs] == [3, 2, 2]
    assert [l["start"] for l in legs] == [1, 4, 6]
    assert legs[0]["arrival"] == 1440 + 14 * 60 + 20
    assert 1200 < legs[0]["km"] < 1500
    assert legs[2]["origin"] == "Mumbai" and "rooms" in legs[2]["room"]
    assert all(o["mode"] == "train" for l in legs for o in l["options"])
    days = ItineraryLLMResponse.model_validate_json(route_samples(obj)[2]).days
    assert len(days) == 7
    assert len(days[0].activities) == 1
    assert days[1].activities[0].time == "14:20"
    assert days[3].title.startswith("Mumbai")
    assert days[5].title.startswith("Bangalore")


def test_weekday_exclusion_and_fallback():
    obj = trip()
    obj.departure_date += timedelta(days=1)
    first = route_plan(obj)[0]
    assert first["options"] == [] and first["notices"] and first["estimates"]["train"]
    unknown = route_plan(trip(destination_city="Small town", additional_destinations=[]))[0]
    assert not unknown["options"] and unknown["km"] is None and unknown["arrival"] is None


def test_explicit_days_and_flight_only():
    legs = route_plan(trip(stop_days=[2, 4, 1], preferences={"transport_modes": ["flight"]}))
    assert [l["start"] for l in legs] == [1, 3, 7]
    assert all(o["mode"] == "flight" for l in legs for o in l["options"])
    assert legs[1]["hotels"] and legs[2]["food"]
