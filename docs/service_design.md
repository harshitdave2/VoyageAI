# AI Travel Planning Platform — Service Design

## Architectural Principle

Every service follows the **Interface Segregation + Single Responsibility** principle:
- Each service owns **one domain** and exposes a clean Python interface
- Services communicate through **typed Pydantic models** — not dicts, not raw strings
- Services are **stateless** — all state lives in PostgreSQL or Redis
- Services are **dependency-injected** — never instantiate infrastructure (DB, Redis) directly

---

## Service Map

```
                       ┌─────────────────────┐
HTTP Request ─────────►│   Itinerary Engine   │  ← Orchestrator / Coordinator
                       └──────────┬──────────┘
                                  │ calls
          ┌───────────┬───────────┼───────────┬───────────┐
          ▼           ▼           ▼           ▼           ▼
   ┌──────────┐ ┌──────────┐ ┌────────┐ ┌────────┐ ┌──────────┐
   │Transport │ │Recommend.│ │Budget  │ │Profile │ │    AI    │
   │ Service  │ │ Service  │ │Planner │ │Service │ │Orchestr. │
   └──────────┘ └──────────┘ └────────┘ └────────┘ └──────────┘
        │             │                               │
        ▼             ▼                               ▼
   Repositories   Repositories                  OpenAI API
        │             │
        ▼             ▼
   PostgreSQL     Redis Cache
```

---

## 1. Itinerary Engine

**File**: `services/itinerary_engine.py`

### Responsibility
The central **orchestrator**. It holds the workflow, not the logic. It calls other services in the correct order and assembles the final result.

### Interface

```python
# Input
class GenerateItineraryCommand(BaseModel):
    trip_id: UUID
    user_id: UUID
    origin: str
    destination: str
    departure_date: date
    return_date: Optional[date]
    num_days: int
    total_budget: Decimal
    currency: str = "INR"
    transport_modes: list[str]
    dietary_prefs: list[str]
    interests: list[str]
    num_travelers: int = 1

# Output (streaming via AsyncGenerator)
AsyncGenerator[ItineraryChunk, None]

# Or final assembled result
ItineraryResponse
```

### Workflow (Step-by-Step)

```
Step 1: Validate feasibility
   - Budget minimum check (num_days × min_daily_cost)
   - City pair exists in catalogue
   - Transport mode available for route

Step 2: Transport Resolution
   → transport_service.find_options(origin, dest, date, modes)
   ← List[TransportOption]

Step 3: Content Resolution
   → recommendation_service.get_hotels(city, budget_bucket, prefs)
   → recommendation_service.get_restaurants(city, dietary_prefs)
   → recommendation_service.get_attractions(city, interests)
   ← RecommendationContext

Step 4: Budget Allocation
   → budget_planner.allocate(total_budget, num_days, transport_options)
   ← BudgetAllocation

Step 5: AI Generation (streaming)
   → ai_orchestrator.generate_itinerary_stream(
         trip_request, transport_options, recommendation_ctx, budget_allocation
     )
   ← AsyncGenerator[ItineraryChunk]
   [Chunks are forwarded directly to SSE stream while also accumulated]

Step 6: Persist result
   → itinerary_repository.save(assembled_itinerary)
   → budget_repository.save(budget_allocation)
   → trip_repository.update_status(trip_id, 'completed')

Step 7: Cache result
   → cache.set(key=trip_cache_key, value=itinerary_response, ttl=3600)
```

### Error Handling
- `TripFeasibilityError` → 422 Unprocessable Entity with reason
- `TransportNotFoundError` → fallback to closest available, log warning
- `LLMGenerationError` → retry once with simplified prompt, then fail with 503
- Any unhandled exception → update trip status to `'failed'`, alert via Sentry

---

## 2. AI Orchestrator

**File**: `services/ai_orchestrator.py`

### Responsibility
Manages all LLM interactions: prompt building, API calls, output parsing, retries, and streaming.

### Design: Multi-Call Chain

The itinerary is generated in **3 sequential LLM calls** — each with structured output:

