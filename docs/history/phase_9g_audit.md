# Phase 9G End-to-End Verification Audit

**Objective:** Prove that the Trip Wizard works correctly in realistic user scenarios.
**Recommendation:** ISSUES REMAIN

---

## 1. Verification Matrix

| Scenario | Status | Evidence |
|----------|--------|----------|
| **1. Route Protection** | PASS | `middleware.ts` enforces Layer 1 protection using `ROUTE_META` (`requiresAuth: true` for `/plan`). Redirects to `/login?returnUrl=/plan`. |
| **2. Happy Path Wizard** | PASS | Stepper advances correctly using `nextStep` from `wizard.store.ts` which updates `currentStep` and `completedSteps`. |
| **3. Budget Validation** | PASS | `WizardStep4Budget.tsx` correctly calculates `minBudget` and disables Next button with `disabled={Boolean(budgetError)}`. |
| **4. Date Validation** | PASS | `WizardStep2Dates.tsx` implements correct validation logic, preventing progression via `Object.keys(errs).length > 0` block in `handleNext()`. |
| **5. Dietary Conflict Validation** | PASS | `WizardStep5Preferences.tsx` checks `DIETARY_INCOMPATIBLE_PAIRS` and displays inline errors on the `MultiSelect` component. |
| **6. Draft Persistence** | PASS | `wizard.store.ts` implements Zustand `persist` middleware using `sessionStorage` with a customized `partialize` filter. |
| **7. Draft Recovery UX** | FAIL | The `hasDraft` property exists in `useWizard`, but it is completely unused. No "Resume / Start Fresh" UI is rendered anywhere in `PlanPage`. |
| **8. Review Page Integrity** | PASS | `WizardStep6Review.tsx` maps all store values correctly, uses `onEdit={wizard.goToStep}` to navigate back, and no fields are missing. |
| **9. Trip Creation** | FAIL | Payload matches schema, but `useWizardSubmit.ts` makes a direct `apiPost` call, bypassing React Query entirely. |
| **10. Backend Validation Errors** | PASS | `useWizardSubmit.ts` correctly catches 422 errors, extracts field errors, maps them via `fieldToStep()`, and navigates to the offender. |
| **11. Generation Handoff** | PASS | Upon successful trip creation, the submit hook correctly runs `router.push(/trips/${tripId}/generate)`. |
| **12. Auth Expiration During Wizard** | FAIL | If session expires, the POST request gets 401. `apiClient` emits `session_expired` to `AuthProvider` which sets `isAuthenticated: false`. However, no component (e.g., `AppShell`, `RouteGuard`) is listening to perform a client-side redirect. The user is left on the wizard with a generic network error. |
| **13. Build Integrity** | PASS | `type-check`, `test` (388 passed), and `build` (Next.js compilation) all completed successfully with zero errors. |
| **14. Architecture Audit** | FAIL | `useWizardSubmit` hook contains direct API calls (`apiPost`), violating the architectural rule of using services/React Query. |
| **15. Performance Audit** | PARTIAL | `useWizard.ts` extracts the entire store (`const store = useWizardStore();`) instead of using fine-grained selectors, causing all wizard components to re-render on every keystroke. |

---

## 2. Defects Found

### Critical
- **Draft Recovery UX Missing:** The user is never prompted to resume or clear their draft. If they have a draft in `sessionStorage`, they are forcefully thrown into their previous state without consent.
- **Auth Expiration Unhandled:** `isAuthenticated: false` does not trigger a client-side route guard. The user remains stranded on protected pages after token revocation.

### High
- **Direct API Calls in UI Layer:** `useWizardSubmit.ts` bypasses React Query and the Service Layer, injecting `apiPost` directly into a UI Hook.

### Medium
- **Performance / Full Re-renders:** `useWizard` does not use Zustand selectors. Typing in the mobility notes text area causes the entire page (including Stepper and Review components) to re-render on every keystroke.

### Low
- **Missing Fallback Route for Review:** If a user jumps directly to the review step via URL manipulation without filling out previous steps, there is no route guard to redirect them to Step 1.

---

## 3. Architectural Concerns

1. **React Query Bypass:** The core mutation of Phase 9G (Trip Creation) does not use `@tanstack/react-query`. This breaks caching, invalidation, and optimistic update patterns established in the frontend architecture.
2. **Missing Client-Side Route Guard:** While Layer 1 (Middleware) protects against hard navigations, Layer 2 (React State) lacks a mechanism to redirect users mid-session if their tokens expire. 

---

## 4. Production Readiness

**Rate: 65%** for Wizard Feature.

The core business logic and validations are pristine. However, missing Draft Recovery UX, missing client-side auth redirection, and severe architectural violations (React Query bypass, massive re-renders) prevent this from being production-ready.

---

## 5. Recommendation

**ISSUES REMAIN**

---

## 6. Next Phase Recommendation

*(Skipped per requirement since status is not VERIFIED COMPLETE)*
