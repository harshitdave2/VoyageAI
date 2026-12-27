# VoyageAI — Reproduction & Forensic Runtime Report

This report summarizes the runtime behavior, errors, and fallback paths observed during the forensic reproduction steps.

---

## 1. Backend Server Offline (Port 8000 Vacant)

### Observed Error
When clicking the **Plan My Trip** button during the initial browser run, the UI displayed:
`Something went wrong: Unable to reach the server. Please check your connection.`

The browser console logs recorded:
```
[log] [1] Submit clicked
[log] [2] Payload built Object
[log] [3] Sending POST /api/v1/trips { ... }
[log] [5] Mutation failed Object
```

### Forensic Port & Process Analysis
A native Windows TCP port scan was executed to locate listening processes:
- `3000` (Next.js frontend) was active.
- `5432` (PostgreSQL database) was active.
- **Port 8000 (FastAPI Backend) was completely vacant.**
- Process search (`Get-Process | Where-Object {$_.Name -match "python|uvicorn|fastapi|api|venv"}`) confirmed that no Python or Uvicorn processes were running on the host system.

### Fallback Behavior
The frontend API client wrapper (`lib/api/request.ts`) successfully caught the connection rejection (`AxiosError`), normalized it using `normalizeApiError()` to `ApiError` with the code `"network_error"`, and fell back to rendering the static error alert banner in `WizardStep6Review.tsx`.

### Resolution for Testing
The FastAPI backend server was started manually as a background process:
- **Cwd:** `apps/api`
- **Command:** `..\..\.venv\Scripts\python -m uvicorn main:app --host 127.0.0.1 --port 8000`
- **Status:** Started successfully, listening on `http://127.0.0.1:8000`.

---

## 2. Stale State Redirect (Zustand Singleton Persistence)

### Observed Error
Once the backend was brought online, subsequent page navigations to `/trips/{tripId}/generate` triggered an immediate redirect back to the `/dashboard` route.

### Root Cause
- `useGenerationStore` is a client-side module-level Zustand store (singleton).
- When a user previously clicks "Cancel Generation" or completes a generation, `machineState` is transitioned to a terminal state (such as `"cancelled"`).
- Since Next.js uses client-side routing, this store is never garbage collected or reset between route transitions.
- On loading a new generation page:
  1. The page's auto-start `useEffect` is guarded by `state === "idle"`. Since the store has a stale terminal state, `start()` is never called.
  2. The page's redirect `useEffect` runs on mount:
     ```typescript
     if (state === "cancelled") {
       router.push(ROUTES.DASHBOARD);
     }
     ```
     Because the state is stale from the previous run, this effect fires immediately, causing the redirect to `/dashboard` before the page skeleton is replaced by live stream events.

---

## 3. Profile Page Infinite Skeleton Loop

### Observed Fallback
If the profile page fails to fetch `/auth/me` due to a transient error, the page gets stuck rendering the loading skeleton indefinitely, with no error feedback.

### Root Cause
`app/(app)/profile/page.tsx` checks both `isLoading` and user authentication status:
```typescript
if (isLoading) return <ProfileSkeleton />;
if (!user || !isAuthenticated) return <ProfileSkeleton />;
```

In `AuthProvider.tsx`, `hydrateSession` executes the following logic:
- If `authService.me()` throws a transient network or server error, it is caught and swallowed by an inner empty `catch {}` block so the local session is not deleted.
- The `finally` block runs: `setLoading(false)`.
- Consequently: `user = null`, `isAuthenticated = false`, but `isLoading = false`.
- The profile page bypasses the `isLoading` check but fails the `!user || !isAuthenticated` check.
- It returns `<ProfileSkeleton />` permanently without throwing or displaying an error alert.

---

## 4. API Schema Type Inconsistency (Divergence)

### Observed Discrepancy
Statically, there is a discrepancy in how `CreateTripResponse` is defined in the workspace:
- **`apps/web/services/trip.service.ts`:**
  ```typescript
  export interface CreateTripResponse {
    trip_id: string;
    status: string;
    message: string;
  }
  ```
- **`packages/shared-types/src/api.ts`:**
  ```typescript
  export interface CreateTripResponse {
    trip_id: string;
    status: "pending";
    stream_url: string;
  }
  ```

### Impact
The backend sends `stream_url` and not `message`. Because `useWizardSubmit.ts` only references the `trip_id` property, this mismatch does not crash the runtime, but it introduces a static type contract violation.
