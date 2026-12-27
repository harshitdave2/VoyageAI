# Phase 9M-G — Edge-Case Validation & Reliability Report

> **Methodology:** Static code-path analysis across all production source files.
> No source code modifications were made during this phase.
> **Date:** 2026-07-22

---

## 1. Test Matrix

### Section 1 — Browser Lifecycle Validation

| Test | Scenario | Verdict | Evidence |
|---|---|---|---|
| 1.1 | Browser refresh during generation — trip preserved? | ✅ PASS | Trip is a DB row; unaffected by client reload |
| 1.2 | Browser refresh during generation — SSE reconnects? | ✅ PASS | Generate page mounts → `useEffect` calls `reset()` then `start()` unconditionally |
| 1.3 | Browser refresh during generation — duplicate generation? | ⚠️ CONCERN | See Issue #1 — trip may be FAILED/GENERATING on reload, generate page retries POST causing 409 |
| 1.4 | Browser refresh during generation — loading restored? | ✅ PASS | `state === "idle" \| "starting"` renders `<GenerationSkeleton />` |
| 1.5 | Browser refresh during generation — user redirected? | ✅ PASS | Middleware cookie gate; AuthProvider hydration redirect (P2) |
| 1.6 | Close browser mid-generation — orphan backend job? | ✅ PASS | `GeneratorExit` caught in orchestrator → `mark_failed()` + DB commit |
| 1.7 | Close browser mid-generation — trip stuck GENERATING? | ✅ PASS | GeneratorExit handler explicitly calls `mark_failed` and commits |
| 1.8 | Close tab + open again — duplicate generation? | ⚠️ CONCERN | See Issue #1 — reopening the same `/trips/{id}/generate` URL auto-starts, but trip is FAILED not PENDING → 409 Conflict error shown to user |
| 1.9 | Navigate to dashboard then back to generate page | ✅ PASS | `hasMounted` ref prevents stale-state redirect; `reset()` + `start()` fires fresh |
| 1.10 | Navigate away — SSE stream closed? | ✅ PASS | `useEffect` cleanup in `useGeneration` calls `subscription.cancel()` on unmount |

### Section 2 — Authentication Stress

| Test | Scenario | Verdict | Evidence |
|---|---|---|---|
| 2.1 | Fresh login → trip creation | ✅ PASS | Access token in memory; POST /trips sends Bearer header |
| 2.2 | Refreshed login → trip creation | ✅ PASS | Interceptor silently refreshes; P1 fix prevents 422 on retry |
| 2.3 | Near-expired token → generation | ✅ PASS | Interceptor refresh fires; token rotated before SSE fetch |
| 2.4 | Expired token → generation | ✅ PASS | SSE fetch uses `tokenStorage.getAccessToken()` directly; if null, 401 → no stream opened |
| 2.5 | Fresh login → profile | ✅ PASS | `/profile` page reads `useAuth().user` which is already hydrated |
| 2.6 | Refreshed login → dashboard | ✅ PASS | React Query stale time 60s; trips refetch in background |
| 2.7 | Near-expired token → profile save | ✅ PASS | PUT /profile would 401 → interceptor refresh → P1 fix prevents 422 |
| 2.8 | Expired token → logout | ✅ PASS | Logout swallows network errors; clearUser() fires regardless |

### Section 3 — Network Failure Validation

| Test | Scenario | Verdict | Evidence |
|---|---|---|---|
| 3.1 | Offline → submit trip | ✅ PASS | `normalizeApiError` catches Axios network error → `code: "network_error"` → `useWizardSubmit` sets "Network error. Please check your connection." |
| 3.2 | Disconnect internet mid-generation | ✅ PASS | `reader.read()` rejects → caught in `_streamFetch` outer catch → `subscription._emitError(networkError)` → `recordFailure()` → `state === "failed"` → `<GenerationError>` rendered |
| 3.3 | Reconnect after SSE disconnect | ⚠️ CONCERN | See Issue #2 — no automatic reconnect; user must press "Retry" which re-starts generation, but trip is now FAILED so backend returns 409 |
| 3.4 | Slow 3G — login | ✅ PASS | 30s Axios timeout; spinner rendered while `submitting === true` |
| 3.5 | Slow 3G — dashboard load | ✅ PASS | Skeleton shown while `isLoading === true` in trip list hooks |
| 3.6 | Slow 3G — generation | ✅ PASS | 30s connection timeout + 60s idle timeout; `<GenerationSkeleton>` shown |
| 3.7 | Request timeout (30s) | ✅ PASS | Axios `ECONNABORTED`/`ETIMEDOUT` → normalized to `code: "timeout"` |
| 3.8 | SSE idle timeout (60s between chunks) | ✅ PASS | `STREAM_IDLE_TIMEOUT_MS = 60_000`; AbortController fires → `AbortError` → `applyEvent("CANCEL")` |

