"""Build local demo days from the same route as the provider prompts."""

import json

from services.route_plan import clock, route_plan, snapshot, minutes
from services.ai.provider.dev_responses import build_analysis_response, build_strategy_response


def route_samples(trip):
    legs = route_plan(trip)
    names = " → ".join(leg["city"] for leg in legs)[:155]
    strategy = json.loads(build_strategy_response(trip.num_days, names))
    prefs = snapshot(trip).get("preferences", {})
    diet = ", ".join(prefs.get("dietary", [])).replace("_", " ")
    days = []
    for leg in legs:
        city = leg["city"]
        stay = next(iter(leg["hotels"]), None)
        sights = iter(leg["sights"])
        arrival = leg["arrival"]
        offset = (arrival or 0) // 1440
        service = leg["service"]
        depart = next(
            (minutes(o["departure"]) for o in leg["options"] if o["name"] == service),
            minutes(snapshot(trip).get("preferred_departure", "08:00")),
        )
        for local in range(leg["days"]):
            n = leg["start"] + local
            activities = []

            def add(t, kind, name, detail, duration=60, location=None):
                activities.append(
                    dict(
                        sequence=len(activities) + 1,
                        time=clock(t),
                        activity_type=kind,
                        title=name[:200],
                        description=detail,
                        duration_minutes=duration,
                        location_name=location,
                    )
                )

            theme = "transit" if local < offset else "arrival" if local == offset else "exploration"
            if n == 1:
                theme = "arrival"
            elif n == trip.num_days:
                theme = "departure"
            strategy["days"][n - 1].update(
                theme=theme, reason=f"Day {n} in the {city} part of the route."
            )
            title = (
                city
                + " · "
                + (
                    "On the way"
                    if local < offset
                    else "Settle in"
                    if local == offset
                    else "Explore"
                )
            )
            if local == 0:
                add(
                    depart,
                    "transport_depart",
                    service or f"Travel to {city}",
                    f"From {leg['origin']} to {city}. Confirm departure, stops and transfers before leaving.",
                    max(5, min(1440 - depart, (arrival - depart) if arrival else 60)),
                )
            if local < offset and local > 0:
                add(
                    480,
                    "rest",
                    f"Continue towards {city}",
                    "Leave the day open for travel and meal breaks.",
                )
            ready = 510
            if local == offset:
                # Without a known route, leave arrival day flexible rather than
                # scheduling a check-in before a transfer can be confirmed.
                land = arrival % 1440 if arrival is not None else 1440
                ready = land + 90
                if local > 0 or (arrival is not None and land < 1380):
                    add(
                        land,
                        "transport_arrive",
                        f"Transfer to {leg['area']}",
                        "Collect luggage and confirm the route to your accommodation.",
                        max(5, min(60, 1440 - land)),
                    )
                if ready < 1350:
                    add(
                        ready,
                        "hotel_checkin",
                        stay or f"Bag drop in {city}",
                        leg["room"] + ". Ask about early check-in or luggage storage.",
                        30,
                        stay,
                    )
                    ready += 60
            if local >= offset:
                for t in (540, 870):
                    if t < ready or (t == 870 and prefs.get("pace") == "relaxed" and ready <= 540):
                        continue
                    place = next(sights, None)
                    if place:
                        add(
                            t,
                            "attraction",
                            place,
                            f"Check opening times and entry rules for {place}. Leave time to get back to {leg['area']}.",
                            90,
                            place,
                        )
                        title = (
                            city + " · " + place
                            if "Explore" in title or "Settle in" in title
                            else title
                        )
                    else:
                        add(
                            t,
                            "free_time",
                            f"{city} neighbourhood walk"
                            if t == 540
                            else f"Explore a local market in {city}",
                            "Ask your host for a walkable route and a local snack stop.",
                        )
                if ready <= 1170:
                    food = leg["food"]
                    meal = food[local % len(food)] if food else f"Local dining near {leg['area']}"
                    add(
                        1170,
                        "meal",
                        meal,
                        "Confirm opening hours"
                        + (
                            f" and ask about {diet} options before ordering."
                            if diet
                            else " and ask for a regional speciality."
                        ),
                        60,
                        meal,
                    )
                elif local == offset:
                    title = city + (" · Late arrival" if arrival is not None else " · Confirm travel time")
            days.append(
                dict(
                    day_number=n,
                    title=title[:200],
                    activities=activities,
                    hotel_name=stay if local >= offset else None,
                    hotel_zone=leg["area"],
                    ai_notes=leg["tip"]
                    if local >= offset
                    else "Keep this day free for the overnight journey.",
                )
            )
    return [
        build_analysis_response(names),
        json.dumps(strategy),
        json.dumps(
            dict(
                days=days,
                overall_confidence=0.8,
                planning_notes="Allow for transfers. Check all times, rooms and menus directly.",
            )
        ),
    ]
