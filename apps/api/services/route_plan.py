"""Offline India route planner. Times use IST. Reference services are never inventory."""

from datetime import timedelta
from math import asin, cos, radians, sin, sqrt, ceil

ALIASES = {
    "Bombay": "Mumbai",
    "Bangalore": "Bengaluru",
    "Mysore": "Mysuru",
    "New Delhi": "Delhi",
    "Panjim": "Panaji",
    "Margao": "Madgaon",
    "Cochin": "Kochi",
    "Calcutta": "Kolkata",
    "Madras": "Chennai",
    "Pondicherry": "Puducherry",
    "Mangalore": "Mangaluru",
}

# Approximate city centres. Goa uses Panaji as the base.
CENTRES = {
    "Jaipur": (26.91, 75.79),
    "Mumbai": (19.08, 72.88),
    "Goa": (15.49, 73.83),
    "Bengaluru": (12.97, 77.59),
    "Delhi": (28.61, 77.21),
    "Udaipur": (24.59, 73.71),
    "Mysuru": (12.30, 76.64),
    "Pune": (18.52, 73.86),
    "Agra": (27.18, 78.01),
    "Chennai": (13.08, 80.27),
    "Kolkata": (22.57, 88.36),
    "Ahmedabad": (23.02, 72.57),
    "Hyderabad": (17.39, 78.49),
    "Kochi": (9.93, 76.27),
    "Munnar": (10.09, 77.06),
    "Ooty": (11.41, 76.70),
    "Darjeeling": (27.04, 88.26),
    "Manali": (32.24, 77.19),
    "Shimla": (31.10, 77.17),
    "Amritsar": (31.63, 74.87),
    "Varanasi": (25.32, 82.97),
    "Jaisalmer": (26.92, 70.91),
    "Jodhpur": (26.24, 73.02),
    "Pushkar": (26.49, 74.55),
    "Ajmer": (26.45, 74.64),
    "Bikaner": (28.02, 73.31),
    "Mount Abu": (24.59, 72.71),
    "Lucknow": (26.85, 80.95),
    "Bhopal": (23.26, 77.41),
    "Indore": (22.72, 75.86),
    "Surat": (21.17, 72.83),
    "Vadodara": (22.31, 73.18),
    "Rishikesh": (30.09, 78.27),
    "Haridwar": (29.95, 78.16),
    "Dehradun": (30.32, 78.03),
    "Chandigarh": (30.73, 76.78),
    "Srinagar": (34.08, 74.8),
    "Leh": (34.15, 77.58),
    "Guwahati": (26.14, 91.74),
    "Shillong": (25.58, 91.89),
    "Patna": (25.59, 85.14),
    "Puri": (19.81, 85.83),
    "Bhubaneswar": (20.3, 85.82),
    "Nagpur": (21.15, 79.09),
    "Nashik": (20, 73.79),
    "Lonavala": (18.75, 73.41),
    "Hampi": (15.34, 76.46),
    "Gokarna": (14.55, 74.32),
    "Mangaluru": (12.91, 74.86),
    "Coorg": (12.42, 75.74),
    "Udupi": (13.34, 74.74),
    "Hubballi": (15.36, 75.12),
    "Alappuzha": (9.5, 76.34),
    "Thiruvananthapuram": (8.52, 76.94),
    "Varkala": (8.74, 76.72),
    "Coimbatore": (11, 76.96),
    "Madurai": (9.92, 78.12),
    "Puducherry": (11.94, 79.81),
    "Visakhapatnam": (17.69, 83.22),
    "Navi Mumbai": (19.03, 73.03),
    "Mumbra": (19.17, 73.03),
    "Mumbai Suburban": (19.12, 72.87),
    "Panaji": (15.49, 73.83),
    "Madgaon": (15.28, 73.96),
    "Mahabaleshwar": (17.92, 73.66),
    "Chhatrapati Sambhajinagar": (19.88, 75.34),
    "Thane": (19.22, 72.98),
    "Chikmagalur": (13.32, 75.77),
    "Badami": (15.92, 75.68),
    "Belagavi": (15.85, 74.5),
    "Calangute": (15.54, 73.76),
    "Vasco Da Gama": (15.4, 73.81),
    "Kota": (25.18, 75.86),
    "Sawai Madhopur": (26.02, 76.36),
    "Wayanad": (11.62, 76.08),
    "Kozhikode": (11.26, 75.78),
    "Kumarakom": (9.62, 76.43),
    "Rameswaram": (9.29, 79.31),
    "Kodaikanal": (10.24, 77.49),
    "Kanyakumari": (8.09, 77.54),
    "Ayodhya": (26.79, 82.2),
    "Mathura": (27.49, 77.67),
    "Vrindavan": (27.58, 77.7),
    "Prayagraj": (25.44, 81.85),
    "Noida": (28.54, 77.39),
    "Bhuj": (23.24, 69.67),
    "Rajkot": (22.3, 70.8),
    "Dwarka": (22.24, 68.97),
    "Gandhinagar": (23.22, 72.65),
    "Dharamshala": (32.22, 76.32),
    "Kasol": (32.01, 77.31),
    "Kullu": (31.96, 77.11),
    "Dalhousie": (32.54, 75.97),
    "Nainital": (29.39, 79.45),
    "Mussoorie": (30.46, 78.07),
    "Auli": (30.53, 79.57),
    "Siliguri": (26.73, 88.43),
    "Ujjain": (23.18, 75.79),
    "Gwalior": (26.22, 78.18),
    "Khajuraho": (24.83, 79.92),
    "Ludhiana": (30.9, 75.85),
    "Patiala": (30.34, 76.39),
    "Warangal": (17.97, 79.59),
    "Konark": (19.89, 86.09),
    "Tirupati": (13.63, 79.42),
    "Vijayawada": (16.51, 80.65),
    "Jammu": (32.73, 74.86),
    "Gangtok": (27.33, 88.61),
    "Port Blair": (11.62, 92.73),
    "Gurugram": (28.46, 77.03),
    "Bodh Gaya": (24.7, 84.99),
    "Raipur": (21.25, 81.63),
    "Ranchi": (23.34, 85.31),
    "Kohima": (25.67, 94.11),
    "Imphal": (24.82, 93.94),
    "Agartala": (23.83, 91.29),
    "Mapusa": (15.59, 73.81),
}

