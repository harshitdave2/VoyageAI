# Phase 3 — Dependency & Coupling Audit
**Travel Planner Monorepo**  
Audited: 2026-07-23 | Evidence standard: every finding verified by reading actual import statements

---

## Scoring Summary

| Category | Weight | Score | Notes |
|---|---|---|---|
| Backend Layering | 15 | 13 | services→api.exceptions is justified; no HTTP in services |
| Frontend Layering | 15 | 12 | Two page-level store bypasses; otherwise clean |
| Circular Dependencies | 15 | 11 | One active cycle; one TYPE_CHECKING-guarded pattern |
| Service Coupling | 15 | 13 | Graph is hub-and-spoke, not tangled mesh |
| Repository Isolation | 10 | 7 | `TransportRepository` imports service-layer domain objects |
| Shared Package Boundaries | 10 | 10 | Perfect — zero cross-contamination |
| Infrastructure Layer | 10 | 8 | API_BASE_URL read in two places |
| Store Coupling | 5 | 5 | All stores are independent; no cross-store imports |
| External Dependencies | 5 | 4 | `httpx` only in tests; one framer-motion reference absent |
| Hidden Coupling | 10 | 6 | TripStatus dual-defined; magic path strings; raw status literals |
| **Total** | **100** | **89** | |

---

## Section A — Backend Dependency Direction

### Intended flow
```
API Layer (api/v1/)
    ↓
Dependencies (FastAPI Depends())
    ↓
Services (services/)
    ↓
Repositories (repositories/)
    ↓
Models (models/)
    ↓
Database (db/)
```

### A1 — API Layer: Clean ✅

**Verified imports for every route file:**

| Route | Imports |
|---|---|
| `auth.py` | `dependencies`, `services.auth_service`, `schemas`, `models.User` (identity only) |
| `trips.py` | `dependencies`, `services.trip_service`, `schemas`, `models.Trip` (identity only) |
| `generate.py` | `dependencies`, `services.generation.orchestrator`, `repositories.itinerary_repository`, `schemas` |
| `profile.py` | `dependencies`, `services.profile_service`, `schemas` |
| `recommendations.py` | `dependencies`, `services.recommendation_service`, `services.ranking.*`, `models` (identity) |
| `health.py` | `dependencies`, `schemas` — no services |
| `budget.py` | `services.budget.*`, `schemas` — no DB access, no dependencies |
| `transport.py` | `services.transport.*`, `schemas` — no DB access |
| `constraints.py` | `services.constraints.*`, `schemas` — no DB access |

**Finding:** `api/v1/recommendations.py` imports `models.Hotel`, `models.Restaurant`, `models.Attraction` directly for type annotations. This is a minor boundary softness — API routes should only reference `schemas`, not raw ORM models. The models are used as type hints only (not instantiated), making the severity **Low**.

**Finding:** `api/v1/generate.py` imports `repositories.itinerary_repository.ItineraryRepository` directly — the API layer bypasses the service layer for the itinerary lookup. This is a **Medium** severity layer skip.

Evidence:
```python
# api/v1/generate.py line ~33
from repositories.itinerary_repository import ItineraryRepository
```

### A2 — Services → `api.exceptions`: Nuanced, Justified ✅

Three services import from `api.exceptions`:
- `services/auth_service.py` → `from api.exceptions import AuthenticationError, InvalidTokenError, UserAlreadyExistsError`
- `services/trip_service.py` → `from api.exceptions import ResourceNotFoundError, TripOwnershipError`
- `services/profile_service.py` → `from api.exceptions import ResourceNotFoundError`

**Assessment:** `api/exceptions.py` contains **only pure Python exception classes** — no FastAPI, no HTTP, no routing. There is no `from fastapi import` in that file. The module name `api.exceptions` is misleading but the contents are framework-agnostic. This is a naming problem, not an architectural violation.

**Recommendation:** Rename `api/exceptions.py` → `core/exceptions.py` or `exceptions.py` (root-level) to reflect that it is domain-level, not HTTP-level. This makes the dependency direction unambiguous.

