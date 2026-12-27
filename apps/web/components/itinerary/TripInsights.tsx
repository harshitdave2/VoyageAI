/**
 * TripInsights — Computed insight cards for the itinerary.
 *
 * Derives interesting facts from the day plans without any API calls:
 *   - Most expensive day
 *   - Day with most attractions
 *   - Furthest travel day (longest transport duration)
 *   - Best photography day (highest average photography_score)
 *   - Cheapest meal day
 *
 * Pure presentational — all computations happen here from props.
 */

import type { DayPlan } from "@/lib/types";

// ---------------------------------------------------------------------------
// InsightCard — individual computed insight tile
// ---------------------------------------------------------------------------

interface InsightCardProps {
  icon: string;
  label: string;
  value: string;
  sub?: string;
}

function InsightCard({ icon, label, value, sub }: InsightCardProps) {
  return (
    <div className="flex items-start gap-3 rounded-xl border border-white/5 bg-surface-900/60 p-3.5 transition-colors hover:border-brand-500/15 hover:bg-surface-900/80">
      <span className="mt-0.5 text-xl" role="img" aria-hidden="true">{icon}</span>
      <div>
        <p className="text-xs text-slate-500">{label}</p>
        <p className="mt-0.5 text-sm font-semibold text-slate-100">{value}</p>
        {sub && <p className="mt-0.5 text-xs text-slate-500">{sub}</p>}
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Insight computations
// ---------------------------------------------------------------------------

interface Insight {
  icon: string;
  label: string;
  value: string;
  sub?: string;
}

function computeInsights(dayPlans: DayPlan[], currency: string): Insight[] {
  if (dayPlans.length === 0) return [];

  const currencySymbol = currency === "INR" ? "₹" : currency;
  const insights: Insight[] = [];

  // Most expensive day
  const mostExpensive = [...dayPlans].sort(
    (a, b) => Number(b.estimated_daily_cost) - Number(a.estimated_daily_cost),
  )[0];
  if (mostExpensive) {
    insights.push({
      icon: "💸",
      label: "Most expensive day",
      value: `Day ${mostExpensive.day} — ${mostExpensive.title}`,
      sub: `${currencySymbol}${Number(mostExpensive.estimated_daily_cost).toLocaleString()}`,
    });
  }

  // Day with most attractions
  const mostAttractions = [...dayPlans].sort(
    (a, b) => b.attractions.length - a.attractions.length,
  )[0];
  if (mostAttractions && mostAttractions.attractions.length > 0) {
    insights.push({
      icon: "🗺️",
      label: "Busiest sightseeing day",
      value: `Day ${mostAttractions.day} — ${mostAttractions.title}`,
      sub: `${mostAttractions.attractions.length} attraction${mostAttractions.attractions.length !== 1 ? "s" : ""}`,
    });
  }

  // Best photography day (avg photography_score across attractions)
  const bestPhoto = [...dayPlans]
    .map((d) => {
      const scoredAttractions = d.attractions.filter((a) => a.photography_score !== null);
      if (scoredAttractions.length === 0) return null;
      const avg = scoredAttractions.reduce((s, a) => s + (a.photography_score ?? 0), 0) / scoredAttractions.length;
      return { day: d, avg };
    })
    .filter(Boolean)
    .sort((a, b) => (b?.avg ?? 0) - (a?.avg ?? 0))[0];

  if (bestPhoto) {
    insights.push({
      icon: "📸",
      label: "Best photography day",
      value: `Day ${bestPhoto.day.day} — ${bestPhoto.day.title}`,
      sub: `Avg score: ${bestPhoto.avg.toFixed(1)}/10`,
    });
  }

  // Furthest travel day (transport duration)
  const longestTravel = [...dayPlans]
    .filter((d) => d.transport !== null)
    .sort(
      (a, b) =>
        (b.transport?.selected_option.duration_minutes ?? 0) -
        (a.transport?.selected_option.duration_minutes ?? 0),
    )[0];
  if (longestTravel?.transport) {
    const mins = longestTravel.transport.selected_option.duration_minutes;
    const dur = mins >= 60 ? `${Math.floor(mins / 60)}h ${mins % 60 > 0 ? `${mins % 60}m` : ""}`.trim() : `${mins}m`;
    insights.push({
      icon: "🚌",
      label: "Longest travel day",
      value: `Day ${longestTravel.day} — ${longestTravel.title}`,
      sub: `${dur} of travel by ${longestTravel.transport.selected_option.mode}`,
    });
  }

  return insights;
}

// ---------------------------------------------------------------------------
// TripInsights
// ---------------------------------------------------------------------------

export interface TripInsightsProps {
  dayPlans: DayPlan[];
  currency?: string;
}

export function TripInsights({ dayPlans, currency = "INR" }: TripInsightsProps) {
  const insights = computeInsights(dayPlans, currency);

  if (insights.length === 0) return null;

  return (
    <section aria-label="Trip insights">
      <h2 className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
        Trip Insights
      </h2>
      <div className="grid gap-3 sm:grid-cols-2">
        {insights.map((insight, idx) => (
          <InsightCard key={idx} {...insight} />
        ))}
      </div>
    </section>
  );
}
