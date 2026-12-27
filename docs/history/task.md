# VoyageAI — Task Tracker

---

## Phase 9K — Profile & Settings

### Store
- [x] `store/settings.store.ts` — Zustand settings store (preferences, theme, notifications) with `persist`
- [x] `store/index.ts` — Exported `useSettingsStore`, `ThemeOption`

### Components — `components/profile/`
- [x] `ToggleSetting.tsx` — Accessible toggle control with label, description, id, aria attrs, keyboard support
- [x] `ProfileCard.tsx` — Generic card wrapper with title/subtitle slot
- [x] `ProfileHeader.tsx` — Avatar placeholder (initials fallback), full name, email, role badge, member since, verified badge
- [x] `PreferenceCard.tsx` — Currency, transport, accommodation, dietary, pace selects wired to `useSettingsStore`
- [x] `AccountSection.tsx` — Read-only profile fields, active session panel, Logout button (reuses `useAuth`)
- [x] `SecuritySection.tsx` — Password indicator, disabled Change Password button with "Coming soon" badge
- [x] `NotificationSection.tsx` — Email updates, trip reminders, AI recommendations toggles via `useSettingsStore`
- [x] `AppearanceSection.tsx` — Light / Dark / System theme radio group wired to `useSettingsStore`
- [x] `ProfileSkeleton.tsx` — Loading state skeleton
- [x] `ProfileError.tsx` — Error boundary fallback
- [x] `index.ts` — Barrel export for all profile components

### Page
- [x] `app/(app)/profile/page.tsx` — Orchestrator with tab navigation (Account, Preferences, Appearance, Notifications, Security), reuses `useAuth`, renders skeleton/error states

### Tests (Implemented, Not Executed)
- [x] `tests/components/profile/ProfileHeader.test.tsx`
- [x] `tests/components/profile/PreferenceCard.test.tsx`
- [x] `tests/components/profile/ToggleSetting.test.tsx`
- [x] `tests/components/profile/AppearanceSection.test.tsx`
- [x] `tests/components/profile/AccountSection.test.tsx`
- [x] `tests/app/profile/profile-page.test.tsx`
- [x] `tests/stores/settings.store.test.ts`

### Validation
- [x] `npm run type-check` — ✅ clean
- [x] `npm run test` — ✅ 70 files, 857 tests, 0 failures
- [x] `npm run build` — ✅ build successful, 0 warnings

---

## Phase 9L — Trip Lifecycle & Management

### Components — `components/trip/` (Rewritten / Enhanced)
- [x] `DeleteDialog.tsx` — Fixed broken import, design-system `Button`, role/aria attrs, danger icon, `tripName` prop
- [x] `ArchiveDialog.tsx` — `Button` component, accessibility attrs, warning icon, improved disabled-state banner
- [x] `DuplicateDialog.tsx` — `Button` component, accessibility attrs, info callout, `tripName` prop
- [x] `CancelGenerationDialog.tsx` — `Button` component, fixed `bg-danger-*` class, `disabled` prop with clear messaging
- [x] `RetryGenerationDialog.tsx` — `Button` component, accessibility attrs, refresh icon
- [x] `TripActions.tsx` — Centralized `STATUS_ACTION_CONFIG`, `Button`, fixed unused imports, `RetryGenerationDialog` rendered, `onRetryGeneration` prop, close guard
- [x] `TripHeader.tsx` — Enhanced: formatted date range, traveler count right column

### Components — `components/trip/` (Pre-existing, Verified)
- [x] `TripSummary.tsx` — Budget, dates, travelers, preferences
- [x] `TripTimeline.tsx` — Visual lifecycle progression per status
- [x] `TripHistory.tsx` — Activity log (backend-derived when available)
- [x] `TripStatusBadge.tsx` — Status → label/style centralized config
- [x] `TripSkeleton.tsx` — Loading state skeleton
- [x] `TripError.tsx` — Error boundary fallback
- [x] `index.ts` — Barrel export

### Hooks
- [x] `hooks/useTrip.ts` — Added `useDeleteTrip` and `useUpdateTrip` mutation hooks
- [x] `hooks/index.ts` — Exported `useDeleteTrip`, `useUpdateTrip`

### Pages
- [x] `app/(app)/trips/[tripId]/page.tsx` — Rewrote to use mutation hooks, `useQueryClient` for cache invalidation, wired `onRetryGeneration`

