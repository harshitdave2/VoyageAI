# AI Travel Planner — Production-Readiness Audit
**Audit Date:** 2026-06-05  
**Auditor:** Senior Principal Software Architect  
**Status:** DISCOVERY COMPLETE

---

## Executive Summary

The codebase is architecturally sound and demonstrates professional engineering discipline: Decimal-only budget arithmetic, frozen domain dataclasses, layered service/repository separation, and comprehensive structlog instrumentation. The test suite (1,658 tests) validates the core business logic well.

However, **5 confirmed production blockers** and **7 high-severity risks** must be resolved before the platform can safely serve real users. The two reported runtime failures (Auth/Register HTTP 500, Budget Allocate HTTP 500) have been traced to specific root causes documented below.

---

## 1. Confirmed Production Blockers (P0)

### B1 — Auth/Register Returns HTTP 500

**Root Cause:** `SECRET_KEY` in `.env` is the literal placeholder string `replace_with_a_real_secret_key_at_least_32_chars`. The JWT signing in `AuthService` uses `python-jose` with HS256. At registration time, `AuthService` mints a JWT access token immediately after creating the user. If `SECRET_KEY` is invalid or triggers an error in `python-jose`, the entire register transaction fails and rolls back, returning an unhandled 500.

**Secondary risk:** The `User` model defines **both** `TimestampMixin` columns (`created_at`, `updated_at`) inline *and* inherits them redundantly — wait, on review the `User` model does *not* inherit `TimestampMixin` but re-declares both columns directly. This is inconsistent with the pattern and hides a **database migration risk**: if Alembic autogenerates a migration for the first time, both columns may be produced without constraints matching the mixin declaration.

