/**
 * ActivityCard — Attraction recommendation presentation component.
 *
 * Pure presentational — renders an AttractionRecommendation with category,
 * duration, entry fee, best time, photography score, tips, and opening hours.
 */

import type { AttractionRecommendation } from "@/lib/types";
import { AttractionCategory, BestTimeOfDay } from "@/lib/types";

// ---------------------------------------------------------------------------
// Display helpers
// ---------------------------------------------------------------------------

const CATEGORY_ICONS: Record<string, string> = {
  [AttractionCategory.HISTORICAL]:    "🏛️",
  [AttractionCategory.RELIGIOUS]:     "🛕",
  [AttractionCategory.NATURAL]:       "🌿",
  [AttractionCategory.ADVENTURE]:     "🧗",
  [AttractionCategory.CULTURAL]:      "🎭",
  [AttractionCategory.ENTERTAINMENT]: "🎪",
  [AttractionCategory.VIEWPOINT]:     "🏔️",
  [AttractionCategory.MARKET]:        "🛍️",
  [AttractionCategory.BEACH]:         "🏖️",
  [AttractionCategory.WILDLIFE]:      "🦁",
};

const BEST_TIME_LABELS: Record<string, string> = {
  [BestTimeOfDay.MORNING]:   "Morning",
  [BestTimeOfDay.AFTERNOON]: "Afternoon",
  [BestTimeOfDay.EVENING]:   "Evening",
  [BestTimeOfDay.ANYTIME]:   "Anytime",
};

const BEST_TIME_ICONS: Record<string, string> = {
  [BestTimeOfDay.MORNING]:   "🌅",
  [BestTimeOfDay.AFTERNOON]: "☀️",
  [BestTimeOfDay.EVENING]:   "🌆",
  [BestTimeOfDay.ANYTIME]:   "🕐",
};

function formatDuration(hours: number): string {
  if (hours < 1) return `${Math.round(hours * 60)} min`;
  if (hours === 1) return "1 hour";
  if (Number.isInteger(hours)) return `${hours} hours`;
  const h = Math.floor(hours);
  const m = Math.round((hours - h) * 60);
  return m > 0 ? `${h}h ${m}m` : `${h}h`;
}

// ---------------------------------------------------------------------------
// ActivityCard
// ---------------------------------------------------------------------------

export interface ActivityCardProps {
  attraction: AttractionRecommendation;
  currency?: string;
  /** Optional sequence number for ordered display */
  sequence?: number;
}

export function ActivityCard({ attraction, currency = "INR", sequence }: ActivityCardProps) {
  const currencySymbol = currency === "INR" ? "₹" : currency;
  const categoryIcon   = CATEGORY_ICONS[attraction.category] ?? "📍";
  const bestTimeLabel  = BEST_TIME_LABELS[attraction.best_time] ?? attraction.best_time;
  const bestTimeIcon   = BEST_TIME_ICONS[attraction.best_time] ?? "🕐";
  const entryFee = Number(attraction.entry_fee);

  return (
    <article
      className="rounded-xl border border-white/5 bg-surface-900/60 p-4 transition-colors hover:border-brand-500/20"
      aria-label={`Attraction: ${attraction.name}`}
    >
      {/* Header */}
      <div className="flex items-start gap-3">
        {/* Sequence badge or category icon */}
        <div className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-lg bg-brand-600/15 text-lg">
          {sequence !== undefined ? (
            <span className="text-xs font-bold text-brand-300" aria-label={`Stop ${sequence}`}>
              {sequence}
            </span>
          ) : (
            <span role="img" aria-label={attraction.category}>{categoryIcon}</span>
          )}
        </div>

        <div className="min-w-0 flex-1">
          <h4 className="truncate text-sm font-semibold text-slate-100">{attraction.name}</h4>
          <p className="mt-0.5 truncate text-xs text-slate-400">{attraction.address}</p>
        </div>

        {/* Rating */}
        {attraction.rating !== null && attraction.rating > 0 && (
          <div className="flex items-center gap-0.5 text-xs text-slate-400">
            <svg className="h-3 w-3 text-accent-400" fill="currentColor" viewBox="0 0 20 20" aria-hidden="true">
              <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
            </svg>
            {attraction.rating.toFixed(1)}
          </div>
        )}
      </div>

      {/* Meta chips */}
      <div className="mt-2.5 flex flex-wrap gap-2 text-xs text-slate-400">
        {/* Duration */}
        <span className="flex items-center gap-1 rounded-full bg-surface-800 px-2 py-0.5">
          <svg className="h-3 w-3" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          {formatDuration(attraction.duration_hours)}
        </span>

        {/* Entry fee */}
        <span className="flex items-center gap-1 rounded-full bg-surface-800 px-2 py-0.5">
          <svg className="h-3 w-3" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 5v2m0 4v2m0 4v2M5 5a2 2 0 00-2 2v3a2 2 0 110 4v3a2 2 0 002 2h14a2 2 0 002-2v-3a2 2 0 110-4V7a2 2 0 00-2-2H5z" />
          </svg>
          {entryFee === 0 ? "Free entry" : `${currencySymbol}${entryFee.toLocaleString()}`}
        </span>

        {/* Best time */}
        <span className="flex items-center gap-1 rounded-full bg-surface-800 px-2 py-0.5">
          <span aria-hidden="true">{bestTimeIcon}</span>
          Best: {bestTimeLabel}
        </span>

        {/* Photography */}
        {attraction.photography_score !== null && (
          <span
            className="flex items-center gap-1 rounded-full bg-surface-800 px-2 py-0.5"
            title={`Photography score: ${attraction.photography_score}/10`}
          >
            📸 {attraction.photography_score}/10
          </span>
        )}

        {/* No photography */}
        {!attraction.photography_allowed && (
          <span className="flex items-center gap-1 rounded-full bg-danger-900/30 px-2 py-0.5 text-danger-300">
            🚫 No photos
          </span>
        )}
      </div>

      {/* Opening hours */}
      {attraction.opening_hours && (
        <p className="mt-2 text-xs text-slate-500">
          🕐 {attraction.opening_hours}
        </p>
      )}

      {/* Tips */}
      {attraction.tips.length > 0 && (
        <ul className="mt-2.5 space-y-1" aria-label="Tips">
          {attraction.tips.map((tip, idx) => (
            <li key={idx} className="flex items-start gap-2 text-xs text-slate-300">
              <span className="mt-0.5 text-accent-400" aria-hidden="true">💡</span>
              {tip}
            </li>
          ))}
        </ul>
      )}
    </article>
  );
}