# Area, value / premium stays, food, sights, local advice. Verify rates and menus directly.
GUIDES = {
    "Goa": (
        "Panaji",
        ["Ginger Goa, Panjim", "Panjim Inn", "Vivanta Goa, Panaji"],
        ["Café Tato", "Ritz Classic", "Viva Panjim"],
        [
            "Fontainhas",
            "Miramar Beach",
            "Basilica of Bom Jesus",
            "Sé Cathedral",
            "Reis Magos Fort",
            "Dona Paula",
        ],
        "Choose one coast per day. Confirm GOI or GOX before booking your pickup. Madgaon station is south of Panaji.",
    ),
    "Mumbai": (
        "Fort & Colaba",
        ["Hotel Suba Palace", "Residency Hotel Fort", "The Taj Mahal Palace"],
        ["Kala Ghoda Café", "Café Mondegar", "Britannia & Co."],
        [
            "Gateway of India",
            "Colaba Causeway",
            "Chhatrapati Shivaji Maharaj Vastu Sangrahalaya",
            "Kala Ghoda",
            "Marine Drive",
            "Crawford Market",
        ],
        "Pair the Gateway with Colaba on foot. Leave a separate transfer window for the airport or LTT.",
    ),
    "Bengaluru": (
        "MG Road",
        ["Hotel Empire International Church Street", "The Chancery Hotel", "The Oberoi Bengaluru"],
        ["MTR, Lalbagh Road", "Vidyarthi Bhavan", "Koshy’s"],
        [
            "Cubbon Park",
            "Vidhana Soudha exterior",
            "Lalbagh Botanical Garden",
            "Basavanagudi",
            "Bangalore Palace",
            "Church Street",
        ],
        "Use the Purple Line around MG Road and Cubbon Park. Allow extra time for the airport outside the city.",
    ),
    "Mysuru": (
        "Palace district",
        ["Hotel Roopa", "Royal Orchid Metropole", "Radisson Blu Plaza Hotel Mysore"],
        ["Vinayaka Mylari", "Raju’s Dosa Point"],
        ["Mysore Palace", "Devaraja Market", "Chamundi Hill", "St Philomena’s Cathedral"],
        "Plan the palace and market together. Confirm illumination days before planning a night visit.",
    ),
    "Jaipur": (
        "Old City",
        ["Zostel Jaipur", "Hotel Arya Niwas", "Rambagh Palace"],
        ["Laxmi Mishthan Bhandar", "Rawat Misthan Bhandar", "Handi Restaurant"],
        [
            "Hawa Mahal",
            "City Palace",
            "Amber Fort",
            "Panna Meena ka Kund",
            "Jantar Mantar",
            "Johari Bazaar",
        ],
        "Photograph Hawa Mahal from across the street in morning light. Save Amber for a separate half day.",
    ),
    "Delhi": (
        "Connaught Place",
        ["Bloomrooms @ New Delhi Railway Station", "The Connaught", "The Imperial"],
        ["Saravana Bhavan, Janpath", "United Coffee House", "Karim’s, Jama Masjid"],
        [
            "India Gate",
            "National Gallery of Modern Art",
            "Red Fort",
            "Chandni Chowk",
            "Humayun’s Tomb",
            "Lodhi Garden",
        ],
        "Use the metro between districts. Check monument closing days before grouping Old Delhi sights.",
    ),
    "Udaipur": (
        "Lake Pichola",
        ["Zostel Udaipur", "Jagat Niwas Palace", "The Leela Palace Udaipur"],
        ["Jheel’s Ginger Coffee Bar", "Ambrai", "Millets of Mewar"],
        [
            "City Palace",
            "Jagdish Temple",
            "Bagore Ki Haveli",
            "Gangaur Ghat",
            "Fateh Sagar Lake",
            "Saheliyon Ki Bari",
        ],
        "Ask where taxis can stop near your stay. Reserve a lake boat slot before sunset.",
    ),
    "Agra": (
        "Taj Ganj",
        ["Joey’s Hostel Agra", "Taj Hotel & Convention Centre", "The Oberoi Amarvilas"],
        ["Dasaprakash", "Pinch of Spice"],
        ["Taj Mahal", "Agra Fort", "Mehtab Bagh", "Itmad-ud-Daulah"],
        "Keep the Taj Mahal off Fridays and check sunrise entry times.",
    ),
}
# Mode, public service, departure, elapsed minutes, optional operating weekdays (Mon=0).
SERVICES = {
    ("Jaipur", "Goa"): [
        ("train", "12978 Maru Sagar · JP – MAO", "12:15", 1565, [4]),
        ("flight", "IndiGo 6E 6977 · JAI – GOX", "05:45", 125, None),
        ("flight", "IndiGo 6E 6429 · JAI – GOI", "19:40", 140, None),
    ],
    ("Mumbai", "Goa"): [
        ("train", "12051 Jan Shatabdi · CSMT – MAO", "05:10", 560, None),
        ("train", "10103 Mandovi · CSMT – MAO", "07:10", 740, None),
        ("train", "20111 Konkan Kanya · CSMT – MAO", "23:02", 640, None),
        ("flight", "Air India AI 603 · BOM – GOI", "05:10", 70, None),
        ("flight", "Air India Express IX 2367 · BOM – GOI", "05:35", 75, None),
        ("flight", "IndiGo 6E 5064 · BOM – GOI", "12:05", 70, None),
    ],
    ("Bengaluru", "Mysuru"): [
        ("train", "12614 Wodeyar · SBC – MYS", "15:15", 150, None),
        ("train", "16216 Chamundi · SBC – MYS", "18:25", 165, None),
    ],
    ("Mysuru", "Bengaluru"): [
        ("train", "16215 Chamundi · MYS – SBC", "06:45", 170, None),
        ("train", "12613 Wodeyar · MYS – SBC", "11:30", 150, None),
    ],
    ("Goa", "Mumbai"): [
        ("train", "22230 Vande Bharat · MAO – CSMT", "14:40", 470, [0, 1, 2, 3, 5, 6]),
        ("train", "10104 Mandovi · MAO – CSMT", "09:15", 750, None),
        ("train", "12052 Jan Shatabdi · MAO – CSMT", "15:05", 545, None),
        ("train", "20112 Konkan Kanya · MAO – CSMT", "19:00", 640, None),
        ("flight", "Air India Express IX 2368 · GOI – BOM", "07:25", 80, None),
        ("flight", "IndiGo 6E 5018 · GOI – BOM", "09:55", 85, None),
        ("flight", "IndiGo 6E 5231 · GOI – BOM", "16:30", 85, None),
        ("flight", "Air India AI 2590 · GOI – BOM", "21:25", 80, None),
    ],
    ("Mumbai", "Bengaluru"): [
        ("train", "11301 Udyan · CSMT – SBC", "07:55", 1325, None),
        ("train", "11013 Coimbatore Express · LTT – SBC", "22:35", 1360, None),
        ("flight", "IndiGo 6E 5193 · BOM – BLR", "07:30", 105, None),
        ("flight", "Akasa Air QP 1332 · BOM – BLR", "08:50", 90, None),
        ("flight", "Air India AI 2623 · BOM – BLR", "11:00", 105, None),
    ],
    ("Delhi", "Jaipur"): [
        ("train", "12015 Ajmer Shatabdi · NDLS – JP", "06:10", 270, None),
        ("train", "12986 Double Decker · DEE – JP", "17:25", 275, None),
        ("flight", "Air India AI 2577 · DEL – JAI", "06:10", 40, None),
        ("flight", "IndiGo 6E 2164 · DEL – JAI", "07:10", 45, None),
        ("flight", "IndiGo 6E 6076 · DEL – JAI", "15:45", 55, None),
    ],
}


