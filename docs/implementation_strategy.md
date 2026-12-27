# AI Travel Planning Platform — Implementation Strategy

## 1. MVP Definition

The MVP answers one question for the user:
> **"Plan my N-day trip from City A to City B, on a ₹X budget, by train, as a vegetarian interested in Y."**

And delivers:
- ✅ Transport recommendation (train, with class and cost)
- ✅ Hotel recommendations (matched to budget and preferences)
- ✅ Restaurant recommendations (vegetarian-filtered)
- ✅ Attraction recommendations (interest-scored)
- ✅ Day-by-day itinerary narrative (AI-generated, streamed live)
- ✅ Budget breakdown (per category, per day)
- ✅ AI explanation of decisions
- ✅ Save, revisit, and share trip link
- ✅ Basic user auth (email + password)

### What is NOT in MVP
| Feature | Phase |
|---|---|
| Flights / buses | Phase 2 |
| Multi-city trips | Phase 2 |
| Dynamic replanning | Phase 3 |
| Weather-aware planning | Phase 3 |
| Event recommendations | Phase 3 |
| Embedding-based personalization | Phase 3 |
| OR-Tools optimization | Phase 4 |
| Mobile app | Phase 5 |
| Payment / premium tier | Phase 4 |

---

## 2. Technology Justifications

| Choice | Technology | Why |
|---|---|---|
| Frontend framework | Next.js 15 (App Router) | RSC for performance, SSE support, TypeScript first-class |
| Styling | Tailwind CSS | Fastest DX for component-level styling at startup speed |
| Backend | FastAPI | Async-native, OpenAPI auto-generation, Pydantic integration |
| Database | PostgreSQL 16 | Mature, JSONB support, pgvector extension, full-text search |
| Cache / Queue | Redis 7 | Multi-purpose: cache + Celery broker + rate limits + SSE pub/sub |
| AI | OpenAI GPT-4o-mini (MVP) | Best cost/quality ratio; structured output via `response_format` |
| Prompt templates | Jinja2 | Separates prompt engineering from code; testable independently |
| ORM | SQLAlchemy 2.0 async | Type-safe, async-native, Alembic integration |
| Auth | JWT + bcrypt | Simple, stateless, no third-party dependency in MVP |
| Task queue | Celery + Redis | PDF generation, email — decoupled from request lifecycle |
| Containerization | Docker Compose (dev) | Reproducible local environment with all dependencies |
| API client (frontend) | TanStack Query + Axios | Caching, background refetch, optimistic updates |

---

## 3. Build Sequence (6 Phases)

### Phase 1: Foundation (Week 1)

**Goal**: A running, empty system with all infrastructure connected.

#### Backend
- [ ] Initialize FastAPI app with `config.py` (pydantic-settings)
- [ ] Set up SQLAlchemy async engine + session factory
- [ ] Set up Alembic migrations
- [ ] Set up Redis connection pool
- [ ] Implement structured logging (structlog)
- [ ] Add health check endpoint `GET /health`
- [ ] Docker Compose: postgres, redis, api, web services
- [ ] `.env.example` with all required variables

#### Frontend
- [ ] Initialize Next.js 15 project with TypeScript + Tailwind
- [ ] Configure `tailwind.config.ts` with design system tokens (colors, spacing, fonts)
- [ ] Set up Axios client with base URL + auth interceptors
- [ ] Set up TanStack Query provider
- [ ] Implement root layout with fonts (Inter from Google Fonts)

**Deliverable**: `docker-compose up` starts everything; health check returns 200.

---

### Phase 2: Data Layer (Week 1-2)

**Goal**: Database schema live, repositories operational, seed data loaded.

#### Backend
- [ ] Create all SQLAlchemy models (users, trips, itineraries, content_catalogue, etc.)
- [ ] Write Alembic migrations for all tables
- [ ] Implement base repository with generic CRUD
- [ ] Implement `UserRepository`, `TripRepository`, `ItineraryRepository`, `CatalogueRepository`
- [ ] Write seed script: 5 cities x 20 hotels + 20 restaurants + 15 attractions
- [ ] Write repository unit tests with pytest + test PostgreSQL instance

**Deliverable**: `python seed.py` populates a usable catalogue; all repositories tested.

---

### Phase 3: Backend Services (Week 2-3)

**Goal**: All domain services implemented and tested; REST API operational.

#### Services (in dependency order)
- [ ] `budget_planner.py` — rule-based allocation (no external deps)
- [ ] `transport_service.py` — static dataset + repository query
- [ ] `recommendation_service.py` — catalogue query + scoring algorithm
- [ ] `profile_service.py` — CRUD over user_profiles
- [ ] `search_service.py` — FTS query over content_catalogue
- [ ] `itinerary_engine.py` — orchestrator (stub AI call first)

