# VOYAGEAI — REPOSITORY-WIDE PHASE MATRIX
### Forensic Edition | Derived entirely from code evidence | 2026-06-11

> **Legend**: ✅ COMPLETE | 🟡 IN PROGRESS | ❌ NOT STARTED | 🔒 BLOCKED

---

## PHASE 1 — INFRASTRUCTURE FOUNDATION
**Goal**: Application skeleton, database connectivity, config, logging, Docker.

```
Phase 1
├── 1A: FastAPI Application Factory
│    ├── Purpose:  App creation, lifespan management, CORS, middleware, router mount
│    ├── Files:    apps/api/main.py (~7KB), apps/api/config.py (~4KB), apps/api/dependencies.py (1.6KB)
│    ├── Tests:    tests/test_health.py (health endpoint smoke test)
│    ├── Status:   ✅ COMPLETE
│    └── Evidence: main.py registers all routers, starts DB pool + Redis on lifespan.
│                  config.py uses PydanticSettings with env overrides for JWT, DB URL,
│                  Redis URL, OpenAI key, bcrypt rounds, CORS origins.
│                  dependencies.py provides get_db() and get_redis() DI generators.
│
├── 1B: PostgreSQL ORM Configuration
│    ├── Purpose:  Async SQLAlchemy engine, session factory, connection pool
│    ├── Files:    apps/api/db/session.py, apps/api/db/__init__.py
│    ├── Tests:    conftest.py (mock AsyncSession via MagicMock/AsyncMock)
│    ├── Status:   ✅ COMPLETE
│    └── Evidence: db/session.py creates AsyncEngine from DATABASE_URL.
│                  get_db() is a proper async generator with finally-close.
│                  conftest.py confirms no real DB is required by unit tests.
│
├── 1C: Redis Cache Client
│    ├── Purpose:  Redis connection for health checks, future caching
│    ├── Files:    apps/api/cache/client.py (1.5KB)
│    ├── Tests:    conftest.py (mock Redis ping)
│    ├── Status:   ✅ COMPLETE (minimal — health check only)
│    └── Evidence: cache/client.py is 1.5KB — establishes connection only.
│                  No cache read/write logic beyond ping. Future caching is a TODO.
│
├── 1D: Alembic Database Migrations
│    ├── Purpose:  Version-controlled schema management
│    ├── Files:    apps/api/db/migrations/versions/8e008a631dda_initial_schema.py (48KB)
│    │             apps/api/alembic.ini, apps/api/db/migrations/env.py
│    ├── Tests:    None (migration tested by running it, not unit tested)
│    ├── Status:   ✅ COMPLETE (single monolithic migration)
│    └── Evidence: One 48KB migration file creates the entire schema in one shot.
│                  Async-capable env.py using run_async_migrations().
│
├── 1E: Structured Logging
│    ├── Purpose:  structlog configuration for JSON output
│    ├── Files:    apps/api/utils/logging.py (2KB)
│    ├── Tests:    Implicit in all service-level tests (structlog used throughout)
│    ├── Status:   ✅ COMPLETE
│    └── Evidence: utils/logging.py sets up structlog. Every service module
│                  calls structlog.get_logger(__name__) and logs structured events.
│
└── 1F: Docker Development Environment
     ├── Purpose:  Local dev with docker-compose (API + DB + Redis)
     ├── Files:    docker-compose.yml (root)
     ├── Tests:    N/A
     ├── Status:   ✅ COMPLETE (dev only)
     └── Evidence: docker-compose.yml present. No Kubernetes/Helm manifests exist.
                   No CI/CD pipeline configuration (GitHub Actions, etc.) found.
```

**Phase 1 Status: ✅ COMPLETE | Effort Remaining: 0**

---

## PHASE 2 — DATA LAYER
**Goal**: ORM models, repositories, seed data, DB constraints.

