"""
Domain constants.

Validation thresholds, default allocation weights, and other named numbers.
Centralised here so they can be referenced in:
  - Pydantic validators (schemas/)
  - Service layer logic (services/)
  - TypeScript equivalents (packages/shared-types/src/constants.ts)

Rule: Never hardcode these values outside this file. Always import them.
"""

from decimal import Decimal

# ---------------------------------------------------------------------------
# Trip constraints
# ---------------------------------------------------------------------------

MIN_TRIP_DAYS: int = 1
MAX_TRIP_DAYS: int = 30

MIN_TRAVELERS: int = 1
MAX_TRAVELERS: int = 12

# ---------------------------------------------------------------------------
# Budget constraints (INR)
# ---------------------------------------------------------------------------

# Absolute minimum viable spend per person per day.
# Covers cheapest dormitory + street food + basic local transport.
MIN_DAILY_BUDGET_PER_PERSON: Decimal = Decimal("500")

# Safety ceiling: ₹1 crore total budget
MAX_TOTAL_BUDGET: Decimal = Decimal("10_000_000")

# Minimum total budget accepted (even for 1-day trips with 1 traveler)
MIN_TOTAL_BUDGET: Decimal = Decimal("500")

# ---------------------------------------------------------------------------
# Budget bucket thresholds (hotel price per night, INR)
# ---------------------------------------------------------------------------

BUDGET_HOTEL_MAX: Decimal     = Decimal("1_500")   # Below this → BUDGET
MID_RANGE_HOTEL_MAX: Decimal  = Decimal("5_000")   # Below this → MID_RANGE
# Above MID_RANGE_HOTEL_MAX   → LUXURY

# ---------------------------------------------------------------------------
# Default budget allocation weights
# (applied before OR-Tools optimization in Phase 4)
# Must sum to Decimal("1.0")
# ---------------------------------------------------------------------------

TRANSPORT_WEIGHT:   Decimal = Decimal("0.30")
HOTEL_WEIGHT:       Decimal = Decimal("0.35")
FOOD_WEIGHT:        Decimal = Decimal("0.20")
ACTIVITIES_WEIGHT:  Decimal = Decimal("0.10")
MISC_WEIGHT:        Decimal = Decimal("0.05")

assert TRANSPORT_WEIGHT + HOTEL_WEIGHT + FOOD_WEIGHT + ACTIVITIES_WEIGHT + MISC_WEIGHT == Decimal("1.00")

# Fraction of remaining budget (after transport) kept as buffer
BUDGET_BUFFER_FRACTION: Decimal = Decimal("0.05")

# ---------------------------------------------------------------------------
# Content scoring
# ---------------------------------------------------------------------------

# Photography score scale
PHOTOGRAPHY_SCORE_MIN: int = 1
PHOTOGRAPHY_SCORE_MAX: int = 10

# Rating scale (matches Google / Tripadvisor)
RATING_MIN: float = 0.0
RATING_MAX: float = 5.0

# ---------------------------------------------------------------------------
# Recommendation limits (per itinerary)
# ---------------------------------------------------------------------------

MAX_HOTEL_OPTIONS:      int = 5
MAX_RESTAURANTS_PER_DAY: int = 3   # breakfast + lunch + dinner
MAX_ATTRACTIONS_PER_DAY: int = 5

# ---------------------------------------------------------------------------
# Streaming
# ---------------------------------------------------------------------------

# Number of SSE generation steps (used to calculate progress)
ITINERARY_GENERATION_STEPS: int = 5
# Step 1: Transport resolution
# Step 2: Budget allocation
# Step 3: Content resolution (hotels/restaurants/attractions)
# Step 4: Day planning (N sub-steps, one per day)
# Step 5: Narrative and explanation

# ---------------------------------------------------------------------------
# Currency
# ---------------------------------------------------------------------------

DEFAULT_CURRENCY: str = "INR"
SUPPORTED_CURRENCIES: frozenset[str] = frozenset({"INR"})  # Phase 2+: USD, EUR