def city_key(name):
    name = " ".join(name.split()).title()
    return ALIASES.get(name, name)


def snapshot(trip):
    raw = getattr(trip, "raw_request", None)
    return raw if isinstance(raw, dict) else {}


def distance(a, b):
    if a not in CENTRES or b not in CENTRES:
        return None
    x, y = map(radians, CENTRES[a])
    u, v = map(radians, CENTRES[b])
    h = sin((x - u) / 2) ** 2 + cos(x) * cos(u) * sin((y - v) / 2) ** 2
    return round(12742 * asin(sqrt(h)))


def minutes(value):
    h, m = map(int, value.split(":"))
    return h * 60 + m


def clock(n):
    return f"{n//60%24:02}:{n%60:02}"


def route_plan(trip):
    raw = snapshot(trip)
    cities = [trip.destination_city, *raw.get("additional_destinations", [])]
    preferences = raw.get("preferences") or {}
    modes = preferences.get("transport_modes") or ["train"]
    days, extra = divmod(trip.num_days, len(cities))
    allocation = raw.get("stop_days") or [days + (i < extra) for i in range(len(cities))]
    wanted = minutes(raw.get("preferred_departure", "08:00"))
    start = 1
    origin = trip.origin_city
    legs = []
    for city, length in zip(cities, allocation):
        date = trip.departure_date + timedelta(days=start - 1)
        a, b = city_key(origin), city_key(city)
        km = distance(a, b)
        hubs = {"Panaji": "Goa", "Madgaon": "Goa"}
        pair = (hubs.get(a, a), hubs.get(b, b))
        options = []
        notices = []
        for mode, name, departure, duration, week in SERVICES.get(pair, []):
            if mode not in modes:
                continue
            if week and date.weekday() not in week:
                notices.append(name + " · " + ("Fridays only" if week == [4] else "except Friday"))
                continue
            options.append(dict(mode=mode, name=name, departure=departure, duration=duration))

        def rank(o):
            return (o["duration"], abs(minutes(o["departure"]) - wanted))

        first = min(options, key=rank, default=None)
        # Estimates are time allowances, never a claim that a direct service exists.
        estimates = {}
        if km:
            for mode, speed in dict(train=58, flight=720, bus=45, car=55).items():
                if (
                    mode in modes
                    and not (mode != "flight" and "Port Blair" in (a, b))
                    and not (mode == "flight" and km < 100)
                ):
                    estimates[mode] = 15 * ceil(
                        (
                            km * (1 if mode == "flight" else 1.25) / speed * 60
                            + (45 if mode == "flight" else 0)
                        )
                        / 15
                    )
        arrival = None
        if first:
            arrival = minutes(first["departure"]) + first["duration"]
        elif estimates:
            arrival = wanted + min(estimates.values())
        area, hotels, food, sights, tip = GUIDES.get(
            b,
            (
                "City centre",
                [],
                [],
                [],
                "Pick a base close to your first stop and check the last connection back.",
            ),
        )
        style = preferences.get("accommodation_style", "mid_range")
        index = {"hostel": 0, "budget": 0, "luxury": 2}.get(style, 1)
        target = round(
            float(trip.total_budget)
            * 0.35
            / max(1, trip.num_days - 1)
            / ceil(trip.num_travelers / 2)
        )
        if hotels:
            hotels = [hotels[index]] + [h for h in hotels if h != hotels[index]]
        people = trip.num_travelers
        room = (
            "Single room"
            if people == 1
            else "Twin or double room"
            if people == 2
            else f"{ceil(people/2)} rooms · ask for connecting rooms"
        )
        if style == "hostel":
            target = round(float(trip.total_budget) * 0.35 / max(1, trip.num_days - 1) / people)
            room = f"{people} hostel bed(s) · check locker access"
        legs.append(
            dict(
                origin=origin,
                city=city,
                start=start,
                days=length,
                date=date.isoformat(),
                km=km,
                options=options,
                notices=notices,
                estimates=estimates,
                area=area,
                hotels=hotels,
                food=food,
                sights=sights,
                tip=tip,
                room=room,
                room_target=target,
                arrival=arrival,
                service=first["name"] if first else None,
            )
        )
        start += length
        origin = city
    return legs