```
Phase 2
├── 2A: SQLAlchemy ORM Models
│    ├── Purpose:  All database table definitions with relationships, indexes, constraints
│    ├── Files:    apps/api/models/sqlalchemy_models.py (2016 lines, 73KB)
│    │             apps/api/models/__init__.py
│    ├── Tests:    test_seed_data.py (validates model field shapes via seed objects)
│    ├── Status:   ✅ COMPLETE
│    └── Evidence: Full schema groups confirmed:
│                  - Identity: User, UserProfile, RefreshToken
│                  - Planning: Trip, TripPreferences
│                  - Output: Itinerary, ItineraryItem (polymorphic content refs)
│                  - Catalogue: Hotel, Restaurant, Attraction, ContentCatalogue
│                  - Transport: TransportRoute
│                  Advanced PG features used: JSONB, ARRAY, GIN indexes,
│                  CheckConstraints, partial indexes, soft-delete, UUID PKs.
│                  pgvector: description_embedding vector(1536) columns on
│                  Hotel, Restaurant, Attraction — schema-ready but never populated.
│
├── 2B: Repository Layer
│    ├── Purpose:  DB-backed CRUD abstractions for each domain
│    ├── Files:    apps/api/repositories/
│    │             ├── user_repository.py (4.8KB)
│    │             ├── token_repository.py (4.4KB)
│    │             ├── trip_repository.py (6.2KB)
│    │             ├── trip_preference_repository.py (1.8KB)
│    │             ├── catalogue_repository.py (9.7KB)
│    │             ├── transport_repository.py (7.4KB)
│    │             └── profile_repository.py (2.3KB)
│    ├── Tests:    test_hotel_repository.py, test_transport_repository.py (unit, mocked DB)
│    ├── Status:   ✅ COMPLETE
│    └── Evidence: All 7 repositories present and sized appropriately.
│                  catalogue_repository.py confirmed: full dietary filter SQL,
│                  GIN-indexed array queries, ILIKE city matching, JSONB support.
│                  Note: no itinerary_repository.py — itinerary CRUD is embedded
│                  in TripService.
│
├── 2C: Seed Data
│    ├── Purpose:  Populate DB with catalogue content for 5 cities
│    ├── Files:    apps/api/db/seeds/seed_data.py (60KB)
│    │             apps/api/db/seeds/transport_seed_data.py (17KB)
│    ├── Tests:    test_seed_data.py (8.8KB), test_seed_provider.py (11.5KB)
│    ├── Status:   ✅ COMPLETE (for 5 cities: Goa, Jaipur, Mumbai, Delhi, Munnar)
│    └── Evidence: 5 cities × ~25 items/city = 125 catalogue entries.
│                  28 transport routes across 6 city-pair corridors.
│                  Reverse routes auto-generated by SeedTransportProvider.
│                  Known data quality issue: GoAir (defunct airline) in seed.
│
└── 2D: Schema / Pydantic Contracts
     ├── Purpose:  All Pydantic v2 models for request/response validation
     ├── Files:    apps/api/schemas/ (15 schema files + api/ subdirectory with 10 more)
     │             Key schemas: streaming.py, enums.py, preferences.py, trip.py,
     │             itinerary.py, analysis.py, day_strategy.py, itinerary_gen.py,
     │             recommendations.py, transport.py, budget.py
     ├── Tests:    tests/schemas/ (4 files): test_streaming.py, test_trip_validation.py,
     │             test_budget_validation.py, test_preferences_validation.py
     ├── Status:   ✅ COMPLETE
     └── Evidence: schemas/streaming.py confirmed: full SSE chunk discriminated union
                   (StatusChunk, TransportChunk, BudgetChunk, DayChunk, ExplanationChunk,
                   DoneChunk, ErrorChunk) + format_sse_event() helper.
                   This is schema-only; the actual SSE endpoint does not exist.
```

**Phase 2 Status: ✅ COMPLETE | Effort Remaining: 0**

---

## PHASE 3 — USER MANAGEMENT & AUTH
**Goal**: User registration, login, JWT auth, trip CRUD, user profiles.
**Router label**: "Phase 3" (confirmed in router.py comments)

```
Phase 3
├── 3A: Authentication Service + Routes
│    ├── Purpose:  Register, login, refresh tokens, logout, GET /me
│    ├── Files:    apps/api/services/auth_service.py (9KB)
│    │             apps/api/api/v1/auth.py (6.6KB)
│    │             apps/api/utils/jwt.py (5.1KB), utils/security.py (3.2KB)
│    ├── Tests:    tests/unit/test_auth_service.py (9.4KB)
│    │             tests/api/test_auth_endpoints.py (11.5KB, full HTTP cycle)
│    │             tests/unit/test_jwt.py (5.7KB), test_security.py (2.8KB)
│    ├── Status:   ✅ COMPLETE
│    └── Evidence: 5 routes live: POST /auth/register, /login, /refresh, /logout,
│                  GET /auth/me. All confirmed in auth.py.
│                  Security: bcrypt, timing-safe login, token rotation, httpOnly
│                  cookie (SameSite=strict), SHA-256 refresh token hashing.
│                  API tests use httpx AsyncClient + dependency_overrides.
│
├── 3B: User Profile Service + Routes
│    ├── Purpose:  Read/update user profile (avatar, full name, settings)
│    ├── Files:    apps/api/services/profile_service.py (3.5KB)
│    │             apps/api/api/v1/profile.py (2.9KB)
│    ├── Tests:    tests/api/test_profile_endpoints.py (6.6KB)
│    ├── Status:   ✅ COMPLETE
│    └── Evidence: profile.py and profile_service.py present with appropriate sizes.
│                  API endpoint tests confirmed in test_profile_endpoints.py.
│
└── 3C: Trip CRUD Service + Routes
     ├── Purpose:  Create/list/get/update/delete trips with pagination + filtering
     ├── Files:    apps/api/services/trip_service.py (8.5KB)
     │             apps/api/api/v1/trips.py (7.5KB)
     ├── Tests:    tests/unit/test_trip_service.py (8.7KB)
     │             tests/api/test_trip_endpoints.py (11.8KB)
     ├── Status:   ✅ COMPLETE
     └── Evidence: 5 routes: POST/GET /trips, GET/PUT/DELETE /trips/{trip_id}.
                   Confirmed: ownership enforcement, soft delete, TripStatus enum,
                   paginated list (page/page_size/status/sort_by params),
                   PaginatedResponse[TripSummary] generic response type.
                   Note: trip creation is PENDING — no itinerary generation triggered
                   from the trips endpoint. That link is NOT built yet.
```

**Phase 3 Status: ✅ COMPLETE | Effort Remaining: 0**

---

## PHASE 4 — RECOMMENDATION ENGINE + SEARCH
**Goal**: Discovery, scoring, and ranking of catalogue items + search endpoints.
**Router label**: "Phase 4" (confirmed in router.py comments)

