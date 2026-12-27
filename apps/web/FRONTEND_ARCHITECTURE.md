# VoyageAI Frontend Architecture

> **Phase 9A** — Established June 2026. **COMPLETE** — All acceptance criteria met.
> All future phases must follow this document. Updates require team review.

---

## Stack

| Concern | Technology | Version |
|---|---|---|
| Framework | Next.js (App Router) | 15.x |
| UI Library | React | 19.x |
| Language | TypeScript (strict) | 5.x |
| Styling | TailwindCSS | 3.x |
| Server state | TanStack Query | 5.x |
| Client state | Zustand | 5.x |
| HTTP client | Axios | 1.x |
| Testing | Vitest + Testing Library | 2.x |
| Shared types | `@travel-planner/shared-types` | workspace |

---

## Folder Structure

```
apps/web/
│
├── app/                          # Next.js App Router
│   ├── (app)/                    # Authenticated route group
│   │   ├── layout.tsx            # App shell (navbar, sidebar in 9C)
│   │   └── dashboard/page.tsx
│   ├── (auth)/                   # Public auth route group
│   │   └── login/page.tsx
│   ├── layout.tsx                # Root layout (fonts, providers)
│   └── page.tsx                  # Landing page
│
├── assets/                       # Static build-time assets
│
├── components/
│   ├── common/                   # Reusable primitives (Alert, Card, Input, Spinner)
│   ├── error/                    # ErrorBoundary, ErrorFallback
│   ├── providers/                # QueryClientProvider, AuthProvider
│   └── ui/                       # Branded UI (Button, …)
│
├── config/
│   ├── env.ts                    # Environment variables + feature flags
│   ├── query.ts                  # TanStack Query defaults
│   └── index.ts
│
├── hooks/
│   ├── useApi.ts                 # useApiQuery / useApiMutation wrappers
│   ├── useAuth.ts                # Auth state reader
│   ├── useTrip.ts                # Trip data hooks + query keys
│   ├── useGeneration.ts          # SSE generation state machine
│   └── index.ts
│
├── lib/
│   ├── api/
│   │   ├── client.ts             # Axios instance (base URL, interceptors)
│   │   ├── errors.ts             # ApiError class + normalizeApiError()
│   │   ├── request.ts            # apiGet / apiPost / apiPatch / apiDelete
│   │   └── index.ts
│   ├── types/
│   │   └── index.ts              # Re-exports shared-types + ApiResponse, Pagination, RouteMeta…
│   └── utils/
│       └── cn.ts                 # Tailwind className merger
│
├── routes/
│   ├── paths.ts                  # ROUTES constants + path builder functions
│   ├── meta.ts                   # RouteMeta interface + ROUTE_META map
│   └── index.ts
│
├── services/
│   ├── auth.service.ts           # AuthService interface + stub
│   ├── trip.service.ts           # TripService interface
│   ├── generation.service.ts     # GenerationService interface (SSE design)
│   └── index.ts
│
├── store/
│   ├── auth.store.ts             # Zustand: user, isAuthenticated, isLoading
│   ├── ui.store.ts               # Zustand: sidebarOpen, activeModal
│   └── index.ts
│
└── tests/
    ├── setup.ts                  # Vitest global setup (jest-dom, next/nav mock)
    ├── sanity.test.ts            # Build smoke tests
    ├── components/
    │   └── primitives.test.tsx   # Alert, Card, Input, Spinner
    ├── hooks/
    │   └── useGeneration.test.tsx # Generation state machine
    └── services/
        ├── api-errors.test.ts   # Error normalization + HTTP status mapping
        ├── routes.test.ts       # Route constants + path builders
        └── stores.test.ts       # Zustand auth + UI store transitions
```

---

## Architectural Principles

### 1 — Pages orchestrate, services execute

Page components (`app/**/page.tsx`) are thin orchestrators. They:
- Call hooks to get data
- Pass data to presentational components
- Handle routing

**Business logic lives in services and hooks only.**

### 2 — Backend contracts are source of truth

All TypeScript types mirror Python Pydantic schemas exactly.
Types are defined in `packages/shared-types/` and consumed via `@/lib/types`.
Do not create frontend-only API contracts.

### 3 — All API calls pass through the API layer

```
Component → Hook → apiGet/apiPost → apiClient → FastAPI
                                  ↓
                            normalizeApiError
                                  ↓
                              ApiError
```

No component calls `fetch()` or `axios` directly.
No service calls `apiClient` directly — use `apiGet` / `apiPost` wrappers.

### 4 — Auth is injectable

The `AuthProvider` accepts an `authService` prop. Tests inject stubs.
The hook `useAuth()` reads Zustand state — never the context directly.

### 5 — Streaming is designed in, not bolted on

The `useGeneration` hook implements a complete state machine via `useReducer`.
The `GenerationService` interface defines the SSE contract.
Phase 9H wires the `EventSource` without changing any hook shape.

---

## State Management

### Decision

| State type | Solution | Rationale |
|---|---|---|
| Server / async data | **TanStack Query** | Handles caching, revalidation, background refetch |
| Auth + UI global | **Zustand** | Minimal boilerplate, no context overhead, SSR-safe |
| Form state | **react-hook-form** (Phase 9C) | Uncontrolled forms, great TS support |
| SSE stream state | **`useReducer`** in `useGeneration` | Local to the component, no global sharing needed |

### What goes where

```
TanStack Query     → trips list, trip detail, itinerary, cities, transport
Zustand auth store → user profile, isAuthenticated, isLoading
Zustand UI store   → sidebarOpen, activeModal, modalPayload
useReducer (local) → SSE generation chunks, progress, state machine
Component state    → form field focus, dropdown open/close
```

### Rules

