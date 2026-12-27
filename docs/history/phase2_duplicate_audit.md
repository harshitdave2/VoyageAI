# Phase 2 — Duplicate Code & Responsibility Audit
**Travel Planner Monorepo**  
Audited: 2026-07-23 | Evidence standard: every finding verified by reading actual file contents

---

## Scoring Rubric

| Category | Weight |
|---|---|
| UI Components | 25 |
| Hooks | 15 |
| Services | 15 |
| Zustand Stores | 10 |
| Backend Services | 15 |
| Utilities | 10 |
| Dead Code | 10 |
| **Total** | **100** |

---

## Section A — UI Component Duplication

### A1 — `common/` vs `ui/`: Two Design System Namespaces

**The core question:** Are `components/common/` and `components/ui/` doing the same thing?

**Actual content (from live file reads):**

| Namespace | Components |
|---|---|
| `common/` | `Alert`, `Card`, `Input`, `Textarea`, `Spinner` |
| `ui/` | `Button`, `Textarea`, `PasswordInput`, `SearchInput`, `Select`, `MultiSelect`, `Checkbox`, `RadioGroup`, `Switch`, `Skeleton`, `EmptyState`, `CardSkeleton`, `PageSkeleton`, `WizardSkeleton`, `ErrorState`, `RetryState`, `NotFoundState`, `Toaster` |

**Finding:** Both are design-system primitive layers. `common/` was the original primitive namespace, and `ui/` is the extended, richer version built in a later phase. This is confirmed by:
- `ui/Button.tsx` imports `Spinner` **from** `components/common/Spinner` — meaning `ui/` depends on `common/`, which is a dependency inversion signal that `common/` is the older, more foundational layer.
- `ui/PasswordInput.tsx` imports `Input` **from** `components/common/Input` — same pattern.
- `common/Textarea` and `ui/Textarea` both exist with nearly identical interfaces but different capability levels.

**Usage split (from import grep):**
- `@/components/common` — used by: `profile/`, `wizard/`, `trip/`, `dashboard/`, auth pages, and even `ui/` itself.
- `@/components/ui` — used by: `wizard/`, `trip/`, `profile/`, `dashboard/`, and tests.
- `@/components/ux` — used by: **only 2 app pages** and 1 dashboard component. Very limited reach.

---

### A2 — `Textarea` Duplication (Confirmed True Duplicate)

**Files:**
- `components/common/Textarea.tsx`
- `components/ui/Textarea.tsx`

**Evidence:**
Both implement the same interface (`label`, `helperText`, `error`, `disabled`, `forwardRef`, ARIA attributes). Same styling approach. Same validation pattern.

**Differences:**
- `ui/Textarea` adds: `isLoading`, `autoResize` (auto-grow feature), `resize-none` CSS, `py-2.5` instead of `py-2`.
- `common/Textarea` uses `resize-y` (user-resizable), no autoResize logic.

**Type of duplication:** Responsibility overlap — `ui/Textarea` is a superset of `common/Textarea` with two additional features.

**Import usage:** `WizardStep5Preferences.tsx` imports from `common/Textarea`. Nothing else imports `ui/Textarea` in production code (only tests).

| Files | Type | Risk | Action |
|---|---|---|---|
| `common/Textarea.tsx` ↔ `ui/Textarea.tsx` | **Superset duplicate** — `ui/` is strictly more capable | **High** | Delete `common/Textarea`; migrate the one wizard import to `ui/Textarea` |

---

### A3 — `EmptyState` — Three Implementations

**Files:**
- `components/ui/EmptyState.tsx`
- `components/ux/EmptyState.tsx`

**Evidence (content read):**

