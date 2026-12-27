/**
 * Trip Generation Page — /trips/[tripId]/generate
 *
 * Phase 9H-C: Complete live generation experience.
 *
 * Architecture:
 *   - Consumes useGeneration(tripId) as the single stream interface.
 *   - Reads trip metadata via useTrip(tripId) for TripSummaryCard.
 *   - All state flows down to components as props — zero direct Zustand
 *     access in this file (useGeneration() handles that internally).
 *   - Navigates to /trips/{tripId}/itinerary/{itineraryId} on completion.
 *   - Navigates to /dashboard on cancellation.
 *
 * State machine visible states:
 *   idle / starting → GenerationSkeleton
 *   streaming       → Full live layout
 *   completed       → CompletionBanner (auto-navigate after 2s)
 *   failed          → GenerationError (retry = reset() + start())
 *   cancelled       → redirect to dashboard immediately
 *
 * Performance:
 *   - selectDaysArray only called via useMemo when events change
 *   - ExplanationChunks filtered once with useMemo
 *   - DayStreamCard is React.memo'd — stable references prevent re-renders
 *   - useGenerationStore selectors are granular — only affected slices update
 */

"use client";

import {destinations} from "@/lib/route";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { useGeneration } from "@/hooks/useGeneration";
import { useGenerationStore, selectDaysArray } from "@/store/generation.store";
import { useTrip, useResetTrip } from "@/hooks/useTrip";
import { buildItineraryPath, ROUTES } from "@/routes";
import type { ExplanationChunk, StatusChunk } from "@/lib/types";

import {
  GenerationHeader,
  TripSummaryCard,
  ProgressPanel,
  GenerationTimeline,
  DayStreamCard,
  ExplanationPanel,
  CompletionBanner,
  GenerationError,
  GenerationSkeleton,
  CancelDialog,
} from "@/components/generation";

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------

