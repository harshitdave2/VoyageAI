/**
 * TripHero — Full-width hero section for the itinerary page.
 *
 * Displays destination banner, trip dates, traveler count, budget, and status.
 * Contains primary action buttons: Regenerate, Export, Share.
 *
 * Pure presentational — all state flows in via props.
 */

import {destinations} from "@/lib/route";
import type { TripDetailResponse, ItineraryDetailResponse } from "@/lib/types";
import { TripStatus } from "@/lib/types";

// ---------------------------------------------------------------------------
// Status badge
// ---------------------------------------------------------------------------

interface StatusBadgeProps {
  status: TripDetailResponse["status"];
}

function StatusBadge({ status }: StatusBadgeProps) {
  const styles: Record<string, string> = {
    [TripStatus.COMPLETED]:  "bg-success-900/60 text-success-300 border-success-500/30",
    [TripStatus.GENERATING]: "bg-brand-900/60 text-brand-300 border-brand-500/30",
    [TripStatus.PENDING]:    "bg-surface-800 text-slate-400 border-surface-700",
    [TripStatus.FAILED]:     "bg-danger-900/60 text-danger-300 border-danger-500/30",
    [TripStatus.ARCHIVED]:   "bg-surface-800 text-slate-500 border-surface-700",
  };
  const labels: Record<string, string> = {
    [TripStatus.COMPLETED]:  "Completed",
    [TripStatus.GENERATING]: "Generating…",
    [TripStatus.PENDING]:    "Pending",
    [TripStatus.FAILED]:     "Failed",
    [TripStatus.ARCHIVED]:   "Archived",
  };

  return (
    <span
      className={`inline-flex items-center rounded-full border px-3 py-1 text-xs font-semibold ${styles[status] ?? styles[TripStatus.PENDING]}`}
      aria-label={`Trip status: ${labels[status] ?? status}`}
    >
      {status === TripStatus.GENERATING && (
        <span className="mr-1.5 inline-block h-1.5 w-1.5 animate-pulse rounded-full bg-brand-400" aria-hidden="true" />
      )}
      {labels[status] ?? status}
    </span>
  );
}

// ---------------------------------------------------------------------------
// TripHero
// ---------------------------------------------------------------------------

export interface TripHeroProps {
  trip: TripDetailResponse;
  itinerary: ItineraryDetailResponse;
  onRegenerate: () => void;
  onExport?: () => void;
  onShare?: () => void;
}