```
Phase 4
├── 4A: Ranking Scorers (DB-backed)
│    ├── Purpose:  Score and rank catalogue items for API recommendations
│    ├── Files:    apps/api/services/ranking/
│    │             ├── base_scorer.py (10.5KB)
│    │             ├── hotel_scorer.py (7KB)
│    │             ├── restaurant_scorer.py (7.4KB)
│    │             └── attraction_scorer.py (7.7KB)
│    ├── Tests:    test_hotel_scorer.py (7KB), test_restaurant_attraction_scorers.py (13.2KB)
│    │             test_base_scorer.py (10.2KB)
│    ├── Status:   ✅ COMPLETE
│    └── Evidence: All 4 files confirmed. HotelScorer, RestaurantScorer,
│                  AttractionScorer all confirmed with weighted scoring.
│                  Weights sum verified with module-level assert guards.
│                  Dietary hard-filter at DB level (CatalogueRepository),
│                  soft scoring thereafter (scorer layer).
│
├── 4B: RecommendationService (DB-backed)
│    ├── Purpose:  Orchestrates catalogue fetch + scoring for API endpoints
│    ├── Files:    apps/api/services/recommendation_service.py (16KB)
│    ├── Tests:    test_recommendation_service.py (10.8KB)
│    ├── Status:   ✅ COMPLETE
│    └── Evidence: recommendation_service.py confirmed (16KB, substantial).
│                  Returns RecommendationResult[Hotel|Restaurant|Attraction].
│                  Fallback logic confirmed: relaxes constraints when < 2 results.
│
├── 4C: Recommendation API Endpoints
│    ├── Purpose:  GET /recommendations/hotels, /restaurants, /attractions
│    ├── Files:    apps/api/api/v1/recommendations.py (11.8KB)
│    ├── Tests:    tests/api/test_recommendation_endpoints.py (15.6KB)
│    ├── Status:   ✅ COMPLETE
│    └── Evidence: 3 GET endpoints confirmed. All public (no auth required).
│                  Accepts city, total_budget, num_days, dietary, min_stars, etc.
│                  Delegates to RecommendationService.
│
└── 4D: Search API Endpoints
     ├── Purpose:  City autocomplete, catalogue full-text search, city coverage stats
     ├── Files:    apps/api/api/v1/search.py (4.2KB)
     │             apps/api/services/search_service.py (5.3KB)
     ├── Tests:    No dedicated test file found (gap)
     ├── Status:   ✅ COMPLETE (no test coverage gap)
     └── Evidence: 3 GET endpoints: /search/cities, /search/catalogue,
                   /search/cities/{city}/summary. All confirmed in search.py.
                   Uses CatalogueRepository + ILIKE queries.
                   ⚠️ No test file found for search_service.py or search endpoints.
```

**Phase 4 Status: ✅ COMPLETE (with test gap in 4D) | Effort Remaining: 2–3 days (add search tests)**

---

## PHASE 5 — CORE PLANNING SERVICES
**Goal**: Transport intelligence, budget allocation, constraint validation.
**Router labels**: "Phase 5A", "5B", "5C" (confirmed in router.py)

```
Phase 5
├── 5A: Transport Service + API
│    ├── Purpose:  Route discovery, scoring, and ranked recommendations
│    ├── Files:    apps/api/services/transport/
│    │             ├── domain.py (6KB) — TransportRoute, TransportRecommendation, etc.
│    │             ├── scorer.py (13.7KB) — TransportScorer, ScoredRoute
│    │             ├── service.py (7.8KB) — TransportService
│    │             └── providers/
│    │                 ├── base.py (4.6KB) — TransportProvider ABC
│    │                 └── seed_provider.py (8.8KB) — SeedTransportProvider
│    │             apps/api/api/v1/transport.py (10.4KB)
│    │             apps/api/repositories/transport_repository.py (7.4KB)
│    ├── Tests:    test_transport_scorer.py (12.5KB), test_transport_service.py (10.5KB)
│    │             test_seed_provider.py (11.5KB), test_transport_repository.py (10.3KB)
│    │             tests/api/test_transport_api.py (14.2KB)
│    ├── Status:   ✅ COMPLETE (seeded data; no live provider)
│    └── Evidence: 2 GET endpoints: /transport/search, /transport/recommendations.
│                  providers/base.py defines TransportProvider ABC for future live integration.
│                  Only SeedTransportProvider exists — no live IRCTC/Duffel/Amadeus provider.
│                  CITY_ALIASES confirmed (Bombay→Mumbai, New Delhi→Delhi).
│                  ⚠️ Remaining: implement a live TransportProvider (e.g. Duffel).
│
├── 5B: Budget Service + API
│    ├── Purpose:  Budget allocation across 5 categories, reallocation, validation
│    ├── Files:    apps/api/services/budget/
│    │             ├── allocator.py (25.4KB) — BudgetAllocator (core logic)
│    │             ├── domain.py (10.1KB) — BudgetAllocation, BudgetProfile, etc.
│    │             ├── service.py (9.6KB) — BudgetService
│    │             └── strategies/
│    │                 ├── base.py (2.5KB) — AllocationStrategy ABC
│    │                 ├── backpacker.py (2.3KB)
│    │                 ├── mid_range.py (2.2KB)
│    │                 └── luxury.py (2.2KB)
│    │             apps/api/api/v1/budget.py (10KB)
│    ├── Tests:    test_budget_allocator.py (31.5KB), test_budget_service.py (13.4KB)
│    │             test_budget_domain_strategies.py (13.9KB)
│    │             tests/api/test_budget_api.py (20.9KB)
│    ├── Status:   ✅ COMPLETE
│    └── Evidence: 3 POST endpoints: /budget/allocate, /reallocate, /validate.
│                  3 concrete strategies (Backpacker, MidRange, Luxury) confirmed.
│                  EMERGENCY reserve minimum ₹500 enforced.
│                  ⚠️ No OR-Tools/CP-SAT. Pure arithmetic percentage weights.
│
└── 5C: Constraint Engine + API
     ├── Purpose:  Validate hard/soft constraints across accommodation, budget, preferences, transport
     ├── Files:    apps/api/services/constraints/
     │             ├── domain.py (17KB) — ConstraintSet, ConstraintViolation, etc.
     │             ├── engine.py (29.4KB) — ConstraintEngine (cross-validation)
     │             └── builders/
     │                 ├── accommodation.py (6.7KB)
     │                 ├── budget.py (7KB)
     │                 ├── preference.py (8.4KB)
     │                 └── transport.py (6.8KB)
     │             apps/api/api/v1/constraints.py (13.7KB)
     ├── Tests:    test_constraint_builders.py (26.7KB), test_constraint_domain.py (26.6KB)
     │             test_constraint_engine.py (25.9KB)
     │             tests/api/test_constraints_api.py (18.9KB)
     ├── Status:   ✅ COMPLETE
     └── Evidence: 4 builders confirmed, each producing domain-specific ConstraintSets.
                   engine.py cross-validates between domains.
                   Returns ConstraintValidationResult with is_valid, violation_count, violations[].
```

