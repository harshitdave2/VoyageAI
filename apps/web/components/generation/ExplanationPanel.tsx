/**
 * ExplanationPanel — renders streamed AI explanation text.
 *
 * Concatenates all ExplanationChunk text values in order.
 * Shows a "typing" indicator while is_final === false.
 * Shows a ✓ completed indicator when is_final === true on the last chunk.
 *
 * Empty state: "Waiting for AI reasoning…"
 *
 * Props: receives the filtered list of ExplanationChunk events from the
 * page — never touches the store directly.
 */

"use client";

import type { ExplanationChunk } from "@/lib/types";
import { cn } from "@/lib/utils/cn";

// ---------------------------------------------------------------------------
// Props
// ---------------------------------------------------------------------------

export interface ExplanationPanelProps {
  /** All ExplanationChunk events received so far, in order. */
  chunks: ExplanationChunk[];
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export function ExplanationPanel({ chunks }: ExplanationPanelProps) {
  const hasText = chunks.length > 0;
  const fullText = chunks.map((c) => c.text).join("");
  const isFinal = chunks.length > 0 && chunks[chunks.length - 1].is_final;

  return (
    <section
      aria-labelledby="explanation-heading"
      className="rounded-2xl border border-white/5 bg-surface-900 p-5 sm:p-6"
    >
      {/* Header */}
      <div className="flex items-center justify-between gap-4 mb-3">
        <h2
          id="explanation-heading"
          className="text-sm font-semibold uppercase tracking-wider text-slate-400"
        >
          AI Reasoning
        </h2>

        {isFinal && (
          <span
            role="status"
            aria-label="AI explanation complete"
            className="inline-flex items-center gap-1.5 rounded-full bg-success-900/40 border border-success-700/50 px-2.5 py-0.5 text-xs font-medium text-success-400"
          >
            <span aria-hidden="true">✓</span>
            Complete
          </span>
        )}
      </div>

      {/* Content */}
      <div
        aria-live="polite"
        aria-atomic="false"
        className="relative"
      >
        {!hasText ? (
          <p className="text-sm text-slate-500 italic">
            Waiting for AI reasoning…
          </p>
        ) : (
          <div className="space-y-2">
            <p className="text-sm leading-relaxed text-slate-300 whitespace-pre-wrap">
              {fullText}
              {/* Typing cursor while still streaming */}
              {!isFinal && (
                <span
                  aria-hidden="true"
                  className={cn(
                    "ml-0.5 inline-block h-3.5 w-px bg-brand-400 align-middle",
                    "motion-safe:animate-pulse",
                  )}
                />
              )}
            </p>
          </div>
        )}
      </div>
    </section>
  );
}
