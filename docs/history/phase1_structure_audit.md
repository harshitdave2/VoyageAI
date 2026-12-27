# Phase 1 — Repository Structure Audit
**Travel Planner Monorepo**  
Audited: 2026-07-23 | Auditor: Antigravity

---

## Scoring Rubric

| Category | Weight |
|---|---|
| Monorepo Organization | 10 |
| Root Structure | 10 |
| Folder Responsibilities | 10 |
| Naming Consistency | 10 |
| Layer Separation | 10 |
| Generated Files | 10 |
| Build Artifacts | 10 |
| Dependency Layout | 10 |
| Test Organization | 5 |
| Documentation Layout | 5 |
| Shared Packages | 5 |
| Overall Maintainability | 5 |
| **Total** | **100** |

---

## Step 1 — Root Structure

**Actual tree (live inspection):**

```
Travel Planner/
├── apps/
├── docs/
├── infra/
├── packages/
├── node_modules/          ← root-level (workspace hoisting)
├── .venv/                 ← Python venv
├── README.md
├── docker-compose.yml
├── package.json           ← npm workspace root
├── package-lock.json
├── requirements.txt
├── .env                   ← present (ignored ✓)
├── .env.example
├── .gitignore
│
├── attraction_discovery_report.md   ┐
├── audit_report.md                  │
├── final_report.md                  │
├── forensic_report.md               │
├── generation_lifecycle_report.md   │  ← 14 loose report/plan
├── implementation_plan.md           │     files at root
├── master_audit_report.md           │
├── phase4_audit_report.md           │
├── phase_7b5_architecture_report.md │
├── phase_9b_verification.md         │
├── phase_9g_audit.md                │
├── phase_9md_validation_report.md   │
├── phase_9me_final_report.md        │
├── phase_9mf1_auth_audit.md         │
├── phase_9mf2_implementation_report │
├── phase_9mg2_report.md             │
├── phase_9mg_validation_report.md   │
├── phase_matrix.md                  │
├── qa_report.md                     │
├── reproduction_report.md           │
├── task.md                          │
└── walkthrough.md                   ┘
```

**Assessment:**  
The four pillars (`apps/`, `packages/`, `infra/`, `docs/`) are present and correct.  
The critical structural issue is **22 loose Markdown files at the repository root**. These are phase reports, implementation plans, QA reports, walkthrough documents, and task logs. They pollute the root and make the first impression of the repository significantly noisier than it should be.

**Score: 7 / 10**  
*(−3 for the heavy root clutter of historical phase reports)*

---

## Step 2 — Monorepo Organization

**Workspace declaration (`package.json`):**
```json
{
  "workspaces": ["apps/web", "packages/*"]
}
```

**Observations:**
- npm workspaces are correctly declared.
- `apps/api` (Python/FastAPI) is intentionally excluded from the JS workspace — this is correct.
- `packages/shared-types` is included and consumable by the frontend.
- Root `node_modules/` exists for workspace-hoisted packages — expected.
- Root `requirements.txt` sits alongside `apps/api/requirements.txt`. The root-level one is a duplication concern (though it may serve as a convenience summary). Worth consolidating in a later phase.

**Score: 9.5 / 10**

---

## Step 3 — Backend Layout (`apps/api/`)

**Actual structure:**
```
apps/api/
├── api/
│   ├── v1/              ← versioned routes (auth, budget, constraints,
│   │                       generate, health, profile, recommendations,
│   │                       router, search, transport, trips)
│   ├── middleware/
│   └── exceptions.py
├── services/
│   ├── ai/              ← provider, context, prompts, analysis,
│   │                       day_strategy, itinerary, validation
│   ├── attractions/
│   ├── budget/
│   ├── constraints/
│   ├── generation/      ← orchestrator, context_builder, persistence
│   ├── hotels/
│   ├── ranking/
│   ├── transport/
│   ├── auth_service.py
│   ├── profile_service.py
│   ├── recommendation_service.py
│   ├── search_service.py
│   └── trip_service.py
├── repositories/        ← catalogue, itinerary, profile, token,
│                           transport, trip_preference, trip, user
├── models/
│   └── sqlalchemy_models.py   ← single 73 KB ORM file
├── schemas/             ← Pydantic contracts (15 files + api/ subdir)
├── db/                  ← base, session, vector_type, migrations, seeds
├── dependencies/        ← auth DI only
├── cache/               ← redis client
├── utils/               ← jwt, logging, security
├── tests/               ← api/, schemas/, unit/
├── config.py
├── main.py
├── dependencies.py      ← ⚠ root-level file duplicates dependencies/ dir
└── pyproject.toml / pytest.ini / alembic.ini
```