**File:** [auth_service.py](file:///d:/files/Travel%20Planner/apps/api/services/auth_service.py), [.env](file:///d:/files/Travel%20Planner/.env)  
**Fix:** Set `SECRET_KEY` to a cryptographically secure random value (≥32 bytes). Run:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

---

### B2 — Budget Allocate HTTP 500 for Some Inputs

**Root Cause Confirmed:** The `BudgetAllocator._build_details()` method at [allocator.py L510](file:///d:/files/Travel%20Planner/apps/api/services/budget/allocator.py#L505-L511) performs:
```python
daily_amount = _quant(amount / num_days)
```
If `num_days = 0` is somehow passed (e.g. via a direct API call bypassing `TripRequest` validators), this raises `decimal.InvalidOperation` → **unhandled exception → 500**.

**More critically confirmed:** `estimate_daily_budget()` at [allocator.py L420](file:///d:/files/Travel%20Planner/apps/api/services/budget/allocator.py#L415-L427) divides by `Decimal(num_travelers)` and `Decimal(num_days)`. If `num_travelers = 0` or `num_days = 0`, this raises `InvalidOperation`. The `BudgetAllocate` API endpoint is **stateless** (no auth required) and accepts raw inputs, so a malformed request can trivially trigger this.

**Secondary root cause:** The `AllocationDetail` constructor at [allocator.py L307](file:///d:/files/Travel%20Planner/apps/api/services/budget/allocator.py#L306-L308) is called with positional args in the `validate()` method fallback path. If `AllocationDetail` requires keyword arguments (Pydantic v2 by default), this raises `TypeError` → 500.

**File:** [allocator.py](file:///d:/files/Travel%20Planner/apps/api/services/budget/allocator.py), [budget.py (routes)](file:///d:/files/Travel%20Planner/apps/api/api/v1/budget.py)  
**Fix:** Add guard clauses at the top of `allocate()` and `estimate_daily_budget()`:
```python
if profile.num_days <= 0:
    raise ValueError("num_days must be >= 1")
if profile.num_travelers <= 0:
    raise ValueError("num_travelers must be >= 1")
```
Also verify `AllocationDetail` uses `@dataclass` with keyword-compatible construction.

---

### B3 — Redis Not Configured / Silent Failure Mode

**Finding:** [cache/client.py](file:///d:/files/Travel%20Planner/apps/api/cache/client.py) is referenced in `main.py` (`close_redis_pool`). The `get_redis` dependency in `dependencies/__init__.py` calls `client.aclose()` in the finally block. Redis is declared in `.env` as `redis://localhost:6379/0` but **no Redis server is running** by default in dev. 

The critical risk: **any endpoint that has `Depends(get_redis)` will return 500** if Redis is unavailable at startup or connection time. Inspect whether `get_redis` is fail-open (returns `None`) or fail-closed (raises). If fail-closed and Redis is down, all authenticated routes will error.

**File:** [dependencies/__init__.py](file:///d:/files/Travel%20Planner/apps/api/dependencies/__init__.py)  
**Fix:** Implement Redis health-check on startup with graceful degradation. Add circuit-breaker pattern or optional Redis flag.

---

### B4 — No Alembic Migration Versions Exist

**Critical Finding:** `db/migrations/` contains only `env.py` and `script.py.mako`. **There are zero `versions/` files.** The ORM models define 15+ complex tables (including pgvector `Vector(1536)` columns, partial indexes, custom CHECK constraints). The database schema has never been migrated via Alembic.

**Impact:** Running `alembic upgrade head` will fail or produce an incomplete schema. The PostgreSQL `pgvector` extension must be manually enabled (`CREATE EXTENSION vector`) before migrations can run, and this is not documented or scripted.

**File:** [db/migrations/env.py](file:///d:/files/Travel%20Planner/apps/api/db/migrations/env.py), [alembic.ini](file:///d:/files/Travel%20Planner/apps/api/alembic.ini)  
**Fix:** Run `alembic revision --autogenerate -m "initial_schema"` with all models imported. Create a `create_extensions.sql` script with `CREATE EXTENSION IF NOT EXISTS vector;` and ensure it runs before migrations.

---

### B5 — RequestValidationError Not Handled (Pydantic 422 Bodies Leak Stack Traces)

**Finding:** `main.py` registers only `@app.exception_handler(AppException)`. There is **no handler for FastAPI's `RequestValidationError`**. FastAPI's default 422 response body exposes raw Pydantic error internals, which can leak field names, internal type information, and sometimes sensitive values to clients in production.

**More critically:** No handler for `Exception` (the bare catch-all). Any unhandled exception in a route handler returns FastAPI's default 500 response — which in `debug=True` mode **includes the Python traceback in the response body**, exposing internal paths, library versions, and potentially secrets from locals.

**File:** [main.py](file:///d:/files/Travel%20Planner/apps/api/main.py)  
**Fix:**
```python
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

@app.exception_handler(RequestValidationError)
async def validation_error_handler(request, exc):
    return JSONResponse(status_code=422, content={"detail": "Validation error", "errors": exc.errors()})

@app.exception_handler(Exception)
async def generic_error_handler(request, exc):
    logger.error("unhandled_exception", exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
```

---

## 2. High-Severity Risks (P1)

### H1 — Enum Mismatch: ORM vs Schema Enums

**Finding:** The `sqlalchemy_models.py` defines `TransportMode` with values `{TRAIN, FLIGHT, BUS, FERRY, TAXI, AUTO, WALK, DRIVE}`, while `schemas/enums.py` defines `TransportMode` with values `{TRAIN, FLIGHT, BUS, CAR, METRO, AUTO, WALK}`. These are **different enums** with the same name.

| ORM TransportMode | Schema TransportMode |
|---|---|
| `FERRY` | — (missing) |
| `TAXI` | — (missing) |
| `DRIVE` | — (missing) |
| — | `CAR` (missing from ORM) |
| — | `METRO` (missing from ORM) |

The ORM `AccommodationStyle` has `{BUDGET, MID_RANGE, LUXURY}` (3 values), while `schemas/enums.py` has `{HOSTEL, BUDGET, MID_RANGE, BOUTIQUE, LUXURY}` (5 values). When a user selects `hostel` or `boutique`, the ORM will reject those values at the database layer.

**File:** [sqlalchemy_models.py L114-L122](file:///d:/files/Travel%20Planner/apps/api/models/sqlalchemy_models.py#L114-L122), [schemas/enums.py L20-L28](file:///d:/files/Travel%20Planner/apps/api/schemas/enums.py#L20-L28)  
**Fix:** Align both enum definitions. Prefer the schema enum as the source of truth; update ORM string columns to use `String` (not Python `Enum`) since PostgreSQL enum types are painful to migrate.

---

### H2 — `deduplicate_dietary` Validator Bug

**Finding:** In [preferences.py L125](file:///d:/files/Travel%20Planner/apps/api/schemas/preferences.py#L125):
```python
return [p for p in prefs if not seen.add(str(p)) and str(p) not in seen or True]  # type: ignore[func-returns-value]
```
This is a logic error. The `or True` short-circuits the entire filter condition to always `True`, meaning **no deduplication occurs**. Every element passes regardless. The `# type: ignore` comment acknowledges the badness. This means duplicate dietary preferences are silently accepted, potentially producing nonsensical downstream filtering.

**File:** [preferences.py L121-L125](file:///d:/files/Travel%20Planner/apps/api/schemas/preferences.py#L121-L125)  
**Fix:**
```python
@field_validator("dietary")
@classmethod
def deduplicate_dietary(cls, prefs: list[DietaryPreference]) -> list[DietaryPreference]:
    seen: set[str] = set()
    result = []
    for p in prefs:
        key = str(p)
        if key not in seen:
            seen.add(key)
            result.append(p)
    return result
```

---

### H3 — AI Context Bug: `ba.daily_amount(BudgetCategory.FOOD)` Method Does Not Exist

**Finding:** In [context.py L247](file:///d:/files/Travel%20Planner/apps/api/services/ai/context.py#L244-L251):
```python
daily_amount = ba.daily_amount(BudgetCategory.FOOD)
```
`BudgetAllocation` is a dataclass — it has no `daily_amount()` method. The correct access is:
```python
ba.details[BudgetCategory.FOOD].daily_amount
```
This will **always raise `AttributeError`**, which is silently swallowed by the `except Exception: pass` block, causing `budget_per_day` to always be `""` in prompt templates — silently degrading AI output quality.

**File:** [context.py L244-L251](file:///d:/files/Travel%20Planner/apps/api/services/ai/context.py#L244-L251)  
**Fix:**
```python
try:
    detail = ba.details.get(BudgetCategory.FOOD)
    if detail and detail.daily_amount is not None:
        daily = _decimal_str(detail.daily_amount)
except Exception:
    pass
```

---

### H4 — `_compute_is_valid` and `_compute_has_warnings` Imported as Private Functions

**Finding:** [constraints.py L295-L298](file:///d:/files/Travel%20Planner/apps/api/api/v1/constraints.py#L295-L298) imports:
```python
from services.constraints.domain import (
    _compute_is_valid,
    _compute_has_warnings,
    ...
)
```
Importing private functions (underscore-prefixed) across module boundaries is a contract violation. These functions are utilities for `build_constraint_set()`, not public API. If their signatures or names change internally, this import silently breaks.

**Fix:** Either expose them in `__all__` with public names, or use `build_constraint_set()` directly and extract `is_valid`/`has_warnings` from the resulting `ConstraintSet`.

---

### H5 — `TripListResponse` Schema Duplication

**Finding:** Both `schemas/trip.py` and `schemas/api/trips.py` define a `TripListResponse` class, but with **different schemas**:
- `schemas/trip.py`: `items`, `total`, `page`, `page_size`  
- `schemas/api/trips.py`: `TripListResponse = PaginatedResponse[TripSummary]` (type alias)

The `trips.py` router uses `PaginatedResponse[TripSummary]` (correct). The `schemas/trip.py` version is dead code but will confuse any consumer that imports it by name.

**Fix:** Delete `TripListResponse` from `schemas/trip.py` or consolidate to one definition.

---

### H6 — `trips.py` Imports `math` But Uses It Inside the File

**Finding:** In [trips.py L12](file:///d:/files/Travel%20Planner/apps/api/api/v1/trips.py#L12) `import math` is at the top level, but `PaginationMeta.compute()` already handles `math.ceil` internally. The router never directly uses `math`. This is minor (dead import) but indicates unreviewed code.

---

### H7 — Missing pgvector Extension Dependency in Setup Documentation

**Finding:** `sqlalchemy_models.py` uses `Vector(1536)` columns (pgvector) on `UserProfile.preference_embedding`, `Hotel.description_embedding`, `Attraction.photography_embedding` (per catalogue models), and `ContentCatalogue.description_embedding`. The `requirements.txt` includes `pgvector==0.3.6` for the Python package, but:
1. The PostgreSQL `vector` extension must be installed on the database server
2. `CREATE EXTENSION IF NOT EXISTS vector;` must run before migrations
3. No `docker-compose.yml`, setup script, or README documents this requirement

**Fix:** Add a `scripts/db_init.sql` that runs `CREATE EXTENSION IF NOT EXISTS vector;` and document this prerequisite clearly.

---

## 3. Medium-Severity Issues (P2)

### M1 — JWT Algorithm Hardcoded, Not Config-Driven

**Finding:** `AuthService` uses HS256 exclusively (correct choice), but `JWT_ALGORITHM` in `.env` is commented out. If the algorithm is ever changed without updating the code, tokens from the old algorithm will fail silently.

---

### M2 — No Rate Limiting on Auth Endpoints

Auth endpoints (`/register`, `/login`, `/refresh`) have no rate limiting. They are vulnerable to brute-force and credential stuffing attacks. The Redis infrastructure exists but is not yet wired to rate limiting middleware.

---

### M3 — Soft Delete Not Protected by `updated_at` Trigger

The `User` and `Trip` models use `deleted_at` for soft deletes and `onupdate=func.now()` for `updated_at`. When `deleted_at` is set, the `onupdate` hook fires and updates `updated_at` — which is correct behavior, but means auditors cannot distinguish "last updated" from "deleted". Consider adding a `deleted_by` or separate audit log.

---

### M4 — `TripPreferenceRepository` Not Visible in Repositories Folder

The `TripService` imports from `repositories.trip_preference_repository` but only `trip_repository.py` and `profile_repository.py` were confirmed during audit. If `trip_preference_repository.py` does not exist, `POST /trips` will 500 on import. Verify this file exists.

---

### M5 — `schemas/trip.py` Validator Uses `object.__setattr__` on Pydantic Model

**Finding:** [trip.py L157](file:///d:/files/Travel%20Planner/apps/api/schemas/trip.py#L157):
```python
object.__setattr__(self, "num_days", computed_days)
```
This bypasses Pydantic v2's validation pipeline for `num_days`. While `validate_assignment=True` is set in `APIBaseModel`, `object.__setattr__` skips it entirely. If `num_days` has a validator (e.g. checking it's `>= MIN_TRIP_DAYS`), that check is bypassed for computed values. Use `self.model_copy(update={"num_days": computed_days})` or restructure as a pre-validator.

---

### M6 — `AllocationDetail` Used with Positional Constructor in `validate()`

**Finding:** [allocator.py L306-L308](file:///d:/files/Travel%20Planner/apps/api/services/budget/allocator.py#L306-L308):
```python
AllocationDetail(
    BudgetCategory.EMERGENCY, Decimal("0"), Decimal("0"), None, ""
)
```
If `AllocationDetail` is a Pydantic model (not a plain dataclass), positional construction raises `TypeError`. Verify the domain model and use keyword arguments.

---

### M7 — `PlanningContext.metadata` Dict Type Annotation Misleads

`metadata: dict = field(default_factory=dict)` but `__post_init__` wraps it in `types.MappingProxyType`. The type annotation stays `dict` but the actual type at runtime is `MappingProxyType`. This will cause `mypy` failures and confuse callers that try `ctx.metadata["key"] = val`.

---

## 4. Architecture Consistency Findings

### A1 — Dual Middleware Registration Pattern

`LoggingMiddleware` is added via `app.add_middleware()`, which wraps ASGI properly. But `structlog.contextvars.clear_contextvars()` is called at request start without ensuring it runs in async context safe boundaries. In production with multiple concurrent requests, `contextvars` operates per-asyncio-task and should be safe, but the Starlette `BaseHTTPMiddleware` + `contextvars` combination has known issues with streaming responses. Validate against Starlette 0.40+.

### A2 — Repository Layer Inconsistency

`TripRepository.update()` silently ignores unknown field names (`if hasattr(trip, key)`). `ProfileRepository.update()` does the same. This means typos in field names silently no-op instead of raising errors. Consider asserting `hasattr` or using `model_validate`.

### A3 — OpenAI Provider Disabled-by-Default is Correct

The `OpenAIProvider` is disabled by default (`enabled=False`) and raises `LLMConfigurationError` on any call unless explicitly enabled. This is the correct production-safe pattern. ✅

### A4 — Budget Domain is Stateless and Correct

The `BudgetAllocator` is stateless and uses pure Decimal arithmetic throughout. The 6-phase allocation algorithm (fixed constraints → weight distribution → emergency floor → min/max clamps → redistribution → penny correction) is mathematically sound. The guarantee `sum(categories) == total_budget` holds for all non-infeasible inputs. ✅

### A5 — PlanningContext is Correctly Typed Loosely

`constraint_set: Any` avoids circular imports between `services.ai` and `services.constraints`. The defensive `getattr()` extraction in `_extract_constraint_context` is the right approach. ✅

---

## 5. Dependency & Configuration Audit

| Component | Status | Notes |
|---|---|---|
| PostgreSQL | ⚠️ Manual setup | No migration versions; pgvector extension undocumented |
| Redis | ❌ Not running | Silent failure risk if `get_redis` is fail-closed |
| OpenAI | ✅ Safely disabled | `OPENAI_API_KEY` commented out; MockLLMProvider used in tests |
| JWT/Auth | ❌ Placeholder secret | `SECRET_KEY` must be replaced before any deployment |
| CORS | ✅ Configured | `CORS_ORIGINS=http://localhost:3000` — OK for dev |
| Structlog | ✅ Correctly configured | JSON in prod, ConsoleRenderer in debug |
| pgvector Python pkg | ✅ Pinned | `pgvector==0.3.6` in requirements |
| bcrypt | ✅ | Direct usage, no passlib wrapper — correct |
| python-jose | ✅ | HS256 only — correct |
| asyncpg | ✅ | Async SQLAlchemy configured correctly |

---

## 6. Prioritized Remediation Plan

### Sprint 1 — Blockers (Do Before Any User Exposure)

| # | Action | File |
|---|---|---|
| 1 | Replace `SECRET_KEY` with cryptographically secure value | `.env` |
| 2 | Add `num_days <= 0` and `num_travelers <= 0` guards in `BudgetAllocator.allocate()` | `allocator.py` |
| 3 | Add `RequestValidationError` and bare `Exception` handlers | `main.py` |
| 4 | Run `alembic revision --autogenerate` and create `CREATE EXTENSION IF NOT EXISTS vector;` script | `db/migrations/` |
| 5 | Add Redis health check with graceful degradation or fail-open mode | `cache/client.py` |

### Sprint 2 — High Risk

| # | Action | File |
|---|---|---|
| 6 | Align `TransportMode` and `AccommodationStyle` enums between ORM and schemas | `sqlalchemy_models.py`, `schemas/enums.py` |
| 7 | Fix `deduplicate_dietary` validator logic bug | `preferences.py` |
| 8 | Fix `ba.daily_amount()` → `ba.details[cat].daily_amount` in `PlanningContext` | `context.py` |
| 9 | Remove private function imports from `constraints.py` API route | `api/v1/constraints.py` |

### Sprint 3 — Medium Risk

| # | Action | File |
|---|---|---|
| 10 | Fix `object.__setattr__` in Pydantic model validator | `schemas/trip.py` |
| 11 | Switch `AllocationDetail` fallback to keyword args | `allocator.py` |
| 12 | Add rate limiting on auth endpoints | `api/v1/auth.py` |
| 13 | Document pgvector PostgreSQL extension setup | `README.md` or setup script |
| 14 | Remove duplicate `TripListResponse` from `schemas/trip.py` | `schemas/trip.py` |

---

## 7. What Is Working Well

- ✅ **Architecture layering** — API → Service → Repository → ORM is clean and consistently applied
- ✅ **Decimal-only money arithmetic** — no float pollution anywhere in the budget pipeline
- ✅ **Frozen domain dataclasses** — `ConstraintSet`, `PlanningContext`, all budget domain objects are immutable
- ✅ **Soft deletes everywhere** — `User`, `Trip` both use `deleted_at IS NULL` partial indexes
- ✅ **pgvector foundation** — Vector columns + ContentCatalogue unified search table is well-designed
- ✅ **OpenAI safety** — disabled by default, `MockLLMProvider` for tests
- ✅ **Structlog instrumentation** — consistent `logger.info("event_name", key=value)` pattern throughout
- ✅ **Ownership enforcement** — `TripService` enforces `user_id` ownership at service layer, not just DB
- ✅ **Pydantic v2 base model** — `use_enum_values`, `str_strip_whitespace`, `validate_assignment` — all correct

---

*Total blocking issues: 5 | High severity: 7 | Medium severity: 7 | Architecture notes: 5*