**Phase 5 Status: ✅ COMPLETE (live transport provider missing) | Effort Remaining: 0 for core; 7–10 days for live transport**

---

## PHASE 6 — AI PIPELINE
**Goal**: LLM provider abstraction, prompt engineering, multi-agent orchestration.
**Labels in docstrings**: Phase 6A (infrastructure), 6B (Trip Analysis), 6C (Day Strategy), 6D (Itinerary Gen)

```
Phase 6
├── 6A: AI Infrastructure
│    ├── Purpose:  Provider abstraction, prompt registry, template renderer, JSON validator
│    ├── Files:    apps/api/services/ai/
│    │             ├── provider/
│    │             │   ├── base.py (11.9KB) — LLMProvider ABC, all error types, GenerationRequest/Response
│    │             │   ├── openai.py (9.4KB) — OpenAIProvider (DISABLED by default)
│    │             │   └── mock.py (7.2KB) — MockLLMProvider (used in all tests)
│    │             ├── prompts/
│    │             │   ├── registry.py (14.4KB) — PromptRegistry, PromptDefinition, version control
│    │             │   ├── renderer.py (9.4KB) — PromptRenderer (Jinja2 environment)
│    │             │   ├── version.py (2.7KB) — PromptVersion semver handling
│    │             │   └── templates/
│    │             │       ├── trip_analysis_v1.j2 (5.3KB) — versioned (v1.1.0 in code)
│    │             │       ├── trip_analysis.j2 (1.9KB) — deprecated draft
│    │             │       ├── day_strategy_v1.j2 (6.3KB) — versioned
│    │             │       ├── day_strategy.j2 (2.5KB) — deprecated draft
│    │             │       ├── itinerary_gen_v1.j2 (6.4KB) — versioned
│    │             │       └── narration.j2 (1.3KB) — unused/experimental
│    │             └── validation/validator.py (7.7KB) — StructuredResponseValidator
│    ├── Tests:    test_ai_provider.py (21.6KB), test_ai_prompt_registry.py (15.2KB)
│    │             test_ai_prompt_renderer.py (17.2KB), test_ai_validator.py (13.6KB)
│    │             test_template_discovery_rendering.py (31.4KB)
│    ├── Status:   ✅ COMPLETE
│    └── Evidence: OpenAIProvider confirmed: uses AsyncOpenAI, lazy-init client,
│                  disabled by default (enabled=False guard), from_settings() factory
│                  reads OPENAI_API_KEY. Model defaults to gpt-4o-mini.
│                  3-strategy JSON extraction in StructuredResponseValidator confirmed.
│                  narration.j2 exists but is NOT referenced by any registry entry.
│
├── 6B: Trip Analysis Agent
│    ├── Purpose:  Consume PlanningContext → produce TripAnalysis (strategy, pacing, zones)
│    ├── Files:    apps/api/services/ai/analysis/
│    │             ├── service.py (13.7KB) — TripAnalysisService
│    │             ├── domain.py (13.5KB) — TripAnalysis, TripStrategy, PlanningDecision, etc.
│    │             └── exceptions.py (2.2KB)
│    ├── Tests:    test_trip_analysis_service.py (22.8KB), test_trip_analysis_domain.py (16.2KB)
│    │             test_trip_analysis_prompt.py (12.1KB), test_trip_analysis_response.py (10.5KB)
│    ├── Status:   ✅ COMPLETE
│    └── Evidence: Outputs: trip_style, activity_density, pacing, hotel_zone_strategy,
│                  transport_strategy, food_strategy, priority_categories — each with
│                  {value, confidence, reason}. Prompt version 1.1.0. Temperature 0.2.
│                  Max retries 2 on LLMValidationError only.
│
├── 6C: Day Strategy Agent
│    ├── Purpose:  Consume TripAnalysis + PlanningContext → TripDayPlan (per-day themes)
│    ├── Files:    apps/api/services/ai/day_strategy/
│    │             ├── service.py (17.9KB) — DayStrategyService
│    │             ├── domain.py (14.8KB) — TripDayPlan, DayStrategy, DayTheme, DayIntensity
│    │             └── exceptions.py (2.2KB)
│    ├── Tests:    test_day_strategy_service.py (28KB), test_day_strategy_domain.py (19.7KB)
│    │             test_day_strategy_prompt.py (11.8KB), test_day_strategy_response.py (12.3KB)
│    ├── Status:   ✅ COMPLETE
│    └── Evidence: Day 1 = arrival, last day = departure enforced in prompt + service.
│                  DayIntensity (LIGHT/MODERATE/FULL) drives budget weights.
│                  Budget weights qualitative only — amounts resolved in Phase 6D.
│
├── 6D: Itinerary Generation Agent
│    ├── Purpose:  Full day-by-day activity schedule; cost injection; day count validation
│    ├── Files:    apps/api/services/ai/itinerary/
│    │             ├── service.py (25.5KB) — ItineraryGenerationService
│    │             ├── domain.py (17.3KB) — GeneratedItinerary, GeneratedDay, GeneratedActivity
│    │             └── exceptions.py (2.4KB)
│    ├── Tests:    test_itinerary_gen_service.py (42.4KB — largest test file)
│    │             test_itinerary_gen_domain.py (18KB), test_itinerary_gen_prompt.py (13.4KB)
│    │             test_itinerary_gen_response.py (13.4KB)
│    ├── Status:   ✅ COMPLETE
│    └── Evidence: LLM forbidden from arithmetic (system prompt + j2 template confirmed).
│                  Costs injected post-generation: activities=DayStrategy.budget_target_amount,
│                  hotel=ACCOMMODATION / num_days, food=FOOD / num_days.
│                  Validates day count, day_number set, finish_reason != "length".
│                  Temperature 0.1, max_tokens 6000.
│
└── 6E: PlanningContext + AI Orchestrator (Context Builder)
     ├── Purpose:  Unified immutable state object aggregating all AI inputs; template hydration
     ├── Files:    apps/api/services/ai/context.py (18.5KB, 458 lines)
     ├── Tests:    test_ai_context.py (26.5KB), test_ai_context_discovery.py (25.8KB)
     ├── Status:   ✅ COMPLETE
     └── Evidence: Frozen dataclass with trip identity, constraints, budget_allocation,
                   transport_recommendation, attraction_discovery_result, hotel_discovery_result.
                   to_template_context() produces flat dict for Jinja2 (Decimal → str, date → ISO).
                   _TOP_ATTRACTIONS_CAP = 10 confirmed.
                   ⚠️ No HTTP endpoint exposes the AI pipeline. It is only callable internally.
                   No /generate or /plan route exists in any router file.
```

