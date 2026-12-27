# AI Travel Planning Platform — System Architecture

## 1. Architecture Philosophy

The platform follows a **Modular Monolith → Microservices** evolution path:
- **MVP**: A well-structured FastAPI monolith with clear domain boundaries
- **Scale Phase**: Each bounded domain can be extracted into an independent service without re-architecting the data layer

This avoids premature complexity while preserving the ability to scale horizontally as traffic warrants.

---

## 2. High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                        CLIENT TIER                                  │
│                                                                     │
│   ┌─────────────────────────────────────────────────────────────┐   │
│   │            Next.js Frontend (TypeScript + Tailwind)         │   │
│   │  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │   │
│   │  │  Trip Wizard │  │  Itinerary   │  │  User Dashboard  │  │   │
│   │  │  (Input UI)  │  │  Viewer      │  │  (Saved Trips)   │  │   │
│   │  └──────────────┘  └──────────────┘  └──────────────────┘  │   │
│   └─────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────┬───────────────────────────────────┘
                                  │ HTTPS / WebSocket (SSE)
┌─────────────────────────────────▼───────────────────────────────────┐
│                       GATEWAY TIER                                  │
│                                                                     │
│   ┌─────────────────────────────────────────────────────────────┐   │
│   │                    API Gateway (FastAPI)                     │   │
│   │    Auth Middleware │ Rate Limiting │ Request Validation      │   │
│   └──────────┬──────────────┬──────────────┬──────────────────┘    │
└──────────────│──────────────│──────────────│──────────────────────┘
               │              │              │
┌──────────────▼──────────────▼──────────────▼──────────────────────┐
│                      APPLICATION TIER                               │
│                                                                     │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐  ┌────────┐  │
│  │  Itinerary  │  │     AI       │  │Recommendation│  │ Budget │  │
│  │   Engine    │  │ Orchestrator │  │   Service    │  │Planner │  │
│  └──────┬──────┘  └──────┬───────┘  └──────┬───────┘  └───┬────┘  │
│         │                │                  │              │        │
│  ┌──────▼──────────────────────────────────────────────────▼────┐  │
│  │                    Internal Service Bus (in-process)          │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                     │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐              │
│  │  Transport  │  │   Profile    │  │   Search &   │              │
│  │   Service   │  │   Service    │  │  Discovery   │              │
│  └─────────────┘  └──────────────┘  └──────────────┘              │
└────────────────────────────┬────────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────────┐
│                        DATA TIER                                     │
│                                                                      │
│  ┌─────────────┐   ┌──────────────┐   ┌───────────┐   ┌──────────┐ │
│  │  PostgreSQL │   │    Redis     │   │  Vector   │   │  Object  │ │
│  │  (Primary)  │   │   (Cache +   │   │   Store   │   │ Storage  │ │
│  │             │   │    Queue)    │   │(pgvector) │   │  (S3)    │ │
│  └─────────────┘   └──────────────┘   └───────────┘   └──────────┘ │
└─────────────────────────────────────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────────┐
│                      EXTERNAL TIER                                   │
│                                                                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │
│  │  OpenAI API  │  │  Maps API    │  │  Rail / Bus  │              │
│  │  (GPT-4o)    │  │  (Places)    │  │  APIs        │              │
│  └──────────────┘  └──────────────┘  └──────────────┘              │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 3. Tier Breakdown

### 3.1 Client Tier — Next.js App Router

| Responsibility | Detail |
|---|---|
| Trip Wizard UI | Multi-step form capturing origin, destination, budget, dates, preferences |
| Streaming Itinerary View | Server-Sent Events (SSE) stream from the backend — shows live generation progress |
| Trip Dashboard | CRUD for saved itineraries, share links, PDF export |
| Auth | NextAuth.js with JWT + session cookie |

**Key pattern**: The frontend uses React Server Components for the dashboard and Client Components only where interactivity is required. Streaming responses from the AI layer are forwarded via an SSE endpoint so the user sees the itinerary being written in real time.

