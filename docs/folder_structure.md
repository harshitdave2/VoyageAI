# AI Travel Planning Platform — Folder Structure

## Root Workspace Layout

```
travel-planner/
├── apps/
│   ├── web/                    # Next.js frontend
│   └── api/                    # FastAPI backend
├── packages/
│   └── shared-types/           # JSON Schema / OpenAPI types shared across apps
├── infra/
│   ├── docker/
│   ├── k8s/                    # Future Kubernetes manifests
│   └── terraform/              # Future IaC
├── docs/
│   ├── architecture.md
│   ├── folder_structure.md
│   ├── database_design.md
│   ├── service_design.md
│   └── implementation_strategy.md
├── docker-compose.yml          # Local dev: postgres, redis, api, web
├── .env.example
└── README.md
```

> **Monorepo Rationale**: Keeping frontend and backend in a single repo eliminates API contract drift — shared Pydantic schema → OpenAPI spec → TypeScript types are generated from a single source.

---

## Frontend: `apps/web/`

```
apps/web/
├── app/                                # Next.js App Router
│   ├── layout.tsx                      # Root layout (fonts, providers, metadata)
│   ├── page.tsx                        # Landing / hero page
│   ├── globals.css
│   │
│   ├── (auth)/                         # Route group — no layout wrapper
│   │   ├── login/
│   │   │   └── page.tsx
│   │   └── register/
│   │       └── page.tsx
│   │
│   ├── (app)/                          # Authenticated route group
│   │   ├── layout.tsx                  # App shell: sidebar + topnav
│   │   │
│   │   ├── dashboard/
│   │   │   └── page.tsx                # Saved trips grid
│   │   │
│   │   ├── plan/
│   │   │   ├── page.tsx                # Trip wizard (multi-step form)
│   │   │   └── [tripId]/
│   │   │       └── page.tsx            # Itinerary detail view
│   │   │
│   │   └── profile/
│   │       └── page.tsx                # User travel preferences
│   │
│   └── api/                            # Next.js Route Handlers (thin proxies)
│       ├── auth/
│       │   └── [...nextauth]/
│       │       └── route.ts
│       └── stream/
│           └── [tripId]/
│               └── route.ts            # SSE proxy to FastAPI stream endpoint
│
├── components/
│   ├── ui/                             # Primitive design system components
│   │   ├── Button.tsx
│   │   ├── Card.tsx
│   │   ├── Badge.tsx
│   │   ├── Input.tsx
│   │   ├── Select.tsx
│   │   ├── Skeleton.tsx
│   │   └── Modal.tsx
│   │
│   ├── layout/
│   │   ├── Sidebar.tsx
│   │   ├── TopNav.tsx
│   │   └── PageShell.tsx
│   │
│   ├── trip/                           # Trip-domain components
│   │   ├── wizard/
│   │   │   ├── TripWizard.tsx          # Orchestrator (multi-step state machine)
│   │   │   ├── steps/
│   │   │   │   ├── RouteStep.tsx       # Origin / destination input
│   │   │   │   ├── DatesStep.tsx       # Date range picker
│   │   │   │   ├── BudgetStep.tsx      # Budget slider + breakdown preview
│   │   │   │   ├── TransportStep.tsx   # Mode selection (train / bus / flight)
│   │   │   │   └── PreferencesStep.tsx # Dietary, accommodation, interests
│   │   │   └── WizardProgress.tsx
│   │   │
│   │   ├── itinerary/
│   │   │   ├── ItineraryView.tsx       # Full itinerary container
│   │   │   ├── DayCard.tsx             # Single-day expandable card
│   │   │   ├── TransportBlock.tsx      # Train/bus/flight segment display
│   │   │   ├── HotelCard.tsx
│   │   │   ├── RestaurantCard.tsx
│   │   │   ├── AttractionCard.tsx
│   │   │   ├── BudgetBreakdown.tsx     # Visual budget pie/bar chart
│   │   │   ├── AIExplanation.tsx       # AI reasoning panel
│   │   │   └── StreamingTyper.tsx      # Animated text reveal during SSE
│   │   │
│   │   └── dashboard/
│   │       ├── TripCard.tsx            # Saved trip thumbnail card
│   │       └── EmptyState.tsx
│   │
│   └── providers/
│       ├── AuthProvider.tsx
│       ├── QueryProvider.tsx           # React Query
│       └── ThemeProvider.tsx
│
├── hooks/
│   ├── useItineraryStream.ts           # SSE connection hook
│   ├── useTripWizard.ts                # Multi-step form state
│   ├── useDebounce.ts
│   └── useLocalStorage.ts
│
├── lib/
│   ├── api/
│   │   ├── client.ts                   # Axios instance with auth interceptors
│   │   ├── trips.ts                    # Trip CRUD API calls
│   │   ├── auth.ts                     # Auth API calls
│   │   └── profile.ts                  # Profile API calls
│   ├── types/
│   │   ├── trip.ts                     # ItineraryResponse, DayPlan, etc.
│   │   ├── user.ts
│   │   └── api.ts                      # Generic ApiResponse<T>
│   └── utils/
│       ├── formatCurrency.ts
│       ├── formatDate.ts
│       └── cn.ts                       # clsx + tailwind-merge helper
│
├── public/
│   ├── icons/
│   └── images/
│
├── next.config.ts
├── tailwind.config.ts
├── tsconfig.json
├── package.json
└── .env.local.example
```

---

## Backend: `apps/api/`