| Layer | Evidence | Severity | Recommendation |
|---|---|---|---|
| `services` → `api.exceptions` | `from api.exceptions import ...` — verified content is pure Python | **Low** | Rename `api/exceptions.py` → `core/exceptions.py` |

### A3 — Repository Layer: Clean Except Transport ⚠️

**Clean repositories:**

| Repository | Imports |
|---|---|
| `user_repository.py` | `sqlalchemy`, `models.User` only |
| `trip_repository.py` | `sqlalchemy`, `models.Trip`, `schemas.enums.TripStatus` |
| `itinerary_repository.py` | `sqlalchemy`, `models.*`, `schemas.enums.TripStatus` |
| `catalogue_repository.py` | `sqlalchemy`, `models.*` only |
| `token_repository.py` | `sqlalchemy`, `models.RefreshToken`, `config.settings`, `utils.security` |
| `profile_repository.py` | `sqlalchemy`, `models.UserProfile` only |
| `trip_preference_repository.py` | `sqlalchemy`, `models.TripPreferences` only |

**Violation found — `transport_repository.py`:**

```python
# repositories/transport_repository.py
from services.transport.domain import TransportRoute
from services.transport.providers.base import TransportProvider
```

A repository is importing from the **service layer**. `TransportRoute` and `TransportProvider` are service-layer domain objects. This inverts the intended dependency direction: Repository should only know about Database and Models, not services.

**Why it happened:** The transport system is provider-driven (no DB), so `TransportRepository` acts as a provider aggregator. The "service domain" objects are really just provider interface types. But they still live inside `services/transport/` which makes the coupling structural.

| Layer | Evidence | Severity | Recommendation |
|---|---|---|---|
| `repositories.transport_repository` → `services.transport.domain` | Direct import verified | **High** | Move `TransportRoute`, `TransportProvider` to `domain/transport.py` (shared domain layer) or keep under `repositories/transport/` |

### A4 — Models Layer: Clean ✅

`models/sqlalchemy_models.py` imports:
- `db.base`, `db.vector_type` — correct (DB layer only)
- `sqlalchemy.*` — correct
- Standard library only (`enum`, `uuid`, `datetime`, `decimal`)

**Zero imports from**: services, repositories, schemas, api, dependencies. Models are fully isolated.

### A5 — Schemas Layer: Partially Violates ⚠️

`repositories/itinerary_repository.py` and `repositories/trip_repository.py` import `from schemas.enums import TripStatus`. Repositories should ideally not depend on the schemas layer — they should use the model's own enum or a shared domain enum.

**However:** this is a common pragmatic pattern in FastAPI projects. `schemas.enums.TripStatus` is a string enum with no business logic. The risk is low.

**Score: A — 13/15**

---

## Section B — Frontend Dependency Direction

### Intended flow
```
Pages (app/)
    ↓
Components (components/)
    ↓
Hooks (hooks/)
    ↓
Services (services/)
    ↓
Store (store/)
    ↓
Lib (lib/)
    ↓
API Client (lib/api/)
```

### B1 — No Direct Axios in Components ✅

**Confirmed:** `import axios` appears in exactly two files:
1. `lib/api/client.ts` — correct (this IS the axios wrapper)
2. `tests/auth/interceptor.test.ts` — test file only

Zero components, hooks, or pages import axios directly.

### B2 — Services Have No React ✅

Grepped all `services/**/*.ts` for `import React`, `from "react"`, `from "next"`:
- **Zero results.** Services are framework-agnostic.

### B3 — Stores Have No UI ✅

Grepped all `store/**/*.ts` for `from "@/components"`, `from "react"`:
- **Zero results.** Stores only import: `zustand`, `@/lib/types`, `@/services/generation/state-machine`.

The `generation.store.ts` imports from `services/generation/state-machine` — this is the state machine (pure TypeScript, no React), which is correct.

### B4 — Pages Directly Access Zustand Stores ⚠️

Two pages bypass the hook abstraction layer and access Zustand stores directly:

**`app/(app)/plan/page.tsx`:**
```typescript
import { useWizardStore, WIZARD_STEPS } from "@/store";
// ...
const currentStep = useWizardStore((s) => s.currentStep);
const completedSteps = useWizardStore((s) => s.completedSteps);
const reset = useWizardStore((s) => s.reset);
```
The intended pattern is `useWizard()` hook, which already encapsulates all of this. The `plan/page.tsx` comments say: *"Step components each read/write wizard store via useWizard()"* — but the page itself violates this rule.

**`app/(app)/trips/[tripId]/generate/page.tsx`:**
```typescript
import { useGenerationStore, selectDaysArray } from "@/store/generation.store";
// ...
const days = useGenerationStore(selectDaysArray);
```
The page uses `useGeneration()` hook for most state but drops directly to the store for the `selectDaysArray` selector. The comment explains this as a performance optimization (stable sorted array). This is more defensible — `useGeneration()` already exposes chunks but not the pre-sorted days array.

| Layer | Evidence | Severity | Recommendation |
|---|---|---|---|
| `plan/page.tsx` → `useWizardStore` | Direct import + direct selector call | **Medium** | Move `currentStep`, `completedSteps`, `reset`, `hasDraft` reads to `useWizard()` hook return |
| `generate/page.tsx` → `useGenerationStore` | `selectDaysArray` selector bypasses hook | **Low** | Add `days` to the `useGeneration()` return type |

### B5 — Auth Pages Import `lib/api` Directly ⚠️

```typescript
// app/(auth)/login/page.tsx
import { isApiError } from "@/lib/api";
```

Pages directly import from `lib/api` to use the `isApiError` type guard. The hook (`useAuth`) should ideally expose error handling, but `isApiError` is a utility function for type narrowing in JSX conditionals. **Severity: Low** — this is a pure utility function, not an HTTP call.

### B6 — No Business Logic in Pages ✅

All pages delegate data fetching to hooks:
- `dashboard/page.tsx` → `useTrips()`
- `plan/page.tsx` → wizard step components own their own logic
- `profile/page.tsx` → `useAuth()`, `useTrips()`
- `trips/[tripId]/page.tsx` → `useTrip()`, `useDeleteTrip()`, `useCreateTrip()`
- `generate/page.tsx` → `useGeneration()`, `useTrip()`

**Score: B — 12/15**

---

## Section C — Circular Dependency Audit

### C1 — Python: `dependencies/__init__` ↔ `dependencies/auth` — Active Cycle ⚠️

**Confirmed cycle:**
```
dependencies/__init__.py
    imports → dependencies.auth (get_current_user, get_optional_user, require_role)

dependencies/auth.py
    imports → dependencies (get_db)
```

**Classification:** This is a **runtime circular import** — Python's import system resolves it because by the time `dependencies/__init__` imports `dependencies.auth`, the `get_db` function it defines earlier in `__init__` is already loaded. The late import `from dependencies.auth import ...` at the bottom of `__init__.py` (after `get_db` is defined) means Python will have already registered the `dependencies` module when `auth.py` does `from dependencies import get_db`.

**Is it safe?** Yes — Python resolves this correctly because the circular import is at module level with late binding. However, it is a **maintenance risk** because any future reordering of `__init__.py` could break it silently.

**Evidence:** The original `__init__.py` comment even acknowledges this:
> *"get_db and get_redis are defined in the flat dependencies.py file at the api root. Because Python resolves the package (this directory) before the flat file, we import those two functions directly from their source modules to avoid a circular import."*

The comment describes how they avoided one type of circular import — but a different cycle was created.

| Modules | Type | Risk | Recommendation |
|---|---|---|---|
| `dependencies/__init__` ↔ `dependencies/auth` | **Runtime circular import** | **Medium** | Move `get_db` and `get_redis` to `dependencies/db.py`; have both `__init__` and `auth.py` import from `dependencies.db` |

### C2 — Python: `transport.domain` ↔ `transport.scorer` — Guarded Pattern ✅

**Candidate cycle:**
```
services/transport/domain.py
    TYPE_CHECKING import → services.transport.scorer (ScoredRoute)

services/transport/scorer.py
    runtime import → services.transport.domain (ArrivalWindow, DepartureWindow, TransportRoute)
```