**Phase 6 Status: ✅ COMPLETE (AI agents + infrastructure) | Effort Remaining: 0 for logic; critical gap: no HTTP route**

---

## PHASE 7 — IN-MEMORY DISCOVERY SERVICES
**Goal**: Stateless, DB-free discovery services for AI pipeline population.
**Labels in docstrings**: Phase 7A (Attractions), 7B (Hotels)

```
Phase 7
├── 7A: AttractionDiscoveryService (In-Memory)
│    ├── Purpose:  Score/rank attractions from in-memory seed without DB latency
│    ├── Files:    apps/api/services/attractions/
│    │             ├── service.py (20.8KB) — AttractionDiscoveryService
│    │             ├── domain.py (not explicitly listed but inferred)
│    │             ├── repository.py — InMemoryAttractionRepository
│    │             └── exceptions.py
│    ├── Tests:    test_attraction_discovery.py (47.4KB — 2nd largest test file)
│    ├── Status:   ✅ COMPLETE
│    └── Evidence: WEIGHTS dict: category_match 35%, rating 25%, review_count 20%,
│                  popularity 20%. Sum guard confirmed.
│                  20+ interest keyword → category mappings (_INTEREST_TO_CATEGORIES).
│                  6 trip style → boosted category mappings (_STYLE_CATEGORY_BOOST).
│                  Fallback: if all filtered → relax to city-wide set, is_fallback=True.
│
└── 7B: HotelDiscoveryService (In-Memory)
     ├── Purpose:  Score/rank hotels from in-memory seed for AI context population
     ├── Files:    apps/api/services/hotels/
     │             ├── service.py (8.5KB) — HotelDiscoveryService
     │             ├── domain.py — HotelCandidate, HotelDiscoveryResult, RankedHotel
     │             ├── repository.py — InMemoryHotelRepository
     │             ├── scoring.py — HotelScorer
     │             └── exceptions.py
     ├── Tests:    test_hotel_service.py (20.9KB), test_hotel_domain.py (16.8KB)
     │             test_hotel_scoring.py (12.7KB), test_hotel_repository.py (6.5KB)
     ├── Status:   ✅ COMPLETE
     └── Evidence: _FALLBACK_SCORE_THRESHOLD = 0.30 confirmed.
                   DEFAULT_TOP_N = 5. HotelStyle coercion (str → HotelStyle).
                   Empty city → returns empty HotelDiscoveryResult (no exception raised).
```

**Phase 7 Status: ✅ COMPLETE | Effort Remaining: 0**

---

## PHASE 8 — STREAMING ENDPOINT (SSE)
**Goal**: HTTP endpoint that runs the full AI pipeline and streams chunks to the frontend.