#### API Endpoints
- [ ] `POST /api/v1/auth/register`
- [ ] `POST /api/v1/auth/login`
- [ ] `POST /api/v1/auth/refresh`
- [ ] `GET  /api/v1/trips/` — list user trips
- [ ] `POST /api/v1/trips/` — create trip request
- [ ] `GET  /api/v1/trips/{id}` — get trip detail
- [ ] `GET  /api/v1/itinerary/{trip_id}` — get cached itinerary
- [ ] `GET  /api/v1/profile/` — get user profile
- [ ] `PUT  /api/v1/profile/` — update user profile
- [ ] `GET  /api/v1/search/cities?q=` — city autocomplete

#### Auth Middleware
- [ ] JWT validation in `api/middleware/auth.py`
- [ ] Rate limiting in `api/middleware/rate_limit.py`

**Deliverable**: Full REST API testable via Postman/HTTPie; services have >80% unit test coverage.

---

### Phase 4: AI Layer (Week 3-4)

**Goal**: LLM-powered itinerary generation with streaming.

#### AI Components
- [ ] OpenAI client factory in `ai/client.py` (base_url configurable)
- [ ] Jinja2 prompt templates for all 3 LLM calls
- [ ] JSON schemas for structured output (`ai/schemas/`)
- [ ] `PromptBuilder` class — assembles prompts from templates + context
- [ ] `ResponseParser` class — validates and converts LLM JSON to Pydantic models
- [ ] `AIOrchestrator` — implements 3-call chain with retry logic

#### Streaming Endpoint
- [ ] `GET /api/v1/itinerary/stream/{trip_id}` — SSE endpoint
- [ ] Streaming logic in `itinerary_engine.py`
- [ ] Chunk format standardized: status / transport / budget / day / explanation / done / error

#### Caching
- [ ] Prompt hash → Redis cache (24h TTL)
- [ ] Full itinerary → Redis cache (1h TTL)
- [ ] Cache invalidation on trip update

#### Testing AI Layer
- [ ] Mock OpenAI client for unit tests (no real API calls in CI)
- [ ] Golden-file tests: given a fixture response, assert correct Pydantic parsing
- [ ] Integration test: full generation with real API (run manually, not in CI)

**Deliverable**: `POST /trips/` then `GET /itinerary/stream/{id}` delivers a complete, streamed itinerary.

---

### Phase 5: Frontend (Week 4-5)

**Goal**: Full user journey from landing page to completed itinerary.

#### Pages and Components (in build order)

**Auth**
- [ ] Login page with form validation
- [ ] Register page
- [ ] JWT token management (httpOnly cookie)

**Trip Wizard** (most complex UI component)
- [ ] Step 1: Route input (origin/destination with city autocomplete)
- [ ] Step 2: Date range picker (departure + return)
- [ ] Step 3: Budget slider with live preview of price bucket
- [ ] Step 4: Transport mode selector (train/bus/flight toggles)
- [ ] Step 5: Preferences (dietary checkboxes, interest tags)
- [ ] Progress bar + step validation
- [ ] Submit → poll for `trip_id` → redirect to streaming view

**Streaming Itinerary View**
- [ ] SSE hook `useItineraryStream(tripId)`
- [ ] Status indicator (animated: "Finding transport..." then "Planning day 1...")
- [ ] `StreamingTyper` — character-by-character reveal animation
- [ ] Day cards that fade in as each day completes
- [ ] Transport block with train icon + timeline
- [ ] Hotel, restaurant, attraction cards with ratings + tags
- [ ] Budget breakdown: bar chart (Recharts or CSS-only bars)
- [ ] AI Explanation panel (collapsible)

**Dashboard**
- [ ] Grid of saved trip cards with destination image, budget, dates
- [ ] Share link copy button
- [ ] Delete trip

**Profile**
- [ ] Preference form (dietary, interests, accommodation style)

**Design System**
- [ ] Color palette: deep indigo primary, amber accent, slate surfaces
- [ ] Typography scale: Inter variable font
- [ ] Glassmorphism cards (backdrop-blur + transparent bg)
- [ ] Smooth page transitions
- [ ] Responsive: mobile-first, works on 375px to 1440px

**Deliverable**: Full user journey works end-to-end in the browser.

---

### Phase 6: Polish and Hardening (Week 5-6)

**Goal**: Production-ready quality.

- [ ] Error boundaries on all async components
- [ ] Empty states for all list views
- [ ] Loading skeletons matching content shape
- [ ] Toast notifications for actions (save, error, copy link)
- [ ] SEO: meta tags, og:image, structured data (JSON-LD TripAction)
- [ ] Performance: `next/image`, dynamic imports for heavy components
- [ ] Security: CSRF protection, input sanitization, rate limit responses
- [ ] Observability: Sentry (frontend + backend), OpenTelemetry traces
- [ ] E2E test: Playwright script covering happy path
- [ ] README: setup guide, env vars, seed instructions

**Deliverable**: Deployable to a cloud provider; Lighthouse score >85.

---

## 4. Local Development Setup

