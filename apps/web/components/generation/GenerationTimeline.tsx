/**
 * GenerationTimeline — vertical stepper matching the backend orchestrator phases.
 *
 * Maps incoming StatusChunks to known generation phases.
 * Each phase is marked completed, current, or pending based on the
 * currentStep message string from useGeneration().
 *
 * Phase labels are matched by partial, case-insensitive substring so the
 * component stays resilient to minor backend message changes.
 *
 * Architecture: receives only `currentStep` (string | null) and `progress`
 * as props — no direct Zustand access.
 */

"use client";

import { useMemo } from "react";
import { TimelineItem, type TimelineItemStatus } from "./TimelineItem";

// ---------------------------------------------------------------------------
// Phase definitions (mirrors orchestrator SSE status messages)
// ---------------------------------------------------------------------------

interface Phase {
  label: string;
  /** Substring(s) to match against the backend status message. Case-insensitive. */
  matchers: string[];
  emoji: string;
}

const PHASES: Phase[] = [
  { label: "Initialising",            matchers: ["initializ", "initialising", "init"],    emoji: "⚙️" },
  { label: "Allocating Budget",       matchers: ["budget", "allocat"],                    emoji: "💰" },
  { label: "Finding Transport",       matchers: ["transport", "finding transport"],        emoji: "🚂" },
  { label: "Building Constraints",    matchers: ["constraint", "building"],                emoji: "📋" },
  { label: "Discovering Attractions", matchers: ["attraction", "discover"],                emoji: "🏛️" },
  { label: "Discovering Hotels",      matchers: ["hotel", "accommodation"],                emoji: "🏨" },
  { label: "Analysing Trip",          matchers: ["analys", "analyzing", "analyz"],         emoji: "🧠" },
  { label: "Creating Strategies",     matchers: ["strateg", "creating strateg"],           emoji: "🗓️" },
  { label: "Generating Itinerary",    matchers: ["generat", "itinerary"],                  emoji: "✍️" },
  { label: "Saving",                  matchers: ["sav", "finaliz"],                        emoji: "💾" },
];

// ---------------------------------------------------------------------------
// Helper: find the index of the phase matching the current step message
// ---------------------------------------------------------------------------

function findCurrentPhaseIndex(currentStep: string | null): number {
  if (!currentStep) return -1;
  const lower = currentStep.toLowerCase();
  for (let i = PHASES.length - 1; i >= 0; i--) {
    if (PHASES[i].matchers.some((m) => lower.includes(m))) {
      return i;
    }
  }
  return -1;
}

// ---------------------------------------------------------------------------
// Props
// ---------------------------------------------------------------------------

export interface GenerationTimelineProps {
  /** Last status message from the backend (useGeneration().currentStep). */
  currentStep: string | null;
  /** Whether generation is complete — marks all items done. */
  isComplete?: boolean;
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export function GenerationTimeline({
  currentStep,
  isComplete = false,
}: GenerationTimelineProps) {
  const currentIndex = useMemo(
    () => (isComplete ? PHASES.length - 1 : findCurrentPhaseIndex(currentStep)),
    [currentStep, isComplete],
  );

  return (
    <section
      aria-labelledby="timeline-heading"
      className="rounded-2xl border border-white/5 bg-surface-900 p-5 sm:p-6"
    >
      <h2
        id="timeline-heading"
        className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-400"
      >
        Generation Steps
      </h2>

      <ol
        role="list"
        aria-label="Generation steps"
        className="relative space-y-3 pl-1"
      >
        {/* Vertical connector line */}
        <div
          aria-hidden="true"
          className="absolute left-3.5 top-3 bottom-3 w-px bg-surface-700"
        />

        {PHASES.map((phase, idx) => {
          let status: TimelineItemStatus;
          if (isComplete || idx < currentIndex) {
            status = "completed";
          } else if (idx === currentIndex) {
            status = "current";
          } else {
            status = "pending";
          }

          return (
            <TimelineItem
              key={phase.label}
              label={phase.label}
              emoji={phase.emoji}
              status={status}
              stepNumber={idx + 1}
              totalSteps={PHASES.length}
            />
          );
        })}
      </ol>
    </section>
  );
}