```
Phase 8
├── 8A: SSE Schema Design
│    ├── Purpose:  Define all streaming chunk types for the wire protocol
│    ├── Files:    apps/api/schemas/streaming.py (4.9KB, 165 lines)
│    ├── Tests:    tests/schemas/test_streaming.py (2.9KB)
│    ├── Status:   ✅ COMPLETE (schema only)
│    └── Evidence: 7 chunk types confirmed: StatusChunk, TransportChunk, BudgetChunk,
│                  DayChunk, ExplanationChunk, DoneChunk, ErrorChunk.
│                  Discriminated union ItineraryChunk + TypeAdapter for runtime parsing.
│                  format_sse_event() helper serialises to SSE wire format.
│                  Step/total_steps on StatusChunk enables determinate progress bars.
│
├── 8B: SSE Streaming Endpoint (HTTP)
│    ├── Purpose:  POST/GET /generate (or /plan) — runs pipeline, streams ItineraryChunks
│    ├── Files:    DOES NOT EXIST. No route file found.
│    ├── Tests:    NONE
│    ├── Status:   ❌ NOT STARTED
│    └── Evidence: router.py has no /generate, /plan, or /stream route.
│                  Searched all 9 route files — none implement EventSourceResponse.
│                  schemas/streaming.py explicitly says this is for "itinerary generation"
│                  but the implementation is absent. Landing page copy promises
│                  "Streamed live as it's created" — the promise is undelivered.
│
└── 8C: Itinerary Persistence After Generation
     ├── Purpose:  Save GeneratedItinerary to DB after stream completes; link to Trip
     ├── Files:    No orchestrator/coordinator service found
     ├── Tests:    NONE
     ├── Status:   ❌ NOT STARTED
     └── Evidence: GeneratedItinerary domain object is built in Phase 6D service,
                   but no code saves it to the itineraries/itinerary_items DB tables.
                   TripService.create_trip() creates trips in PENDING status only.
                   No status transition (PENDING → GENERATING → COMPLETE) implemented.
```

**Phase 8 Status: 🟡 IN PROGRESS (schema complete; endpoint + persistence NOT STARTED)**
**Effort Remaining: 5–7 days**

---

## PHASE 9 — FRONTEND (Next.js)
**Goal**: Web UI — auth flow, trip planning wizard, streaming view, dashboard.

```
Phase 9
├── 9A: Application Shell & Design System
│    ├── Purpose:  Next.js 15 App Router setup, Tailwind config, global styles, base layout
│    ├── Files:    apps/web/app/layout.tsx (1.9KB), apps/web/app/globals.css (2.8KB)
│    │             apps/web/tailwind.config.ts (2.4KB), apps/web/next.config.ts (724B)
│    │             apps/web/components/providers/index.tsx (1.5KB)
│    ├── Tests:    tests/sanity.test.ts, tests/setup.ts (basic vitest setup)
│    ├── Status:   ✅ COMPLETE (shell only)
│    └── Evidence: Next.js 15 + React 19. Tailwind CSS configured.
│                  @tanstack/react-query installed (^5.62.3).
│                  axios (^1.7.9) installed. @travel-planner/shared-types workspace dep.
│                  components/providers/index.tsx likely sets up QueryClientProvider.
│                  globals.css is 2.8KB — has some custom styles but is minimal.
│
├── 9B: API Client & Type System
│    ├── Purpose:  Axios client, auth interceptors, shared TypeScript types
│    ├── Files:    apps/web/lib/api/client.ts (2KB)
│    │             apps/web/lib/types/index.ts (1.1KB)
│    │             apps/web/lib/utils/cn.ts (478B)
│    ├── Tests:    NONE
│    ├── Status:   🟡 IN PROGRESS (skeleton only — auth injection commented out)
│    └── Evidence: client.ts confirmed: axios client to NEXT_PUBLIC_API_URL/api/v1.
│                  Auth header injection commented out ("Phase 2: Inject here").
│                  Token refresh interceptor commented out ("Phase 2: Handle 401 here").
│                  lib/types/index.ts re-exports @travel-planner/shared-types + defines
│                  WizardStep, AsyncStatus, FieldError types — typed but unused.
│
├── 9C: Landing Page
│    ├── Purpose:  Marketing landing page with hero, CTA, feature highlights
│    ├── Files:    apps/web/app/page.tsx (4.3KB)
│    ├── Tests:    NONE
│    ├── Status:   🟡 IN PROGRESS (static shell — no interactivity)
│    └── Evidence: page.tsx has gradient orbs, hero text, CTA button linking to /register.
│                  Comment: "Phase 5: Replace with full hero, feature sections, pricing".
│                  No /register route exists. Landing page links to a dead route.
│
├── 9D: UI Component Library
│    ├── Purpose:  Reusable React components (Button, Input, Card, etc.)
│    ├── Files:    apps/web/components/ui/Button.tsx (2.6KB)
│    ├── Tests:    NONE
│    ├── Status:   🟡 IN PROGRESS (1 component only)
│    └── Evidence: Only Button.tsx exists. No Input, Card, Modal, Badge, Spinner, etc.
│                  Zero form components. Zero layout components. Zero navigation.
│
├── 9E: Auth UI (Login / Register)
│    ├── Purpose:  Login form, register form, token management in browser
│    ├── Files:    apps/web/app/(auth)/login/page.tsx (3.1KB)
│    │             NO register page found — directory listing shows only /login
│    ├── Tests:    NONE
│    ├── Status:   ❌ NOT STARTED (form is disabled)
│    └── Evidence: login/page.tsx confirmed: all inputs have `disabled` attribute.
│                  Submit button reads "Sign in — available in Phase 2".
│                  No /register route. Landing page CTA links to non-existent /register.
│                  API client auth interceptors are commented out.
│
├── 9F: Dashboard (Trip List)
│    ├── Purpose:  Authenticated user dashboard listing saved trips
│    ├── Files:    apps/web/app/(app)/dashboard/page.tsx (1.5KB)
│    │             apps/web/app/(app)/layout.tsx (1.8KB)
│    ├── Tests:    NONE
│    ├── Status:   ❌ NOT STARTED (empty state placeholder)
│    └── Evidence: dashboard/page.tsx is 1.5KB — only an empty state.
│                  Comment: "Phase 5: Replace with trip grid fetched via React Query".
│                  No useQuery hooks. No API calls. No trip list rendering.
│                  CTA button links to href="/plan" — route does NOT exist.
│
├── 9G: Trip Planning Wizard (Multi-Step Form)
│    ├── Purpose:  Multi-step form: route → dates → budget → travelers → preferences → review
│    ├── Files:    DOES NOT EXIST. No /plan route found in any directory.
│    ├── Tests:    NONE
│    ├── Status:   ❌ NOT STARTED
│    └── Evidence: lib/types/index.ts defines WizardStep type:
│                  "route" | "dates" | "budget" | "travelers" | "preferences" | "review"
│                  — this is the full type definition but zero implementation exists.
│                  No step components, no form state management, no validation.
│
└── 9H: Streaming Itinerary View
     ├── Purpose:  SSE consumer that renders the AI-generated itinerary live
     ├── Files:    DOES NOT EXIST.
     ├── Tests:    NONE
     ├── Status:   ❌ NOT STARTED
     └── Evidence: schemas/streaming.py defines the SSE protocol from the backend side.
                   lib/types/index.ts has no SSE-related types.
                   No EventSource hook, no streaming state management, no day-card
                   components, no itinerary display page of any kind.
```