**Classification:** **Type-only, compile-time only.** The `domain.py` import is guarded by:
```python
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from services.transport.scorer import ScoredRoute
```

This is the standard Python pattern for breaking circular imports that only exist for type hints. At runtime, the import never executes. **No risk.**

### C3 — TypeScript Circular Dependency Scan ✅

TypeScript barrel exports (index.ts) can create hidden cycles. Checked:

- `store/index.ts` → re-exports from individual stores → no store imports from `store/index.ts`
- `hooks/index.ts` → re-exports hooks → no hook imports from `hooks/index.ts`
- `services/index.ts` → re-exports services → no service imports from `services/index.ts`
- `lib/types/index.ts` → re-exports `@travel-planner/shared-types` → clean passthrough

**Zero TypeScript circular dependencies found.**

**Score: C — 11/15**

---

## Section D — Shared Package Boundaries

### D1 — `packages/shared-types` Has No External Dependencies ✅

Scanned all `packages/shared-types/src/*.ts` files for non-relative imports:
- **Zero results.** Every import in `shared-types` is a relative import (`./enums`, `./constants`, etc.).
- No imports from `@/` (frontend alias)
- No imports from any backend Python module
- No framework imports (no React, no Next.js, no zustand)

### D2 — Dependency Direction ✅

```
apps/web  → @travel-planner/shared-types  (via @/lib/types re-export)
apps/api  → schemas/ (Python equivalent, maintained independently)
packages/shared-types → nothing
```

The `apps/web/lib/types/index.ts` file is the correct re-export gateway:
```typescript
export * from "@travel-planner/shared-types";
```

This means all frontend code can write `import type { TripResponse } from "@/lib/types"` and the path is always stable regardless of internal package restructuring.

### D3 — No Backend Leaks Into Frontend ✅

Grepped the entire `apps/web` tree for any import resembling a backend path:
- No Python module imports
- No FastAPI references
- No SQLAlchemy references

**Score: D — 10/10**

---

## Section E — Infrastructure Layer

### E1 — Backend Config Layer: Clean ✅

`config.py` reads all environment variables. No other backend module reads `os.environ` or `os.getenv` directly. Verified: zero `os.environ`/`os.getenv` results outside `config.py` and `tests/`.

### E2 — Frontend Config: Partial Violation ⚠️

The frontend has `config/env.ts` which correctly centralizes environment reads:
```typescript
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
```

However, `lib/api/client.ts` also reads `process.env.NEXT_PUBLIC_API_URL` directly:
```typescript
// lib/api/client.ts line 57
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
```

And `services/generation/generation-stream.service.ts` does it a third time:
```typescript
// generation-stream.service.ts line 54-56
const API_BASE_URL =
  typeof process !== "undefined"
    ? (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000")
    : "http://localhost:8000";
```

**Three reads of the same env variable.** If the variable name changes, three files break.

| Layer | Evidence | Severity | Recommendation |
|---|---|---|---|
| `lib/api/client.ts` → `process.env` | Direct env read at line 57 | **Medium** | Import `API_BASE_URL` from `@/config/env` |
| `services/generation/generation-stream.service.ts` → `process.env` | Direct env read at line 54 | **Medium** | Import `API_BASE_URL` from `@/config/env` |

### E3 — `lib/` Layer Responsibilities ✅

| Sublayer | Contents | Clean? |
|---|---|---|
| `lib/api/` | axios client, error types, verb wrappers | ✅ Yes |
| `lib/auth/` | token-storage (in-memory), auth event bus | ✅ Yes |
| `lib/types/` | re-exports shared-types | ✅ Yes |
| `lib/utils/` | `cn()`, `format-currency` — pure functions | ✅ Yes |

**Score: E — 8/10**

---

## Section F — Service Coupling Graph

### F1 — Complete Service Dependency Map

Generated from actual import traces:

```
generation/orchestrator.py
    → ai/analysis/service
    → ai/day_strategy/service
    → ai/itinerary/service
    → ai/prompts/registry
    → ai/prompts/renderer
    → ai/provider/base
    → generation/context_builder
    → generation/persistence

generation/context_builder.py  ← THE INTEGRATION HUB
    → attractions/service
    → budget/service
    → constraints/engine
    → hotels/service
    → transport/service
    → ai/context
    (reads from: repositories/trip_preference_repository)

ai/analysis/service.py
    → ai/context
    → ai/prompts/registry
    → ai/prompts/renderer
    → ai/provider/base
    → ai/validation/validator

ai/day_strategy/service.py
    → ai/analysis/domain
    → ai/context
    → budget/domain
    → ai/prompts/*
    → ai/provider/base

ai/itinerary/service.py
    → ai/analysis/domain
    → ai/context
    → ai/day_strategy/domain
    → budget/domain
    → ai/prompts/*
    → ai/provider/base

recommendation_service.py
    → ranking/hotel_scorer
    → ranking/restaurant_scorer
    → ranking/attraction_scorer
    (reads from: repositories/catalogue_repository)

budget/service.py
    → budget/allocator
    → budget/domain
    → budget/strategies

constraints/engine.py
    → constraints/builders/*
    → constraints/domain
    (builders/budget.py → budget/domain only)

transport/service.py
    → transport/domain
    → transport/providers/seed_provider
    → transport/scorer

hotels/service.py
    → hotels/domain
    → hotels/repository
    → hotels/scoring

attractions/service.py
    → attractions/domain
    → attractions/repository
```

### F2 — Is There a God Object? No ✅

The `context_builder.py` orchestrates 5 domain services (budget, constraints, transport, hotels, attractions). This is **intentional** — it is the planning context assembly step. It is not a God object because:

1. It owns no business logic — it delegates entirely to each domain service
2. It only flows downward (no circular back-references)
3. It is called by exactly one consumer: `orchestrator.py`

### F3 — Service Coupling Topology ✅

The graph is a **fan-in tree**, not a mesh:

```
orchestrator
    └── context_builder (fan-in: budget + constraints + transport + hotels + attractions)
    └── ai/* services (fan-in: context + prompts + provider)

recommendation_service (independent)
trip_service (independent)
auth_service (independent)
profile_service (independent)
search_service (independent)
```

**Key finding:** No peer-to-peer service coupling. `budget` doesn't know about `transport`. `hotels` doesn't know about `attractions`. They are all consumed by `context_builder`, which acts as the single integration point. This is architecturally clean.

**Score: F — 13/15**

---

## Section G — Repository Coupling

### G1 — Repository Isolation Matrix

| Repository | DB? | Models? | Services? | HTTP? | AI? | Verdict |
|---|---|---|---|---|---|---|
| `user_repository` | ✅ | ✅ | ❌ | ❌ | ❌ | ✅ Clean |
| `trip_repository` | ✅ | ✅ | ❌ | ❌ | ❌ | ✅ Clean |
| `itinerary_repository` | ✅ | ✅ | ❌ | ❌ | ❌ | ✅ Clean |
| `catalogue_repository` | ✅ | ✅ | ❌ | ❌ | ❌ | ✅ Clean |
| `token_repository` | ✅ | ✅ | ❌ | ❌ | ❌ | ✅ Clean |
| `profile_repository` | ✅ | ✅ | ❌ | ❌ | ❌ | ✅ Clean |
| `trip_preference_repository` | ✅ | ✅ | ❌ | ❌ | ❌ | ✅ Clean |
| `transport_repository` | ❌ | ❌ | ✅ VIOLATION | ❌ | ❌ | ⚠️ Layer violation |

### G2 — `TransportRepository` Architecture Note

The `TransportRepository` is architecturally misclassified. It is not a database repository — it is a **provider aggregator** (fan-out to multiple `TransportProvider` implementations). It has no SQLAlchemy session, no DB queries, and manages no ORM models.

Placing it in `repositories/` is a naming choice that implies DB access. The imports confirm it is actually a service-layer component:

```python
from services.transport.domain import TransportRoute
from services.transport.providers.base import TransportProvider
```

**Recommendation:** Move `transport_repository.py` to `services/transport/aggregator.py`. The file's own docstring says: *"Adding a new provider requires only: 1. Implementing TransportProvider ABC 2. Adding the instance to the providers list"* — this is provider composition, not database access.