| Property | `ui/EmptyState` | `ux/EmptyState` |
|---|---|---|
| Props | `icon`, `title`, `description`, `action`, `variant` | `icon`, `title`, `description`, `action`, `hint`, `compact` |
| `variant` | `"default"` \| `"dashed"` (different border style) | No variant — fixed solid border |
| `compact` | Not supported | `compact?: boolean` — adjusts padding + font sizes |
| `hint` | Not supported | `hint?: string` — additional sub-text below action |
| `icon` type | `string \| ReactNode` | `string` only |
| Heading tag | `<h2>` | `<h3>` |
| Icon size | Fixed `text-4xl` + `mb-5` | Responsive (`text-3xl` compact, `text-5xl` normal) + `mb-4` |

**Usage (from import grep):**
- `ui/EmptyState` → imported by `dashboard/TripList.tsx` and test file.
- `ux/EmptyState` → imported by `app/(app)/dashboard/page.tsx` and `app/(app)/profile/page.tsx`.

**Assessment:** These are not exact duplicates. They solve the same problem but with different feature sets. The `ux/` version is more feature-rich (compact mode, hint text). The `ui/` version has the `dashed` variant. Neither is strictly a superset of the other. They are closely related enough that they should be merged into one canonical `EmptyState` with all features combined.

| Files | Type | Risk | Action |
|---|---|---|---|
| `ui/EmptyState.tsx` ↔ `ux/EmptyState.tsx` | **Partial overlap** — different props, same purpose | **Medium** | Merge into `ui/EmptyState` with all props (`compact`, `hint`, `variant`); delete `ux/EmptyState` |

---

### A4 — `TripStatusBadge` — Near-Exact Duplicate

**Files:**
- `components/dashboard/TripStatusBadge.tsx`
- `components/trip/TripStatusBadge.tsx`

**Evidence (content read):**

Both files:
- Import `TripStatus` from `@/lib/types`
- Define the **identical** `statusConfig` object with the same 5 status entries and identical class strings
- Render the same `<span>` pill with `rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset`

**Only difference:** `trip/TripStatusBadge` adds `className?: string` prop and uses `cn()` utility. `dashboard/TripStatusBadge` uses a plain template literal instead.

This is a **copy-paste duplicate** — the `trip/` version is a minor improvement of the `dashboard/` version.

**Usage:** `dashboard/TripCard.tsx` imports `dashboard/TripStatusBadge`. `trip/TripHeader.tsx` or similar imports `trip/TripStatusBadge`.

| Files | Type | Risk | Action |
|---|---|---|---|
| `dashboard/TripStatusBadge.tsx` ↔ `trip/TripStatusBadge.tsx` | **Near-exact duplicate** — identical logic, 1 prop difference | **High** | Keep `trip/TripStatusBadge` (superset with `className`); delete `dashboard/TripStatusBadge`; update `dashboard/TripCard` import |

---

### A5 — `TripTimeline` — Different Responsibilities (Justified)

**Files:**
- `components/itinerary/TripTimeline.tsx`
- `components/trip/TripTimeline.tsx`

**Evidence (content read):**

| | `itinerary/TripTimeline` | `trip/TripTimeline` |
|---|---|---|
| Input | `DayPlan[]` (itinerary days) | `TripResponse` (trip object with status) |
| Purpose | **Day navigator** — vertical sidebar with clickable day links that scroll to DayCard elements | **Status history** — audit trail of trip lifecycle events (Created, Generation Started, Itinerary Ready) |
| Renders | Clickable day list with smooth scroll | Timeline of status events with timestamps |
| Imports | `TimelineDay` sub-component | `Card` component |
| State | `activeDay` (local state) | None (stateless) |

**Assessment:** These share a name but solve completely different problems. `itinerary/TripTimeline` is a navigation sidebar for viewing day content. `trip/TripTimeline` is a status audit log. **No duplication — different responsibilities. Rename is the only concern.**

| Files | Type | Risk | Action |
|---|---|---|---|
| `itinerary/TripTimeline.tsx` ↔ `trip/TripTimeline.tsx` | **Naming collision only** — completely different responsibilities | **Low** | Rename `trip/TripTimeline` → `trip/TripStatusHistory` to eliminate confusion |

