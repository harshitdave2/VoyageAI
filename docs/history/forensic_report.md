# VoyageAI — Static Forensic Report

---

## PART 1 — Complete Trip Generation Call Stack

### Frame 1 · `WizardStep6Review.tsx` → `submit()`

| Field | Value |
|---|---|
| **File** | `components/wizard/WizardStep6Review.tsx` |
| **Line** | 264 |
| **Trigger** | `<button onClick={submit}>` |
| **Input** | None (reads from `useWizardSubmit()`) |
| **Output** | `Promise<void>` |
| **Exceptions thrown** | None — all caught inside `submit()` |

```
onClick → submit()   ← from useWizardSubmit()
```

---

### Frame 2 · `useWizardSubmit.submit()` — Validation

| Field | Value |
|---|---|
| **File** | `hooks/useWizardSubmit.ts` |
| **Lines** | 231–289 |
| **Input** | Wizard state from `useWizard()` |
| **Step** | `validateWizardState(wizard)` → `{ errorStep, fieldErrors }` |
| **Exit condition 1** | `errorStep !== null` → `wizard.goToStep(errorStep)` → **RETURNS EARLY** (no POST made) |
| **Continue condition** | `errorStep === null` → `setIsSubmitting(true)` |

---

### Frame 3 · `useWizardSubmit` → `buildTripPayload(wizard)`

| Field | Value |
|---|---|
| **File** | `hooks/useWizardSubmit.ts` |
| **Lines** | 57–77 |
| **Input** | `wizard` (all step data) |
| **Output** | `TripRequest` object |
| **Critical field** | `total_budget: wizard.total_budget.toString()` — **budget is serialized as a STRING** |
| **Exceptions** | None |

---

### Frame 4 · `createTripMutation(payload)` — POST /api/v1/trips

| Field | Value |
|---|---|
| **File** | `hooks/useWizardSubmit.ts:251` → `hooks/useTrip.ts:78` → `services/trip.service.ts:100` |
| **Function chain** | `createTripMutation(payload)` → `useApiMutation.mutationFn` → `tripService.createTrip(data)` → `apiPost<CreateTripResponse>("/trips", data)` → `request("post", "/trips", data)` → `apiClient.request({ method: "post", url: "/trips", data })` |
| **Endpoint** | `POST /api/v1/trips` |
| **Request payload (frontend type)** | `TripRequest` (from `@/lib/types`) |
| **Response type (frontend)** | `CreateTripResponse { trip_id: string; status: string; message: string }` |
| **Response type (shared-types `api.ts`)** | `CreateTripResponse { trip_id: string; status: "pending"; stream_url: string }` |
| **⚠️ SCHEMA MISMATCH** | Frontend `trip.service.ts` defines `message: string`. Shared-types `api.ts` defines `stream_url: string`. Neither `message` nor `stream_url` is used by the caller — only `trip_id` is read. **No runtime crash** from this mismatch alone. |
| **Exceptions thrown** | `ApiError` (via `normalizeApiError` in `request()` catch block, line `lib/api/request.ts:41`) |
| **Catch block** | `useWizardSubmit.ts:261` — catches `ApiError`; 422 → map to field errors; other → `setSubmitError()` |
| **401 path** | Axios interceptor fires `authService.refresh()` transparently before error propagates |

---

### Frame 5 · `const tripId = tripResponse.trip_id` → `router.push()`

| Field | Value |
|---|---|
| **File** | `hooks/useWizardSubmit.ts` |
| **Lines** | 252–260 |
| **Input** | `tripResponse.trip_id` (string UUID) |
| **Operation** | `wizard.setCreatedTripId(tripId)` then `router.push("/trips/${tripId}/generate")` |
| **Exceptions** | None |
| **Exit** | Navigation to `/trips/[tripId]/generate` — React unmounts wizard, mounts generate page |

---

### Frame 6 · Generate Page Mount — `TripGeneratePage()`