#### Call 1: Transport Reasoning
```
System: You are a travel logistics expert. Analyze transport options and recommend the best one.
User:   [Route] [Available transport options] [Budget] [Traveler preferences]
Output: TransportDecision (JSON schema enforced)
{
  "selected_option": { ... },
  "reason": "Rajdhani Express chosen for overnight journey — saves hotel night 1",
  "alternatives": [ ... ]
}
```

#### Call 2: Day-by-Day Planning (Streaming)
```
System: You are a master travel planner creating day-by-day itineraries.
User:   [Trip params] [TransportDecision] [Available hotels/restaurants/attractions] [BudgetAllocation]
Output: DayPlan[] streamed as partial JSON
```
This call uses **streaming mode** — `stream=True`. The server pushes each partial `DayPlan` chunk through SSE as it arrives.

#### Call 3: Budget Narrative
```
System: You are a financial travel advisor explaining budget decisions.
User:   [BudgetAllocation] [DayPlan summary]
Output: Plain text explanation (non-streaming, fast)
```

### Prompt Template System

Templates live in `ai/templates/` as Jinja2 files:

```jinja2
{# system_context.j2 #}
You are VoyageAI, an expert Indian travel planner with deep knowledge of:
- Train routes across the Indian Railways network
- Hotels rated for {{ traveler_budget_style }} travelers
- Vegetarian restaurant recommendations
- Photography hotspots and golden-hour timings

Today is {{ current_date }}. Plan for {{ num_travelers }} traveler(s).
The traveler {{ dietary_restriction_text }}.
```

This separation means prompt engineering changes require **zero Python code changes**.

### Structured Output Enforcement

All LLM calls use `response_format={"type": "json_schema", "json_schema": {...}}`.
JSON schemas live in `ai/schemas/` and are versioned. If the LLM returns invalid JSON:
1. A **repair call** is made with: `"The previous response was invalid JSON. Return only valid JSON matching this schema: {schema}"`
2. If repair fails → raise `LLMParsingError`

### Model Routing

```python
def get_model_for_user(user: User) -> str:
    if user.role == "premium":
        return "gpt-4o"
    return "gpt-4o-mini"
```

The client is initialized with `base_url` from config — enabling drop-in replacement with:
- Anthropic (via compatibility layer)
- Google Gemini (via compatibility layer)
- Self-hosted models (Ollama, vLLM)

---

## 3. Recommendation Service

**File**: `services/recommendation_service.py`

### Responsibility
Fetches and ranks contextually appropriate hotels, restaurants, and attractions.

### Interface

```python
async def get_recommendations(
    city: str,
    budget_allocation: BudgetAllocation,
    preferences: TravelerPreferences,
    interests: list[str],
    num_days: int
) -> RecommendationContext:
    ...

class RecommendationContext(BaseModel):
    hotels: list[HotelRecommendation]          # top 5 options
    restaurants_by_day: list[list[RestaurantRecommendation]]  # 3 per day
    attractions_by_day: list[list[AttractionRecommendation]]  # 3-5 per day
    fallback_used: bool                        # True if live API used (not catalogue)
```

### Selection Algorithm

**Hotels**:
```
1. Filter by city + is_active
2. Filter by price_per_night ≤ budget_allocation.hotel_per_night
3. Filter by dietary tags if preferences require it
4. Sort by: (rating × 0.6) + (reviews_normalized × 0.4) DESC
5. Return top 5
```

**Restaurants**:
```
1. Filter by city + is_active
2. Filter by dietary tags (e.g., 'vegetarian' must be in tags)
3. Filter by avg_cost_for_two ≤ budget_allocation.food_per_meal × 2
4. Sort by rating DESC
5. Distribute across days (breakfast/lunch/dinner variety)
```

**Attractions**:
```
1. Filter by city + is_active
2. Score by interest overlap: sum(interest in attraction.tags) for interest in user.interests
3. Apply photography_score boost if 'photography' in user.interests
4. Distribute across days (avoid clustering all high-effort attractions on day 1)
```