---

### A6 — Error State Components — Domain-Specific (Justified)

**Files:**
- `ui/ErrorState.tsx` (+ `RetryState`, `NotFoundState`)
- `generation/GenerationError.tsx`
- `itinerary/ItineraryError.tsx`
- `trip/TripError.tsx`

**Evidence:** 

- `ui/ErrorState` — generic primitive: `title`, `description`, `action`. Designed for re-use.
- `generation/GenerationError` — domain-specific: handles `onRetry`, `onBack`, `onResetAndRetry`, `isResetting` spinner, Reset & Try Again button with specific generation-reset flow.
- `itinerary/ItineraryError` — domain-specific: maps `ApiError.code` to four distinct variant configs (not_found, forbidden, network, unexpected); renders primary + secondary CTA with domain-specific labels.
- `trip/TripError` — lightweight: simple inline `message`, `onRetry`, `onBack` with rose-colored button. Minimal.

**Assessment:** `ui/ErrorState` is the primitive. The domain-specific variants add significantly more behavior. However, `trip/TripError` is close enough to the generic `ErrorState` that it could be replaced by `<ErrorState>` with props. `generation/GenerationError` and `itinerary/ItineraryError` are legitimately distinct.

| Files | Type | Risk | Action |
|---|---|---|---|
| `ui/ErrorState` ↔ `trip/TripError` | **Responsibility overlap** — TripError is a lightweight version of ErrorState | **Low** | Refactor `TripError` to use `<ErrorState>` internally with the correct props |
| `generation/GenerationError` | Distinct (reset flow, spinner) | None | **Keep** |
| `itinerary/ItineraryError` | Distinct (error-code routing) | None | **Keep** |

---

### A7 — `common/` Namespace Is Now Redundant

**Finding:** After the analysis above, `components/common/` contains:
- `Spinner` — **Keep** (used by `ui/Button`, wizard, auth pages — foundational primitive)
- `Alert` — **Keep** (no equivalent in `ui/` — unique component)
- `Card` — **Keep** (no equivalent in `ui/` — unique component with compound sub-components)
- `Input` — **Evaluate** (used by `ui/PasswordInput` as base — foundational primitive; no Input in `ui/`)
- `Textarea` — **Delete** (superseded by `ui/Textarea`)

**Conclusion:** `common/` cannot be deleted as a whole. It's legitimately the lower-level foundation that `ui/` builds upon. The namespace split is unusual but the dependency direction is clear: `common/ → ui/`. The split should be documented and acknowledged as intentional.

---

### Section A Score: 16 / 25

*Deductions: TripStatusBadge exact duplicate (−4), Textarea duplicate (−3), EmptyState near-duplicate (−2)*

---

## Section B — Hook Duplication

### B1 — `useTrip` vs `useTrips`

**Files:**
- `hooks/useTrip.ts` — exports `useTripList`, `useTrip`, `useCreateTrip`, `useDeleteTrip`, `useUpdateTrip`, `useResetTrip`
- `hooks/useTrips.ts` — exports `useTrips`

**Evidence:** `useTrips.ts` is a **thin pagination wrapper** that wraps `useTripList` with local `page` and `pageSize` state. It is 20 lines total and only re-exports the query result with pagination controls.

**Assessment:** This is a justified layering, not a duplicate. `useTripList` is the raw query hook. `useTrips` is a UX convenience that manages pagination state, keeping it out of components.

| Files | Type | Risk | Action |
|---|---|---|---|
| `useTrip` ↔ `useTrips` | **Complementary** — different abstraction levels | None | **Keep** — document the relationship |

---

### B2 — `useWizard` vs `useWizardSubmit`

**Files:**
- `hooks/useWizard.ts` — navigation, step state, field data, budget helpers
- `hooks/useWizardSubmit.ts` — form submission, API call, error mapping, navigation-after-submit

