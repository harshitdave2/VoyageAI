/**
 * TripTimeline — Vertical day navigation sidebar.
 *
 * Renders a clickable day-by-day navigator. Clicking a day scrolls to
 * the corresponding DayCard (via id="day-card-{day}") and marks it active.
 *
 * Pure presentational — manages its own "active day" selection state but
 * accepts the day plans as props.
 */

"use client";

import { useState, useCallback } from "react";
import type { DayPlan } from "@/lib/types";
import { TimelineDay } from "./TimelineDay";

// ---------------------------------------------------------------------------
// TripTimeline
// ---------------------------------------------------------------------------

export interface TripTimelineProps {
  dayPlans: DayPlan[];
}

export function TripTimeline({ dayPlans }: TripTimelineProps) {
  const [activeDay, setActiveDay] = useState<number>(dayPlans[0]?.day ?? 1);

  const handleDayClick = useCallback((day: number) => {
    setActiveDay(day);
    // Scroll to the corresponding DayCard
    const el = document.getElementById(`day-card-${day}`);
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, []);

  if (dayPlans.length === 0) return null;

  return (
    <nav
      aria-label="Day navigator"
      className="rounded-2xl border border-white/5 bg-surface-900/70 p-3 shadow-elevation-1"
    >
      <h2 className="mb-3 px-1 text-xs font-semibold uppercase tracking-widest text-slate-500">
        Day Navigator
      </h2>

      <ol className="space-y-1">
        {dayPlans.map((plan) => (
          <li key={plan.day}>
            <TimelineDay
              day={plan.day}
              date={plan.date}
              title={plan.title}
              isActive={plan.day === activeDay}
              onClick={handleDayClick}
            />
          </li>
        ))}
      </ol>
    </nav>
  );
}
