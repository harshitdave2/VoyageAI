/**
 * GenerationHeader — top header for the generation page.
 *
 * Displays trip title, destination, day count, a colour-coded
 * status badge, and the cancel button.  The cancel button is
 * disabled when the stream is not active (nothing to cancel).
 *
 * All state comes from props — no Zustand access here.
 * The hook layer (page.tsx) owns state; this is pure presentation.
 */

"use client";


import { cn } from "@/lib/utils/cn";
import type { GenerationState } from "@/hooks/useGeneration";

// ---------------------------------------------------------------------------
// Status badge config
// ---------------------------------------------------------------------------

interface BadgeConfig {
  label: string;
  className: string;
}

const STATUS_BADGE: Record<GenerationState, BadgeConfig> = {
  idle:      { label: "Waiting",    className: "bg-surface-700 text-slate-400 border-surface-600" },
  starting:  { label: "Connecting", className: "bg-brand-900/60 text-brand-300 border-brand-700 animate-pulse" },
  streaming: { label: "Generating", className: "bg-brand-900/60 text-brand-300 border-brand-600" },
  completed: { label: "Complete",   className: "bg-success-900 text-success-400 border-success-600" },
  failed:    { label: "Failed",     className: "bg-danger-900 text-danger-400 border-danger-600" },
  cancelled: { label: "Cancelled",  className: "bg-surface-700 text-slate-400 border-surface-600" },
};

// ---------------------------------------------------------------------------
// Props
// ---------------------------------------------------------------------------

export interface GenerationHeaderProps {
  /** Trip title — shown as the page heading. */
  tripTitle?: string;
  /** Destination city for context. */
  destination?: string;
  /** Total number of days in the trip. */
  numDays?: number;
  /** Current generation state — drives the status badge. */
  state: GenerationState;
  /** Whether the cancel button should be interactive. */
  isActive: boolean;
  /** Called when the user clicks Cancel. */
  onCancel: () => void;
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export function GenerationHeader({
  tripTitle = "Your Trip",
  destination,
  numDays,
  state,
  isActive,
  onCancel,
}: GenerationHeaderProps) {
  const badge = STATUS_BADGE[state];

  return (
    <header
      className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between"
      role="banner"
    >
      {/* Left: Title + meta */}
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <h1
            id="generation-heading"
            className="text-xl font-bold text-slate-100 sm:text-2xl"
          >
            {tripTitle}
          </h1>

          {/* Status badge */}
          <span
            role="status"
            aria-live="polite"
            aria-atomic="true"
            aria-label={`Generation status: ${badge.label}`}
            className={cn(
              "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold tracking-wide",
              badge.className,
            )}
          >
            {(state === "streaming" || state === "starting") && (
              <span
                aria-hidden="true"
                className="h-1.5 w-1.5 rounded-full bg-brand-400 animate-pulse"
              />
            )}
            {badge.label}
          </span>
        </div>

        {/* Meta row */}
        <div
          className="mt-1.5 flex flex-wrap items-center gap-3 text-sm text-slate-400"
          aria-label="Trip details"
        >
          {destination && (
            <span className="flex items-center gap-1">
              <span aria-hidden="true">📍</span>
              {destination}
            </span>
          )}
          {numDays !== undefined && (
            <span className="flex items-center gap-1">
              <span aria-hidden="true">📅</span>
              {numDays} {numDays === 1 ? "day" : "days"}
            </span>
          )}
        </div>
      </div>

      {/* Right: Cancel button */}
      <div className="shrink-0">
        <button
          id="cancel-generation-btn"
          type="button"
          onClick={onCancel}
          disabled={!isActive}
          aria-label="Cancel itinerary generation"
          aria-disabled={!isActive}
          className={cn(
            "inline-flex items-center gap-2 rounded-xl border px-4 py-2 text-sm font-medium transition-all duration-150",
            isActive
              ? "border-danger-600/40 bg-danger-900/20 text-danger-400 hover:border-danger-500 hover:bg-danger-900/40 focus-visible:outline-danger-500"
              : "cursor-not-allowed border-surface-700 bg-surface-800/50 text-slate-600",
          )}
        >
          <span aria-hidden="true">✕</span>
          Cancel
        </button>
      </div>
    </header>
  );
}
