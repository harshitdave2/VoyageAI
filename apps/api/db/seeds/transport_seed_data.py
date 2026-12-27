"""
Seed transport data — static in-memory route dataset for development and testing.

City pairs covered (both directions):
  Delhi ↔ Mumbai      (train × 2, flight × 3, bus × 1)
  Delhi ↔ Jaipur      (train × 2, bus × 2, flight × 1)
  Delhi ↔ Goa         (train × 1, flight × 3)
  Mumbai ↔ Goa        (train × 2, bus × 2, flight × 2)
  Jaipur ↔ Mumbai     (train × 1, flight × 2, bus × 1)
  Mumbai ↔ Munnar     (flight × 1, bus × 1)

External-id pattern: {mode}_{ORIG_CODE}_{DEST_CODE}_{seq:03d}
  e.g., train_DEL_MUM_001

All prices in INR (per person). Comfort scores are on [0.0, 1.0]:
  0.9 → luxury / 1A AC / business class
  0.8 → AC chair / 2A / economy with good legroom
  0.7 → 3A sleeper / regular economy
  0.6 → sleeper class / low-cost
  0.4 → basic bus (no AC)
  0.3 → overnight non-AC bus
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import time
from decimal import Decimal
from typing import Optional


# ---------------------------------------------------------------------------
# Typed seed record
# ---------------------------------------------------------------------------

@dataclass
class TransportRouteSeed:
    """Seed record for a single transport route."""
    external_id: str           # deterministic slug
    origin: str                # city name (Title Case)
    destination: str           # city name (Title Case)
    mode: str                  # "train" | "bus" | "flight"
    operator: str              # e.g., "Indian Railways", "IndiGo"
    service_name: str          # e.g., "Rajdhani Express"
    service_number: str        # e.g., "12301", "6E-345"
    vehicle_class: str         # e.g., "3A", "economy", "sleeper"
    departure_time: time
    arrival_time: time
    duration_minutes: int
    price: Decimal             # per-person in INR
    comfort_score: float       # 0.0–1.0
    availability: str = "available"
    is_direct: bool = True
    attributes: dict = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Helper to build time objects cleanly
# ---------------------------------------------------------------------------

def _t(h: int, m: int = 0) -> time:
    return time(h, m)


# ---------------------------------------------------------------------------
# Delhi ↔ Mumbai
# ---------------------------------------------------------------------------

DELHI_MUMBAI: list[TransportRouteSeed] = [
    TransportRouteSeed(
        external_id="train_DEL_MUM_001",
        origin="Delhi", destination="Mumbai",
        mode="train", operator="Indian Railways",
        service_name="Rajdhani Express", service_number="12951",
        vehicle_class="2A",
        departure_time=_t(16, 25), arrival_time=_t(8, 35),
        duration_minutes=975,  # ~16h 10m
        price=Decimal("2200"),
        comfort_score=0.80,
        availability="available",
    ),
    TransportRouteSeed(
        external_id="train_DEL_MUM_002",
        origin="Delhi", destination="Mumbai",
        mode="train", operator="Indian Railways",
        service_name="Duronto Express", service_number="12261",
        vehicle_class="3A",
        departure_time=_t(23, 0), arrival_time=_t(17, 5),
        duration_minutes=1085,  # ~18h
        price=Decimal("1650"),
        comfort_score=0.70,
        availability="available",
    ),
    TransportRouteSeed(
        external_id="flight_DEL_MUM_001",
        origin="Delhi", destination="Mumbai",
        mode="flight", operator="IndiGo",
        service_name="Morning IndiGo", service_number="6E-501",
        vehicle_class="economy",
        departure_time=_t(6, 5), arrival_time=_t(8, 20),
        duration_minutes=135,
        price=Decimal("4500"),
        comfort_score=0.72,
        availability="available",
    ),
    TransportRouteSeed(
        external_id="flight_DEL_MUM_002",
        origin="Delhi", destination="Mumbai",
        mode="flight", operator="Air India",
        service_name="Afternoon Air India", service_number="AI-101",
        vehicle_class="economy",
        departure_time=_t(13, 30), arrival_time=_t(15, 40),
        duration_minutes=130,
        price=Decimal("5800"),
        comfort_score=0.78,
        availability="available",
    ),
    TransportRouteSeed(
        external_id="flight_DEL_MUM_003",
        origin="Delhi", destination="Mumbai",
        mode="flight", operator="Vistara",
        service_name="Evening Vistara", service_number="UK-905",
        vehicle_class="business",
        departure_time=_t(19, 15), arrival_time=_t(21, 25),
        duration_minutes=130,
        price=Decimal("12500"),
        comfort_score=0.92,
        availability="limited",
    ),
    TransportRouteSeed(
        external_id="bus_DEL_MUM_001",
        origin="Delhi", destination="Mumbai",
        mode="bus", operator="RedBus Volvo",
        service_name="Overnight Volvo AC", service_number="RB-DM-001",
        vehicle_class="sleeper",
        departure_time=_t(18, 0), arrival_time=_t(18, 0),  # +24h
        duration_minutes=1440,
        price=Decimal("1800"),
        comfort_score=0.42,
        availability="available",
    ),
]


# ---------------------------------------------------------------------------
# Delhi ↔ Jaipur
# ---------------------------------------------------------------------------

DELHI_JAIPUR: list[TransportRouteSeed] = [
    TransportRouteSeed(
        external_id="train_DEL_JAI_001",
        origin="Delhi", destination="Jaipur",
        mode="train", operator="Indian Railways",
        service_name="Shatabdi Express", service_number="12015",
        vehicle_class="CC",  # chair car AC
        departure_time=_t(6, 5), arrival_time=_t(10, 35),
        duration_minutes=270,
        price=Decimal("785"),
        comfort_score=0.82,
        availability="available",
    ),
    TransportRouteSeed(
        external_id="train_DEL_JAI_002",
        origin="Delhi", destination="Jaipur",
        mode="train", operator="Indian Railways",
        service_name="Intercity Express", service_number="12413",
        vehicle_class="SL",
        departure_time=_t(14, 45), arrival_time=_t(19, 50),
        duration_minutes=305,
        price=Decimal("385"),
        comfort_score=0.55,
        availability="available",
    ),
    TransportRouteSeed(
        external_id="bus_DEL_JAI_001",
        origin="Delhi", destination="Jaipur",
        mode="bus", operator="Rajasthan Roadways",
        service_name="Volvo AC Express", service_number="RR-DEJ-001",
        vehicle_class="AC seater",
        departure_time=_t(7, 30), arrival_time=_t(12, 30),
        duration_minutes=300,
        price=Decimal("550"),
        comfort_score=0.62,
        availability="available",
    ),
    TransportRouteSeed(
        external_id="bus_DEL_JAI_002",
        origin="Delhi", destination="Jaipur",
        mode="bus", operator="RSRTC",
        service_name="Ordinary Express", service_number="RSRTC-DEJ-002",
        vehicle_class="non-AC seater",
        departure_time=_t(9, 0), arrival_time=_t(14, 30),
        duration_minutes=330,
        price=Decimal("320"),
        comfort_score=0.35,
        availability="available",
    ),
    TransportRouteSeed(
        external_id="flight_DEL_JAI_001",
        origin="Delhi", destination="Jaipur",
        mode="flight", operator="SpiceJet",
        service_name="Morning SpiceJet", service_number="SG-104",
        vehicle_class="economy",
        departure_time=_t(7, 0), arrival_time=_t(8, 5),
        duration_minutes=65,
        price=Decimal("3800"),
        comfort_score=0.68,
        availability="available",
    ),
]


# ---------------------------------------------------------------------------
# Delhi ↔ Goa
# ---------------------------------------------------------------------------

DELHI_GOA: list[TransportRouteSeed] = [
    TransportRouteSeed(
        external_id="train_DEL_GOA_001",
        origin="Delhi", destination="Goa",
        mode="train", operator="Indian Railways",
        service_name="Goa Express", service_number="12780",
        vehicle_class="3A",
        departure_time=_t(15, 5), arrival_time=_t(19, 30),  # +28h
        duration_minutes=1705,  # ~28h 25m
        price=Decimal("1850"),
        comfort_score=0.65,
        availability="available",
    ),
    TransportRouteSeed(
        external_id="flight_DEL_GOA_001",
        origin="Delhi", destination="Goa",
        mode="flight", operator="IndiGo",
        service_name="Morning IndiGo", service_number="6E-711",
        vehicle_class="economy",
        departure_time=_t(5, 50), arrival_time=_t(8, 25),
        duration_minutes=155,
        price=Decimal("5200"),
        comfort_score=0.72,
        availability="available",
    ),
    TransportRouteSeed(
        external_id="flight_DEL_GOA_002",
        origin="Delhi", destination="Goa",
        mode="flight", operator="Air India",
        service_name="Afternoon Air India", service_number="AI-659",
        vehicle_class="economy",
        departure_time=_t(11, 0), arrival_time=_t(13, 30),
        duration_minutes=150,
        price=Decimal("6800"),
        comfort_score=0.78,
        availability="available",
    ),
    TransportRouteSeed(
        external_id="flight_DEL_GOA_003",
        origin="Delhi", destination="Goa",
        mode="flight", operator="Vistara",
        service_name="Evening Vistara Business", service_number="UK-811",
        vehicle_class="business",
        departure_time=_t(18, 45), arrival_time=_t(21, 10),
        duration_minutes=145,
        price=Decimal("15000"),
        comfort_score=0.93,
        availability="limited",
    ),
]


# ---------------------------------------------------------------------------
# Mumbai ↔ Goa
# ---------------------------------------------------------------------------

MUMBAI_GOA: list[TransportRouteSeed] = [
    TransportRouteSeed(
        external_id="train_MUM_GOA_001",
        origin="Mumbai", destination="Goa",
        mode="train", operator="Indian Railways",
        service_name="Konkan Kanya Express", service_number="10111",
        vehicle_class="3A",
        departure_time=_t(22, 10), arrival_time=_t(10, 25),
        duration_minutes=735,  # ~12h 15m
        price=Decimal("850"),
        comfort_score=0.68,
        availability="available",
    ),
    TransportRouteSeed(
        external_id="train_MUM_GOA_002",
        origin="Mumbai", destination="Goa",
        mode="train", operator="Indian Railways",
        service_name="Mandovi Express", service_number="10103",
        vehicle_class="2A",
        departure_time=_t(7, 10), arrival_time=_t(17, 45),
        duration_minutes=635,
        price=Decimal("1450"),
        comfort_score=0.78,
        availability="available",
    ),
    TransportRouteSeed(
        external_id="bus_MUM_GOA_001",
        origin="Mumbai", destination="Goa",
        mode="bus", operator="Neeta Tours",
        service_name="Overnight Sleeper AC", service_number="NTK-MG-001",
        vehicle_class="sleeper",
        departure_time=_t(21, 0), arrival_time=_t(9, 0),
        duration_minutes=720,
        price=Decimal("950"),
        comfort_score=0.55,
        availability="available",
    ),
    TransportRouteSeed(
        external_id="bus_MUM_GOA_002",
        origin="Mumbai", destination="Goa",
        mode="bus", operator="Paulo Travels",
        service_name="Volvo Multi-Axle", service_number="PT-MG-001",
        vehicle_class="AC sleeper",
        departure_time=_t(22, 30), arrival_time=_t(10, 30),
        duration_minutes=720,
        price=Decimal("1200"),
        comfort_score=0.65,
        availability="available",
    ),
    TransportRouteSeed(
        external_id="flight_MUM_GOA_001",
        origin="Mumbai", destination="Goa",
        mode="flight", operator="IndiGo",
        service_name="Morning IndiGo", service_number="6E-131",
        vehicle_class="economy",
        departure_time=_t(6, 30), arrival_time=_t(7, 35),
        duration_minutes=65,
        price=Decimal("3200"),
        comfort_score=0.70,
        availability="available",
    ),
    TransportRouteSeed(
        external_id="flight_MUM_GOA_002",
        origin="Mumbai", destination="Goa",
        mode="flight", operator="GoAir",
        service_name="Afternoon GoAir", service_number="G8-401",
        vehicle_class="economy",
        departure_time=_t(14, 15), arrival_time=_t(15, 20),
        duration_minutes=65,
        price=Decimal("2800"),
        comfort_score=0.65,
        availability="limited",
    ),
]


# ---------------------------------------------------------------------------
# Jaipur ↔ Mumbai
# ---------------------------------------------------------------------------

JAIPUR_MUMBAI: list[TransportRouteSeed] = [
    TransportRouteSeed(
        external_id="train_JAI_MUM_001",
        origin="Jaipur", destination="Mumbai",
        mode="train", operator="Indian Railways",
        service_name="Jaipur Mumbai Superfast", service_number="12956",
        vehicle_class="3A",
        departure_time=_t(14, 30), arrival_time=_t(8, 55),
        duration_minutes=1105,  # ~18h 25m
        price=Decimal("1350"),
        comfort_score=0.68,
        availability="available",
    ),
    TransportRouteSeed(
        external_id="flight_JAI_MUM_001",
        origin="Jaipur", destination="Mumbai",
        mode="flight", operator="IndiGo",
        service_name="Morning IndiGo", service_number="6E-5355",
        vehicle_class="economy",
        departure_time=_t(7, 15), arrival_time=_t(9, 25),
        duration_minutes=130,
        price=Decimal("4200"),
        comfort_score=0.70,
        availability="available",
    ),
    TransportRouteSeed(
        external_id="flight_JAI_MUM_002",
        origin="Jaipur", destination="Mumbai",
        mode="flight", operator="Air India",
        service_name="Evening Air India", service_number="AI-449",
        vehicle_class="economy",
        departure_time=_t(17, 30), arrival_time=_t(19, 40),
        duration_minutes=130,
        price=Decimal("5500"),
        comfort_score=0.77,
        availability="available",
    ),
    TransportRouteSeed(
        external_id="bus_JAI_MUM_001",
        origin="Jaipur", destination="Mumbai",
        mode="bus", operator="VRL Travels",
        service_name="Overnight Volvo AC", service_number="VRL-JM-001",
        vehicle_class="AC sleeper",
        departure_time=_t(17, 0), arrival_time=_t(15, 0),
        duration_minutes=1320,  # ~22h
        price=Decimal("1500"),
        comfort_score=0.50,
        availability="available",
    ),
]


# ---------------------------------------------------------------------------
# Mumbai ↔ Munnar
# ---------------------------------------------------------------------------

MUMBAI_MUNNAR: list[TransportRouteSeed] = [
    TransportRouteSeed(
        external_id="flight_MUM_MNN_001",
        origin="Mumbai", destination="Munnar",
        mode="flight", operator="IndiGo",
        service_name="Via Kochi IndiGo", service_number="6E-201",
        vehicle_class="economy",
        departure_time=_t(6, 0), arrival_time=_t(12, 30),
        duration_minutes=390,  # 1h flight + ~3h taxi from Kochi
        price=Decimal("4800"),
        comfort_score=0.68,
        is_direct=False,
        availability="available",
        attributes={"connection": "Kochi Airport → Munnar by taxi (3h)"},
    ),
    TransportRouteSeed(
        external_id="bus_MUM_MNN_001",
        origin="Mumbai", destination="Munnar",
        mode="bus", operator="KSRTC",
        service_name="Overnight KSRTC Super Deluxe", service_number="KSRTC-SD-001",
        vehicle_class="AC sleeper",
        departure_time=_t(15, 0), arrival_time=_t(15, 0),  # +24h
        duration_minutes=1440,
        price=Decimal("1200"),
        comfort_score=0.45,
        availability="available",
        attributes={"note": "Via Ernakulam, change at Ernakulam for Munnar bus"},
    ),
]


# ---------------------------------------------------------------------------
# Aggregator — all seed routes (one direction)
# The SeedTransportProvider will build reverse routes automatically.
# ---------------------------------------------------------------------------

ALL_SEED_ROUTES: list[TransportRouteSeed] = (
    DELHI_MUMBAI
    + DELHI_JAIPUR
    + DELHI_GOA
    + MUMBAI_GOA
    + JAIPUR_MUMBAI
    + MUMBAI_MUNNAR
)

# City normalization map for case-insensitive matching
CITY_ALIASES: dict[str, str] = {
    "delhi": "Delhi",
    "new delhi": "Delhi",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "goa": "Goa",
    "panaji": "Goa",
    "jaipur": "Jaipur",
    "munnar": "Munnar",
}

SUPPORTED_CITIES: frozenset[str] = frozenset(CITY_ALIASES.values())