### Fallback Strategy
If catalogue returns < 3 results for any category → trigger Google Places API call, cache result for 12 hours, then store in `content_catalogue` for future use.

---

## 4. Transport Service

**File**: `services/transport_service.py`

### Responsibility
Resolves available transport options between two cities.

### Interface

```python
async def find_options(
    origin: str,
    destination: str,
    travel_date: date,
    modes: list[str],
    num_travelers: int = 1
) -> list[TransportOption]:
    ...

class TransportOption(BaseModel):
    mode: str                          # 'train' | 'bus' | 'flight'
    provider_name: str                 # "Rajdhani Express 12951"
    provider_code: str
    origin: str
    destination: str
    departure_time: time
    arrival_time: time
    duration_minutes: int
    seat_classes: list[SeatClass]
    is_overnight: bool
    booking_url: Optional[str]

class SeatClass(BaseModel):
    name: str                          # '3AC', 'Sleeper', '2AC'
    cost_per_person: Decimal
    availability_indicator: str        # 'high' | 'medium' | 'low' | 'unknown'
```

### MVP Data Strategy
In MVP, transport data is sourced from a **seeded static dataset** of major Indian railway routes. This covers:
- Delhi ↔ Mumbai (Rajdhani, Duronto, Gujarat Mail)
- Delhi ↔ Bangalore (Karnataka Express, Rajdhani)
- Mumbai ↔ Goa (Mandovi Express, Jan Shatabdi)
- 20+ more major corridor pairs

**Future**: IRCTC API integration via an adapter pattern — the service interface stays identical, only the data source changes.

### Route Resolution
For multi-city trips (future), the service uses a **graph traversal**:
```
cities = graph nodes
routes = directed edges with cost/duration
Dijkstra or A* on cost or duration (user preference)
```

---

## 5. Budget Planner

**File**: `services/budget_planner.py`

### Responsibility
Validates trip feasibility and distributes the total budget across categories and days.

### Interface

```python
async def allocate(
    total_budget: Decimal,
    num_days: int,
    num_travelers: int,
    transport_options: list[TransportOption],
    preferences: TravelerPreferences
) -> BudgetAllocation:
    ...

class BudgetAllocation(BaseModel):
    total_budget: Decimal
    is_feasible: bool
    feasibility_message: Optional[str]

    # Round-trip transport (fixed cost)
    transport_budget: Decimal
    selected_transport_cost: Decimal

    # Per-day allocations
    hotel_per_night: Decimal
    food_per_day: Decimal
    activities_per_day: Decimal
    misc_per_day: Decimal
    buffer: Decimal                    # 5-10% buffer

    # Computed
    total_accommodation_budget: Decimal
    total_food_budget: Decimal
    total_activities_budget: Decimal
    per_day_breakdown: list[DailyBudget]

    price_bucket: str                  # 'budget' | 'mid-range' | 'luxury'
```

### Allocation Algorithm (MVP — Rule-Based)

```python
ALLOCATION_WEIGHTS = {
    "transport": 0.30,
    "hotel":     0.35,
    "food":      0.20,
    "activities": 0.10,
    "misc":      0.05,
}

def allocate_budget(total, num_days, transport_cost):
    remaining = total - transport_cost   # transport is fixed first
    hotel_total = remaining * 0.40
    food_total  = remaining * 0.25
    activity_total = remaining * 0.20
    buffer = remaining * 0.10
    misc = remaining * 0.05

    return BudgetAllocation(
        hotel_per_night = hotel_total / num_days,
        food_per_day    = food_total  / num_days,
        ...
    )
```

**Future (OR-Tools)**:
Replace rule-based allocation with a **constraint satisfaction problem** solver:
- Variables: budget per category per day
- Constraints: `sum(all) ≤ total`, `hotel ≥ min_hotel_cost`, `food ≥ min_food_cost`
- Objective: maximize `weighted_satisfaction_score(preferences)`

---

## 6. Profile Service

**File**: `services/profile_service.py`