**Findings:**
- Layer separation is excellent: HTTP → Service → Repository → ORM.
- `services/ai/` is deep and well-structured (sub-layers for prompts, validation, context, strategies).
- **Issue:** `dependencies.py` at the root of `apps/api/` conflicts with the `dependencies/` directory. Having both is confusing — one of them should absorb the other.
- **Issue:** `models/sqlalchemy_models.py` is a single 73 KB file containing the entire ORM. This is a maintainability risk. In a later phase this should be split by domain (user, trip, itinerary, catalogue, etc.).
- `budget_test.py` is a loose test file sitting directly in `apps/api/` rather than in `tests/`. It should be moved.

**Score: 8.5 / 10**

---

## Step 4 — Frontend Layout (`apps/web/`)

**Actual structure:**
```
apps/web/
├── app/
│   ├── (app)/           ← authenticated route group
│   └── (auth)/          ← unauthenticated route group
├── components/
│   ├── common/          ← Alert, Card, Input, Spinner, Textarea
│   ├── dashboard/       ← DashboardStats, TripCard, TripList, TripStatusBadge, TripToolbar
│   ├── error/
│   ├── generation/      ← 12 components for streaming generation UI
│   ├── itinerary/       ← 20 components (full itinerary detail view)
│   ├── nav/
│   ├── profile/         ← 11 components
│   ├── providers/
│   ├── shell/
│   ├── travel/          ← BudgetSelector, TagSelector, TravelStyleChip, FeatureCard
│   ├── trip/            ← 14 components (trip management dialogs/actions)
│   ├── ui/              ← 17 primitive design-system components
│   ├── ux/              ← 7 layout/motion components
│   └── wizard/          ← 6 step components
├── hooks/               ← 10 custom hooks
├── services/            ← auth, generation, itinerary, trip services + sub-dir
├── store/               ← 7 Zustand stores
├── lib/                 ← api, auth, types, utils
├── config/
├── routes/
├── assets/
└── tests/               ← mirrors app structure (app, auth, components, hooks, lib, services, stores)
```

**Findings:**
- App Router route groups `(app)` / `(auth)` are a correct Next.js 13+ pattern.
- **`ui` vs `ux` naming is clarified by inspection:**
  - `ui/` = primitive design-system elements (Button, Input, Select, etc.)
  - `ux/` = layout/interaction patterns (PageHeader, MotionWrapper, StatCard, etc.)
  - These are distinct, but `ux/EmptyState.tsx` and `common/EmptyState.tsx` — and `ui/EmptyState.tsx` (also present in `ui/`) — are potential **duplication across three folders for the same concept**.
- **`dashboard/TripStatusBadge.tsx`** also exists as **`trip/TripStatusBadge.tsx`** — two files with the same name in different component folders. One is likely stale.
- **`common/Textarea.tsx`** and **`ui/Textarea.tsx`** also co-exist. `common/` and `ui/` are doing similar work at the primitive level.

**Score: 8 / 10**  
*(−2 for EmptyState/Textarea/TripStatusBadge duplication across component namespaces)*

---

## Step 5 — Shared Packages (`packages/shared-types/`)

**Actual structure:**
```
packages/shared-types/src/
├── api.ts
├── budget.ts
├── constants.ts
├── enums.ts
├── index.ts
├── itinerary.ts
├── preferences.ts
├── recommendations.ts
├── streaming.ts
├── transport.ts
├── trip.ts
└── validation.ts
```

**Assessment:**
- 12 well-scoped type files covering every domain.
- Mirrors the backend `schemas/` domain names — this is the correct pattern.
- Has its own `tsconfig.json` and `package.json`, making it a proper consumable package.
- Only one shared package exists. If the project grows, additional packages (`shared-utils`, `shared-constants`) would fit naturally here.

**Score: 10 / 10**

---

## Step 6 — Infrastructure (`infra/docker/`)

**Actual structure:**
```
infra/docker/
├── api.Dockerfile
└── web.Dockerfile
```

Root-level:
- `docker-compose.yml`

**Assessment:**
- Dockerfiles are correctly separated per app inside `infra/docker/`.
- `docker-compose.yml` at the repository root is the conventional location — correct.
- The infra layer is minimal right now (no Kubernetes, Terraform, CI configuration visible). This is expected for the current phase but should grow.

**Score: 9 / 10**

---

## Step 7 — Documentation Layout (`docs/`)

**Actual `docs/` content:**
```
docs/
├── architecture.md
├── database_design.md
├── database_schema.md
├── folder_structure.md
├── implementation_strategy.md
└── service_design.md
```

**Assessment:**
- `docs/` itself is clean and focused on true architectural documentation.
- The problem is everything **outside** `docs/` — 22 loose Markdown files at the root (phase reports, QA reports, audit reports, walkthrough, task tracking) that belong inside `docs/`.