---

### 3.2 Gateway Tier — FastAPI Application

The gateway is the **single entry point** for all client traffic.

| Middleware | Purpose |
|---|---|
| `AuthMiddleware` | Validates JWT, injects `user_context` into request state |
| `RateLimitMiddleware` | Per-user sliding-window rate limiting backed by Redis |
| `RequestValidationMiddleware` | Pydantic schema validation — fast-fail before reaching business logic |
| `LoggingMiddleware` | Structured JSON logs to stdout (shipped to observability stack) |
| `CORSMiddleware` | Controlled origin allow-list |

---

### 3.3 Application Tier — Domain Services

#### Itinerary Engine
The **coordinator** service. It does not hold business logic — it orchestrates:
1. Validates the trip request
2. Calls Transport Service → gets travel options
3. Calls Recommendation Service → gets hotels, restaurants, attractions
4. Calls Budget Planner → validates and distributes budget
5. Calls AI Orchestrator → generates narrative, decisions, and day plan
6. Persists the result and returns it (or streams it)

#### AI Orchestrator
Manages all interactions with the LLM layer:
- Builds structured prompt chains using a **template registry**
- Handles retries, timeouts, and fallback models
- Parses LLM outputs into structured `ItineraryBlock` objects
- Manages conversation context for **replanning** (future)

#### Recommendation Service
Populates the content slots in the itinerary:
- Hotels: price, rating, vegetarian-friendly flag, proximity
- Restaurants: cuisine tags, dietary filters, price bucket
- Attractions: category (photography, heritage, adventure), opening hours

**Data source**: Initially from a seeded PostgreSQL catalogue + Google Places API for live data. Later: our own crawled and verified dataset.

#### Transport Service
Responsible for route and transport option resolution:
- Origin → Destination graph traversal
- Mode filter: train / bus / flight / drive
- Returns structured `TransportOption[]` with cost, duration, class
- Future: integrates with IRCTC, RedBus, and flight aggregator APIs

#### Budget Planner
Given total budget and trip parameters:
- Assigns budget brackets to each category (transport, hotel, food, attractions)
- Validates whether the trip is feasible
- Returns `BudgetAllocation` with per-day breakdowns
- Future: OR-Tools for multi-variable optimization

#### Profile Service
Manages the long-term user travel profile:
- Dietary preferences, mobility requirements, accommodation style
- Historical trips for personalization signal
- Future: embedding-based preference similarity for recommendations

#### Search & Discovery Service
Provides full-text + semantic search:
- City/POI search using PostgreSQL FTS + `pg_trgm`
- Future: pgvector for semantic similarity (e.g. "places like Rishikesh")

---

### 3.4 Data Tier

| Store | Role |
|---|---|
| **PostgreSQL** | Source of truth — users, trips, content catalogue, profiles |
| **Redis** | Response cache (trip results), rate-limit counters, async task queue (Celery broker), pub/sub for SSE fan-out |
| **pgvector** (Postgres extension) | Semantic embeddings for attractions, reviews, and user preferences |
| **Object Storage (S3-compatible)** | Exported PDFs, trip cover images, user-uploaded photos |

---

## 4. Communication Patterns

### 4.1 Request / Response (Synchronous)
Used for: auth, user profile CRUD, simple queries.
- Standard HTTP/JSON via FastAPI routers

### 4.2 Server-Sent Events (Streaming)
Used for: itinerary generation.
- Client holds SSE connection open to `/api/v1/itinerary/stream/{trip_id}`
- Backend pushes `ItineraryChunk` events as the AI produces them
- Enables perceived performance improvement — user reads while AI writes

### 4.3 Background Tasks (Async Queue)
Used for: PDF generation, sending email, caching warm-up.
- Celery + Redis broker
- Tasks are idempotent and retryable