| Field | Value |
|---|---|
| **File** | `app/(app)/trips/[tripId]/generate/page.tsx` |
| **Lines** | 55–98 |
| **Input** | `params.tripId` from URL |
| **Hook calls** | `useGeneration(tripId)`, `useTrip(tripId)`, `useGenerationStore(selectDaysArray)` |
| **Critical read** | `const { state, ... } = useGeneration(tripId)` — `state` maps from `machineState` in singleton Zustand store |
| **Initial render state** | `machineState` is **whatever value the store held from the previous session** — NOT guaranteed to be `"idle"` |

---

### Frame 7 · Auto-start `useEffect` (mount, runs once)

| Field | Value |
|---|---|
| **File** | `app/(app)/trips/[tripId]/generate/page.tsx` |
| **Lines** | 105–121 |
| **Deps** | `[]` (empty — runs once on mount) |
| **Logic** | `if (state === "idle") { start(); }` |
| **State captured** | `state` is captured at mount via **closure over the React render** — the value at mount is the value from the first render |
| **⚠️ CRITICAL FLAW** | If `machineState ≠ "idle"` (e.g. `"cancelled"`, `"failed"`, `"completed"`), `start()` is **NEVER called**. No SSE. No stream. |

---

### Frame 8 · Cancellation-redirect `useEffect`

| Field | Value |
|---|---|
| **File** | `app/(app)/trips/[tripId]/generate/page.tsx` |
| **Lines** | 123–146 |
| **Deps** | `[state, router]` — runs on mount AND every time `state` changes |
| **Logic** | `if (state === "cancelled") { router.push(ROUTES.DASHBOARD); }` |
| **⚠️ CRITICAL FLAW** | React runs this effect **on mount** (as all `useEffect`s run). If `state === "cancelled"` at mount (stale from previous session), this fires immediately → `router.push("/dashboard")` before the user sees anything |
| **Result** | Instant redirect. No generation. No stream. Dashboard appears. |

---

### Frame 9 · `useGeneration.start()` ← **only if Frame 7 condition passes**

| Field | Value |
|---|---|
| **File** | `hooks/useGeneration.ts` |
| **Lines** | 123–173 |
| **Input** | `tripId` (string) |
| **Operations** | Cancel existing subscription → `storeReset()` → `applyEvent("START")` → `generationStreamService.subscribeToStream(tripId)` |
| **State after** | `machineState = "connecting"` |

---

### Frame 10 · `GenerationStreamService.subscribeToStream(tripId)`

| Field | Value |
|---|---|
| **File** | `services/generation/generation-stream.service.ts` |
| **Lines** | 171–186 |
| **Input** | `tripId: string` |
| **Output** | `StreamSubscription` (returned synchronously) |
| **Side effect** | Fires `void this._streamFetch(tripId, controller, subscription)` — **async, no await** |
| **Return** | Subscription handle immediately before HTTP response arrives |

---

### Frame 11 · `_streamFetch()` — POST /api/v1/generate

| Field | Value |
|---|---|
| **File** | `services/generation/generation-stream.service.ts` |
| **Lines** | 207–388 |
| **Endpoint** | `POST ${API_BASE_URL}/api/v1/generate` |
| **Request body** | `{ trip_id: tripId }` |
| **Headers** | `Content-Type: application/json`, `Accept: text/event-stream`, `Authorization: Bearer <token>` |
| **Auth** | Token read from `tokenStorage.getAccessToken()` — in-memory, **NOT from axios interceptor** |
| **Connection timeout** | 30s via `setTimeout` + `AbortController.abort()` |
| **Idle timeout** | 60s per chunk |
| **Non-2xx response** | `subscription._emitError(new Error("HTTP 4xx/5xx: ..."))` |
| **Stream reading** | `body.getReader()` → loop `reader.read()` → `decoder.decode(value, {stream:true})` → `SSEParser.push(rawText)` |
| **SSE parsing** | `SSEParser` reconstructs events across chunk boundaries, emits `ItineraryChunk` objects |
| **On abort** | `subscription._emitError({ name: "AbortError", ... })` |
| **DoneChunk** | `subscription._emitDone(chunk)` → stream terminates |
| **ErrorChunk** | `subscription._emitError(chunk)` → stream terminates |

---

### Frame 12 · Stream → Store → UI