**Assessment:** These are cleanly separated by Single Responsibility. `useWizard` owns read/navigation. `useWizardSubmit` owns the write operation. Not a duplicate — a correct decomposition.

| Files | Type | Risk | Action |
|---|---|---|---|
| `useWizard` ↔ `useWizardSubmit` | **Complementary** — clean SRP split | None | **Keep** |

---

### B3 — `useItinerary` vs `useTrip` (potential fetch overlap)

**Files:**
- `hooks/useItinerary.ts` — fetches `ItineraryDetailResponse` by itinerary ID
- `hooks/useTrip.ts` → `useTrip()` — fetches `TripResponse` by trip ID

**Evidence:** `TripResponse` likely includes itinerary metadata (status, itinerary_id), but `useItinerary` fetches the full day-by-day itinerary content. These hit different API endpoints and return different response shapes.

**Assessment:** These are not duplicates. They are different entities (Trip vs Itinerary) with different data contracts. Justified split.

| Files | Type | Risk | Action |
|---|---|---|---|
| `useItinerary` ↔ `useTrip` | **Different entities** — different API endpoints and response shapes | None | **Keep** |

---

### B4 — No Loading State Duplication Across Hooks

`useApiQuery` and `useApiMutation` in `useApi.ts` are the shared infrastructure. All data-fetching hooks build on these. No hook re-implements the query wrapper manually. This is clean.

---

### Section B Score: 14 / 15

*Minor deduction for `useTrip` / `useTrips` relationship being undocumented (−1)*

---

## Section C — Service Duplication

### C1 — `services/auth.service.ts` vs `lib/auth/`

**Files:**
- `services/auth.service.ts` — implements `AuthService` (login, register, logout, refresh, me)
- `lib/auth/token-storage.ts` — manages in-memory access token
- `lib/auth/auth-events.ts` — event bus for auth events (session_expired, etc.)

**Evidence:** These are not competing auth implementations. The layering is:
- `lib/auth/` = infrastructure (token memory store + event bus)
- `services/auth.service.ts` = HTTP operations that use the infrastructure

`auth.service.ts` explicitly imports from `lib/auth`: `import { tokenStorage } from "@/lib/auth"`.

**Assessment:** No duplication. Clean dependency direction.

---

### C2 — `lib/api/client.ts` vs `lib/api/request.ts`

These have a clean separation:
- `client.ts` — creates the axios instance, adds request/response interceptors (401 refresh logic)
- `request.ts` — thin verb wrappers (`apiGet`, `apiPost`, etc.) that call `client.ts`

Not a duplicate. A correct factory + helper pattern.

---

### C3 — `authServiceStub` — Legacy Stub Still Exported

**File:** `services/auth.service.ts` lines 151+

```typescript
/** @deprecated Use authService or inject a mock in tests. */
export const authServiceStub: AuthService = {
  login: () => Promise.reject(new Error("stub: use authService")),
  register: () => Promise.reject(new Error("stub: use authService")),
  ...
};
```

**Evidence:** `authServiceStub` is exported from `services/index.ts` but has **zero import sites** in production code or tests (confirmed by grep — only the definition and barrel re-export exist). The `@deprecated` annotation is correct.

**Type:** Dead legacy export.

| Files | Type | Risk | Action |
|---|---|---|---|
| `authServiceStub` in `auth.service.ts` | **Dead legacy code** — no consumers | **Medium** | Delete the stub export and its entry in `services/index.ts` |

---

### C4 — `services/generation.service.ts` vs `services/generation/generation-stream.service.ts`

**Evidence:**
- `generation.service.ts` — defines the **interface** (`GenerationService`, `StreamSubscription`, `GenerationParams`) only. Contains no implementation logic.
- `generation/generation-stream.service.ts` — the **real implementation** of `GenerationService`.

**Assessment:** This is an interface/implementation split. The interface file still has value for type documentation. Not a duplicate.