export function TripHero({ trip, itinerary, onRegenerate, onExport, onShare }: TripHeroProps) {
  const currencySymbol = trip.currency === "INR" ? "₹" : trip.currency;

  const departureFmt = new Date(trip.departure_date + "T00:00:00").toLocaleDateString("en-IN", {
    day: "numeric", month: "short", year: "numeric",
  });
  const returnFmt = trip.return_date
    ? new Date(trip.return_date + "T00:00:00").toLocaleDateString("en-IN", {
        day: "numeric", month: "short", year: "numeric",
      })
    : null;

  return (
    <header className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-brand-950 via-surface-900 to-surface-950 shadow-elevation-3">
      {/* Decorative background glow */}
      <div
        className="pointer-events-none absolute -right-32 -top-32 h-96 w-96 rounded-full bg-brand-600/10 blur-3xl"
        aria-hidden="true"
      />
      <div
        className="pointer-events-none absolute -bottom-20 -left-20 h-64 w-64 rounded-full bg-accent-500/5 blur-3xl"
        aria-hidden="true"
      />

      <div className="relative p-6 sm:p-8">
        {/* Route breadcrumb */}
        <p className="mb-2 text-xs font-medium uppercase tracking-widest text-slate-500">
          {trip.origin_city}
          <span className="mx-2 text-slate-600">→</span>
          {destinations(trip)}
        </p>

        {/* Main heading + status */}
        <div className="flex flex-wrap items-start gap-3">
          <h1 className="text-3xl font-bold tracking-tight text-white sm:text-4xl">
            {destinations(trip)}
            <span className="ml-2 text-gradient"> Itinerary</span>
          </h1>
          <StatusBadge status={trip.status} />
        </div>

        {/* Trip meta row */}
        <div className="mt-4 flex flex-wrap gap-x-6 gap-y-2 text-sm text-slate-300">
          <span className="flex items-center gap-1.5">
            <svg className="h-4 w-4 text-brand-400" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
            <span>
              {departureFmt}
              {returnFmt && ` → ${returnFmt}`}
            </span>
          </span>

          <span className="flex items-center gap-1.5">
            <svg className="h-4 w-4 text-brand-400" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364-6.364l-.707.707M6.343 17.657l-.707.707M17.657 17.657l-.707-.707M6.343 6.343l-.707-.707" />
            </svg>
            {trip.num_days} day{trip.num_days !== 1 ? "s" : ""}
          </span>

          <span className="flex items-center gap-1.5">
            <svg className="h-4 w-4 text-brand-400" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z" />
            </svg>
            {trip.num_travelers} traveler{trip.num_travelers !== 1 ? "s" : ""}
          </span>

          <span className="flex items-center gap-1.5 font-semibold text-accent-300">
            <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            {currencySymbol}{Number(trip.total_budget).toLocaleString()} total budget
          </span>
        </div>

        {/* Cost estimate vs budget */}
        <div className="mt-3 text-sm text-slate-400">
          <span>Estimated trip cost: </span>
          <span className="font-semibold text-slate-200">
            {currencySymbol}{Number(itinerary.total_cost_estimate).toLocaleString()}
          </span>
          {Number(itinerary.total_cost_estimate) <= Number(trip.total_budget) ? (
            <span className="ml-2 text-xs text-success-400">✓ Within budget</span>
          ) : (
            <span className="ml-2 text-xs text-danger-400">⚠ Exceeds budget</span>
          )}
        </div>

        {/* Version pill */}
        {itinerary.version > 1 && (
          <div className="mt-2">
            <span className="rounded-full border border-surface-700 bg-surface-800 px-2.5 py-1 text-xs text-slate-400">
              Version {itinerary.version}
            </span>
          </div>
        )}

        {/* Action buttons */}
        <div className="mt-6 flex flex-wrap gap-3">
          <button
            type="button"
            onClick={onRegenerate}
            id="hero-regenerate-btn"
            className="flex items-center gap-2 rounded-xl bg-brand-600 px-4 py-2 text-sm font-semibold text-white shadow-elevation-1 transition-all hover:bg-brand-500 hover:shadow-brand-glow focus-visible:outline-brand-400"
          >
            <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            Regenerate
          </button>

          {onExport && (
            <button
              type="button"
              onClick={onExport}
              id="hero-export-btn"
              className="flex items-center gap-2 rounded-xl border border-white/10 bg-surface-800 px-4 py-2 text-sm font-semibold text-slate-300 transition-all hover:border-white/20 hover:bg-surface-700 hover:text-white focus-visible:outline-brand-400"
            >
              <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              Export PDF
            </button>
          )}

          {onShare && (
            <button
              type="button"
              onClick={onShare}
              id="hero-share-btn"
              className="flex items-center gap-2 rounded-xl border border-white/10 bg-surface-800 px-4 py-2 text-sm font-semibold text-slate-300 transition-all hover:border-white/20 hover:bg-surface-700 hover:text-white focus-visible:outline-brand-400"
            >
              <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.684 13.342C8.886 12.938 9 12.482 9 12c0-.482-.114-.938-.316-1.342m0 2.684a3 3 0 110-2.684m0 2.684l6.632 3.316m-6.632-6l6.632-3.316m0 0a3 3 0 105.367-2.684 3 3 0 00-5.367 2.684zm0 9.316a3 3 0 105.368 2.684 3 3 0 00-5.368-2.684z" />
              </svg>
              Share
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