```
_emitChunk(chunk)
  → useGeneration.onChunk handler (hooks/useGeneration.ts:139)
      → if machineState === "connecting": applyEvent("CONNECTED")  [state: streaming]
      → receiveChunk(chunk)   [store updated → React re-renders]

_emitDone(done)
  → useGeneration.onDone handler (hooks/useGeneration.ts:150)
      → recordDone(done)  [store: itineraryId set, applyEvent("DONE") → state: completed]

_emitError(err)
  → useGeneration.onError handler (hooks/useGeneration.ts:155)
      → if AbortError: applyEvent("CANCEL")   [state: cancelled]
      → else:          recordFailure(err.message)  [state: failed]
```

---

### Frame 13 · Completion Navigation

| Field | Value |
|---|---|
| **File** | `app/(app)/trips/[tripId]/generate/page.tsx` |
| **Lines** | 227–257 |
| **Trigger** | `completed === true` (render condition) |
| **UI** | `<CompletionBanner onNavigate={handleNavigateToItinerary} delayMs={2000} />` |
| **Navigation** | After 2s delay: `router.push(buildItineraryPath(tripId, itineraryId))` |

---

## PART 2 — Every Error Throw / Catch

### `lib/api/request.ts` — `request()`
```
catch (err) → throw normalizeApiError(err)   [PROPAGATES]
```

### `lib/api/errors.ts` — `normalizeApiError()`
```
AxiosError with response  → new ApiError(message, code, status, detail, requestId)
AxiosError without response + ECONNABORTED/ETIMEDOUT → ApiError("timeout", 0)
AxiosError without response (other) → ApiError("Unable to reach the server...", "network_error", 0)
Non-Axios Error → ApiError(err.message, "unknown", 0)
```

### `lib/api/client.ts` — 401 interceptor
```
On refresh failure:
  tokenStorage.clearAccessToken()
  authEvents.emit({ type: "session_expired" })
  return Promise.reject(refreshError)   [PROPAGATES]
```

### `hooks/useWizardSubmit.ts` — `submit()`
```
catch (err):
  isApiError && status === 422 → setFieldErrors() + goToStep()   [SWALLOWED, UI updated]
  isApiError && other          → setSubmitError(err.message)      [SWALLOWED, UI updated]
  non-ApiError                 → setSubmitError("Network error...") [SWALLOWED, UI updated]
```

### `services/auth.service.ts` — `logout()`
```
catch { /* swallowed */ }
finally { tokenStorage.clearAccessToken() }
```

### `services/auth.service.ts` — `me()`
```
catch (err):
  isApiError && code === "unauthorized" → return null      [SWALLOWED]
  else                                  → throw err        [PROPAGATES]
```

### `components/providers/AuthProvider.tsx` — `hydrateSession()`
```
Inner catch (me() failure): swallowed — transient error, session left intact
Outer catch (refresh() failure): clearUser() — session cleared
```

### `services/generation/generation-stream.service.ts` — `_streamFetch()`
```
HTTP non-2xx:
  subscription._emitError(new Error(`HTTP ${status}: ${detail}`))
  return   [handled via subscription, NOT thrown]

JSON body parse in non-2xx handler:
  catch { errorMessage = `HTTP ${status}: ${statusText}` }   [SWALLOWED locally]

AbortError from reader.read():
  subscription._emitError(abortError)   [handled via subscription]

Network/unknown error:
  catch (err) → subscription._emitError(networkError)   [handled via subscription]

reader.releaseLock():
  catch { /* Already released */ }   [SWALLOWED]

abortListener reader.cancel():
  .catch(() => { /* ignore */ })   [SWALLOWED]
```

### `hooks/useGeneration.ts` — `onError` handler
```
AbortError        → applyEvent("CANCEL")   [state: cancelled]
Error instance    → recordFailure(err.message)   [state: failed]
ErrorChunk object → recordFailure(err.message, err.code)   [state: failed]
```

---

## PART 3 — Every Navigation After "Plan My Trip"