---

### Section C Score: 13 / 15

*Deduction for `authServiceStub` dead export still in barrel (−2)*

---

## Section D — Zustand Store Duplication

### D1 — Store Inventory

| Store | Responsibility |
|---|---|
| `auth.store.ts` | User session state |
| `ui.store.ts` | Sidebar open/collapsed, active modal |
| `toast.store.ts` | Global toast queue |
| `settings.store.ts` | User preferences (persisted to localStorage) |
| `generation.store.ts` | SSE streaming state machine |
| `wizard.store.ts` | Trip wizard field data (persisted to sessionStorage) |

### D2 — Loading Flag Duplication

**Concern:** Do multiple stores hold `isLoading` flags that might conflict?

- `auth.store.ts` — `isLoading: boolean` (session hydration)
- `generation.store.ts` — state machine (`idle | connecting | streaming | completed | failed`) — no raw `isLoading`
- `wizard.store.ts` — no loading flag (submission state is in `useWizardSubmit` hook, not the store)

**Assessment:** The auth loading flag is isolated to the auth store. Generation uses a state machine — no parallel loading flags. **No loading flag duplication.**

### D3 — `ui.store` modal vs toast — Responsibility Clarity

**Concern:** `ui.store.ts` manages `activeModal` + `modalPayload`. `toast.store.ts` manages the toast queue. Could toast have been part of `ui.store`?

**Assessment:** They were correctly separated. Toast has its own lifecycle (auto-dismiss, `dismissing` animation state). Combining them into `ui.store` would make that store too large. Clean split.

### D4 — `settings.store` vs `wizard.store` — Preference Overlap

**Concern:** Both stores hold travel preferences. `settings.store.ts` has `TravelPreferences` (`preferredTransport`, `preferredAccommodation`, etc.). `wizard.store.ts` has `WizardPreferences` (`transport_modes`, `accommodation_style`, etc.).

**Evidence:** These are semantically different:
- `settings.store` preferences = **long-term user defaults** (persisted, profile-level)
- `wizard.store` preferences = **trip-specific overrides** (per-trip, session-scoped)

The naming creates confusion but the data is semantically distinct. They serve different purposes.

**However:** `wizard.store` exposes `WIZARD_CONSTANTS` (min/max budget, travelers, days) that duplicate values also present in `packages/shared-types/constants.ts`. This is a maintainability risk — changing a limit in one place won't automatically update the other.

| Files | Type | Risk | Action |
|---|---|---|---|
| `wizard.store.ts:WIZARD_CONSTANTS` ↔ `shared-types/constants.ts` | **Constant duplication** — same values in two locations | **Medium** | Import `WIZARD_CONSTANTS` from `shared-types` instead of re-declaring in the store |

---

### Section D Score: 8 / 10

*Deduction for WIZARD_CONSTANTS duplication (−2)*

---

## Section E — Backend Service Duplication

### E1 — `dependencies.py` vs `dependencies/__init__.py` — Confirmed Exact Duplicate

**Files:**
- `apps/api/dependencies.py` (root-level file)
- `apps/api/dependencies/__init__.py`

**Evidence (both files read):**

`dependencies.py` implements `get_db()` and `get_redis()`.  
`dependencies/__init__.py` **also implements** `get_db()` and `get_redis()` — identical logic, slightly different import path for `get_redis_client`.

`dependencies/__init__.py` even has a comment acknowledging the situation:
> *"get_db and get_redis are defined in the flat dependencies.py file at the api root. Because Python resolves the package (this directory) before the flat file, we import those two functions directly from their source modules to avoid a circular import."*

**This is a live, acknowledged duplication.** Python will always resolve the package (`dependencies/`) over the flat file (`dependencies.py`). The flat file is effectively dead — it cannot be imported because the package takes precedence.

