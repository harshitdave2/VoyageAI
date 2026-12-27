/**
 * ErrorFallback — default fallback UI for ErrorBoundary.
 *
 * Shown when a component subtree crashes during rendering.
 * Provides a minimal, non-crashing UI that lets the user retry.
 *
 * Phase 9C: Replace with a branded design system component.
 */

"use client";

import type { ErrorBoundaryFallbackProps } from "./ErrorBoundary";

export function ErrorFallback({ error, resetError }: ErrorBoundaryFallbackProps) {
  return (
    <div
      role="alert"
      className="flex flex-col items-center justify-center gap-4 rounded-2xl border border-red-500/20 bg-red-500/5 px-6 py-12 text-center"
    >
      <div className="text-4xl" aria-hidden="true">
        ⚠
      </div>
      <div>
        <h2 className="text-base font-semibold text-slate-200">
          Something went wrong
        </h2>
        <p className="mt-1 text-sm text-slate-400">
          {error.message || "An unexpected error occurred."}
        </p>
      </div>
      <button
        onClick={resetError}
        className="rounded-lg border border-white/10 bg-surface-800 px-4 py-2 text-sm font-medium text-slate-300 transition-colors hover:bg-surface-700 hover:text-slate-100"
      >
        Try again
      </button>
    </div>
  );
}