**Phase 9 Status: ❌ NOT STARTED (shell only) | Effort Remaining: 4–6 weeks**

---

## PHASE 10 — LIVE INTEGRATIONS (FUTURE)
**Goal**: Replace seeded data with live external API providers.

```
Phase 10
├── 10A: Live Transport Provider
│    ├── Purpose:  Replace SeedTransportProvider with live IRCTC/Duffel/Amadeus
│    ├── Files:    Interface defined: providers/base.py (TransportProvider ABC)
│    ├── Tests:    NONE
│    ├── Status:   ❌ NOT STARTED
│    └── Evidence: base.py defines the interface. Only seed_provider.py implements it.
│
├── 10B: Google Places / Live Catalogue
│    ├── Purpose:  Fetch hotels/restaurants/attractions from Google Places API
│    ├── Files:    NONE
│    ├── Tests:    NONE
│    ├── Status:   ❌ NOT STARTED
│    └── Evidence: CatalogueRepository.search_catalogue() notes: "upgrade to pg_trgm"
│                  but no external API calls exist anywhere in the codebase.
│
└── 10C: pgvector Embedding Pipeline
     ├── Purpose:  Generate and store embeddings; enable semantic similarity search
     ├── Files:    Column exists: description_embedding vector(1536) on Hotel, Restaurant, Attraction
     ├── Tests:    NONE
     ├── Status:   ❌ NOT STARTED
     └── Evidence: ENABLE_VECTOR_SEARCH config flag exists in config.py but is never
                   read by any service. No embedding generation pipeline, no similarity
                   query, no vector index creation SQL in any migration or seed script.
```

**Phase 10 Status: ❌ NOT STARTED | Effort Remaining: 3–5 weeks**

---

## SUMMARY TABLES

### Complete Phases
| Phase | Name | Confidence |
|---|---|---|
| 1A–1F | Infrastructure Foundation | HIGH |
| 2A–2D | Data Layer | HIGH |
| 3A–3C | User Management & Auth | HIGH |
| 4A–4C | Recommendation Engine | HIGH |
| 5A–5C | Core Planning Services | HIGH |
| 6A–6E | AI Pipeline | HIGH |
| 7A–7B | In-Memory Discovery Services | HIGH |
| 8A | SSE Schema Design | HIGH |

### Partially Complete Phases
| Phase | Name | What's Done | What's Missing |
|---|---|---|---|
| 4D | Search API | Routes, service | Tests for search endpoints |
| 8B–8C | SSE Streaming Endpoint | Schema, chunks | HTTP route, pipeline orchestrator, itinerary persistence |
| 9A | App Shell | Next.js setup, Tailwind | Real pages |
| 9B | API Client | axios skeleton | Auth token injection, refresh logic |
| 9C | Landing Page | Static shell | Live CTAs, route connections |
| 9D | UI Components | Button.tsx only | All other components |

### Missing Phases (Zero Code)
| Phase | Name | Why Critical |
|---|---|---|
| 9E | Auth UI | Users cannot log in or register |
| 9F | Dashboard | Users cannot see their trips |
| 9G | Trip Wizard | Users cannot create a trip |
| 9H | Streaming View | Users cannot see the itinerary |
| 10A | Live Transport | Product only works for 6 corridors |
| 10B | Google Places | Product only works for 5 seeded cities |
| 10C | pgvector Embeddings | Semantic personalization absent |