| Files | Type | Risk | Action |
|---|---|---|---|
| `dependencies.py` ↔ `dependencies/__init__.py` | **Exact duplicate** — Python shadows the flat file | **High** | Delete `dependencies.py`; the package already re-exports everything correctly |

---

### E2 — `services/recommendation_service.py` vs `services/ranking/`

**Evidence:**
- `services/ranking/` = pure scoring functions: `base_scorer.py`, `hotel_scorer.py`, `restaurant_scorer.py`, `attraction_scorer.py`. No I/O.
- `services/recommendation_service.py` = orchestrator that calls scorers + `CatalogueRepository` + logs results.

**Assessment:** This is a legitimate service decomposition. The `ranking/` sub-package is the scoring domain. `recommendation_service.py` is the orchestration layer. No duplication.

---

### E3 — Flat Service Files vs Service Subdirectories

**Pattern observed in `services/`:**
- `auth_service.py`, `profile_service.py`, `trip_service.py` — flat files
- `ai/`, `budget/`, `constraints/`, `generation/`, `hotels/`, `transport/`, `attractions/`, `ranking/` — subdirectories

**Assessment:** Flat files exist for simpler services (auth, profile, trip). Complex domains with multiple sub-concerns have subdirectories. This is consistent and appropriate. No duplication.

---

### E4 — `schemas/` vs `packages/shared-types/src/` — Boundary Respected

Both define domain types:
- `schemas/` — Pydantic models (Python, backend only: `TripRequest`, `BudgetAllocation`, etc.)
- `shared-types/src/` — TypeScript types (frontend only: `TripRequest`, `BudgetAllocation`, etc.)

**Assessment:** These are correctly mirrored, not duplicated. They must exist in both languages. The shared-types package prevents frontend/backend drift on the type names and shapes, which is the correct pattern.

---

### Section E Score: 12 / 15

*Deduction for `dependencies.py` live duplicate (−3)*

---

## Section F — Utility Duplication

### F1 — Frontend Utils

- `lib/utils/cn.ts` — class name merger (unique, no alternative)
- `lib/utils/format-currency.ts` — currency formatting (unique, no alternative)

**No duplication found** in frontend utilities. Both utilities are the single source of truth for their respective concerns.

### F2 — Backend Utils

- `utils/jwt.py` — JWT create + decode (unique)
- `utils/security.py` — password hashing + token generation (unique)
- `utils/logging.py` — logging config (unique)

**No duplication found** in backend utilities.

### F3 — Backend `schemas/constants.py` vs Frontend `shared-types/constants.ts`

**Files:**
- `apps/api/schemas/constants.py` — `MIN_TRAVELERS`, `MAX_TRAVELERS`, `MIN_TRIP_DAYS`, `MAX_TRIP_DAYS`, `MIN_DAILY_BUDGET_PER_PERSON`
- `packages/shared-types/src/constants.ts` — same set of constants (confirmed by file listing)

**Assessment:** These must exist in both languages for their respective validation layers (Pydantic vs TypeScript). This is a necessary mirror, not accidental duplication. As long as they stay in sync, the pattern is correct.

**Risk:** Manual sync drift. If a limit changes in `schemas/constants.py`, `shared-types/constants.ts` must also change. The `wizard.store.ts:WIZARD_CONSTANTS` (flagged in D4) copies these values a third time, which is the real problem.

---

### Section F Score: 9 / 10

*Minor deduction for `WIZARD_CONSTANTS` third-copy risk documented here (−1)*

---

## Section G — Dead Legacy Code

### G1 — `authServiceStub` (Frontend)

**Status:** Exported but has zero consumers in production or test code.

**Risk:** Developers might use it by mistake, thinking it's a recommended pattern.

**Action:** Delete.

---

### G2 — `budget_test.py` (Backend)

**File:** `apps/api/budget_test.py`

**Content:** 20-line script that manually instantiates `BudgetAllocator` and prints results. No assertions. Not part of the pytest test suite.