### Section 4 — Input Validation

| Test | Input | Client Validates | Backend Validates | Verdict |
|---|---|---|---|---|
| 4.1 | Empty destination | ✅ `!wizard.destination_city.trim()` | ✅ `min_length=2` | ✅ PASS |
| 4.2 | Spaces only destination | ✅ `.trim()` → empty check | ✅ `normalise_city_name` strips + min_length | ✅ PASS |
| 4.3 | 500 char city name | ⚠️ No client max-length check | ✅ `max_length=100` → 422 | ⚠️ CONCERN (Issue #3) |
| 4.4 | Emoji-only city name | ⚠️ Passes client (non-empty) | ✅ After `.strip().title()`, Pydantic passes | ❌ FAIL — emoji city accepted (Issue #4) |
| 4.5 | SQL injection string | ✅ PASS (treated as string, parameterized queries) | ✅ SQLAlchemy ORM prevents injection | ✅ PASS |
| 4.6 | HTML tags in city | ✅ PASS (no HTML rendering of city names) | ✅ Backend stores as text | ✅ PASS |
| 4.7 | Return date before departure | ✅ `new Date(return_date) <= new Date(dep)` | ✅ `model_validator` checks same | ✅ PASS |
| 4.8 | Same day departure/return | ✅ `<= departure` check catches same day | ✅ `return_date <= departure_date` raises | ✅ PASS |
| 4.9 | Past departure date | ✅ `dep < today` check | ✅ `departure_date < today` raises | ✅ PASS |
| 4.10 | 1-year trip (365 days) | ✅ `num_days > 30` check | ✅ `MAX_TRIP_DAYS=30` enforced | ✅ PASS |
| 4.11 | Zero budget | ✅ `total_budget <= 0` check | ✅ `PositiveMoney` field + min budget check | ✅ PASS |
| 4.12 | Negative budget | ✅ `total_budget <= 0` check | ✅ `PositiveMoney` (Decimal validator) | ✅ PASS |
| 4.13 | Very high budget (₹2 crore) | ⚠️ No client ceiling check | ✅ `MAX_TOTAL_BUDGET=₹1cr` → 422 | ⚠️ CONCERN (Issue #3) |
| 4.14 | Budget as text | N/A (number input type) | ✅ Pydantic rejects non-numeric | ✅ PASS |
| 4.15 | Decimal budget | ✅ `toString()` converts | ✅ `Decimal` field accepts decimals | ✅ PASS |
| 4.16 | Zero travelers | ✅ `num_travelers < MIN_TRAVELERS (1)` | ✅ `ge=MIN_TRAVELERS` | ✅ PASS |
| 4.17 | Negative travelers | ✅ Same check | ✅ Same | ✅ PASS |
| 4.18 | 1000 travelers | ✅ `num_travelers > 12` | ✅ `le=MAX_TRAVELERS (12)` | ✅ PASS |
| 4.19 | mobility_notes > 500 chars | ✅ Length check in `validateWizardState` | ✅ Backend `TravelerPreferences` field limits | ✅ PASS |
| 4.20 | Contradictory dietary (vegan + non-veg) | ✅ INCOMPATIBLE_PAIRS check on client | ✅ Backend `preferences.py` cross-validator | ✅ PASS |

### Section 5 — Duplicate Submission

| Test | Scenario | Verdict | Evidence |
|---|---|---|---|
| 5.1 | Double-click submit button | ✅ PASS | `isSubmitting === true` after first click; button has `disabled={isDisabled}` |
| 5.2 | Triple-click submit | ✅ PASS | Same disabled guard |
| 5.3 | Rapid Enter key on form | ✅ PASS | Button disabled prevents second `handleSubmit` |
| 5.4 | Second trip creation during navigation | ✅ PASS | `wizard.setCreatedTripId()` stores the created ID; navigation fires before second submit possible |
| 5.5 | Second POST /generate while first in flight | ✅ PASS | Backend SELECT FOR UPDATE + status check `!= PENDING` → 409 Conflict |
| 5.6 | Client-side race: start() called twice | ✅ PASS | `start()` calls `this._abortTrip(tripId)` first, then opens new stream |
| 5.7 | Retry during generation | ✅ PASS | `handleRetry` calls `reset()` + `start()`; `reset()` aborts stream first |

### Section 6 — Concurrent Tabs

| Test | Scenario | Verdict | Evidence |
|---|---|---|---|
| 6.1 | Two tabs create trips simultaneously | ✅ PASS | Independent React Query mutation instances; separate network requests |
| 6.2 | Tab A logs out → Tab B | ✅ PASS (P3 fix) | BroadcastChannel propagates `logout` → Tab B's session_expired handler fires |
| 6.3 | Tab A and Tab B generate for same trip_id | ✅ PASS | Backend SELECT FOR UPDATE returns 409 for second tab |
| 6.4 | Both tabs refresh token simultaneously | ✅ PASS | Each tab has its own refresh token (issued separately per tab's hydration); not shared |
| 6.5 | Edit profile in Tab A; Tab B has stale data | ⚠️ CONCERN | React Query stale time 60s on profile; Tab B may show stale user data up to 60s (Issue #5) |

### Section 7 — Long-Running Operations

| Test | Trip Length | Analysis | Verdict |
|---|---|---|---|
| 7.1 | 1-day trip | Steps: 10+1=11; SSE stream brief | ✅ PASS |
| 7.2 | 7-day trip | Steps: 10+7=17; 7 DayChunks emitted | ✅ PASS |
| 7.3 | 14-day trip | Steps: 10+14=24; 14 DayChunks | ✅ PASS |
| 7.4 | 30-day trip | Steps: 10+30=40; 30 DayChunks | ⚠️ CONCERN — 30 DayChunks × N activities per day: `events` array grows proportionally; all stored in Zustand state. For 30 days with ~8 activities each, ~240+ chunks in React state. Each chunk causes a store update → re-render. No pagination or virtualization of the events array (Issue #6) |
| 7.5 | SSE idle timeout during long generation | ⚠️ CONCERN | If AI model takes >60s between chunks (e.g., slow day generation), idle timeout fires and aborts stream. 60s is tight for a complex 30-day trip (Issue #7) |

### Section 8 — Error Recovery

| Test | Failure | Verdict | Evidence |
|---|---|---|---|
| 8.1 | Backend restart mid-generation | ✅ PASS | `fetch()` stream closes → reader.read() resolves `{done:true}` or rejects → `recordFailure()` → GenerationError shown |
| 8.2 | Redis unavailable | ✅ PASS | Cache miss falls back to DB (cache client has error handling); generation doesn't require Redis |
| 8.3 | OpenAI timeout | ✅ PASS | `LLMTimeoutError` → orchestrator catches → `ErrorChunk` emitted with `code: "llm_timeout"` → `recordFailure()` |
| 8.4 | DB unavailable | ✅ PASS | SQLAlchemy raises → orchestrator catches → `ErrorChunk` + `mark_failed()` attempt → commit fails → rollback |
| 8.5 | Invalid LLM JSON response | ✅ PASS | `LLMValidationError` raised in service → orchestrator catches → `ErrorChunk` |
| 8.6 | SSE interrupted mid-stream | ✅ PASS | AbortController or `reader.read()` rejection → `_emitError` → `state="failed"` or `"cancelled"` |
| 8.7 | Retry after failure (FAILED trip) | ❌ FAIL | See Issue #1 — `handleRetry()` calls `start()` which calls `subscribeToStream(tripId)` → POST /generate → 409 because trip is in FAILED status |

### Section 9 — Performance (Static Analysis)

| Operation | Expected Latency | Bottleneck |
|---|---|---|
| Login | 150–400ms | bcrypt verify (work factor 12) + DB lookup + JWT sign |
| Refresh | 50–150ms | DB hash lookup + JWT sign + cookie write |
| Logout | 30–100ms | DB update (SET is_revoked=True) |
| Dashboard initial load | 200–600ms | Auth hydration (refresh + me) + trips list query |
| Dashboard reload | 100–300ms | Auth hydration only (trips cached ≤60s) |
| Trip create | 100–300ms | DB insert + response |
| Generation start (1-day) | 2–10s | MockLLMProvider: near-instant; real OpenAI: 3–10s per AI call |
| Generation start (30-day) | 30–120s | Three AI calls + 30 DayChunks streaming |
| Profile load | 50–150ms | DB select via `/auth/me` |
| Profile save | 100–250ms | DB upsert |

**P95 concerns:**
- bcrypt at work factor 12 takes ~200–300ms CPU per login on low-powered servers
- OpenAI API latency variance is high (1s–30s per call in practice)
- DB connection pool exhaustion under load not tested

### Section 10 — UX Review

| Aspect | Area | Verdict | Evidence |
|---|---|---|---|
| 10.1 | Loading — skeletons | ✅ PASS | `<ProfileSkeleton>`, `<GenerationSkeleton>`, `<TripList>` skeleton rows all present |
| 10.2 | Loading — spinners | ✅ PASS | `<Spinner>` in login button, wizard submit button |
| 10.3 | Errors — friendly messages | ✅ PASS | `resolveErrorMessage()` in login page; `useWizardSubmit` maps errors; `<GenerationError>` |
| 10.4 | Errors — actionable | ✅ PASS | Retry buttons on generation error; "Go to dashboard" fallback |
| 10.5 | Error — 409 conflict after retry | ❌ FAIL | User sees "Trip is not in a state that allows generation" (backend message) without guidance (Issue #1) |
| 10.6 | Navigation — predictable | ✅ PASS | `returnUrl` preserved across login; dashboard → generate → itinerary flow clear |
| 10.7 | Recovery — automatic | ⚠️ PARTIAL | Session refresh is automatic; SSE reconnect is NOT automatic (user presses Retry) |
| 10.8 | Recovery — manual | ✅ PASS | Retry button on GenerationError triggers `reset()` + `start()` |
| 10.9 | Accessibility — keyboard | ✅ PASS | All buttons have `type="button"`, forms have `noValidate` + `aria-label`; cancel dialog has accessible markup |
| 10.10 | Accessibility — focus | ✅ PASS | `focus-visible:outline-brand-400` pattern consistently used |
| 10.11 | Accessibility — screen reader | ✅ PASS | `aria-live="polite"` on generation section; `aria-label` on major landmarks |

### Section 11 — Security Regression

| Check | Verdict | Evidence |
|---|---|---|
| 11.1 | No access token in localStorage | ✅ PASS | `token-storage.ts`: `let _accessToken: string | null = null` — module-level variable only |
| 11.2 | No access token in sessionStorage | ✅ PASS | No `sessionStorage` API in auth stack |
| 11.3 | No access token in cookies | ✅ PASS | Only `refresh_token` cookie is set (by backend) |
| 11.4 | Refresh cookie httpOnly | ✅ PASS | `httponly=True` in `_set_refresh_cookie()` |
| 11.5 | Refresh cookie SameSite=strict | ✅ PASS | `samesite="strict"` |
| 11.6 | Token rotation intact | ✅ PASS | `revoke(existing)` + `create(new)` in same transaction |
| 11.7 | Authorization header correct | ✅ PASS | Request interceptor: `Bearer ${token}` only when `token !== null` |
| 11.8 | BroadcastChannel no secrets | ✅ PASS | `AuthEvent` only carries `type`, `userId?`, `reason?` — no token fields exist |
| 11.9 | No sensitive data in console | ❌ FAIL | See Issue #8 — `console.log("[10] Opening SSE stream", { authorization: token ? \`Bearer ${token}\` : null })` logs the Bearer token in plaintext |
| 11.10 | SHA-256 hash storage (no plaintext) | ✅ PASS | `generate_token_hash()` in token_repository.py |
| 11.11 | Access token not sent to /auth/refresh | ✅ PASS | `authService.refresh()` sends empty body `{}`; cookie only |
| 11.12 | JWT algorithm confusion prevention | ✅ PASS | `algorithms=["HS256"]` allowlist in `decode_access_token()` |

### Section 12 — Phase 9M-F2 Regression Verification

| Fix | Check | Verdict | Evidence |
|---|---|---|---|
| P1 — 422 silent refresh retry | `typeof originalRequest.data === "string"` guard in two interceptor paths | ✅ INTACT | Verified `client.ts:158` and `client.ts:192` |
| P1 — FormData not affected | `typeof FormData !== "string"` — guard skips | ✅ INTACT | Type check is correct |
| P2 — Hydration redirect | `queryClient.clear()` + `router.push(loginUrl)` in outer catch | ✅ INTACT | `AuthProvider.tsx:161-171` |
| P2 — Public routes not redirected | `isProtectedPath` false for `/login`, `/register`, `/` | ✅ INTACT | `ROUTE_META["/login"].requiresAuth = false` |
| P3 — BroadcastChannel | Logout emits → `_broadcastToOtherTabs` → other tabs receive | ✅ INTACT | `auth-events.ts:171` |
| P3 — No token in broadcast | `AuthEvent` interface has no token field | ✅ INTACT | Verified interface definition |
| P3 — SSR safe | `typeof window === "undefined"` guard | ✅ INTACT | `auth-events.ts:103` |
| P4 — Prefix protection | `resolveRouteMeta` checks `PROTECTED_PREFIXES` | ✅ INTACT | `middleware.ts:78-83` |
| P4 — Existing /trips/* still protected | `/trips` in `PROTECTED_PREFIXES` array | ✅ INTACT | First element |

---

## 2. Issues Found

---

### Issue #1 — Retry After Disconnect Causes 409 Conflict

**Severity: HIGH**

**Description:**
When a user's browser disconnects mid-generation (refresh, network drop, tab close+reopen), the backend's `GeneratorExit` handler marks the trip as `FAILED`. When the user returns to `/trips/{id}/generate`, the page auto-starts generation via `useEffect → reset() → start()`. This calls `POST /generate` with the trip in `FAILED` status. The backend check requires `status === PENDING`, so it returns **409 Conflict** with the message "Trip is not in a state that allows generation." The `<GenerationError>` component shows this technical message with a Retry button — but pressing Retry triggers the same 409 again. The user is permanently locked out of generating this trip unless they navigate away.

**Files involved:**
- [`generate.py:122-127`](file:///c:/New%20folder/files/Travel%20Planner/apps/api/api/v1/generate.py#L122-L127) — PENDING-only guard
- [`generate/page.tsx:131-135`](file:///c:/New%20folder/files/Travel%20Planner/apps/web/app/(app)/trips/%5BtripId%5D/generate/page.tsx#L131-L135) — unconditional auto-start on mount
- [`orchestrator.py:289-304`](file:///c:/New%20folder/files/Travel%20Planner/apps/api/services/generation/orchestrator.py#L289-L304) — marks FAILED on disconnect

**Root cause:** There is no mechanism to re-set a FAILED trip back to PENDING to allow re-generation. The backend design requires PENDING status as a prerequisite for generation; once a trip is FAILED, it can only be regenerated if a backend endpoint resets its status.

**Recommended fix:** Add a `PATCH /api/v1/trips/{id}/reset` endpoint (or repurpose `PUT /trips/{id}`) that sets `status = PENDING` for FAILED trips. The generate page, on receiving a 409, should offer "Reset and try again" which calls this endpoint then retries. Alternatively, add a backend option to `/generate` that resets FAILED trips in the same locked transaction.

---

### Issue #2 — No Automatic SSE Reconnect After Network Drop

**Severity: MEDIUM**

**Description:**
After a transient network disconnect during generation (e.g., WiFi switch), the SSE fetch stream terminates and the UI transitions to `state === "failed"`. The user must manually press "Retry." However, Retry triggers a new `POST /generate` — which the backend rejects with 409 because the trip is now `FAILED`. There is no automatic reconnect or recovery path.

**Files involved:**
- [`generation-stream.service.ts:396-401`](file:///c:/New%20folder/files/Travel%20Planner/apps/web/services/generation/generation-stream.service.ts#L396-L401) — network error emitted, no retry
- [`useGeneration.ts:160-172`](file:///c:/New%20folder/files/Travel%20Planner/apps/web/hooks/useGeneration.ts#L160-L172) — error handler dispatches `recordFailure`, no reconnect

**Root cause:** The `_streamFetch` method has no reconnect loop. This is by design for the current phase but becomes a UX problem given Issue #1.

**Recommended fix:** Implement exponential back-off reconnect within `_streamFetch` (up to 3 attempts) before transitioning to `failed` state. This would handle transient drops without requiring the backend to reset trip status.

---

### Issue #3 — Missing Client-Side Ceiling Validation for Budget and City Length

**Severity: LOW**

**Description:**
The client-side wizard validator (`validateWizardState`) does not enforce:
- `origin_city` / `destination_city` max length (backend: `max_length=100`)
- `total_budget` ceiling (backend: `MAX_TOTAL_BUDGET = ₹1 crore`)

A user who types a 200-character city name or a ₹20 crore budget will pass client validation, reach the backend, receive a 422, and see a generic field error rather than inline feedback at the wizard step.

**Files involved:**
- [`useWizardSubmit.ts:96-110`](file:///c:/New%20folder/files/Travel Planner/apps/web/hooks/useWizardSubmit.ts#L96-L110) — Step 0 validation
- [`useWizardSubmit.ts:139-148`](file:///c:/New%20folder/files/Travel Planner/apps/web/hooks/useWizardSubmit.ts#L139-L148) — Budget validation

**Root cause:** Constants were not mirrored exhaustively between backend and frontend wizard validator.

**Recommended fix:** Add `max_length: 100` check for city fields and `total_budget > WIZARD_CONSTANTS.MAX_TOTAL_BUDGET` check using the already-defined `WIZARD_CONSTANTS` object.

---

### Issue #4 — Emoji-Only City Name Accepted

**Severity: LOW**

**Description:**
A city name consisting solely of emoji (e.g., "🏔️🌊") passes both client validation (non-empty after trim) and backend validation (backend `normalise_city_name` strips whitespace; Pydantic only checks `min_length=2`). The city is stored and used in LLM prompts, producing nonsense itineraries.

**Files involved:**
- [`useWizardSubmit.ts:97-109`](file:///c:/New%20folder/files/Travel%20Planner/apps/web/hooks/useWizardSubmit.ts#L97-L109) — city validation
- [`trip.py:105-108`](file:///c:/New%20folder/files/Travel%20Planner/apps/api/schemas/trip.py#L105-L108) — field_validator

**Root cause:** Neither client nor backend validates that city names contain real Latin/Devanagari characters.

**Recommended fix:** Add a regex check on the backend: `if not re.search(r'[a-zA-Z\u0900-\u097F]', v): raise ValueError(...)`. Add same check client-side. This is a data quality issue, not a security issue.

---

### Issue #5 — Profile Data Stale Up to 60 Seconds After Update in Another Tab

**Severity: LOW**

**Description:**
The `user` object displayed in the Profile page is sourced from `useAuth().user`, which is populated once during session hydration from `/auth/me`. React Query `staleTime` for user data is 30s. If a user updates profile preferences in Tab A, Tab B's profile page will display stale data until the next window focus or manual refresh. The BroadcastChannel (P3) does not broadcast profile update events — only auth lifecycle events.

**Files involved:**
- [`AuthProvider.tsx`](file:///c:/New%20folder/files/Travel%20Planner/apps/web/components/providers/AuthProvider.tsx) — one-time hydration
- [`query.ts:36`](file:///c:/New%20folder/files/Travel%20Planner/apps/web/config/query.ts#L36) — `refetchOnWindowFocus: false`

**Root cause:** `refetchOnWindowFocus: false` in QueryClient config prevents automatic re-sync on tab focus. Low severity because profile data is non-critical.

**Recommended fix:** Enable `refetchOnWindowFocus: true` for user/profile queries specifically, or broadcast a "profile_updated" event via BroadcastChannel and invalidate the user query in Tab B.

---

### Issue #6 — Zustand Events Array Grows Unbounded for 30-Day Trips

**Severity: LOW**

**Description:**
The `useGenerationStore.events` array accumulates every SSE chunk received. For a 30-day trip with 8+ activities per day plus status chunks, the array can contain 300+ items. Each `receiveChunk()` call produces a new array via `[...state.events, chunk]`, triggering React re-renders. The `days` Map is derived from DayChunks within this same update. All selectors subscribed to `events` re-run on every chunk.

**Files involved:**
- [`generation.store.ts:143-166`](file:///c:/New%20folder/files/Travel%20Planner/apps/web/store/generation.store.ts#L143-L166) — `receiveChunk()`
- [`generate/page.tsx:91-103`](file:///c:/New%20folder/files/Travel%20Planner/apps/web/app/(app)/trips/%5BtripId%5D/generate/page.tsx#L91-L103) — `useMemo` on `chunks`

**Root cause:** The events array stores all chunks including status chunks, which serve no display purpose after the current step changes. No garbage collection of old status chunks.

**Recommended fix:** Store only the last N status chunks or move status chunks to a separate lightweight counter. DayChunks already have their own `days` Map. Separating concerns would reduce unnecessary re-renders.

---

### Issue #7 — 60-Second Idle Timeout May Abort Legitimate Long-Running Generation

**Severity: MEDIUM**

**Description:**
The SSE stream idle timeout (`STREAM_IDLE_TIMEOUT_MS = 60_000`) fires if no chunk is received for 60 seconds. During real OpenAI generation, AI calls for complex 30-day trips may take longer than 60 seconds at peak load. The timeout would abort the stream mid-generation, leaving the trip in `FAILED` state and the user with no itinerary.

**Files involved:**
- [`generation-stream.service.ts:63`](file:///c:/New%20folder/files/Travel%20Planner/apps/web/services/generation/generation-stream.service.ts#L63) — `STREAM_IDLE_TIMEOUT_MS = 60_000`
- [`generation-stream.service.ts:313-317`](file:///c:/New%20folder/files/Travel%20Planner/apps/web/services/generation/generation-stream.service.ts#L313-L317) — idle timeout inside read loop

**Root cause:** The backend emits StatusChunks only at phase transitions, not as keepalives. Between the last `StatusChunk("Generating itinerary")` and the first `DayChunk`, the AI call may exceed 60 seconds for complex trips.

**Recommended fix:** Either (a) increase idle timeout to 120s, (b) add a backend keepalive `StatusChunk` ("AI is thinking…") every 30s during long AI calls, or (c) implement backend heartbeat via SSE comment lines (`: keepalive\n\n`).

---

### Issue #8 — Access Token Logged to Browser Console in Plaintext

**Severity: HIGH**

**Description:**
`GenerationStreamService._streamFetch()` contains a `console.log` that prints the full `Authorization: Bearer <token>` header to the browser's developer console:

```typescript
console.log("[10] Opening SSE stream", {
  url: `${API_BASE_URL}/api/v1/generate`,
  authorization: token ? `Bearer ${token}` : null,  // ← SECURITY ISSUE
  trip_id: tripId,
});
```

Similarly, `useWizardSubmit.ts:282-291` logs detailed error state including `responseBody`, `requestUrl`, and `stack` which may contain sensitive routing information.

The access token in the console can be:
- Read by malicious browser extensions
- Captured in log aggregation tools (Sentry, Datadog) if console logs are forwarded
- Seen by shoulder-surfers in demo environments

**Files involved:**
- [`generation-stream.service.ts:231-235`](file:///c:/New%20folder/files/Travel%20Planner/apps/web/services/generation/generation-stream.service.ts#L231-L235) — token logged
- [`generation-stream.service.ts:108`](file:///c:/New%20folder/files/Travel%20Planner/apps/web/services/generation/generation-stream.service.ts#L108) — chunk content logged
- [`useWizardSubmit.ts:232`](file:///c:/New%20folder/files/Travel%20Planner/apps/web/hooks/useWizardSubmit.ts#L232) — `[1] Submit clicked` logged
- [`useWizardSubmit.ts:250-256`](file:///c:/New%20folder/files/Travel%20Planner/apps/web/hooks/useWizardSubmit.ts#L250-L256) — payload logged

**Root cause:** Debug instrumentation added during development was not removed or gated behind `process.env.NODE_ENV === "development"`.

**Recommended fix:** Remove or gate all `console.log` statements with `process.env.NODE_ENV !== "production"`. Specifically, never log Authorization header values or token strings under any condition.

---

## 3. Reliability Score

| Area | Score | Rationale |
|---|---|---|
| Authentication | **9/10** | Solid architecture; P1–P4 fixes verified intact; minor: 60s console log of token |
| Browser Recovery | **6/10** | Refresh during generation causes 409 loop (Issue #1); no auto-reconnect (Issue #2) |
| Network Resilience | **7/10** | Timeout handling good; SSE reconnect absent; idle timeout risk for 30-day trips |
| SSE Stability | **7/10** | Robust parsing; idle timeout concern; no reconnect; GeneratorExit handled correctly |
| Input Validation | **8/10** | Good coverage; missing city max-length and budget ceiling on client; emoji city accepted |
| Route Protection | **10/10** | Two-layer model intact; P4 prefix-array strengthening verified; all protected prefixes covered |
| UX Under Failure | **7/10** | Good skeletons and error states; 409 after disconnect is confusing; no auto-recover guidance |
| Error Recovery | **7/10** | All errors caught and displayed; FAILED trip cannot be regenerated without backend change |
| Security | **7/10** | Token architecture correct; BroadcastChannel safe; access token logged in console is a defect |
| Multi-tab Sync | **9/10** | P3 BroadcastChannel fully functional; profile staleness is minor |
| Performance | **8/10** | Lightweight client; unbounded events array for 30-day trips; bcrypt OK at scale |
| Concurrency | **9/10** | DB SELECT FOR UPDATE prevents duplicate generation; refresh queue handles concurrent 401s |

**Overall Reliability Score: 7.8 / 10**

---

## 4. Production Blockers

The following issues should be resolved before production release:

### 🔴 Blocker 1 — Access Token Logged to Console (Issue #8)

Logging `Authorization: Bearer <token>` to the browser console is a **security vulnerability**. It can be exploited by malicious extensions, log forwarding tools, or shoulder-surfing. This must be fixed before any production deployment.

**Files:** [`generation-stream.service.ts:231-235`](file:///c:/New%20folder/files/Travel%20Planner/apps/web/services/generation/generation-stream.service.ts#L231-L235)

**Fix:** Remove the `authorization` key from the console.log, or gate the entire log block behind `process.env.NODE_ENV !== "production"`.

---

### 🔴 Blocker 2 — FAILED Trip Cannot Be Regenerated (Issue #1)

After any disconnect or generation failure, the trip is permanently locked in `FAILED` status. The user cannot regenerate without a backend endpoint to reset trip status. This creates a broken user flow for a class of users who experience network interruptions.

**Files:** [`generate.py:122-127`](file:///c:/New%20folder/files/Travel%20Planner/apps/api/api/v1/generate.py#L122-L127), [`generate/page.tsx:131-135`](file:///c:/New%20folder/files/Travel%20Planner/apps/web/app/(app)/trips/%5BtripId%5D/generate/page.tsx#L131-L135)

**Fix:** Allow generation from `FAILED` status (reset to GENERATING in the lock transaction) or expose a reset endpoint.

---

## 5. Non-Blocking Issues (Post-Release Improvements)

| Issue | Severity | Fix Effort |
|---|---|---|
| Issue #2 — No SSE auto-reconnect | Medium | Medium — add retry loop in `_streamFetch` |
| Issue #3 — Missing client ceiling validations | Low | Trivial — add 2 checks to `validateWizardState` |
| Issue #4 — Emoji city names accepted | Low | Low — add regex to backend field_validator |
| Issue #5 — Profile stale across tabs | Low | Low — enable `refetchOnWindowFocus` for user queries |
| Issue #6 — Events array unbounded for 30-day trips | Low | Medium — separate status vs data chunks in store |
| Issue #7 — 60s idle timeout too aggressive | Medium | Low — increase to 120s or add keepalive |

---

## 6. Regression Summary

**Phase 9M-F2 fixes are all intact and verified:**

| Fix | Status |
|---|---|
| P1 — 422 double-serialization prevention (main retry path) | ✅ Verified: `client.ts:192` — `typeof originalRequest.data === "string"` |
| P1 — 422 double-serialization prevention (queue drain path) | ✅ Verified: `client.ts:158` — same guard |
| P1 — FormData/Blob/null not affected | ✅ Verified: `typeof FormData !== "string"` — guard never fires |
| P2 — Hydration failure redirect on protected routes | ✅ Verified: `AuthProvider.tsx:161-171` — `ROUTE_META` check + `router.push` |
| P2 — Public routes not redirected | ✅ Verified: `isProtectedPath` evaluates false for `/login`, `/register`, `/` |
| P3 — BroadcastChannel cross-tab logout | ✅ Verified: `auth-events.ts` — `emit()` → `_broadcastToOtherTabs()` |
| P3 — No token in broadcast messages | ✅ Verified: `AuthEvent` interface has no token field; only `type`, `userId?`, `reason?` |
| P3 — SSR safe (no window reference on server) | ✅ Verified: `typeof window === "undefined"` constructor guard |
| P3 — localStorage fallback | ✅ Verified: `_storageListener` set when BroadcastChannel unavailable |
| P4 — Prefix-based route protection | ✅ Verified: `middleware.ts:51,58,72` — `PROTECTED_PREFIXES`, `PUBLIC_AUTH_PREFIXES`, `resolveRouteMeta()` |
| P4 — Existing /trips/* protection preserved | ✅ Verified: `/trips` is first element of `PROTECTED_PREFIXES` |

**No regressions introduced by Phase 9M-F2.**

---

## 7. Phase 9N — Production Readiness Pre-requisites

The following must be completed before Phase 9N (Production Readiness):

**Must fix (production blockers):**
1. Remove access token from `console.log` in `generation-stream.service.ts`
2. Implement FAILED → PENDING trip reset mechanism (backend + frontend)

**Recommended before release:**
3. Increase SSE idle timeout to 120s (or add keepalive)
4. Add client-side city max-length and budget ceiling validation
5. Remove all development `console.log` instrumentation or gate behind `NODE_ENV`

**Post-release roadmap:**
6. SSE auto-reconnect with exponential back-off
7. Generation events array optimization for 30-day trips
8. Profile cross-tab staleness fix
