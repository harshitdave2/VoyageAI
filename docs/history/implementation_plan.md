# Forensic Investigation — Trip Generation Flow Failure

## Part 1: Forensic Trace

### Execution Path: Step-by-Step

---

#### Step 1 — Review Step (`WizardStep6Review.tsx`)
- **Expected:** User sees trip summary, clicks "🚀 Plan My Trip"
- **Actual:** ✅ PASS — Component renders correctly
- **Evidence:** [WizardStep6Review.tsx](file:///d:/files/Travel%20Planner/apps/web/components/wizard/WizardStep6Review.tsx#L261-L279) — button wired to `onClick={submit}` from `useWizardSubmit()`
- **Result:** `submit()` is called on click

---

#### Step 2 — `useWizardSubmit().submit()` → Validation
- **Expected:** Cross-step validation passes, payload is built
- **Actual:** ✅ PASS — `validateWizardState()` runs, if no errors proceeds to `createTripMutation`
- **Evidence:** [useWizardSubmit.ts#L231-L251](file:///d:/files/Travel%20Planner/apps/web/hooks/useWizardSubmit.ts#L231-L251)

---

#### Step 3 — `useCreateTrip()` → `tripService.createTrip()` → `POST /api/v1/trips`
- **Expected:** Returns `CreateTripResponse { trip_id, status, message }`
- **Actual:** ✅ PASS — Backend is confirmed healthy, POST /trips works
- **Evidence:** [trip.service.ts#L99-L101](file:///d:/files/Travel%20Planner/apps/web/services/trip.service.ts#L99-L101)
- The response shape uses `trip_id` (not `id`) — correctly typed in `CreateTripResponse`

---

#### Step 4 — `trip_id` extraction → `wizard.setCreatedTripId()` → `router.push()`
- **Expected:** `tripId = tripResponse.trip_id` → navigate to `/trips/${tripId}/generate`
- **Actual:** ✅ PASS — Correctly accesses `.trip_id`, correctly calls `router.push(\`/trips/${tripId}/generate\`)`
- **Evidence:** [useWizardSubmit.ts#L251-L260](file:///d:/files/Travel%20Planner/apps/web/hooks/useWizardSubmit.ts#L251-L260)

---

#### Step 5 — Generation Page Mount (`/trips/[tripId]/generate/page.tsx`)
- **Expected:** Page mounts, reads `tripId` from params, calls `useGeneration(tripId)`, auto-starts via `useEffect`
- **Actual:** ⚠️ **CONDITIONALLY FAILS** — depends on state of `useGenerationStore`
- **Evidence:** [generate/page.tsx#L103-L109](file:///d:/files/Travel%20Planner/apps/web/app/%28app%29/trips/%5BtripId%5D/generate/page.tsx#L103-L109)

```typescript
// Line 103-109 — THE PROBLEM IS HERE
useEffect(() => {
  if (state === "idle") {  // ← Only starts if state is "idle"
    start();
  }
  // eslint-disable-next-line react-hooks/exhaustive-deps
}, []); // ← Empty deps array: runs ONCE on mount
```

---

#### Step 6 — `useGeneration(tripId)` state reading
- **Expected:** `state` should be `"idle"` on first visit to the generate page
- **Actual:** ⛔ **FAILS** — `useGenerationStore` is a **module-level Zustand singleton**. It persists across client-side navigations. If the store is in `"cancelled"`, `"failed"`, or `"completed"` state from a prior session, `state !== "idle"`.
- **Evidence:** [generation.store.ts#L129](file:///d:/files/Travel%20Planner/apps/web/store/generation.store.ts#L129) — `create<...>()` at module level; no reset on navigation

The mapping in `useGeneration.ts` line 218:
```typescript
const state: GenerationState = machineState === "connecting" ? "starting" : machineState;
```

So `machineState = "cancelled"` → `state = "cancelled"`. The check `if (state === "idle")` fails.

---

#### Step 7 — Second `useEffect` fires: Cancellation Redirect
- **Expected:** This redirect only fires when the user explicitly cancels
- **Actual:** ⛔ **CRITICAL BUG** — This fires immediately on mount if the store is in `"cancelled"` state from a previous generation
- **Evidence:** [generate/page.tsx#L112-L116](file:///d:/files/Travel%20Planner/apps/web/app/%28app%29/trips/%5BtripId%5D/generate/page.tsx#L112-L116)

```typescript
// Line 112-116 — CAUSES THE DASHBOARD REDIRECT
useEffect(() => {
  if (state === "cancelled") {
    router.push(ROUTES.DASHBOARD); // ← FIRES IMMEDIATELY if stale "cancelled" state
  }
}, [state, router]);
```

This `useEffect` has `[state, router]` as dependencies, so it runs on **every render** where `state === "cancelled"`. Since the store is a singleton and persists, if the last generation was cancelled or even completed (and then the store was never reset), this effect fires immediately on mount of the next generation attempt and pushes to dashboard.

---

#### Steps 8-end — NEVER REACHED
- `start()` is never called → No `applyEvent("START")` → Store stays in stale state
- `subscribeToStream()` is never called → No HTTP POST to `/api/v1/generate`
- No SSE connection → No streaming → No itinerary
- Instead: immediate redirect to `/dashboard`

---

## Part 2: Root Cause

### Root Cause #1 (Primary — Direct Cause of Redirect)

**File:** [generate/page.tsx](file:///d:/files/Travel%20Planner/apps/web/app/%28app%29/trips/%5BtripId%5D/generate/page.tsx)  
**Lines:** 112–116  
**Function:** Anonymous `useEffect` (cancellation redirect)

```typescript
useEffect(() => {
  if (state === "cancelled") {
    router.push(ROUTES.DASHBOARD); // ← Fires on mount if store has stale "cancelled" state
  }
}, [state, router]);
```

**Why it fails:** The `useGenerationStore` is a module-level Zustand singleton. When the user navigates away (e.g., back to dashboard after a cancellation or after completing a trip), the store's `machineState` remains `"cancelled"` (or `"completed"`, `"failed"`). When the user creates a new trip and navigates to `/trips/{newId}/generate`, this effect runs immediately because `state === "cancelled"` is true from the stale state — and pushes right back to dashboard.

---

### Root Cause #2 (Secondary — Prevents Recovery)

**File:** [generate/page.tsx](file:///d:/files/Travel%20Planner/apps/web/app/%28app%29/trips/%5BtripId%5D/generate/page.tsx)  
**Lines:** 103–109  
**Function:** Auto-start `useEffect`

```typescript
useEffect(() => {
  if (state === "idle") {   // ← Guard fails when store is in non-idle state
    start();
  }
}, []);
```

**Why it fails:** The `if (state === "idle")` guard prevents `start()` from being called when the store is in any non-idle state. However, `start()` itself already calls `storeReset()` before setting state (see [useGeneration.ts#L131](file:///d:/files/Travel%20Planner/apps/web/hooks/useGeneration.ts#L131)), so the guard is overly restrictive. It should guard against re-entrant starts (already in `connecting`/`streaming`) but not against stale terminal states.

---

### Why This Specific Symptom

| User Action | Store State After | Next Generation Page Visit |
|---|---|---|
| First trip, no prior generation | `idle` | ✅ Works |
| User cancelled a generation | `cancelled` | ⛔ Instant redirect to dashboard |
| Generation failed | `failed` | ⛔ `start()` never called, no stream |
| Generation completed, user creates another trip | `completed` | ⛔ `start()` never called, no stream |

The most common real-world scenario: user cancelled during a previous trip → store is `"cancelled"` → next attempt instantly redirects to dashboard.

---

## Part 3: Implementation Plan

### Minimum Changes Required

> [!IMPORTANT]
> Only **one file** needs to be modified: `generate/page.tsx`. Zero changes to architecture, services, stores, or hooks.

---

#### [MODIFY] [generate/page.tsx](file:///d:/files/Travel%20Planner/apps/web/app/%28app%29/trips/%5BtripId%5D/generate/page.tsx)

**Change 1 — Auto-start `useEffect` (lines 103–109)**

Remove the `if (state === "idle")` guard. The `start()` function already handles reset internally (`storeReset()` is its first operation). The correct guard is to not start if already `connecting` or `streaming` (already active). This prevents double-start but allows starting from any terminal/stale state.

```typescript
// BEFORE (broken):
useEffect(() => {
  if (state === "idle") {
    start();
  }
  // eslint-disable-next-line react-hooks/exhaustive-deps
}, []);

// AFTER (fixed):
useEffect(() => {
  // start() calls storeReset() internally — safe to call from any terminal state.
  // Guard only against re-entrant starts (already connecting or streaming).
  const currentMachineState = useGenerationStore.getState().machineState;
  if (currentMachineState !== "connecting" && currentMachineState !== "streaming") {
    start();
  }
  // eslint-disable-next-line react-hooks/exhaustive-deps
}, []);
```

**Change 2 — Cancellation redirect `useEffect` (lines 112–116)**

Add a `mountedRef` guard so the cancellation redirect only fires on **subsequent** state changes, NOT on initial mount. This prevents stale `"cancelled"` state from triggering an instant redirect.

```typescript
// BEFORE (broken):
useEffect(() => {
  if (state === "cancelled") {
    router.push(ROUTES.DASHBOARD);
  }
}, [state, router]);

// AFTER (fixed):
const hasMountedRef = useRef(false);
useEffect(() => {
  if (!hasMountedRef.current) {
    hasMountedRef.current = true;
    return; // Skip on initial mount — state may be stale from previous session
  }
  if (state === "cancelled") {
    router.push(ROUTES.DASHBOARD);
  }
}, [state, router]);
```

---

### Why This Fix Is Surgical

- ✅ Preserves architecture (no store changes, no service changes, no hook changes)
- ✅ Preserves React Query (no mutation changes)
- ✅ Preserves Zustand (singleton stays as-is)
- ✅ Preserves `GenerationStreamService` (no streaming changes)
- ✅ Preserves existing UI (no rendering changes)
- ✅ Handles all stale states: cancelled, failed, completed
- ✅ Does not break the cancellation redirect for actual in-session cancellations

---

## Verification Plan

### Automated Tests
```bash
cd apps/web
npm run type-check
npm run test
npm run build
```

### Manual Verification
1. Register/Login
2. Complete wizard → "Plan My Trip"
3. Observe: stays on `/trips/{id}/generate`, shows skeleton → streaming → completion
4. Observe: after completion, navigate back to `/plan`, create another trip → same flow works
5. Test cancellation: click "Cancel Generation" → redirects to dashboard ✅
6. Test retry: after cancellation, create new trip → generation starts correctly ✅