### Responsibility
CRUD for user travel preferences. Used to pre-populate the trip wizard and personalize recommendations.

### Interface

```python
async def get_profile(user_id: UUID) -> UserProfile
async def update_profile(user_id: UUID, update: ProfileUpdate) -> UserProfile
async def get_preferences_for_trip(user_id: UUID) -> TravelerPreferences
```

### Personalization Pipeline (Future)
1. After each completed trip, generate an embedding from the `ItineraryResponse`
2. Update `user_profiles.preference_embedding` with exponential moving average
3. Use cosine similarity at recommendation time to find "similar traveler profiles" and borrow their highly-rated attractions

---

## 7. Search & Discovery Service

**File**: `services/search_service.py`

### Responsibility
Powers city/attraction search in the UI.

### MVP: Full-Text Search

```python
async def search_cities(query: str, limit: int = 10) -> list[CityResult]
async def search_attractions(city: str, query: str) -> list[AttractionResult]
```

Uses PostgreSQL `ts_vector` + `pg_trgm` for typo-tolerant fuzzy matching.

### Future: Semantic Search

```python
async def find_similar_destinations(description: str) -> list[CityResult]:
    # "places with beach and mountains"
    embedding = await openai.embed(description)
    return await vector_store.similarity_search(embedding, top_k=10)
```

---

## 8. Inter-Service Communication

### MVP: In-Process Function Calls

All services are Python modules. The Itinerary Engine imports and calls them directly:

```python
from services.transport_service import TransportService
from services.recommendation_service import RecommendationService
from services.budget_planner import BudgetPlanner
from services.ai_orchestrator import AIOrchestrator
```

**No HTTP, no serialization, no latency**. This is the right choice for MVP.

### Service Extraction Path (Future Microservices)

When a service needs to scale independently:
1. Wrap it in its own FastAPI app
2. Generate OpenAPI spec from existing Pydantic schemas (zero schema rewrite)
3. Replace direct imports with an HTTP client that speaks the same Pydantic contract
4. Add service discovery (Kubernetes DNS or Consul)

This is the **"strangler fig"** pattern applied to services.

---

## 9. Streaming Architecture

SSE streaming for live itinerary generation:

```
Browser ─────── GET /api/v1/itinerary/stream/{trip_id}
                         │
                    FastAPI SSE endpoint
                         │
                    Itinerary Engine
                         │
                    AI Orchestrator (stream=True)
                         │
                OpenAI Streaming API
                         │
                    Token chunks arrive
                         │
                Parse partial JSON (ijson / manual buffer)
                         │
                Emit ItineraryChunk events via SSE
                         │
Browser ◄────── data: {"type": "day_plan", "day": 1, "content": {...}}
```

**Chunk types**:
```typescript
type ItineraryChunk =
  | { type: "status"; message: string }          // "Finding transport options..."
  | { type: "transport"; data: TransportOption } // Transport decided
  | { type: "budget"; data: BudgetAllocation }   // Budget allocated
  | { type: "day"; day: number; data: DayPlan }  // One day completed
  | { type: "explanation"; text: string }         // AI explanation
  | { type: "done"; trip_id: string }            // Generation complete
  | { type: "error"; message: string }           // Error occurred
```

---

## 10. Error Handling Contract

All services use a **Result pattern** internally but raise structured exceptions at service boundaries:

| Exception | HTTP Status | When |
|---|---|---|
| `TripFeasibilityError` | 422 | Budget too low, route impossible |
| `ResourceNotFoundError` | 404 | Trip/user not found |
| `LLMGenerationError` | 503 | LLM unavailable after retries |
| `RateLimitExceededError` | 429 | Per-user rate limit hit |
| `AuthenticationError` | 401 | Invalid/expired token |
| `AuthorizationError` | 403 | Accessing another user's trip |
| `ValidationError` (Pydantic) | 422 | Invalid request schema |
| `CatalogueEmptyError` | 503 | No content for city (triggers fallback) |

All exceptions include a `request_id` field (injected by logging middleware) for traceability.