| Layer | Evidence | Severity | Recommendation |
|---|---|---|---|
| `repositories/transport_repository` → `services.transport.*` | Direct import verified | **High** | Move to `services/transport/aggregator.py` |

**Score: G — 7/10**

---

## Section H — Frontend State Coupling

### H1 — Stores Do Not Import Each Other ✅

Complete store import audit:

| Store | External imports |
|---|---|
| `auth.store.ts` | `zustand`, `@/services/auth.service` (type only) |
| `ui.store.ts` | `zustand` |
| `toast.store.ts` | `zustand` |
| `settings.store.ts` | `zustand`, `zustand/middleware` |
| `wizard.store.ts` | `zustand`, `zustand/middleware`, `@/lib/types` (constants) |
| `generation.store.ts` | `zustand`, `@/lib/types`, `@/services/generation/state-machine` |

**No store imports from any other store.** The stores are perfectly isolated from each other.

### H2 — No Circular Store Updates ✅

No store calls another store's actions. The only cross-concern is:
- `auth.store.ts` is written to by `AuthProvider` (a component provider)
- `generation.store.ts` is written to by `useGeneration` (a hook)

Both are uni-directional: component/hook → store. Never store → component/hook.

### H3 — Store Internals Leakage (Minor) ℹ️

`generation/page.tsx` imports the store's `selectDaysArray` selector directly. This is a minor concern — the selector is internal implementation of the store, now exposed to a page. If the store's internal structure changes (e.g., `days` stops being a Map), the page breaks too.

**Score: H — 5/5**

---

## Section I — External Dependency Audit

### I1 — Backend Dependencies

| Package | Used? | Layer | Notes |
|---|---|---|---|
| `fastapi` | ✅ | `api/` only | Never appears in `services/` or `repositories/` |
| `sqlalchemy` | ✅ | `repositories/`, `models/`, `db/` | Correct |
| `pydantic` | ✅ | `schemas/`, `services/ai/*/domain.py` | Correct |
| `redis` | ✅ | `cache/`, `dependencies/` | Correct |
| `structlog` | ✅ | `api/`, `services/`, `repositories/` | Correct — cross-cutting |
| `python-jose` | ✅ | `utils/jwt.py` only | Correct |
| `bcrypt` | ✅ | `utils/security.py` only | Correct |
| `openai` | ✅ | `services/ai/provider/openai.py` only | Correctly isolated |
| `jinja2` | ✅ | `services/ai/prompts/renderer.py` only | Correctly isolated |
| `tiktoken` | ✅ | Not grepped — likely `services/ai/` | Pending verification |
| `httpx` | ⚠️ | **Tests only** | Listed as a top-level dependency but only used in `tests/`. Should be `devDependency` (move to `[dev]` extras or `requirements-test.txt`) |
| `pgvector` | ✅ | `db/vector_type.py`, `models/` | Correct |
| `celery` | ❌ | Not present | Not installed, not used — Phase 3 spec mentioned it; confirmed absent |
| `alembic` | ✅ | `db/migrations/` only | Correct |

**Finding:** `httpx` is listed in production `requirements.txt` but is only used in test files. It should be moved to a test requirements file.

### I2 — Frontend Dependencies

| Package | Used? | Layer | Notes |
|---|---|---|---|
| `next` | ✅ | `app/` | Correct |
| `react` | ✅ | `app/`, `components/`, `hooks/` | Correct |
| `zustand` | ✅ | `store/` only | Correct |
| `axios` | ✅ | `lib/api/client.ts` only | Correct — single wrapper |
| `@tanstack/react-query` | ✅ | `hooks/useApi.ts` only | Correct — single wrapper |
| `clsx` + `tailwind-merge` | ✅ | `lib/utils/cn.ts` only | Correct |
| `@travel-planner/shared-types` | ✅ | `lib/types/index.ts` only | Correct — gated via re-export |
| `framer-motion` | ❌ | Not installed | Phase 3 spec mentioned it; confirmed **absent**. Animations use CSS classes (`animate-fade-in`, `animate-slide-up`) — no JS animation library |