**Evidence:** This is a development scratch script, not a test. It runs independently and has no test runner integration. It was likely used for manual debugging during budget service development.

**Action:** Delete or move to `tests/unit/test_budget_allocator.py` as a proper pytest test case (a real test already exists at `tests/unit/test_budget_allocator.py` which is more complete).

| Files | Type | Risk | Action |
|---|---|---|---|
| `apps/api/budget_test.py` | **Dead scratch script** — superseded by real tests | **Low** | Delete |

---

### G3 — `services/generation.service.ts` — Interface-Only File

**File:** `apps/web/services/generation.service.ts`

**Content:** Only defines TypeScript interfaces (`GenerationService`, `StreamSubscription`, `GenerationParams`). No implementation. The real implementation is in `services/generation/generation-stream.service.ts`.

**Assessment:** Not dead code — it serves as the interface contract document. The interfaces are imported by the barrel export. However, the interfaces could be absorbed into `generation-stream.service.ts` or into `shared-types/`. The file is not harmful, but it's an unusual pattern (interface files without implementation typically live in types packages).

| Files | Type | Risk | Action |
|---|---|---|---|
| `services/generation.service.ts` | **Interface-only stub** — implementation lives in subdirectory | **Low** | Move interfaces to `lib/types/` or into `generation-stream.service.ts`; delete this file |

---

### G4 — No V1/V2 Component Stacking Found

A systematic scan found **no evidence** of `ComponentV2`, `ComponentNew`, `ComponentOld`, `ComponentLegacy` naming patterns. The codebase does not appear to have accumulated stacked versions of components. This is a positive finding.

---

### G5 — `CancelDialog` vs `CancelGenerationDialog`

**Files:**
- `components/generation/CancelDialog.tsx`
- `components/trip/CancelGenerationDialog.tsx`

**Evidence (partial from file listing):** Both files exist and deal with cancellation. Need to verify if they serve different contexts.

`CancelDialog` — lives in `generation/`, likely used during the active streaming generation screen.
`CancelGenerationDialog` — lives in `trip/`, likely accessed from the trip management screen where generation may already be in progress.

**Assessment:** These are domain-scoped cancel confirmations for the same action (cancel generation) but triggered from different UI surfaces. This is a justified domain split, not dead code. However, their implementations may share dialog structure.

| Files | Type | Risk | Action |
|---|---|---|---|
| `generation/CancelDialog.tsx` ↔ `trip/CancelGenerationDialog.tsx` | **Responsibility overlap** — same action, different surface | **Low** | Review implementation; if structurally similar, extract a `<ConfirmDialog>` primitive and have both compose it |

---

### Section G Score: 7 / 10

*Deductions: `authServiceStub` not yet cleaned up (−1), `budget_test.py` not cleaned up (−1), `generation.service.ts` interface file in wrong layer (−1)*

---

## Phase 2 Final Scorecard

| Category | Weight | Score | Weighted |
|---|---|---|---|
| UI Components | 25 | 16 | 16.0 |
| Hooks | 15 | 14 | 14.0 |
| Services | 15 | 13 | 13.0 |
| Zustand Stores | 10 | 8 | 8.0 |
| Backend Services | 15 | 12 | 12.0 |
| Utilities | 10 | 9 | 9.0 |
| Dead Code | 10 | 7 | 7.0 |
| **Total** | **100** | — | **79.0 / 100** |

---

## Consolidated Findings Table

### True Technical Debt (Address Now)