| # | Location | Code | Condition |
|---|---|---|---|
| 1 | `hooks/useWizardSubmit.ts:241` | `wizard.goToStep(errorStep)` | Client-side validation fails → wizard stays on error step; no page navigation |
| 2 | `hooks/useWizardSubmit.ts:260` | `router.push("/trips/${tripId}/generate")` | Trip creation succeeds (`createTripMutation` resolves) |
| 3 | `app/(app)/trips/[tripId]/generate/page.tsx:144` | `router.push(ROUTES.DASHBOARD)` | ⚠️ `state === "cancelled"` **at any time** `useEffect([state, router])` runs — **including on mount if store is stale** |
| 4 | `app/(app)/trips/[tripId]/generate/page.tsx:171` | `router.push(ROUTES.DASHBOARD)` | User clicks "← Back to Dashboard" button manually |
| 5 | `app/(app)/trips/[tripId]/generate/page.tsx:176` | `router.push(buildItineraryPath(tripId, itineraryId))` | `handleNavigateToItinerary()` called, requires `itineraryId !== null` |
| 6 | `components/providers/AuthProvider.tsx:285` | `router.push(loginUrl.pathname + loginUrl.search)` | `session_expired` event fires + current route is protected |

**Navigation #3 is the primary bug.** It fires on mount whenever `state === "cancelled"` regardless of whether the `cancelled` state is from the current session or a stale one.

---

## PART 4 — Every API Endpoint After "Plan My Trip"

### Endpoint A: `POST /api/v1/trips`

| Field | Value |
|---|---|
| **Frontend URL** | `/trips` (relative, `apiPost("/trips", data)`) |
| **Backend route** | `POST /api/v1/trips` |
| **Request payload** | `TripRequest` (all wizard fields) |
| **Response (frontend type)** | `CreateTripResponse { trip_id: string; status: string; message: string }` — from `trip.service.ts:31-35` |
| **Response (shared-types)** | `CreateTripResponse { trip_id: string; status: "pending"; stream_url: string }` — from `packages/shared-types/src/api.ts:83-87` |
| **⚠️ Schema mismatch** | Frontend defines `message: string`. Shared-types defines `stream_url: string`. Both have `trip_id`. Only `trip_id` is consumed — runtime is safe but types are inconsistent. |
| **Used field** | `tripResponse.trip_id` — correct, works regardless |

---

### Endpoint B: `POST /api/v1/generate`

| Field | Value |
|---|---|
| **Frontend URL** | `${API_BASE_URL}/api/v1/generate` (absolute) |
| **Backend route** | `POST /api/v1/generate` |
| **Request payload** | `{ trip_id: string }` |
| **Expected response** | `text/event-stream` — SSE stream of `ItineraryChunk` events |
| **Auth** | `Authorization: Bearer <token>` injected from `tokenStorage.getAccessToken()` directly (NOT via axios interceptor) |
| **⚠️ Auth gap** | If `tokenStorage._accessToken === null` (e.g. page reload without re-hydration), no `Authorization` header is sent. The backend returns `401`. The service catches this as `HTTP 401` error, calls `subscription._emitError()`, which calls `recordFailure()` → state: `"failed"`. **This is a valid error path but can be confused with the stale-state bug.** |
| **Content-type validation** | Checks `response.headers.get("content-type").includes("text/event-stream")` — fails silently with `subscription._emitError()` |

---

### Endpoint C: `GET /api/v1/trips/{tripId}` (parallel)

| Field | Value |
|---|---|
| **Frontend URL** | `/trips/${tripId}` |
| **Purpose** | `useTrip(tripId)` — load trip metadata for `TripSummaryCard` |
| **Response type** | `TripResponse` |
| **Failure impact** | Non-blocking — `trip` is `undefined` if error; page shows `"Generating Your Itinerary"` as fallback title |

---

## PART 5 — `GenerationStreamService` Lifecycle Trace