---

## CRITICAL BLOCKERS

| # | Blocker | Severity | Blocks |
|---|---|---|---|
| **B1** | No `/generate` or `/plan` HTTP endpoint | 🔴 CRITICAL | The entire AI pipeline is unreachable from any HTTP client |
| **B2** | No itinerary persistence after generation | 🔴 CRITICAL | Generated trips are never saved; trip status never transitions |
| **B3** | Login/Register forms are `disabled` | 🔴 CRITICAL | No user can authenticate via the browser UI |
| **B4** | `/register` route does not exist | 🔴 CRITICAL | Landing page CTA is a dead link |
| **B5** | `/plan` route does not exist | 🔴 CRITICAL | Dashboard CTA is a dead link |
| **B6** | API client auth token injection is commented out | 🟠 HIGH | All authenticated API calls from frontend will fail |
| **B7** | OpenAI provider disabled by default, no route to enable via env | 🟠 HIGH | No real LLM calls without manual code change (need OPENAI_API_KEY in env) |

> **Note on B7**: `OpenAIProvider.from_settings()` reads `settings.openai_api_key`. If the environment variable is set, the provider self-enables. This is by design — but it means deployment without `OPENAI_API_KEY` set produces an API that returns no AI output.

---

## RECOMMENDED NEXT IMPLEMENTATION ORDER

| Order | Task | Phase | Effort | Unblocks |
|---|---|---|---|---|
| **1** | Build `/api/v1/generate` SSE endpoint (orchestrates 6B→6C→6D pipeline, streams chunks) | 8B | 3–4 days | B1, B2 |
| **2** | Itinerary persistence (save GeneratedItinerary to DB, transition Trip to COMPLETE) | 8C | 1–2 days | B2 |
| **3** | Next.js login + register forms (enable inputs, wire to API client, store JWT) | 9E | 2 days | B3, B4, B6 |
| **4** | API client auth interceptors (inject Bearer token, handle 401 → refresh → retry) | 9B | 1 day | B6 |
| **5** | Next.js `/plan` Trip Wizard (6-step form, POST to /trips, redirect to stream view) | 9G | 5–7 days | B5 |
| **6** | Next.js Streaming Itinerary View (SSE consumer, day card rendering, progress bar) | 9H | 4–5 days | Depends on #1, #5 |
| **7** | Next.js Dashboard (React Query fetch /trips, trip grid, CTA to /plan) | 9F | 2 days | Depends on #3, #4 |
| **8** | Add search endpoint tests (cover search_service.py + /search/* routes) | 4D | 1–2 days | None |
| **9** | Deploy OpenAI provider (set OPENAI_API_KEY in env, switch from Mock in production) | 6A | 0.5 days | B7 |

---

## COMPLETION PERCENTAGES

> Derived from file count, service completeness, route coverage, test coverage, and functional completeness.

### Backend API
| Layer | Completion | Rationale |
|---|---|---|
| Infrastructure (P1) | 100% | Full stack in place |
| Data Layer (P2) | 100% | Full schema, repos, seed |
| Auth + Trips (P3) | 100% | All routes, services, tests |
| Recommendations (P4) | 95% | All routes live; search test gap |
| Planning Services (P5) | 100% | Budget, transport, constraints done |
| AI Pipeline (P6) | 95% | All agents done; no HTTP route |
| Discovery Services (P7) | 100% | Both in-memory services complete |
| SSE Endpoint (P8) | 15% | Schema done; endpoint absent |
| **Backend Total** | **88%** | Core logic complete; streaming layer missing |

### AI Layer
| Component | Completion |
|---|---|
| LLM Provider Abstraction | 100% |
| OpenAI Provider | 100% (disabled by default — ready to use) |
| Prompt Registry + Renderer | 100% |
| JSON Validator + Retry | 100% |
| PlanningContext | 100% |
| Trip Analysis Agent (6B) | 100% |
| Day Strategy Agent (6C) | 100% |
| Itinerary Gen Agent (6D) | 100% |
| SSE Streaming Orchestration | 0% |
| **AI Layer Total** | **93%** |

### Data Layer
| Component | Completion |
|---|---|
| ORM Models | 100% |
| Migrations | 100% |
| Repositories | 100% |
| Seed Data | 100% |
| pgvector Embeddings | 5% (columns only) |
| Live Data Integration | 0% |
| **Data Layer Total** | **75%** |

### Frontend
| Component | Completion |
|---|---|
| App Shell + Config | 80% |
| API Client | 30% (auth injection missing) |
| Landing Page | 20% (static, dead links) |
| UI Component Library | 5% (Button only) |
| Auth UI (login/register) | 0% |
| Dashboard | 5% (empty state only) |
| Trip Wizard | 0% |
| Streaming View | 0% |
| **Frontend Total** | **8%** |

### Entire Product
| Dimension | Weight | Score | Weighted |
|---|---|---|---|
| Backend | 35% | 88% | 30.8% |
| AI Layer | 25% | 93% | 23.3% |
| Data Layer | 15% | 75% | 11.3% |
| Frontend | 25% | 8% | 2.0% |
| **TOTAL** | **100%** | — | **67%** |

> **Interpretation**: The system is a production-quality headless API. The remaining 33% is almost entirely the frontend + the SSE endpoint that bridges the two. The core AI logic is essentially done. The product does not yet have a user-accessible interface.