### Tests (Implemented, Not Executed)
- [x] `tests/components/trip/DeleteDialog.test.tsx` — isOpen=false, role=dialog, tripName prop, loading state
- [x] `tests/components/trip/DuplicateDialog.test.tsx` — isOpen=false, role=dialog, tripName prop, all buttons
- [x] `tests/components/trip/TripActions.test.tsx` — All 5 statuses, dialog open/close, Duplicate dialog
- [x] `tests/components/trip/TripHeader.test.tsx` — Dates, traveler count (singular/plural), status badge
- [x] `tests/components/trip/TripTimeline.test.tsx` — All 5 statuses covered
- [x] `tests/app/trips/[tripId]/trip-page.test.tsx` — New hook mocks, undefined-data state, full success state

### Validation
- [x] `npm run type-check` — ✅ clean (fixed: 6 errors — `toast(msg, variant)` → `toast.success/error(msg)`)
- [x] `npm run test` — ✅ 76 files, 894 tests, 0 failures (fixed: 3 regressions)
- [x] `npm run build` — ✅ build successful, 0 warnings

---

## Phase 9M-A — Product Stabilization

### Task 1 — Plan My Trip Stabilization
- [x] Root cause identified (Runtime): `isApiError` used in `useWizardSubmit.ts` catch block but never imported (ReferenceError at runtime).
- [x] Fixed: Added `import { isApiError } from "@/lib/api"` to `hooks/useWizardSubmit.ts`.
- [x] Fixed: Added `createTripMutation` to `useCallback` deps array (stale closure).
- [x] Root cause identified (Type mismatch): Backend `POST /api/v1/trips` returns `trip_id`, but frontend local interface `CreateTripResponse` incorrectly typed it as `id: string`. This caused `useWizardSubmit` to read `tripResponse.id`, resulting in `undefined` and routing the user to `/trips/undefined/generate`.
- [x] Fixed: Added `CreateTripResponse` interface in `services/trip.service.ts` matching the backend schema (`trip_id`).
- [x] Fixed: Updated `useCreateTrip` in `hooks/useTrip.ts` to use the correct `CreateTripResponse`.
- [x] Fixed: Removed faulty local interface in `hooks/useWizardSubmit.ts`, imported correct type, and updated property access to `tripResponse.trip_id`.

### Task 2 — Profile Page Stabilization
- [x] Root cause identified: `authService.me()` swallowed ALL errors returning `null`, causing `clearUser()` on transient network failures → `isAuthenticated=false` → profile error state for authenticated users.
- [x] Fixed: `services/auth.service.ts` — `me()` now returns `null` only on genuine 401 (unauthorized), rethrows other errors.
- [x] Fixed: `components/providers/AuthProvider.tsx` — `hydrateSession` uses nested try/catch: outer handles refresh failure, inner handles me() failure separately (transient me() errors no longer clear session).
- [x] Fixed: `components/providers/AuthProvider.tsx` — Added `finally` block to guarantee `setLoading(false)` even on cancellation.
- [x] Fixed: `app/(app)/profile/page.tsx` — Profile error condition now only triggers on explicit `error` from auth actions, not on `!isAuthenticated` alone (protected route — transient state shows skeleton).
- [x] Tests: Added `AuthProvider.test.tsx` coverage for transient `me()` failures during hydration and login.

### Task 3 — Logout Stabilization
- [x] Root cause identified: `logout()` in `AuthProvider.tsx` did not clear the React Query cache, leaving stale trip/profile data accessible after logout.
- [x] Fixed: `components/providers/AuthProvider.tsx` — `useQueryClient` imported, `queryClient.clear()` called in `logout()` finally block before redirect.

### Task 4 — Navigation Stabilization
- [x] Root cause identified: `session_expired` handler in `AuthProvider.tsx` only redirected for static routes in `ROUTE_META`, missing dynamic `/trips/*` paths.
- [x] Fixed: `components/providers/AuthProvider.tsx` — `session_expired` handler now also handles `/trips/` prefix routes and clears React Query cache.
- [x] Fixed: Session expiry returnUrl now uses `URL` + `searchParams.set()` (consistent with middleware.ts, avoids double-encoding).

### Files Modified
- `hooks/useWizardSubmit.ts`
- `hooks/useTrip.ts`
- `services/auth.service.ts`
- `services/trip.service.ts`
- `components/providers/AuthProvider.tsx`
- `app/(app)/profile/page.tsx`
- `tests/providers/AuthProvider.test.tsx`
