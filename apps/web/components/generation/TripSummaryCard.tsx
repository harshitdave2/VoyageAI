/**
 * TripSummaryCard — read-only summary of the trip being generated.
 *
 * Shows origin, destination, dates, budget, travelers, and travel style.
 * When trip data is not yet available (loading), renders skeleton rows.
 *
 * Props: an optional TripResponse — if undefined, skeleton is shown.
 * This makes the component safe to render before the trip query resolves.
 */

"use client";

import {destinations} from "@/lib/route";
import { cn } from "@/lib/utils/cn";
import type { TripResponse } from "@/lib/types";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function formatDate(iso: string): string {
  try {
    return new Date(iso).toLocaleDateString("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric",
    });
  } catch {
    return iso;
  }
}

function formatBudget(amount: string, currency: string): string {
  try {
    const num = parseFloat(amount);
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency,
      maximumFractionDigits: 0,
    }).format(num);
  } catch {
    return `${currency} ${amount}`;
  }
}

function formatPreferences(prefs: TripResponse["preferences"]): string {
  const parts: string[] = [];
  if (prefs.pace)       parts.push(prefs.pace.charAt(0).toUpperCase() + prefs.pace.slice(1) + " pace");
  if (prefs.accommodation_style) {
    const style = prefs.accommodation_style.replace("_", " ");
    parts.push(style.charAt(0).toUpperCase() + style.slice(1));
  }
  return parts.join(" • ") || "Standard";
}

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

interface RowProps {
  label: string;
  value: string;
  icon: string;
}

function SummaryRow({ label, value, icon }: RowProps) {
  return (
    <div className="flex items-start gap-3">
      <span
        aria-hidden="true"
        className="mt-0.5 shrink-0 text-base leading-none"
      >
        {icon}
      </span>
      <div className="min-w-0">
        <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
          {label}
        </p>
        <p className="mt-0.5 text-sm text-slate-200">{value}</p>
      </div>
    </div>
  );
}

function SkeletonRow() {
  return (
    <div className="flex items-start gap-3">
      <div className="skeleton mt-0.5 h-4 w-4 shrink-0 rounded" />
      <div className="flex-1 space-y-1">
        <div className="skeleton h-2.5 w-16 rounded" />
        <div className="skeleton h-3.5 w-32 rounded" />
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Main Component
// ---------------------------------------------------------------------------

export interface TripSummaryCardProps {
  trip?: TripResponse;
}

export function TripSummaryCard({ trip }: TripSummaryCardProps) {
  const isLoading = !trip;

  return (
    <section
      aria-labelledby="trip-summary-heading"
      className="rounded-2xl border border-white/5 bg-surface-900 p-5 sm:p-6"
    >
      <h2
        id="trip-summary-heading"
        className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-400"
      >
        Trip Summary
      </h2>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        {isLoading ? (
          <>
            <SkeletonRow />
            <SkeletonRow />
            <SkeletonRow />
            <SkeletonRow />
            <SkeletonRow />
            <SkeletonRow />
          </>
        ) : (
          <>
            <SummaryRow
              icon="🛫"
              label="Origin"
              value={trip.origin_city}
            />
            <SummaryRow
              icon="🛬"
              label="Destination"
              value={destinations(trip)}
            />
            <SummaryRow
              icon="📅"
              label="Departure"
              value={formatDate(trip.departure_date)}
            />
            <SummaryRow
              icon="📅"
              label={trip.return_date ? "Return" : "Duration"}
              value={
                trip.return_date
                  ? formatDate(trip.return_date)
                  : `${trip.num_days} days`
              }
            />
            <SummaryRow
              icon="💰"
              label="Total Budget"
              value={formatBudget(trip.total_budget, trip.currency)}
            />
            <SummaryRow
              icon="👥"
              label="Travelers"
              value={`${trip.num_travelers} ${trip.num_travelers === 1 ? "person" : "people"}`}
            />
            {trip.preferences && (
              <SummaryRow
                icon="🎒"
                label="Travel Style"
                value={formatPreferences(trip.preferences)}
              />
            )}
          </>
        )}
      </div>
    </section>
  );
}
