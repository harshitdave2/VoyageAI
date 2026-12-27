# VoyageAI — AI Travel Planning Platform

An AI-powered travel itinerary generator for Indian destinations.
Plan personalised multi-day trips with transport, hotels, restaurants,
attractions, and budget breakdowns — streamed live as they're generated.

---

## Repository Structure

```
travel-planner/
├── apps/
│   ├── api/              FastAPI backend (Python 3.12)
│   └── web/              Next.js 15 frontend (TypeScript + Tailwind)
├── packages/
│   └── shared-types/     Canonical TypeScript type definitions
├── infra/
│   └── docker/           Dockerfiles for development
├── docs/                 Architecture and design documents
├── docker-compose.yml    Full local stack
└── .env.example          Environment variable template
```

---

## Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.12+ | [python.org](https://python.org) |
| Node.js | 20+ | [nodejs.org](https://nodejs.org) |
| Docker Desktop | Latest | [docker.com](https://docker.com) |

---

## Quick Start (Recommended: Docker Compose)

### 1. Clone and configure environment

```bash
# Copy the environment template
cp .env.example .env

# Generate a secure secret key and paste it into .env
python -c "import secrets; print(secrets.token_hex(32))"
# Set SECRET_KEY=<output> in .env
```

### 2. Start the full stack

```bash
docker-compose up
```

Services start at:
| Service | URL |
|---------|-----|
| Frontend (Next.js) | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| API Docs (dev only) | http://localhost:8000/api/docs |
| PostgreSQL | localhost:5432 |
| Redis | localhost:6379 |

### 3. Verify health

```bash
curl http://localhost:8000/api/v1/health
# {"status":"ok","version":"0.1.0","environment":"development","services":{"database":"ok","cache":"ok"}}
```

---

## Local Development (Without Docker)

Run infrastructure via Docker, then run services natively for faster
hot-reload and easier debugging.

### Step 1: Start infrastructure only

```bash
docker-compose up -d postgres redis
```

### Step 2: Backend

```bash
cd apps/api

# Create and activate virtual environment
python -m venv .venv
.venv\Scripts\activate          # Windows PowerShell
# source .venv/bin/activate     # macOS / Linux

# Install dependencies
pip install -r requirements.txt

# Copy environment variables
cp ../../.env.example .env
# Edit .env: set DATABASE_URL, REDIS_URL, SECRET_KEY

# Run database migrations
alembic upgrade head

# Start the development server
uvicorn main:app --reload --port 8000
```

### Step 3: Frontend

```bash
cd apps/web

npm install

# Copy environment variables
cp ../../.env.example .env.local
# Set NEXT_PUBLIC_API_URL=http://localhost:8000 in .env.local

npm run dev
```

Open http://localhost:3000.

---

## Running Tests

### Backend

```bash
cd apps/api

# Activate venv first (see above)
pytest                          # Run all tests
pytest -v                       # Verbose output
pytest --cov=. --cov-report=html  # With coverage report
```

### Frontend

```bash
cd apps/web

npm test                        # Run tests once
npm run test:watch              # Watch mode
npm run test:coverage           # With coverage
npm run type-check              # TypeScript check only
```

---

## Linting and Formatting

### Backend

```bash
cd apps/api

ruff check .                    # Lint
ruff check . --fix              # Lint and auto-fix
ruff format .                   # Format
mypy .                          # Type check
```

### Frontend

```bash
cd apps/web

npm run lint                    # ESLint
npm run lint:fix                # ESLint with auto-fix
npm run type-check              # TypeScript check
```

---

## Database Migrations

All schema changes must go through Alembic migrations.
Never run manual `ALTER TABLE` statements on the database.

```bash
cd apps/api

# Activate venv and ensure DATABASE_URL is set

# Generate a migration from model changes:
alembic revision --autogenerate -m "add_users_table"

# Apply all pending migrations:
alembic upgrade head

# Roll back one migration:
alembic downgrade -1

# Show current migration state:
alembic current
```

---

## Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | ✅ | — | PostgreSQL URL (`postgresql+asyncpg://...`) |
| `REDIS_URL` | ✅ | — | Redis URL (`redis://...`) |
| `SECRET_KEY` | ✅ | — | ≥32 char random string for JWT signing |
| `ENVIRONMENT` | No | `development` | `development` or `production` |
| `DEBUG` | No | `false` | Enables SQL logging and API docs |
| `CORS_ORIGINS` | No | `http://localhost:3000` | Comma-separated allowed origins |
| `NEXT_PUBLIC_API_URL` | No | `http://localhost:8000` | FastAPI URL (browser-visible) |

---

## Architecture Overview

See [`docs/architecture.md`](docs/architecture.md) for the full system design.

**Key decisions:**
- **Modular monolith first** — all services are Python modules in one FastAPI app; extracted to microservices when traffic warrants
- **Async throughout** — FastAPI + asyncpg + redis-py async for high concurrency without threads
- **SSE streaming** — itinerary generation streams to the browser live (Phase 4)
- **UUID PKs everywhere** — prevents enumeration, safe for future distributed ID generation
- **Jinja2 prompt templates** — LLM prompts are `.j2` files, not Python strings (Phase 4)

---

## Implementation Phases

| Phase | Scope | Status |
|-------|-------|--------|
| **1** | Foundation (this PR) | ✅ Complete |
| 2 | Auth (JWT), User model, Trip CRUD API | — |
| 3 | Backend services (transport, recommendations, budget) | — |
| 4 | AI orchestrator, SSE streaming, itinerary generation | — |
| 5 | Full frontend (Trip Wizard, Itinerary View, Dashboard) | — |
| 6 | Polish, E2E tests, production hardening | — |

---

## Port Reference

| Service | Port |
|---------|------|
| Next.js | 3000 |
| FastAPI | 8000 |
| PostgreSQL | 5432 |
| Redis | 6379 |

---

## Troubleshooting

**`DATABASE_URL` connection refused**
Ensure PostgreSQL is running: `docker-compose ps postgres`

**`asyncpg` compile error on Windows**
Install Visual C++ Build Tools from the Microsoft website, then re-run `pip install`.

**Next.js hot reload not working in Docker**
Add `CHOKIDAR_USEPOLLING=true` and `WATCHPACK_POLLING=true` to the `web` service environment in `docker-compose.yml`.

**Alembic "no such table" error**
Run `alembic upgrade head` to apply all pending migrations.

**Port already in use**
Change the host port in `docker-compose.yml` (left side of `ports: "HOST:CONTAINER"`).
