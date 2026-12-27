/**
 * DayStreamCard — renders a single DayChunk as it arrives from the stream.
 *
 * Animates into view with a fade-in-up entrance.
 * Handles all nullable fields gracefully (transport, hotel, meals, etc.).
 *
 * Performance: wrapped in React.memo — only re-renders when dayChunk
 * reference changes.  Since the store creates a new Map entry per day,
 * each card renders exactly once and never re-renders.
 *
 * Reduced motion: entrance animation is suppressed via CSS media query.
 */

"use client";

import { memo } from "react";
import type { DayChunk } from "@/lib/types";
import { cn } from "@/lib/utils/cn";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function formatCost(cost: string, currency = "INR"): string {
  try {
    const num = parseFloat(cost);
    if (isNaN(num)) return cost;
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency,
      maximumFractionDigits: 0,
    }).format(num);
  } catch {
    return cost;
  }
}

function formatTime(time: string | null): string {
  if (!time) return "";
  return time;
}

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

interface SectionHeadingProps {
  children: React.ReactNode;
}
function SectionHeading({ children }: SectionHeadingProps) {
  return (
    <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
      {children}
    </h4>
  );
}

// ---------------------------------------------------------------------------
// Props
// ---------------------------------------------------------------------------

export interface DayStreamCardProps {
  dayChunk: DayChunk;
  /** Whether the entrance animation should play (first render only). */
  animateIn?: boolean;
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export const DayStreamCard = memo(function DayStreamCard({
  dayChunk,
  animateIn = true,
}: DayStreamCardProps) {
  const { day, data } = dayChunk;

  return (
    <article
      id={`day-card-${day}`}
      aria-labelledby={`day-card-heading-${day}`}
      className={cn(
        "rounded-2xl border border-white/5 bg-surface-900 p-5 sm:p-6",
        animateIn && "animate-fade-in motion-reduce:animate-none",
      )}
    >
      {/* Day header */}
      <div className="flex items-start justify-between gap-4 pb-4 border-b border-white/5">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-brand-400">
            Day {day}
          </p>
          <h3
            id={`day-card-heading-${day}`}
            className="mt-0.5 text-base font-bold text-slate-100"
          >
            {data.title}
          </h3>
          {data.theme && (
            <p className="mt-0.5 text-sm text-slate-400">{data.theme}</p>
          )}
        </div>
        <div className="shrink-0 text-right">
          <p className="text-xs text-slate-500">Daily cost</p>
          <p className="text-base font-bold text-accent-400">
            {formatCost(data.estimated_daily_cost)}
          </p>
        </div>
      </div>

      <div className="mt-4 space-y-4">
        {/* Hotel */}
        {data.hotel && (
          <div>
            <SectionHeading>🏨 Hotel</SectionHeading>
            <p className="text-sm font-medium text-slate-200">{data.hotel.name}</p>
            {data.hotel.address && (
              <p className="text-xs text-slate-500 mt-0.5">{data.hotel.address}</p>
            )}
          </div>
        )}

        {/* Transport */}
        {data.transport && (
          <div>
            <SectionHeading>🚂 Transport</SectionHeading>
            <p className="text-sm text-slate-200">
              {data.transport.selected_option.mode} —{" "}
              {data.transport.selected_option.origin} →{" "}
              {data.transport.selected_option.destination}
            </p>
            {data.transport.total_cost && (
              <p className="text-xs text-slate-500 mt-0.5">
                {formatCost(data.transport.total_cost)}
              </p>
            )}
          </div>
        )}

        {/* Activities */}
        {data.activities && data.activities.length > 0 && (
          <div>
            <SectionHeading>🗓️ Activities</SectionHeading>
            <ul className="space-y-2" role="list">
              {data.activities.map((activity, i) => (
                <li
                  key={i}
                  className="flex items-start gap-2 text-sm"
                  role="listitem"
                >
                  {activity.time && (
                    <span className="shrink-0 text-xs font-mono text-slate-500 mt-0.5 w-10">
                      {formatTime(activity.time)}
                    </span>
                  )}
                  <span className="text-slate-200">{activity.title}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Meals */}
        {data.meals && data.meals.length > 0 && (
          <div>
            <SectionHeading>🍽️ Meals</SectionHeading>
            <ul className="space-y-1" role="list">
              {data.meals.map((meal, i) => (
                <li key={i} className="text-sm text-slate-200" role="listitem">
                  {meal.name}
                  {meal.cuisines && meal.cuisines.length > 0 && (
                    <span className="text-slate-500"> · {meal.cuisines.join(", ")}</span>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* AI notes */}
        {data.ai_notes && (
          <div>
            <SectionHeading>💡 Notes</SectionHeading>
            <p className="text-sm text-slate-400 leading-relaxed">{data.ai_notes}</p>
          </div>
        )}
      </div>
    </article>
  );
});
