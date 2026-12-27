/**
 * ProgressPanel — reusable generation progress display.
 *
 * Shows:
 *   - Animated progress bar (CSS transition, not layout-shifting)
 *   - Current percentage
 *   - Current step label (from the last StatusChunk)
 *   - Step counter ("Step N of M")
 *   - Backend status message
 *
 * All values come from useGeneration() via props — zero Zustand access.
 *
 * Accessibility:
 *   - role="progressbar" with aria-valuenow / min / max
 *   - aria-live="polite" for status announcements to screen readers
 *   - Reduced motion respected via CSS
 */

"use client";

import { cn } from "@/lib/utils/cn";

// ---------------------------------------------------------------------------
// Props
// ---------------------------------------------------------------------------

export interface ProgressPanelProps {
  /** Progress percentage 0–100. */
  progress: number;
  /** Current backend status message. */
  currentStep: string | null;
  /** Step index (1-based). */
  stepIndex?: number;
  /** Total steps. */
  totalSteps?: number;
  /** Whether the stream is actively running. */
  isActive: boolean;
  /** Whether generation is complete. */
  isComplete?: boolean;
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export function ProgressPanel({
  progress,
  currentStep,
  stepIndex,
  totalSteps,
  isActive,
  isComplete = false,
}: ProgressPanelProps) {
  const clampedProgress = Math.min(100, Math.max(0, progress));
  const showStepCounter = stepIndex !== undefined && totalSteps !== undefined;

  return (
    <section
      aria-labelledby="progress-heading"
      className="rounded-2xl border border-white/5 bg-surface-900 p-5 sm:p-6"
    >
      {/* Header row */}
      <div className="flex items-center justify-between gap-4">
        <h2
          id="progress-heading"
          className="text-sm font-semibold text-slate-200"
        >
          {isComplete ? "✓ Complete" : isActive ? "Generating itinerary…" : "Progress"}
        </h2>

        <span
          aria-label={`${clampedProgress}% complete`}
          className={cn(
            "text-2xl font-bold tabular-nums transition-all duration-700",
            isComplete ? "text-success-400" : "text-brand-400",
          )}
        >
          {clampedProgress}%
        </span>
      </div>

      {/* Progress bar */}
      <div className="mt-3">
        <div
          role="progressbar"
          aria-valuenow={clampedProgress}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label="Itinerary generation progress"
          className="relative h-2.5 w-full overflow-hidden rounded-full bg-surface-700"
        >
          <div
            className={cn(
              "absolute inset-y-0 left-0 rounded-full transition-all duration-700 ease-out",
              "[transition-property:width] motion-reduce:transition-none",
              isComplete
                ? "bg-gradient-to-r from-success-600 to-success-400"
                : "bg-gradient-to-r from-brand-600 to-brand-400",
              isActive && !isComplete && "animate-pulse-slow",
            )}
            style={{ width: `${clampedProgress}%` }}
          />
        </div>
      </div>

      {/* Step info */}
      <div className="mt-3 flex items-center justify-between gap-2">
        <p
          aria-live="polite"
          aria-atomic="true"
          className="text-sm font-medium text-slate-100 truncate"
        >
          {currentStep ?? (isActive ? "Connecting to AI…" : "Waiting to start…")}
        </p>

        {showStepCounter && (
          <span
            aria-label={`Step ${stepIndex} of ${totalSteps}`}
            className="shrink-0 text-xs font-medium text-slate-500"
          >
            {stepIndex} / {totalSteps}
          </span>
        )}
      </div>
    </section>
  );
}