### 4.4 Internal Service Communication (MVP)
In the MVP monolith, services communicate via **direct Python function calls** — no network overhead, no serialization.
Each service is a Python module with a clean interface contract (defined via Pydantic models) so it can later be extracted into a microservice with a gRPC or HTTP transport layer added.

---

## 5. AI Orchestration Flow

```
TripRequest
    │
    ▼
PromptBuilder.build_system_context(trip_request)
    │
    ▼
[LLM Call 1] — Transport & Route Reasoning
    → Returns: TransportDecision (structured JSON)
    │
    ▼
[LLM Call 2] — Itinerary Day Planning
    Input: TransportDecision + RecommendationContext
    → Returns: DayPlan[] (streaming)
    │
    ▼
[LLM Call 3] — Budget Justification Narrative
    Input: BudgetAllocation + DayPlan
    → Returns: BudgetExplanation (text block)
    │
    ▼
Assembled ItineraryResponse
```

Each LLM call uses a **typed function-calling schema** (OpenAI `response_format: json_schema`) to guarantee parseable structured output.
Fallback: if structured parsing fails, a repair prompt is sent before raising an error.

---

## 6. Caching Strategy

| Data | Cache Layer | TTL |
|---|---|---|
| Transport options (city pair) | Redis | 6 hours |
| Hotel / restaurant catalogue | Redis | 12 hours |
| Full itinerary result | Redis | 1 hour |
| User profile | Redis | 15 minutes |
| LLM response (identical prompt hash) | Redis | 24 hours |

**Cache key schema**: `{service}:{version}:{hash(params)}`
This ensures cache invalidation is safe when service versions change.

---

## 7. Security Architecture

| Concern | Approach |
|---|---|
| Authentication | JWT (short-lived access token) + refresh token rotation |
| Authorization | Role-based (user, premium, admin) enforced in middleware |
| API Key Protection | All third-party keys in environment variables / secrets manager |
| LLM Prompt Injection | Input sanitization + system prompt hardening |
| Rate Limiting | Per-user sliding window in Redis |
| Data Encryption | TLS in transit; AES-256 at rest for PII fields |

---

## 8. Observability

| Signal | Tool |
|---|---|
| Structured Logs | stdout JSON → shipped to Loki / CloudWatch |
| Metrics | Prometheus + Grafana (request rate, LLM latency, cache hit rate) |
| Distributed Tracing | OpenTelemetry with trace propagation through all services |
| Error Tracking | Sentry |
| LLM Cost Tracking | Custom middleware tracking token usage per request |

---

## 9. Scalability Considerations

### Horizontal Scaling
- FastAPI is stateless — any number of replicas behind a load balancer
- Redis handles all shared state (rate limits, sessions, cache)
- PostgreSQL scales via read replicas for catalogue queries

### LLM Cost Control
- Response caching for identical prompts
- Streaming prevents timeout on slow networks
- Token budgeting per request (max_tokens per call)
- Tier-based model routing: free users get GPT-4o-mini, premium get GPT-4o

### Database Scaling Path
1. MVP: Single PostgreSQL instance with read replica
2. Growth: Connection pooling via PgBouncer
3. Scale: Partition `trips` table by `created_at`, archive old data to cold storage

---

## 10. MVP vs. Full System

| Feature | MVP | Full System |
|---|---|---|
| Transport modes | Train only | Trains, flights, buses, drive |
| Trip type | Single origin → destination | Multi-city, open-jaw |
| AI model | GPT-4o-mini | Multi-model routing |
| Recommendations | Seeded DB | Live API + crawled data |
| Optimization | Rule-based budget split | OR-Tools multi-variable |
| Replanning | No | Dynamic mid-trip replanning |
| Weather | No | Weather-aware day planning |
| Events | No | Local events integration |
| Profile | Basic preferences | Embedding-based personalization |
| Auth | JWT | JWT + OAuth (Google) |
| Payments | No | Stripe (premium tier) |
