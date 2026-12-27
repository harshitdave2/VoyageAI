/**
 * GenerationError — error state display for the generation page.
 *
 * Shown when state === "failed".
 * Displays:
 *   - Danger-styled error card
 *   - Backend error message
 *   - Retry button (calls reset() then start() via props)
 *   - Back to dashboard button
 *
 * Retry flow: the parent page is responsible for calling reset() then start()
 * when the retry button is clicked. This component only fires the callback.
 */

"use client";

// ---------------------------------------------------------------------------
// Props
// ---------------------------------------------------------------------------

export interface GenerationErrorProps {
  /** Human-readable error message from the backend. */
  errorMessage: string | null;
  /** Called when the user clicks Retry (simple reset+start, for non-409 failures). */
  onRetry: () => void;
  /** Called when the user clicks Back to Dashboard. */
  onBack: () => void;
  /**
   * Optional: called when the trip is in FAILED status and needs a backend
   * reset before generation can be retried. When provided, a distinct
   * "Reset & Try Again" button is shown as the primary action.
   */
  onResetAndRetry?: () => void;
  /** True while the reset API call is in flight. */
  isResetting?: boolean;
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export function GenerationError({
  errorMessage,
  onRetry,
  onBack,
  onResetAndRetry,
  isResetting = false,
}: GenerationErrorProps) {
  return (
    <div
      role="alert"
      aria-live="assertive"
      aria-atomic="true"
      className="animate-fade-in motion-reduce:animate-none"
    >
      <div className="rounded-2xl border border-danger-600/30 bg-danger-900/20 p-8 text-center shadow-elevation-2">
        {/* Error icon */}
        <div
          aria-hidden="true"
          className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-full border border-danger-600/40 bg-danger-900/60 text-2xl"
        >
          ⚠️
        </div>

        {/* Heading */}
        <h2 className="text-lg font-bold text-danger-400">
          Generation Failed
        </h2>

        {/* Error message */}
        <p className="mt-2 text-sm text-slate-300">
          {errorMessage ?? "An unexpected error occurred during generation."}
        </p>

        {onResetAndRetry ? (
          <p className="mt-1 text-xs text-slate-500">
            This trip needs to be reset before it can be regenerated.
          </p>
        ) : (
          <p className="mt-1 text-xs text-slate-500">
            This may be a temporary issue. Try again or return to the dashboard.
          </p>
        )}

        {/* Actions */}
        <div className="mt-6 flex flex-col items-center gap-3 sm:flex-row sm:justify-center">
          {onResetAndRetry ? (
            <button
              id="reset-and-retry-btn"
              type="button"
              onClick={onResetAndRetry}
              disabled={isResetting}
              className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-5 py-2.5 text-sm font-medium text-white transition-colors hover:bg-brand-500 focus-visible:outline-brand-400 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isResetting ? (
                <>
                  <span
                    aria-hidden="true"
                    className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white"
                  />
                  Resetting…
                </>
              ) : (
                <>
                  <span aria-hidden="true">↺</span>
                  Reset &amp; Try Again
                </>
              )}
            </button>
          ) : (
            <button
              id="retry-generation-btn"
              type="button"
              onClick={onRetry}
              className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-5 py-2.5 text-sm font-medium text-white transition-colors hover:bg-brand-500 focus-visible:outline-brand-400"
            >
              <span aria-hidden="true">↺</span>
              Try Again
            </button>
          )}

          <button
            id="back-to-dashboard-btn"
            type="button"
            onClick={onBack}
            className="inline-flex items-center gap-2 rounded-xl border border-surface-700 bg-surface-800 px-5 py-2.5 text-sm font-medium text-slate-300 transition-colors hover:border-surface-600 hover:text-slate-100 focus-visible:outline-brand-400"
          >
            ← Back to Dashboard
          </button>
        </div>
      </div>
    </div>
  );
}