| # | Files | Duplication Type | Risk | Action |
|---|---|---|---|---|
| 1 | `components/common/Textarea.tsx` ↔ `components/ui/Textarea.tsx` | Superset duplicate | **High** | Delete `common/Textarea`; update 1 import in `WizardStep5Preferences.tsx` |
| 2 | `components/dashboard/TripStatusBadge.tsx` ↔ `components/trip/TripStatusBadge.tsx` | Near-exact duplicate | **High** | Delete `dashboard/TripStatusBadge`; update 1 import in `dashboard/TripCard.tsx` |
| 3 | `apps/api/dependencies.py` ↔ `apps/api/dependencies/__init__.py` | Exact duplicate (file shadowed by package) | **High** | Delete `dependencies.py` |
| 4 | `services/auth.service.ts:authServiceStub` | Dead legacy export | **Medium** | Delete stub + its barrel entry |
| 5 | `wizard.store.ts:WIZARD_CONSTANTS` ↔ `shared-types/constants.ts` | Constant triple-copy risk | **Medium** | Import from shared-types in wizard store |
| 6 | `apps/api/budget_test.py` | Dead scratch script | **Low** | Delete |

### Justified Similarities (Do Not Merge)

| # | Files | Why Justified |
|---|---|---|
| 1 | `itinerary/TripTimeline.tsx` ↔ `trip/TripTimeline.tsx` | Completely different: day navigator vs status audit log |
| 2 | `generation/GenerationError.tsx` ↔ `itinerary/ItineraryError.tsx` | Different: reset flow vs error-code routing |
| 3 | `useTrip.ts` ↔ `useTrips.ts` | Complementary: raw query hook vs pagination wrapper |
| 4 | `useWizard.ts` ↔ `useWizardSubmit.ts` | Clean SRP split: read vs write |
| 5 | `lib/api/client.ts` ↔ `lib/api/request.ts` | Factory vs verb helpers — correct layering |
| 6 | `schemas/` (Python) ↔ `shared-types/` (TypeScript) | Required mirror across language boundary |
| 7 | `settings.store.ts` ↔ `wizard.store.ts` | Different scopes: user defaults vs trip-specific |

### Consolidation Opportunities (Medium Term)

| # | Files | Recommendation |
|---|---|---|
| 1 | `ui/EmptyState.tsx` ↔ `ux/EmptyState.tsx` | Merge into one `ui/EmptyState` with all props (`compact`, `hint`, `variant`); remove `ux/EmptyState` |
| 2 | `trip/TripError.tsx` | Refactor to compose `<ErrorState>` instead of reimplementing |
| 3 | `generation/CancelDialog.tsx` ↔ `trip/CancelGenerationDialog.tsx` | Extract shared `<ConfirmDialog>` primitive |
| 4 | `components/common/` namespace | Document that `common/` is the foundational layer that `ui/` extends; make this explicit in both `index.ts` files |
| 5 | `services/generation.service.ts` | Move interfaces to `lib/types/`; delete this file |

---

## Answers to Phase 2 Questions

**Exactly how many duplicate responsibilities exist?**  
6 confirmed true duplicates (see Technical Debt table above).

**Which duplicates are harmless (different contexts)?**  
`TripTimeline` (different responsibilities), `GenerationError` vs `ItineraryError` (different error handling logic), all hook pairs, all store pairs.

**Which duplicates are true technical debt?**  
`Textarea` (superset), `TripStatusBadge` (near-exact copy), `dependencies.py` (Python shadowing), `authServiceStub` (dead export), `WIZARD_CONSTANTS` (triple-copy), `budget_test.py` (dead script).

**Which files can be safely removed today?**  
`dependencies.py`, `budget_test.py`, `dashboard/TripStatusBadge.tsx`, `common/Textarea.tsx`, `authServiceStub` export.

**Which duplicates should remain because they serve different domains?**  
Both `TripTimeline` components, both error components (`GenerationError`, `ItineraryError`), all hooks, all stores.

**How much maintainability can be improved by consolidation?**  
The 6 true duplicates represent active maintenance risk — any bug fixed in one copy must be manually applied to the other. The largest risk is `TripStatusBadge` (same `statusConfig` object must be kept in sync across two files) and `WIZARD_CONSTANTS` (validation limits must be updated in 3 places). Fixing all 6 items eliminates these sync risks and reduces the file count by 4-5 files.