export default function TripGeneratePage() {
  const params = useParams();
  const router = useRouter();
  const tripId = params.tripId as string;

  // ── Streaming engine (the only place we touch useGeneration) ────────────
  const {
    state,
    chunks,
    progress,
    currentStep,
    itineraryId,
    errorMessage,
    completed,
    isActive,
    start,
    cancel,
    reset,
  } = useGeneration(tripId);

  // ── Trip metadata (for TripSummaryCard) ─────────────────────────────────
  // Note: useTrip is Phase 9D — may not resolve yet; component handles undefined
  const { data: tripData } = useTrip(tripId);
  const trip = tripData;

  // ── Derived state via Zustand selectors ─────────────────────────────────
  // selectDaysArray returns a stable sorted array without re-sorting every render
  const days = useGenerationStore(selectDaysArray);

  // Filter ExplanationChunks — only re-computed when chunks array reference changes
  const explanationChunks = useMemo(
    () => chunks.filter((c): c is ExplanationChunk => c.type === "explanation"),
    [chunks],
  );

  // Derive step counter from last StatusChunk
  const lastStatus = useMemo(
    () =>
      [...chunks]
        .reverse()
        .find((c): c is StatusChunk => c.type === "status"),
    [chunks],
  );

  // ── Dialog state ────────────────────────────────────────────────────────
  const [showCancelDialog, setShowCancelDialog] = useState(false);

  /**
   * hasMounted tracks whether this page instance has completed its first
   * render cycle. Used by the cancellation-redirect effect to distinguish
   * between:
   *   - stale `cancelled` state left in the singleton store from a previous
   *     trip (hasMounted.current === false → do NOT redirect)
   *   - a real in-session cancel triggered by the user on THIS page
   *     (hasMounted.current === true → redirect is valid)
   */
  const hasMounted = useRef(false);

  // ── FIX 1 & 2: Auto-start generation on mount ────────────────────────
  //
  // start() internally calls storeReset() + applyEvent("START"), which
  // clears any stale terminal state from a previous session and transitions
  // to 'connecting'. We do NOT call reset() separately here because:
  //   1. start() already resets the store.
  //   2. reset() used to cancel any active subscription, which under React
  //      Strict Mode would abort the live stream opened by Mount #1.
  //
  // The GenerationStreamService is idempotent: if a stream is already live
  // for this tripId, subscribeToStream() attaches a new subscriber to it
  // instead of firing a second POST /generate.
  //
  // hasMounted.current is reset to false here to disarm the cancellation-
  // redirect guard for this mount cycle. Under React Strict Mode, refs
  // persist across the synthetic unmount, so without this reset, the guard
  // would be armed on the second (real) mount even before the setter effect
  // runs — which would cause the redirect to fire if state is 'cancelled'
  // due to the Strict Mode cleanup having aborted the stream.
  //
  // Dependencies: intentionally empty — runs exactly once per mount.
  useEffect(() => {
    hasMounted.current = false; // Re-arm guard for this mount cycle
    start();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // ── FIX 3: Cancellation redirect — guarded against stale mount state ────
  //
  // Root cause: When the store holds a stale `cancelled` state from a
  // previous trip, this effect fires immediately on mount and redirects
  // the user to dashboard before the new generation even starts.
  //
  // Fix: hasMounted.current starts as false on each mount (reset above).
  // The redirect effect checks it and bails on mount. The setter effect
  // (declared second, runs after in React's effect flush order) then sets
  // it to true, so every subsequent state change — including a real user
  // cancel — passes the guard and redirects normally.
  //
  // Preserved behaviour: A user who cancels during THIS session still gets
  // redirected — hasMounted.current is true by the time cancel() fires.
  useEffect(() => {
    if (!hasMounted.current) {
      // First-render pass: state may be stale from a previous session or
      // from a Strict Mode cleanup cycle. Bail out without redirecting.
      return;
    }

    if (state === "cancelled") {
      router.push(ROUTES.DASHBOARD);
    }
  }, [state, router, tripId]);

  // Runs after the redirect effect on every render. On the first render this
  // is a no-op (redirect already bailed). On all subsequent renders the
  // redirect effect above will see hasMounted.current === true and act.
  useEffect(() => {
    hasMounted.current = true;
  });

  // ── Callbacks ────────────────────────────────────────────────────────────

  const handleCancelRequest = useCallback(() => {
    if (isActive) {
      setShowCancelDialog(true);
    }
  }, [isActive]);

  const handleCancelConfirm = useCallback(() => {
    setShowCancelDialog(false);
    cancel();
  }, [cancel]);

  const handleCancelDismiss = useCallback(() => {
    setShowCancelDialog(false);
  }, []);

  const handleRetry = useCallback(() => {
    reset();
    start();
  }, [reset, start]);

  // ── R2: FAILED trip recovery ─────────────────────────────────────────────
  //
  // When a trip is in FAILED status, POST /generate returns 409. The error
  // message from the stream service will contain "HTTP 409". In that case
  // we surface a "Reset & Try Again" button that:
  //   1. Calls PATCH /trips/{tripId}/reset (sets status → PENDING)
  //   2. On success, calls reset() + start() to restart the stream.
  //
  // If the reset itself fails (e.g. trip was already PENDING), handleRetry
  // is called as a fallback — the user will see a new 409 error or success.
  const { mutateAsync: resetTripMutation, isPending: isResetting } =
    useResetTrip();

  // True when the failure was a 409 Conflict (trip in non-PENDING state).
  const isConflict = Boolean(
    errorMessage && errorMessage.includes("HTTP 409"),
  );

  const handleResetAndRetry = useCallback(async () => {
    try {
      await resetTripMutation(tripId);
      // Reset succeeded — trip is now PENDING. Restart generation.
      reset();
      start();
    } catch {
      // Reset failed (e.g. trip is already PENDING or in another state).
      // Fall back to a normal retry — the user will see a clear error if it
      // still cannot generate.
      reset();
      start();
    }
  }, [resetTripMutation, tripId, reset, start]);

  const handleBack = useCallback(() => {
    router.push(ROUTES.DASHBOARD);
  }, [router]);

  const handleNavigateToItinerary = useCallback(() => {
    if (itineraryId) {
      router.push(buildItineraryPath(tripId, itineraryId));
    }
  }, [router, tripId, itineraryId]);

  // ── Derived display values ───────────────────────────────────────────────
  const tripTitle = trip?.destination_city
    ? `Trip to ${destinations(trip)}`
    : "Generating Your Itinerary";

  const isLoadingState = state === "idle" || state === "starting";
  const isFailedState  = state === "failed";

  // ── Skeleton state ──────────────────────────────────────────────────────
  if (isLoadingState) {
    return (
      <>
        <div className="animate-fade-in space-y-6">
          <GenerationSkeleton />
        </div>
        {/* Cancel dialog (unlikely in loading state but safe) */}
        <CancelDialog
          isOpen={showCancelDialog}
          onConfirm={handleCancelConfirm}
          onClose={handleCancelDismiss}
        />
      </>
    );
  }

  // ── Error state ──────────────────────────────────────────────────────────
  if (isFailedState) {
    return (
      <div className="animate-fade-in space-y-6">
        <GenerationHeader
          tripTitle={tripTitle}
          destination={trip?destinations(trip):undefined}
          numDays={trip?.num_days}
          state={state}
          isActive={false}
          onCancel={handleCancelRequest}
        />
        <GenerationError
          errorMessage={errorMessage}
          onRetry={handleRetry}
          onBack={handleBack}
          onResetAndRetry={isConflict ? handleResetAndRetry : undefined}
          isResetting={isResetting}
        />
      </div>
    );
  }

  // ── Completion state ─────────────────────────────────────────────────────
  if (completed) {
    return (
      <div className="animate-fade-in space-y-6">
        <GenerationHeader
          tripTitle={tripTitle}
          destination={trip?destinations(trip):undefined}
          numDays={trip?.num_days}
          state={state}
          isActive={false}
          onCancel={handleCancelRequest}
        />
        <ProgressPanel
          progress={100}
          currentStep="Itinerary saved successfully!"
          isActive={false}
          isComplete={true}
          stepIndex={10}
          totalSteps={10}
        />
        <CompletionBanner onNavigate={handleNavigateToItinerary} delayMs={2000} />
        {/* Show day cards generated */}
        {days.length > 0 && (
          <div className="space-y-4">
            {days.map((dayChunk) => (
              <DayStreamCard key={dayChunk.day} dayChunk={dayChunk} animateIn={false} />
            ))}
          </div>
        )}
      </div>
    );
  }

  // ── Streaming / main layout ──────────────────────────────────────────────
  return (
    <>
      <div className="animate-fade-in space-y-6">
        {/* Header */}
        <GenerationHeader
          tripTitle={tripTitle}
          destination={trip?destinations(trip):undefined}
          numDays={trip?.num_days}
          state={state}
          isActive={isActive}
          onCancel={handleCancelRequest}
        />

        {/* Main grid: sidebar + content */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">

          {/* ── Left column: summary + progress + timeline ─────────────── */}
          <aside className="space-y-6 lg:col-span-1">
            <TripSummaryCard trip={trip} />

            <ProgressPanel
              progress={progress}
              currentStep={currentStep}
              isActive={isActive}
              isComplete={completed}
              stepIndex={lastStatus?.step}
              totalSteps={lastStatus?.total_steps}
            />

            <GenerationTimeline
              currentStep={currentStep}
              isComplete={completed}
            />
          </aside>

          {/* ── Right column: day cards + explanation ─────────────────── */}
          <div className="space-y-6 lg:col-span-2">
            {/* AI Explanation */}
            <ExplanationPanel chunks={explanationChunks} />

            {/* Streaming day cards */}
            <section
              aria-label="Generated itinerary days"
              aria-live="polite"
              aria-relevant="additions"
            >
              {days.length === 0 ? (
                <div className="rounded-2xl border border-white/5 bg-surface-900/50 p-8 text-center">
                  <p
                    aria-live="polite"
                    className="text-sm text-slate-500"
                  >
                    Waiting for AI to generate your itinerary…
                  </p>
                </div>
              ) : (
                <div className="space-y-4">
                  {days.map((dayChunk) => (
                    <DayStreamCard
                      key={dayChunk.day}
                      dayChunk={dayChunk}
                      animateIn={true}
                    />
                  ))}
                </div>
              )}
            </section>
          </div>
        </div>

        {/* Bottom action bar */}
        <div
          role="navigation"
          aria-label="Generation actions"
          className="flex items-center justify-between border-t border-white/5 pt-4"
        >
          <button
            type="button"
            onClick={handleBack}
            className="text-sm text-slate-500 transition-colors hover:text-slate-300 focus-visible:outline-brand-400"
          >
            ← Back to Dashboard
          </button>

          {isActive && (
            <button
              id="bottom-cancel-btn"
              type="button"
              onClick={handleCancelRequest}
              className="text-sm text-danger-500 transition-colors hover:text-danger-400 focus-visible:outline-danger-500"
              aria-label="Cancel generation"
            >
              Cancel Generation
            </button>
          )}
        </div>
      </div>

      {/* Cancel confirmation dialog (portal-like positioning) */}
      <CancelDialog
        isOpen={showCancelDialog}
        onConfirm={handleCancelConfirm}
        onClose={handleCancelDismiss}
      />
    </>
  );
}