1. **Never** put server data in Zustand.
2. **Never** put UI state in TanStack Query.
3. **Never** share `useGeneration` state globally — it belongs to one page.

---

## API Layer

### Request flow

```typescript
// Feature code:
import { apiGet } from "@/lib/api";
const trip = await apiGet<TripResponse>("/trips/abc");

// Internals:
// apiGet → apiClient.request() → AxiosResponse<T>
//        → error? normalizeApiError(err) → throw ApiError
//        → success? return response.data
```

### Error handling

All API errors are `ApiError` instances with:
- `code: ApiErrorCode` — for switch statements in UI
- `status: number` — HTTP status (0 = network error)
- `detail` — raw backend ErrorResponse.detail (field errors for 422)
- `getFieldErrors()` — `{ fieldName: "error message" }` map for forms
- `hasFieldErrors` — true when 422 with structured detail

```typescript
try {
  await createTrip(data);
} catch (err) {
  if (isApiError(err)) {
    switch (err.code) {
      case "conflict":     // trip already generating
      case "validation":   // show err.getFieldErrors() on the form
      case "unauthorized": // redirect to login
    }
  }
}
```

### Auth token injection

`lib/api/client.ts` has a stubbed request interceptor.
Phase 9B fills in:
```typescript
// Uncomment in client.ts:
const token = getAccessToken();
if (token) config.headers.Authorization = `Bearer ${token}`;
```

---

## Routing

### Route constants

```typescript
import { ROUTES, buildTripPath } from "@/routes";

router.push(ROUTES.DASHBOARD);
router.push(buildTripPath(trip.id));
```

Never hardcode `/dashboard`, `/trips/123`, etc. in components.

### Route groups (Next.js App Router)

| Group | URL prefix | Layout | Auth required |
|---|---|---|---|
| `(auth)` | /login, /register | PublicLayout | No |
| `(app)` | /dashboard, /plan, /profile, /trips/* | AppLayout | Yes (Phase 9B middleware) |

### Auth guard

Phase 9B creates `middleware.ts` at the root of `apps/web/`.
It reads `ROUTE_META[pathname].requiresAuth` and redirects to `/login` when no session exists.

---

## Provider System

```
<QueryClientProvider>       ← TanStack Query (server state)
  <AuthProvider>            ← Auth context + service injection
    <App />
    {/* Phase 9C: <Toaster /> */}
  </AuthProvider>
</QueryClientProvider>
```

### Injecting services for tests

```tsx
render(
  <QueryClientProvider client={testClient}>
    <AuthProvider authService={mockAuthService}>
      <ComponentUnderTest />
    </AuthProvider>
  </QueryClientProvider>
);
```

---

## Streaming Architecture (Phase 9H Preview)

```
useGeneration(tripId)
  │
  ├── dispatch({ type: "START" })
  │
  ├── GenerationService.startGeneration({ tripId })
  │   └── POST /api/v1/trips/{id}/generate
  │
  ├── GenerationService.subscribeToStream(tripId)
  │   └── new EventSource("/api/v1/trips/{id}/generate")
  │       ├── onmessage → parse chunk → dispatch({ type: "CHUNK", chunk })
  │       ├── onerror  → dispatch({ type: "FAIL", message })
  │       └── [DoneChunk] → dispatch({ type: "DONE", done })
  │
  └── Cleanup: eventSource.close() on component unmount
```

### SSE chunk handling

```typescript
const { state, chunks, progress, start, cancel } = useGeneration(tripId);

switch (state) {
  case "streaming":  // show progress bar + chunks
  case "completed":  // navigate to itinerary
  case "failed":     // show error + retry button
}
```

---

## Testing

### Setup

- **Runner**: Vitest 2.x with jsdom environment
- **Matchers**: `@testing-library/jest-dom` (via `tests/setup.ts`)
- **Mocks**: `next/navigation` mocked globally in `tests/setup.ts`

### Test location convention

```
tests/
├── setup.ts        # Global test setup (jest-dom, navigation mocks)
├── sanity.test.ts  # Build smoke tests
├── components/     # Component rendering + interaction tests
├── hooks/          # Hook logic tests (via renderHook)
└── services/       # Pure utility, service, store, and route tests
```

### Key conventions

1. Always use `renderHook` from `@testing-library/react` for hooks.
2. Reset Zustand stores in `beforeEach` with `store.setState({})` — never rely on singleton state.
3. Mock services (not stores) when testing hooks.
4. Component tests use `screen.getBy*` with accessible queries (role, label, text).

### Running tests

```bash
npm run test                 # Run all tests once
npm run test:watch           # Watch mode
npm run test:coverage        # Coverage report
npm run type-check           # TypeScript strict check
```

---

## Feature Flag Usage

```typescript
import { FEATURES } from "@/config";

if (FEATURES.streamingGeneration) {
  return <GenerationViewer />;
}
```

Phase 9C+: Replace boolean literals with remote flag evaluation.

---

## Phase Roadmap

| Phase | Scope |
|---|---|
| **9A** ✅ | Foundation: API layer, routes, services, stores, hooks, error boundaries |
| **9B** | Auth: login, register, JWT refresh, middleware guard, `useAuth` fully wired |
| **9C** | Design system: theme, typography, Toast, form components, wizard skeleton |
| **9D** | Dashboard + Trip CRUD: `TripService` implementation, trip list/detail pages |
| **9E** | Trip Wizard: multi-step form with validation, preference builder |
| **9F** | Budget + Transport UI: allocation display, transport selection |
| **9G** | Profile: user settings, preferences, account management |
| **9H** | Streaming: `GenerationService` implementation, live itinerary viewer |
| **9I** | Polish: animations, skeleton loaders, PWA, performance audit |