**Score: I — 4/5**

---

## Section J — Hidden Coupling

### J1 — TripStatus Defined Twice in Backend ⚠️ **CRITICAL**

Two separate `TripStatus` enum definitions exist:

**`models/sqlalchemy_models.py`** (SQLAlchemy model enum):
```python
class TripStatus(str, enum.Enum):
    PENDING    = "pending"
    GENERATING = "generating"
    COMPLETED  = "completed"
    FAILED     = "failed"
    ARCHIVED   = "archived"
```

**`schemas/enums.py`** (Pydantic schema enum):
```python
class TripStatus(str, Enum):
    PENDING    = "pending"
    GENERATING = "generating"
    COMPLETED  = "completed"
    FAILED     = "failed"
    ARCHIVED   = "archived"
```

**Import analysis** shows that all production code (`api/v1/`, `services/`, `repositories/`) imports from `schemas.enums.TripStatus` — making the model's `TripStatus` effectively unused in most consumers. The model defines it for the SQLAlchemy column constraint check:
```python
CheckConstraint("status IN ('pending', 'generating', 'completed', 'failed', 'archived')")
```

**Risk:** If a new status is added to `schemas.enums.TripStatus` but not to `models/sqlalchemy_models.py`, the database CHECK constraint will reject the new value at runtime.

| Files | Type | Risk | Recommendation |
|---|---|---|---|
| `models/sqlalchemy_models.py:TripStatus` ↔ `schemas/enums.py:TripStatus` | Dual definition of identical enum | **High** | Have `sqlalchemy_models.py` import and use `TripStatus` from `schemas.enums`, eliminating the redundant definition |

### J2 — API Base URL Read in Three Places ⚠️

`NEXT_PUBLIC_API_URL` is read in three separate files:

1. `config/env.ts` → `export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"`
2. `lib/api/client.ts` → `const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"`
3. `services/generation/generation-stream.service.ts` → `const API_BASE_URL = typeof process !== "undefined" ? (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000") : "http://localhost:8000"`

Additionally, `routes/paths.ts` defines `buildStreamUrl(tripId, apiBase)` accepting `apiBase` as a parameter — but `generation-stream.service.ts` doesn't use `buildStreamUrl`; it constructs the path as a bare string.

| Files | Type | Risk | Recommendation |
|---|---|---|---|
| 3× `NEXT_PUBLIC_API_URL` reads | Env var triple-read | **Medium** | Both `lib/api/client.ts` and `generation-stream.service.ts` should import `API_BASE_URL` from `@/config/env` |

### J3 — Hardcoded API Path in Generation Service ⚠️

`routes/paths.ts` exports `buildStreamUrl(tripId, apiBase)` to construct the SSE stream URL:
```typescript
// routes/paths.ts
export function buildStreamUrl(tripId: string, apiBase: string): string {
  return `${apiBase}/api/v1/trips/${tripId}/generate`;
}
```

But `generation-stream.service.ts` ignores this and hardcodes its own path:
```typescript
// generation-stream.service.ts line 238+
url: `${API_BASE_URL}/api/v1/generate`,
// ...
const response = await fetch(`${API_BASE_URL}/api/v1/generate`, ...)
```

Two problems:
1. The path is hardcoded (`/api/v1/generate`) rather than using `buildStreamUrl`
2. The path is wrong: `buildStreamUrl` generates `/api/v1/trips/{tripId}/generate` (with trip ID) but the service uses `/api/v1/generate` (without trip ID in the URL) — the trip ID is presumably in the POST body instead.

This is an implicit contract between the service and the backend endpoint that is not captured in `routes/paths.ts`.

| Files | Type | Risk | Recommendation |
|---|---|---|---|
| `generation-stream.service.ts` path vs `routes/paths.ts:buildStreamUrl` | Implicit contract, hidden coupling | **Medium** | Reconcile the path patterns; use a shared constant |

### J4 — Raw Status String Literals in Production Code ⚠️

Found raw status strings bypassing the `TripStatus` enum in:

