/**
 * TripStats — Quick-glance statistics row for the itinerary.
 *
 * Shows computed summary statistics across the full itinerary:
 *   - Total days
 *   - Total budget / estimated cost
 *   - Hotel nights
 *   - Attraction count
 *   - Meal count
 *
 * Pure presentational — all values derived from props.
 */

import type { TripDetailResponse, ItineraryDetailResponse } from "@/lib/types";

// ---------------------------------------------------------------------------
// StatCard — individual stat tile
// ---------------------------------------------------------------------------

interface StatCardProps {
  label: string;
  value: string;
  sub?: string;
  icon: string;
  accentClass?: string;
}

function StatCard({ label, value, sub, icon, accentClass = "text-brand-400" }: StatCardProps) {
  return (
    <div className="flex flex-col gap-1 rounded-xl border border-white/5 bg-surface-900/60 p-4 transition-colors hover:border-brand-500/15 hover:bg-surface-900/80">
      <span className={`text-xl ${accentClass}`} aria-hidden="true">{icon}</span>
      <span className="text-xl font-bold text-slate-100">{value}</span>
      <span className="text-xs font-medium text-slate-500">{label}</span>
      {sub && <span className="text-xs text-slate-600">{sub}</span>}
    </div>
  );
}

// ---------------------------------------------------------------------------
// TripStats
// ---------------------------------------------------------------------------

export interface TripStatsProps {
  trip: TripDetailResponse;
  itinerary: ItineraryDetailResponse;
}

export function TripStats({ trip, itinerary }: TripStatsProps) {
  const currencySymbol = trip.currency === "INR" ? "₹" : trip.currency;

  // Derive aggregated counts from day_plans
  const totalMeals = itinerary.day_plans.reduce((sum, d) => sum + d.meals.length, 0);
  const totalAttractions = itinerary.day_plans.reduce((sum, d) => sum + d.attractions.length, 0);
  const hotelNights = itinerary.day_plans.filter((d) => d.hotel !== null).length;

  const totalCost = Number(itinerary.total_cost_estimate);
  const budget    = Number(trip.total_budget);
  const isFeasible = totalCost <= budget;

  return (
    <div
      className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5"
      role="region"
      aria-label="Trip statistics"
    >
      <StatCard
        icon="☀️"
        label="Days"
        value={`${trip.num_days}`}
        sub={trip.num_travelers > 1 ? `${trip.num_travelers} travelers` : "solo"}
        accentClass="text-accent-400"
      />
      <StatCard
        icon="💰"
        label="Est. Cost"
        value={`${currencySymbol}${totalCost.toLocaleString()}`}
        sub={isFeasible ? "Within budget ✓" : "Over budget ⚠"}
        accentClass={isFeasible ? "text-success-400" : "text-danger-400"}
      />
      <StatCard
        icon="🏨"
        label="Hotel nights"
        value={`${hotelNights}`}
        sub={`${currencySymbol}${Number(itinerary.accommodation_cost).toLocaleString()} total`}
        accentClass="text-brand-400"
      />
      <StatCard
        icon="📍"
        label="Attractions"
        value={`${totalAttractions}`}
        sub={`${currencySymbol}${Number(itinerary.activities_cost).toLocaleString()} total`}
        accentClass="text-brand-300"
      />
      <StatCard
        icon="🍽️"
        label="Meals"
        value={`${totalMeals}`}
        sub={`${currencySymbol}${Number(itinerary.food_cost).toLocaleString()} total`}
        accentClass="text-accent-300"
      />
    </div>
  );
}
