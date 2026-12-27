"""Run against a disposable local dev database. Creates a user and one trip."""
import json
import uuid
from datetime import date, timedelta

import httpx

with httpx.Client(base_url="http://127.0.0.1:8000/api/v1/", timeout=90, trust_env=False) as client:
    def check(response, expected=200):
        print(response.request.url.path, response.status_code)
        if response.status_code != expected:
            raise RuntimeError(response.text[:400])
        return response

    health = check(client.get("health")).json()
    assert health["status"] == "ok", health
    assert health.get("planner_mode") == "demo", "Only run against the sample planner"
    credentials = {"email": f"test-{uuid.uuid4().hex}@example.com", "password": f"Trip9{uuid.uuid4().hex}"}
    check(client.post("auth/register", json={**credentials, "full_name": "Demo Traveller"}), 201)
    token = check(client.post("auth/login", json=credentials)).json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    check(client.get("auth/me"))
    payload = dict(origin_city="Delhi", destination_city="Jaipur",
                   departure_date=str(date.today() + timedelta(days=14)),
                   num_days=3, total_budget=30000, num_travelers=2,
                   preferences={"transport_modes": ["train"]})
    trip = check(client.post("trips", json=payload), 201).json()
    request = {"trip_id": trip["trip_id"]}
    stream = check(client.post("generate", json=request))
    events = [json.loads(line[6:]) for line in stream.iter_lines() if line.startswith("data: ")]
    print([e["type"] for e in events])
    assert events[-1]["type"] == "done", events[-1]
    saved = check(client.get("itinerary/" + events[-1]["itinerary_id"])).json()
    assert len(saved["day_plans"]) == 3
    assert saved["outbound_transport"]["selected_option"]["destination"] == "Jaipur"
    assert float(saved["budget_allocation"]["total_budget"]) == 30000
    assert saved["generation_meta"]["model"].startswith("mock")
    check(client.post("generate", json=request), 409)
    detail = check(client.get("trips/" + trip["trip_id"])).json()
    assert detail["status"] == "completed"
    assert detail["itinerary_id"] == saved["itinerary_id"]
    path = "trips/" + trip["trip_id"] + "/companion"
    options = check(client.get(path)).json()
    assert options["hotels"] and options["places"] and options["routes"]
    book = options["book"]
    book["expenses"] = [dict(label="Lunch", category="Food", paise=55050, payer=2, day=1)]
    saved_book = check(client.put(path, json=book)).json()
    check(client.put(path, json=book), 409)
    assert check(client.get(path)).json()["book"] == saved_book
    check(client.put(path, json={**saved_book, "memories":[dict(day=4, text="Invalid")]}), 422)
    journey = dict(payload, origin_city="Jaipur", destination_city="Goa",
                   additional_destinations=["Mumbai","Bengaluru"], preferred_departure="10:00",
                   stop_days=[2, 2, 2], num_days=6, total_budget=85000,
                   preferences={"transport_modes":["train","flight"]})
    check(client.post("trips", json={**journey, "num_days":2}), 422)
    multi = check(client.post("trips", json=journey), 201).json()["trip_id"]
    multi_path = "trips/" + multi
    check(client.put(multi_path, json={"stop_days":[1, 2, 2]}), 422)
    stream = check(client.post("generate", json={"trip_id":multi}))
    done = [json.loads(line[6:]) for line in stream.iter_lines() if line.startswith("data: ")][-1]
    assert done["type"] == "done", done
    route = check(client.get(multi_path)).json()
    assert [leg["origin"] for leg in route["legs"]] == ["Jaipur","Goa","Mumbai"]
    assert route["legs"][1]["options"] and route["preferred_departure"] == "10:00"
    plans = check(client.get("itinerary/"+done["itinerary_id"])).json()["day_plans"]
    assert [day["title"].split(" · ")[0] for day in plans] == ["Goa"]*2+["Mumbai"]*2+["Bengaluru"]*2
    other = check(client.post("auth/register", json={**credentials, "email": f"other-{uuid.uuid4().hex}@example.com", "full_name": "Other"}), 201)
    client.headers["Authorization"] = "Bearer " + other.json()["access_token"]
    check(client.get("itinerary/" + saved["itinerary_id"]), 403)
    check(client.get(path), 404)
    check(client.put(path, json=saved_book), 404)