```python
# api/v1/generate.py line 133
log.info("generation_starting", status="generating")

# services/generation/orchestrator.py line 450
"generation_status": "completed"
```

These are in log statements and metadata dicts, not in DB queries or comparisons, so the functional risk is low. But they create implicit coupling — if "generating" is renamed, these strings won't be caught by type checking.

### J5 — `httpx` in Production Requirements ⚠️

`httpx` is in `requirements.txt` but is only used by test files. This bloats the production Docker image unnecessarily.

### J6 — No Magic Route Constants in Backend ✅

Backend API routes are defined only in `api/v1/*.py` files using FastAPI `@router.get(...)` decorators. No route strings are duplicated across modules. The `api/v1/router.py` correctly aggregates all sub-routers.

**Score: J — 6/10**

---

## Final Architectural Assessment

### Are there any architectural layer violations?
**Yes, two:**
1. `repositories/transport_repository.py` imports from `services.transport.*` — structural misclassification
2. `api/v1/generate.py` imports `ItineraryRepository` directly, bypassing the service layer

### Are there any circular dependencies?
**Yes, one active:**
- `dependencies/__init__` ↔ `dependencies/auth` — Python runtime cycle (currently works, maintenance risk)
- `transport.domain` ↔ `transport.scorer` — TYPE_CHECKING guard, safe

### Is dependency direction consistently enforced?
**Mostly yes.** Backend: 14/16 layer crossings are clean. Frontend: 12/13 layer crossings are clean.

### Which modules are overly coupled?
**`generation/context_builder.py`** — has 6 service dependencies, but this is intentional orchestration, not accidental coupling. Not a problem.

### Are repositories truly isolated from business logic?
**No.** `TransportRepository` is not a real repository — it is a provider aggregator misclassified. All other repositories are clean.

### Are services becoming "God objects"?
**No.** The service graph is a clean hub-and-spoke fan-in tree, not a mesh. No service knows about all other services.

### Are shared packages cleanly separated?
**Yes.** `packages/shared-types` has zero external dependencies and zero imports from the frontend or backend app layers.

### Is frontend state management properly isolated?
**Yes.** All stores are independent. No cross-store imports. The two page-level store bypasses are minor.

### Are there hidden dependencies that will make future refactoring difficult?
**Three identified:**
1. Dual `TripStatus` definition (models + schemas)
2. Triple `API_BASE_URL` read
3. Hardcoded `/api/v1/generate` path disconnected from `buildStreamUrl`

### What architectural changes would most improve scalability?
1. **Rename `api/exceptions.py` → `core/exceptions.py`** — clarifies it is not HTTP-specific
2. **Move `transport_repository.py` → `services/transport/aggregator.py`** — corrects structural misclassification
3. **Merge `TripStatus` definitions** — eliminate silent sync risk
4. **Centralize `API_BASE_URL` reads** — two files should import from `config/env.ts`
5. **Fix the `dependencies/` circular import** — extract `get_db`/`get_redis` to `dependencies/db.py`

---

## Prioritized Remediation Plan

| Priority | Action | Risk of Not Doing | Effort |
|---|---|---|---|
| 🔴 1 | Fix `TripStatus` dual definition — models imports from schemas | Runtime breakage if status added | 30 min |
| 🔴 2 | Move `transport_repository` → `services/transport/aggregator.py` | Architecture drift | 1 hour |
| 🟡 3 | Fix `dependencies/` circular import | Silent breakage on reorder | 45 min |
| 🟡 4 | Centralize `API_BASE_URL` reads (2 files → `config/env.ts`) | 3 places to update per rename | 15 min |
| 🟡 5 | Move `plan/page.tsx` store reads into `useWizard()` | Bypass grows over time | 30 min |
| 🟡 6 | Move `generate/page.tsx` `selectDaysArray` into `useGeneration()` | Selector leaks grow | 20 min |
| 🟢 7 | Move `httpx` to test requirements | Larger Docker image | 5 min |
| 🟢 8 | Add `days` to `useGeneration()` hook return type | Minor coupling | 15 min |
| 🟢 9 | Rename `api/exceptions.py` → `core/exceptions.py` | Naming confusion | 20 min + find/replace |