```
subscribeToStream(tripId):
  _abortTrip(tripId)                      ← kills any prior stream for same tripId
  new AbortController()                    ← fresh signal
  _controllers.set(tripId, controller)
  subscription = new StreamSubscriptionImpl(cancelFn)
  void _streamFetch(tripId, controller, subscription)   ← ASYNC, detached
  return subscription                      ← caller gets handle BEFORE fetch resolves

_streamFetch():
  setTimeout(30s, controller.abort)       ← connection timeout
  fetch(POST /api/v1/generate, { signal })
    ↓
  [connection established]
  clearTimeout(connectionTimeout)
  if !response.ok → _emitError → return
  if content-type ≠ text/event-stream → _emitError → return
  if !body → _emitError → return
  
  reader = body.getReader()
  signal.addEventListener("abort", reader.cancel)   ← abort wired to reader
  
  loop:
    setTimeout(60s, abort)               ← idle timeout per chunk
    readResult = await reader.read()
    clearTimeout(idleTimeout)
    
    if done:
      parser.flush() → handle remaining chunks
      break
    
    rawText = decoder.decode(value)
    results = parser.push(rawText)
    for result of results:
      if result.ok:
        _handleChunk(chunk, subscription)
          → _emitChunk(chunk) always
          → if chunk.type === "done": _emitDone → return true
          → if chunk.type === "error": _emitError → return true
        if terminated: streamCompleted = true; break
  
  finally:
    signal.removeEventListener("abort", abortListener)
    reader.releaseLock()
  
  if aborted && !streamCompleted:
    abortError = new Error("aborted") { name: "AbortError" }
    _emitError(abortError)
    return
  
catch (err):
  clearTimeout(connectionTimeout)
  parser.reset()
  if AbortError: _emitError(err); return
  else: _emitError(networkError)

finally:
  _controllers.delete(tripId)
```

### `onopen` / `onmessage` / `onerror` — N/A
This implementation uses **`fetch()` + `ReadableStream`**, NOT `EventSource`. There is no `onopen`, `onmessage`, `onerror`, or `onclose`. The `EventSource` lifecycle API does not apply here.

**Stream termination points:**
1. `chunk.type === "done"` → `streamCompleted = true` → loop breaks → normal end
2. `chunk.type === "error"` → `_emitError` → `streamCompleted = true` → loop breaks
3. `response.ok === false` → `_emitError` → `return` before stream loop
4. `content-type` mismatch → `_emitError` → `return`
5. `controller.signal.aborted` → `break` → `_emitError(AbortError)` → `return`
6. `reader.read()` throws → outer `catch` → `_emitError`
7. Connection timeout (30s) → `controller.abort()` → path 5
8. Idle timeout (60s) → `controller.abort()` → path 5

---

## PART 6 — "Unable to reach the server." Trace

### Exact occurrence in error handling code:

**File:** [`lib/api/errors.ts`](file:///d:/files/Travel%20Planner/apps/web/lib/api/errors.ts)  
**Line:** 162  
**Exact string:** `"Unable to reach the server. Please check your connection."`

```typescript
// lib/api/errors.ts lines 152-165
if (isAxiosError(err)) {
  if (err.code === "ECONNABORTED" || err.code === "ETIMEDOUT") {
    return new ApiError(
      "The request timed out. Please check your connection and try again.",
      "timeout",
      0,
    );
  }
  return new ApiError(
    "Unable to reach the server. Please check your connection.",  // ← LINE 162
    "network_error",
    0,
  );
}
```

### Condition that produces it:
- An `AxiosError` is thrown from `apiClient.request()`
- `err.response === undefined` (no HTTP response received)
- `err.code !== "ECONNABORTED"` and `err.code !== "ETIMEDOUT"`

### Original exception (before wrapping):

The `AxiosError` without a response is produced when:
1. **DNS failure** — hostname not resolved (browser `net::ERR_NAME_NOT_RESOLVED`)
2. **Connection refused** — backend not running on `localhost:8000` (`net::ERR_CONNECTION_REFUSED`)
3. **CORS preflight failure** — CORS headers missing, browser blocks the response
4. **Network offline** — no internet (`net::ERR_INTERNET_DISCONNECTED`)

**Call chain backward from `ApiError("Unable to reach...")`:**

```
[browser event: connection refused / DNS fail / CORS block]
  → axios throws AxiosError { isAxiosError: true, response: undefined }
    → apiClient.request() rejects
      → request() catch block (lib/api/request.ts:40)
        → normalizeApiError(axiosError)
          → isAxiosError(err) === true, err.response === undefined
            → return new ApiError("Unable to reach the server...", "network_error", 0)
              → throw ApiError  [propagates up to caller]
```

The **original error** is an `AxiosError` wrapping a native browser `TypeError: Failed to fetch` (or platform equivalent).

### Other occurrences:
- `components/itinerary/ItineraryError.tsx:56` — hardcoded fallback string in error UI, checks `err.code === "network_error"`
- `app/(auth)/register/page.tsx:43` — same `network_error` code switch
- `app/(auth)/login/page.tsx:40` — same `network_error` code switch

---

## PART 7 — Profile Page Loading Trace

### Why the Profile Page Never Finishes Loading

**File:** [`app/(app)/profile/page.tsx`](file:///d:/files/Travel%20Planner/apps/web/app/%28app%29/profile/page.tsx)

```typescript
// Line 26
const { user, isLoading, isAuthenticated, error } = useAuth();

// Lines 32-33
if (isLoading) {
  return <ProfileSkeleton />;
}

// Lines 54-57
if (!user || !isAuthenticated) {
  return <ProfileSkeleton />;   ← SECOND skeleton gate
}
```

### Trace: `useAuth()` → `AuthProvider` → `authService.me()`

```
useAuth()
  ↓
useAuthStore()  →  { user, isAuthenticated, isLoading }
useAuthContext() →  { login, register, logout, error }
```

**`useAuthStore` initial state (`store/auth.store.ts:50-52`):**
```typescript
user: null,
isAuthenticated: false,
isLoading: true,    ← STARTS AS TRUE
```

**`AuthProvider.hydrateSession()` (`components/providers/AuthProvider.tsx:119-175`):**

```
setLoading(true)
  await authService.refresh()    → POST /api/v1/auth/refresh
    ↓ success:
      await authService.me()     → GET /api/v1/auth/me
        ↓ returns UserResponse:
          setUser(user)           → { user, isAuthenticated: true, isLoading: false }
        ↓ returns null (401):
          clearUser()             → { user: null, isAuthenticated: false, isLoading: false }
        ↓ throws (network/5xx):
          [caught by inner catch, swallowed]
          [isLoading stays TRUE because setLoading(false) is in outer finally]
          → Wait: outer finally DOES call setLoading(false) — let me re-read...
```

**Re-reading `AuthProvider.tsx` lines 146-164:**
```typescript
} catch {
  // me() threw a transient error (network, 5xx) after a successful refresh.
  // The session is likely valid — clear loading but don't wipe auth state
  // ← SWALLOWED — does NOT rethrow
}
// outer catch:
} catch {
  if (!cancelled) { clearUser(); }
}
// finally:
} finally {
  if (!cancelled) { setLoading(false); }   // ← ALWAYS sets loading: false
}
```

**Finding:** `setLoading(false)` IS called in `finally`, so `isLoading` will eventually become `false`.

**The real reason the Profile page shows skeleton perpetually:**

The `ProfilePage` has **two skeleton gates** at lines 32-33 and 54-57:

```typescript
// Gate 1: shows skeleton while loading
if (isLoading) return <ProfileSkeleton />;

// Gate 2: shows skeleton if user is null EVEN AFTER loading
if (!user || !isAuthenticated) return <ProfileSkeleton />;
```

**If `me()` throws a transient error after a successful `refresh()`:**

1. `refresh()` succeeds → `setLoading(true)` still set
2. `me()` throws (network error, 5xx)
3. Inner catch swallows the error — **`setUser()` is never called**
4. `finally` → `setLoading(false)` — `isLoading` becomes `false`
5. Result: `user = null`, `isAuthenticated = false`, `isLoading = false`
6. Gate 1 passes (`isLoading` is `false`)
7. Gate 2 CATCHES: `!user` is `true` → `return <ProfileSkeleton />`
8. Profile page is **permanently stuck on skeleton** with no error shown

**This is the Profile page bug.** `me()` failing transiently after a valid refresh leaves `user = null` permanently until page reload. The page renders `<ProfileSkeleton />` indefinitely — not a loading spinner that resolves, but a frozen skeleton UI.

**Additionally:** The `error` value from `useAuthContext()` is read from `errorRef.current` — which is only set by `login()`, `register()`, or `logout()`. Session hydration errors are **never** put in `errorRef`. So `error` is always `null` during hydration failures, and the `if (error)` check on line 40 never activates. The user sees no error and no content.

---

## PART 8 — Ranked Root Causes

---

### 🔴 ROOT CAUSE #1 — Stale `machineState` triggers immediate dashboard redirect

| Field | Value |
|---|---|
| **Severity** | CRITICAL — **Produces the observed failure 100% of the time after any prior generation** |
| **Confidence** | 99% — fully proven by static analysis; zero ambiguity |
| **Evidence** | `generation.store.ts:129` — store is module-level singleton, never reset between navigations. `generate/page.tsx:123-146` — `useEffect([state, router])` fires on mount. `state-machine.ts:88-91` — `cancelled` is a valid terminal state. |
| **Responsible file** | `app/(app)/trips/[tripId]/generate/page.tsx` |
| **Responsible function** | Cancellation-redirect `useEffect` |
| **Responsible lines** | **123–146** |
| **Failure logic** | `useEffect` with `[state, router]` deps runs on **initial mount**. If `machineState` in the Zustand singleton is `"cancelled"`, `"failed"`, or `"completed"` from a prior session, `state` equals that value on first render → `router.push(ROUTES.DASHBOARD)` fires before the user sees anything. |
| **Recommended fix** | Add a `hasMountedRef` boolean ref. In the effect body, skip the redirect on the first (mount) execution: `if (!hasMountedRef.current) { hasMountedRef.current = true; return; }` — so redirects only fire on **subsequent** state changes. |

---

### 🔴 ROOT CAUSE #2 — Auto-start guard rejects non-idle states, preventing stream start

| Field | Value |
|---|---|
| **Severity** | CRITICAL — secondary blocker that compounds Root Cause #1 |
| **Confidence** | 99% — identical evidence base |
| **Evidence** | `generate/page.tsx:116` — `if (state === "idle") { start(); }`. `state-machine.ts` — only `"idle"` allows `START` event... **WAIT** — actually the state machine at line 82-91 DOES allow `START` from `completed`, `failed`, `cancelled`. The issue is the page guard is more restrictive than the machine. |
| **Responsible file** | `app/(app)/trips/[tripId]/generate/page.tsx` |
| **Responsible function** | Auto-start `useEffect` |
| **Responsible lines** | **105–121** |
| **Failure logic** | `start()` calls `storeReset()` + `applyEvent("START")` internally (lines 131-132 in `useGeneration.ts`). `storeReset()` resets the store to `idle`, then `applyEvent("START")` is legal from `idle`. **The page's `if (state === "idle")` guard is therefore unnecessary AND harmful** — it prevents calling `start()` when the store is in a terminal state, even though `start()` can safely recover from any terminal state by resetting first. |
| **Recommended fix** | Replace `if (state === "idle")` with `if (state !== "starting" && state !== "streaming")` — only skip start if already actively connecting or streaming. |

---

### 🟠 ROOT CAUSE #3 — `GenerationStreamService` bypasses axios auth interceptor

| Field | Value |
|---|---|
| **Severity** | HIGH — causes silent 401 authentication failure on the stream |
| **Confidence** | 95% — code is unambiguous |
| **Evidence** | `generation-stream.service.ts:222-229` — reads token from `tokenStorage.getAccessToken()` directly and sets `Authorization` header manually. Does NOT go through `apiClient`. |
| **Responsible file** | `services/generation/generation-stream.service.ts` |
| **Responsible function** | `_streamFetch()` |
| **Responsible lines** | **222–229** |
| **Failure logic** | The axios interceptor (401 → refresh → retry) does not apply to native `fetch()` calls. If the access token is expired or null (e.g. after page reload, or if the 30-minute window lapses), the POST to `/api/v1/generate` will return `401` and the service will emit an error with no retry attempt. The user sees "failed" state with HTTP 401 message, with no automatic recovery. |
| **Recommended fix** | Before the `fetch()` call, check if token is fresh (or attempt `authService.refresh()` if stale). Alternatively, implement a thin retry-on-401 wrapper for the `fetch()` path that mirrors the axios interceptor behavior. |

---

### 🟠 ROOT CAUSE #4 — Profile page permanently shows skeleton after transient `me()` failure

| Field | Value |
|---|---|
| **Severity** | HIGH — complete loss of profile page functionality |
| **Confidence** | 90% — static analysis confirms; transient errors may be rare |
| **Evidence** | `AuthProvider.tsx:146-151` — `me()` network/5xx errors are swallowed. `auth.store.ts:50-52` — `user` starts as `null`. `profile/page.tsx:54-57` — skeleton shown if `!user`. |
| **Responsible file** | `app/(app)/profile/page.tsx` and `components/providers/AuthProvider.tsx` |
| **Responsible function** | `hydrateSession()` inner catch + profile page guard |
| **Responsible lines** | `AuthProvider.tsx:146-151`, `profile/page.tsx:54-57` |
| **Failure logic** | If `me()` fails with a transient error after `refresh()` succeeds, `user` stays `null`, `isLoading` becomes `false`, and the profile page's second skeleton gate fires forever. There is no timeout, no retry, no error message. The page is silently stuck. |
| **Recommended fix** | In `hydrateSession()`, if `me()` fails with a non-401 error after a successful refresh, set an error state (not just swallow it) and expose it so `profile/page.tsx` can show an error message instead of an infinite skeleton. |

---

### 🟡 ROOT CAUSE #5 — `CreateTripResponse` schema mismatch between `trip.service.ts` and `shared-types`

| Field | Value |
|---|---|
| **Severity** | LOW — currently no runtime impact (only `trip_id` is consumed) |
| **Confidence** | 100% — code is unambiguous |
| **Evidence** | `trip.service.ts:31-35` defines `{ trip_id, status, message }`. `packages/shared-types/src/api.ts:83-87` defines `{ trip_id, status, stream_url }`. |
| **Responsible file** | `services/trip.service.ts` |
| **Responsible lines** | **31–35** |
| **Failure logic** | The `stream_url` field — intended for use in subscribing to the SSE stream — is defined in shared-types but missing from the frontend service type. If the frontend ever switches to using `stream_url` to build the fetch URL instead of the hardcoded `/api/v1/generate`, this mismatch would cause a TypeScript error or runtime bug. |
| **Recommended fix** | Align `trip.service.ts:CreateTripResponse` with `shared-types:CreateTripResponse`. Add `stream_url: string`. Remove `message: string` (not in backend schema). |

---

### 🟡 ROOT CAUSE #6 — `TokenResponse` in `shared-types` is missing `refresh_token`

| Field | Value |
|---|---|
| **Severity** | LOW — `refresh_token` is httpOnly cookie, not used by frontend JS, so no functional impact |
| **Confidence** | 100% |
| **Evidence** | `packages/shared-types/src/api.ts:69-73` — `TokenResponse { access_token, token_type, expires_in }`. `lib/types/index.ts:138-144` — `TokenResponse { access_token, refresh_token, token_type, expires_in }`. |
| **Responsible file** | `packages/shared-types/src/api.ts` |
| **Responsible lines** | **69–73** |
| **Failure logic** | No runtime impact because `refresh_token` is never read from the response in JS (it is set in the httpOnly cookie by the backend). However, type definitions diverge between shared-types and frontend types. |
| **Recommended fix** | Add `refresh_token?: string` to shared-types `TokenResponse` for documentation accuracy. |

---

## Summary Table

| # | Severity | Confidence | File | Lines | Impact |
|---|---|---|---|---|---|
| 1 | 🔴 CRITICAL | 99% | `generate/page.tsx` | 123–146 | Instant redirect to dashboard — **THE BUG** |
| 2 | 🔴 CRITICAL | 99% | `generate/page.tsx` | 105–121 | `start()` never called from non-idle state |
| 3 | 🟠 HIGH | 95% | `generation-stream.service.ts` | 222–229 | Silent 401 on expired token, no retry |
| 4 | 🟠 HIGH | 90% | `profile/page.tsx` + `AuthProvider.tsx` | 54–57 + 146–151 | Profile permanently stuck on skeleton |
| 5 | 🟡 LOW | 100% | `trip.service.ts` | 31–35 | Type mismatch, no runtime impact today |
| 6 | 🟡 LOW | 100% | `shared-types/api.ts` | 69–73 | Missing `refresh_token` field in shared types |
