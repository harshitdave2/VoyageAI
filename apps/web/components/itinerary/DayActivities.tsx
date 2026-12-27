/**
 * DayActivities — Ordered activity timeline within a single day.
 *
 * Renders the sequence of DayActivity items (from DayPlan.activities)
 * as a vertical timeline, ordered by sequence number.
 *
 * Pure presentational — no API calls.
 */

import type { DayActivity } from "@/lib/types";

// ---------------------------------------------------------------------------
// Activity type icons
// ---------------------------------------------------------------------------

const ACTIVITY_TYPE_ICONS: Record<string, string> = {
  transport:   "🚌",
  sightseeing: "📸",
  meal:        "🍽️",
  hotel:       "🏨",
  leisure:     "🌿",
  shopping:    "🛍️",
  activity:    "🎯",
  rest:        "😴",
};

// ---------------------------------------------------------------------------
// DayActivities
// ---------------------------------------------------------------------------

export interface DayActivitiesProps {
  activities: DayActivity[];
  currency?: string;
}

export function DayActivities({ activities, currency = "INR" }: DayActivitiesProps) {
  if (activities.length === 0) return null;

  const currencySymbol = currency === "INR" ? "₹" : currency;

  // Sort by sequence, fallback to original order
  const sorted = [...activities].sort((a, b) => a.sequence - b.sequence);

  return (
    <section aria-label="Day activities timeline">
      <h5 className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
        Activity Schedule
      </h5>

      <ol className="relative space-y-0 border-l border-surface-700">
        {sorted.map((activity, idx) => {
          const icon = ACTIVITY_TYPE_ICONS[activity.activity_type.toLowerCase()] ?? "📍";
          const cost = Number(activity.cost);

          return (
            <li
              key={`${activity.sequence}-${idx}`}
              className="relative pb-6 pl-6 last:pb-0"
            >
              {/* Timeline dot */}
              <div
                className="absolute -left-2 flex h-4 w-4 items-center justify-center rounded-full border-2 border-surface-800 bg-brand-600/30 text-[10px]"
                aria-hidden="true"
              >
                <span>{icon}</span>
              </div>

              <div className="rounded-lg border border-white/5 bg-surface-900/40 p-3 transition-colors hover:bg-surface-900/60">
                {/* Time + title */}
                <div className="flex items-start justify-between gap-2">
                  <div>
                    {activity.time && (
                      <span className="mr-2 text-xs font-semibold tabular-nums text-brand-400">
                        {activity.time}
                      </span>
                    )}
                    <span className="text-sm font-medium text-slate-100">
                      {activity.title}
                    </span>
                  </div>
                  {cost > 0 && (
                    <span className="flex-shrink-0 text-xs font-medium text-slate-400">
                      {currencySymbol}{cost.toLocaleString()}
                    </span>
                  )}
                </div>

                {/* Description */}
                {activity.description && (
                  <p className="mt-1 text-xs text-slate-400">{activity.description}</p>
                )}

                {/* Duration + location */}
                <div className="mt-1 flex flex-wrap gap-3 text-xs text-slate-500">
                  {activity.duration_minutes !== null && (
                    <span>⏱ {activity.duration_minutes >= 60
                      ? `${Math.floor(activity.duration_minutes / 60)}h ${activity.duration_minutes % 60 > 0 ? `${activity.duration_minutes % 60}m` : ""}`.trim()
                      : `${activity.duration_minutes} min`
                    }</span>
                  )}
                  {activity.location && (
                    <span>📍 {activity.location}</span>
                  )}
                </div>

                {/* Notes */}
                {activity.notes && (
                  <p className="mt-1.5 text-xs italic text-slate-500">
                    {activity.notes}
                  </p>
                )}
              </div>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
