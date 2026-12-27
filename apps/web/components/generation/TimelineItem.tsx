/**
 * TimelineItem — a single step in the generation timeline.
 *
 * Three visual states:
 *   completed — tick icon, brand/success colour, solid
 *   current   — spinner animation, brand colour, pulsing
 *   pending   — grey dot, muted, reduced opacity
 *
 * Reduced motion: pulse animation is suppressed.
 */

"use client";

import { cn } from "@/lib/utils/cn";

export type TimelineItemStatus = "completed" | "current" | "pending";

export interface TimelineItemProps {
  label: string;
  emoji: string;
  status: TimelineItemStatus;
  /** Human-readable step number for ARIA. */
  stepNumber: number;
  totalSteps: number;
}

export function TimelineItem({
  label,
  emoji,
  status,
  stepNumber,
  totalSteps,
}: TimelineItemProps) {
  return (
    <li
      role="listitem"
      aria-label={`Step ${stepNumber} of ${totalSteps}: ${label} — ${status}`}
      className="flex items-center gap-3"
    >
      {/* Icon container */}
      <div
        aria-hidden="true"
        className={cn(
          "flex h-7 w-7 shrink-0 items-center justify-center rounded-full border text-xs transition-all duration-300",
          status === "completed" &&
            "border-success-600 bg-success-900/40 text-success-400",
          status === "current" &&
            "border-brand-500 bg-brand-900/40 text-brand-400 motion-safe:animate-pulse",
          status === "pending" &&
            "border-surface-700 bg-surface-800 text-slate-600",
        )}
      >
        {status === "completed" ? "✓" : status === "current" ? emoji : "○"}
      </div>

      {/* Label */}
      <span
        className={cn(
          "text-sm font-medium transition-colors duration-300",
          status === "completed" && "text-success-400",
          status === "current"   && "text-brand-300",
          status === "pending"   && "text-slate-600",
        )}
      >
        {label}
      </span>
    </li>
  );
}