```
travel-planner/
docker-compose.yml
  Services:
  - postgres:16-alpine   localhost:5432
  - redis:7-alpine       localhost:6379
  - api (FastAPI)        localhost:8000
  - web (Next.js)        localhost:3000

Environment variables required:
  DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/travel_planner
  REDIS_URL=redis://localhost:6379/0
  OPENAI_API_KEY=sk-...
  JWT_SECRET=...
  JWT_ALGORITHM=HS256
  JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
  JWT_REFRESH_TOKEN_EXPIRE_DAYS=30
```

Developer workflow:
```bash
docker-compose up -d postgres redis
cd apps/api && uvicorn main:app --reload --port 8000
cd apps/web && npm run dev
```

---

## 5. Testing Strategy

| Level | Framework | Coverage Target |
|---|---|---|
| Unit tests (backend) | pytest + pytest-asyncio | >80% on services + AI layer |
| Integration tests (backend) | pytest + testcontainers | DB + Redis tests against real containers |
| API tests | pytest + httpx.AsyncClient | All endpoints, happy + error paths |
| Frontend unit tests | Vitest + React Testing Library | Form validation, hooks, utility functions |
| E2E tests | Playwright | Full happy-path user journey |
| LLM tests | Golden-file fixtures | Parser correctness without real API calls |

CI pipeline (GitHub Actions):
1. Lint (ruff, mypy, ESLint, TypeScript check)
2. Backend unit + integration tests (with testcontainers)
3. Frontend unit tests
4. Build check (Next.js build)
5. E2E tests (Playwright against docker-compose)

---

## 6. Deployment Architecture (First Production)

```
Cloudflare (DNS + WAF + CDN)
        |
  ------+------
  |           |
Vercel      Railway/Render
(Next.js)   (FastAPI Docker)
                 |
         --------+--------+----------
         |                |          |
     Supabase          Railway    Cloudflare R2
    (PostgreSQL)       (Redis)   (Object Storage)
```

Cost estimate (MVP):
- Vercel: Free tier → ~$20/mo at growth
- Railway/Render: ~$15/mo for API + Redis
- Supabase: Free tier → ~$25/mo at growth
- OpenAI: ~$0.15 per itinerary (GPT-4o-mini) → $15 per 100 trips

---

## 7. Future Expansion Roadmap

### Phase 2: Transport Expansion
- **Flights**: Integrate Duffel or Amadeus API behind `TransportService` interface
- **Buses**: RedBus API (same interface, zero service-layer changes)
- **Multi-city**: Graph-based route planning in `TransportService`

### Phase 3: Intelligence Layer
- **Weather awareness**: OpenWeatherMap forecast → AI re-weights outdoor attractions
- **Event recommendations**: Ticketmaster / BookMyShow API → `events` table
- **Dynamic replanning**: New endpoint `PATCH /itinerary/{id}/replan` with changed constraints

### Phase 4: Optimization
- **OR-Tools integration**: Replace rule-based `BudgetPlanner` with CP-SAT solver
- **Route optimization**: TSP solver for attraction visit order within a day

### Phase 5: Personalization
- **Preference embeddings**: Generate embeddings from completed trips, store in `user_profiles.preference_embedding`
- **Similar-traveler recommendations**: Cosine similarity across user embedding space

### Phase 6: Platform
- **Premium tier**: Stripe integration, GPT-4o model, unlimited saves
- **Mobile app**: React Native (shares API client and TypeScript types)
- **API product**: Public API with OAuth2 for third-party travel apps
- **Microservices extraction**: Split AI Orchestrator and Recommendation Service as traffic demands

---

## 8. Risk Register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| LLM hallucinations (wrong hotel names, prices) | High | Medium | Grounding in catalogue data; structured output; post-processing validation |
| OpenAI rate limits or outages | Medium | High | Retry with exponential backoff; queue-based generation; fallback to GPT-4o-mini |
| LLM cost overrun | Medium | Medium | Per-user request budget; response caching; token limits per call |
| Catalogue data quality | High | Medium | Manual curation + verification flag; fallback to Google Places |
| SSE connection drops | Low | Low | Client-side reconnect logic; ability to fetch cached result on reconnect |
| PostgreSQL slow queries | Low | High | Proper indexes from day 1; EXPLAIN ANALYZE before each release |
| Feature creep in MVP | High | High | Strict MVP definition above; all new features go to backlog |

---

## 9. Definition of Done (MVP)

The MVP is complete when:
1. A new user can register, log in, and plan a trip in under 60 seconds of interaction
2. The itinerary streams live and is readable within 10 seconds of submission
3. The result includes transport, hotels, restaurants, attractions, and budget breakdown
4. The trip can be saved and retrieved across sessions
5. The trip can be shared via a public link
6. The system handles 20 concurrent generation requests without degradation
7. All unit + integration tests pass in CI
8. Lighthouse performance score is 85 or above on mobile