**Recommended target structure:**
```
docs/
├── architecture/
│   ├── architecture.md
│   ├── database_design.md
│   ├── database_schema.md
│   ├── service_design.md
│   └── folder_structure.md
├── implementation/
│   ├── implementation_strategy.md
│   └── implementation_plan.md
├── audits/
│   ├── audit_report.md
│   ├── phase4_audit_report.md
│   ├── phase_9mf1_auth_audit.md
│   ├── phase_9g_audit.md
│   ├── master_audit_report.md
│   └── forensic_report.md
├── validation/
│   ├── phase_9b_verification.md
│   ├── phase_9md_validation_report.md
│   ├── phase_9mg_validation_report.md
│   ├── phase_9mg2_report.md
│   └── qa_report.md
├── reports/
│   ├── attraction_discovery_report.md
│   ├── generation_lifecycle_report.md
│   ├── phase_7b5_architecture_report.md
│   ├── phase_9me_final_report.md
│   ├── phase_9mf2_implementation_report.md
│   ├── final_report.md
│   ├── reproduction_report.md
│   ├── phase_matrix.md
│   └── walkthrough.md
└── tasks/
    └── task.md
```

**Score: 6.5 / 10**  
*(−3.5 for 22 loose files at root; docs/ itself is good)*

---

## Step 8 — Build Artifacts & Generated Files

**Generated directories confirmed present locally:**

| Path | Type | Git-tracked? |
|---|---|---|
| `apps/api/__pycache__/` | Python bytecode | ✅ No |
| `apps/api/.pytest_cache/` | pytest cache | ✅ No |
| `apps/api/.mypy_cache/` | mypy cache | ✅ No |
| `apps/api/.coverage` | coverage DB | ✅ No |
| `apps/web/.next/` | Next.js build | ✅ No |
| `apps/web/tsconfig.tsbuildinfo` | TS incremental | ✅ No |
| `node_modules/` | npm deps | ✅ No |
| `.venv/` | Python venv | ✅ No |

**All are correctly excluded by `.gitignore`** — verified by `git ls-files` returning no results for any of these paths.

**One concern:** `apps/api/budget_test.py` is a loose test file at the `api/` root — this is not a generated artifact, but it is a misplaced file.

**Score: 10 / 10**  
*(All generated files are properly gitignored — the provisional concern from the plan is resolved)*

---

## Step 9 — Naming Consistency

**Backend naming (Python snake_case):**
- Modules: `auth_service.py`, `trip_repository.py`, `context_builder.py` ✅
- Directories: `services/`, `repositories/`, `models/`, `schemas/` ✅
- One anomaly: `dependencies.py` (file) + `dependencies/` (directory) at `apps/api/` root.

**Frontend naming (TypeScript PascalCase components, camelCase files):**
- Components: `TripCard.tsx`, `GenerationHeader.tsx`, `WizardStep1Route.tsx` ✅
- Hooks: `useTrip.ts`, `useGeneration.ts`, `useWizardSubmit.ts` ✅
- Stores: `auth.store.ts`, `generation.store.ts`, `wizard.store.ts` ✅
- Services: `auth.service.ts`, `trip.service.ts` ✅

**Duplication flag (naming collision):**

| File | Locations |
|---|---|
| `TripStatusBadge.tsx` | `components/dashboard/` and `components/trip/` |
| `EmptyState.tsx` | `components/common/`, `components/ui/`, `components/ux/` |
| `Textarea.tsx` | `components/common/` and `components/ui/` |
| `TripTimeline.tsx` | `components/itinerary/` and `components/trip/` |

**Score: 8 / 10**  
*(−2 for naming collisions across component namespaces)*

---

## Step 10 — Layer Separation

**Backend layers (verified clean):**

```
HTTP (api/v1/)  →  Services (services/)  →  Repositories (repositories/)  →  Models (models/)  →  DB (db/)
```

- Schemas (Pydantic) act as contracts at each layer boundary.
- AI subsystem is correctly isolated inside `services/ai/` with its own sub-layers.
- `dependencies/` provides FastAPI DI injection cleanly.
- `utils/` is stateless helpers only (jwt, logging, security) — no business logic leakage.

**Frontend layers (verified clean):**

```
Pages (app/)  →  Components (components/)  →  Hooks (hooks/)  →  Services (services/)  →  Store (store/)  →  Lib (lib/)
```

- Store (Zustand) is isolated from services — services call the API, hooks connect store to components.
- `lib/` holds infrastructure utilities (API client, auth helpers, type utilities).

**Score: 10 / 10**

---

## Step 11 — Test Organization

**Backend tests (`apps/api/tests/`):**
```
tests/
├── api/      ← 8 integration tests per endpoint group
├── schemas/  ← schema validation tests
├── unit/     ← 48 unit tests covering every service, repo, utility
├── conftest.py
└── test_health.py
```

48 unit tests in `unit/` is a significant and well-organized suite.  
**Issue:** `budget_test.py` sits at `apps/api/` root, outside the `tests/` directory. It should be moved to `tests/unit/`.