```
apps/api/
├── main.py                             # FastAPI app factory, middleware, router registration
├── config.py                           # Settings via pydantic-settings (env vars)
├── dependencies.py                     # Shared FastAPI dependencies (get_db, get_current_user)
│
├── api/                                # HTTP layer — routers only, no business logic
│   ├── __init__.py
│   ├── v1/
│   │   ├── __init__.py
│   │   ├── router.py                   # Aggregates all v1 routers
│   │   ├── trips.py                    # POST /trips, GET /trips/{id}, etc.
│   │   ├── itinerary.py                # POST /itinerary/generate, GET /itinerary/stream/{id}
│   │   ├── auth.py                     # POST /auth/login, /auth/refresh, /auth/logout
│   │   └── profile.py                  # GET/PUT /profile
│   └── middleware/
│       ├── auth.py
│       ├── rate_limit.py
│       └── logging.py
│
├── services/                           # Domain service layer (pure business logic)
│   ├── __init__.py
│   ├── itinerary_engine.py             # Orchestrator — coordinates all services
│   ├── ai_orchestrator.py              # LLM prompt chains & response parsing
│   ├── recommendation_service.py       # Hotels, restaurants, attractions
│   ├── transport_service.py            # Route resolution & transport options
│   ├── budget_planner.py               # Budget allocation & validation
│   ├── profile_service.py              # User preference management
│   └── search_service.py              # FTS + future semantic search
│
├── ai/                                 # AI / LLM subsystem
│   ├── __init__.py
│   ├── client.py                       # OpenAI client factory (supports base_url override)
│   ├── prompt_builder.py               # Builds system + user prompts from templates
│   ├── response_parser.py              # Parses & validates LLM JSON outputs
│   ├── schemas/                        # JSON schemas for LLM function calling
│   │   ├── transport_decision.json
│   │   ├── day_plan.json
│   │   └── budget_explanation.json
│   └── templates/                      # Jinja2 prompt templates
│       ├── system_context.j2
│       ├── transport_reasoning.j2
│       ├── day_planning.j2
│       └── budget_justification.j2
│
├── models/                             # SQLAlchemy ORM models
│   ├── __init__.py
│   ├── user.py
│   ├── trip.py
│   ├── itinerary.py
│   ├── hotel.py
│   ├── restaurant.py
│   ├── attraction.py
│   └── transport_route.py
│
├── schemas/                            # Pydantic request/response schemas
│   ├── __init__.py
│   ├── trip.py                         # TripRequest, TripResponse
│   ├── itinerary.py                    # ItineraryResponse, DayPlan, ItineraryChunk
│   ├── transport.py                    # TransportOption, TransportDecision
│   ├── recommendation.py               # HotelRecommendation, RestaurantRecommendation
│   ├── budget.py                       # BudgetAllocation, BudgetBreakdown
│   ├── user.py                         # UserCreate, UserRead, UserUpdate
│   └── auth.py                         # TokenResponse, LoginRequest
│
├── repositories/                       # Data access layer — all DB queries here
│   ├── __init__.py
│   ├── base.py                         # Generic CRUD base repository
│   ├── trip_repository.py
│   ├── user_repository.py
│   ├── itinerary_repository.py
│   └── catalogue_repository.py         # Hotels, restaurants, attractions
│
├── cache/                              # Redis cache abstraction
│   ├── __init__.py
│   ├── client.py                       # Redis connection pool
│   ├── keys.py                         # Cache key builders
│   └── decorators.py                   # @cacheable(ttl=3600) decorator
│
├── tasks/                              # Celery background tasks
│   ├── __init__.py
│   ├── celery_app.py
│   ├── pdf_export.py
│   └── email_notifications.py
│
├── db/                                 # Database setup & migrations
│   ├── __init__.py
│   ├── session.py                      # SQLAlchemy async engine + session factory
│   ├── base.py                         # Declarative base
│   └── migrations/                     # Alembic migrations
│       ├── env.py
│       ├── script.py.mako
│       └── versions/
│
├── utils/
│   ├── __init__.py
│   ├── security.py                     # JWT creation/validation, password hashing
│   ├── exceptions.py                   # Custom exception classes
│   ├── pagination.py
│   └── logging.py                      # Structlog configuration
│
└── tests/
    ├── conftest.py                     # Fixtures (test DB, mock LLM client)
    ├── unit/
    │   ├── test_budget_planner.py
    │   ├── test_prompt_builder.py
    │   └── test_response_parser.py
    ├── integration/
    │   ├── test_itinerary_engine.py
    │   └── test_recommendation_service.py
    └── api/
        ├── test_trips.py
        └── test_itinerary.py
```

---

## Naming Conventions

| Layer | Convention | Example |
|---|---|---|
| API routers | `snake_case.py` noun-plural | `trips.py`, `itinerary.py` |
| Service files | `snake_case_service.py` | `itinerary_engine.py` |
| SQLAlchemy models | `snake_case.py` singular | `trip.py`, `user.py` |
| Pydantic schemas | `PascalCase` class names | `TripRequest`, `ItineraryResponse` |
| React components | `PascalCase.tsx` | `DayCard.tsx`, `TripWizard.tsx` |
| Hooks | `use` prefix camelCase | `useItineraryStream.ts` |
| API lib functions | camelCase verb-noun | `createTrip()`, `fetchItinerary()` |
| DB table names | `snake_case` plural | `trips`, `hotel_recommendations` |
| Redis keys | `service:version:hash` | `itinerary:v1:abc123` |

---

## Key Separation of Concerns

```
API Router → receives HTTP, validates input, calls service, returns HTTP
Service    → pure business logic, calls repositories and other services
Repository → all DB queries, returns domain models
Cache      → transparent caching layer over repositories
AI         → LLM communication, prompt building, output parsing
Tasks      → async background work, never called synchronously by API
```

This enforces a clean **dependency direction**: API → Service → Repository → DB. Nothing flows upward. This is the key rule that enables safe microservice extraction later.