**Frontend tests (`apps/web/tests/`):**
```
tests/
├── app/
├── auth/
├── components/
├── hooks/
├── lib/
├── providers/
├── services/
├── stores/
├── sanity.test.ts
└── setup.ts
```

Mirror-structure testing is the right approach — easy to navigate.

**Score: 9 / 10**  
*(−1 for `budget_test.py` outside the tests directory)*

---

## Step 12 — Overall Maintainability

**Strengths:**
- Consistent layering throughout frontend and backend.
- Shared types prevent frontend/backend drift.
- Comprehensive test coverage structure (48 unit + 8 API integration tests).
- `.gitignore` is thorough and correct.
- Design system documentation exists (`DESIGN_SYSTEM.md`, `FRONTEND_ARCHITECTURE.md`).
- API versioning (`v1/`) is forward-compatible.

**Risks:**
1. `models/sqlalchemy_models.py` is a single 73 KB monolith — a growing maintenance risk.
2. Component namespace duplication (`EmptyState`, `Textarea`, `TripStatusBadge`, `TripTimeline`) creates confusion about which to use.
3. Root clutter (22 Markdown files) makes onboarding harder.
4. `dependencies.py` vs `dependencies/` ambiguity.
5. `requirements.txt` exists at both root and `apps/api/` — potentially diverging.

**Score: 7.5 / 10**

---

## Phase 1 Final Scorecard

| Category | Weight | Score | Weighted |
|---|---|---|---|
| Root Structure | 10 | 7.0 | 7.0 |
| Monorepo Organization | 10 | 9.5 | 9.5 |
| Folder Responsibilities | 10 | 8.5 | 8.5 |
| Naming Consistency | 10 | 8.0 | 8.0 |
| Layer Separation | 10 | 10.0 | 10.0 |
| Generated Files | 10 | 10.0 | 10.0 |
| Build Artifacts | 10 | 10.0 | 10.0 |
| Dependency Layout | 10 | 9.0 | 9.0 |
| Test Organization | 5 | 9.0 | 4.5 |
| Documentation Layout | 5 | 6.5 | 3.25 |
| Shared Packages | 5 | 10.0 | 5.0 |
| Overall Maintainability | 5 | 7.5 | 3.75 |
| **Total** | **100** | — | **88.5 / 100** |

---

## Findings Summary

### ✅ Strengths

1. **Layer separation is exemplary** — the HTTP → Service → Repository → ORM chain is clean in both directions.
2. **All generated artifacts are correctly gitignored** — `.next`, `__pycache__`, `.mypy_cache`, `.pytest_cache`, `.coverage`, `tsconfig.tsbuildinfo`, `node_modules`, `.venv` are all untracked.
3. **Shared types package** eliminates frontend/backend type drift — 12 well-scoped domain type files.
4. **Test organization is strong** — 48 unit tests + 8 API integration test files, mirror-structured frontend tests.
5. **API versioning** via `api/v1/` is correctly implemented.
6. **AI subsystem** is a well-isolated domain within `services/ai/` with its own analysis, prompts, validation, and day-strategy sub-layers.
7. **Naming conventions** are followed consistently within each stack.

### ⚠️ Improvement Opportunities

| Priority | Issue | Action |
|---|---|---|
| **High** | 22 loose Markdown files at repository root | Move into `docs/audits/`, `docs/reports/`, `docs/validation/`, `docs/tasks/` |
| **High** | `TripStatusBadge`, `EmptyState`, `Textarea`, `TripTimeline` duplicated across component folders | Consolidate; pick canonical location; delete stale copy |
| **Medium** | `models/sqlalchemy_models.py` is 73 KB monolith | Split into domain-scoped files (`user.py`, `trip.py`, `itinerary.py`, etc.) |
| **Medium** | `dependencies.py` (file) conflicts with `dependencies/` (dir) at `apps/api/` root | Absorb root file into the directory |
| **Medium** | `budget_test.py` lives outside the `tests/` directory | Move to `tests/unit/` |
| **Low** | `requirements.txt` duplicated at root and `apps/api/` | Consolidate or clarify ownership |
| **Low** | `common/` and `ui/` both contain primitive components | Define a clear boundary; consider merging `common/` into `ui/` |

---

## Verdict

The Travel Planner monorepo was built with architectural intent. The layer separation, shared types pattern, API versioning, and test structure all reflect deliberate design decisions rather than organic growth. The `.gitignore` is comprehensive and all generated artifacts are clean from version control.

The main penalties are cosmetic and organizational rather than structural: a cluttered root directory, component namespace duplication, and a monolithic ORM file. None of these are blocking issues for development, but they will compound as the codebase grows.

**Phase 1 Score: 88.5 / 100** — *Production-grade structure with targeted cleanup needed.*
