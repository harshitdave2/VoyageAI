/**
 * HotelCard — Hotel recommendation presentation component.
 *
 * Pure presentational — no API calls, no Zustand.
 * Receives a HotelRecommendation and renders it in a card layout.
 * Designed to be reusable for PDF export, print, and sharing.
 */

import type { HotelRecommendation } from "@/lib/types";
import { AvailabilityIndicator } from "@/lib/types";

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

interface StarRatingProps {
  stars: number | null;
}

function StarRating({ stars }: StarRatingProps) {
  if (!stars) return null;
  return (
    <span className="flex items-center gap-0.5" aria-label={`${stars} star hotel`}>
      {Array.from({ length: 5 }).map((_, i) => (
        <svg
          key={i}
          className={`h-3.5 w-3.5 ${i < stars ? "text-accent-400" : "text-surface-700"}`}
          fill="currentColor"
          viewBox="0 0 20 20"
          aria-hidden="true"
        >
          <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
        </svg>
      ))}
    </span>
  );
}

interface AvailabilityBadgeProps {
  availability: HotelRecommendation["availability"];
}

function AvailabilityBadge({ availability }: AvailabilityBadgeProps) {
  const styles: Record<string, string> = {
    [AvailabilityIndicator.HIGH]:    "bg-success-900/50 text-success-300 border-success-500/30",
    [AvailabilityIndicator.MEDIUM]:  "bg-warning-900/50 text-warning-300 border-warning-500/30",
    [AvailabilityIndicator.LOW]:     "bg-danger-900/50 text-danger-300 border-danger-500/30",
    [AvailabilityIndicator.UNKNOWN]: "bg-surface-800/50 text-slate-400 border-surface-700/30",
  };
  const labels: Record<string, string> = {
    [AvailabilityIndicator.HIGH]:    "High availability",
    [AvailabilityIndicator.MEDIUM]:  "Medium availability",
    [AvailabilityIndicator.LOW]:     "Low availability",
    [AvailabilityIndicator.UNKNOWN]: "Availability unknown",
  };

  return (
    <span
      className={`inline-flex items-center rounded-full border px-2 py-0.5 text-xs font-medium ${styles[availability] ?? styles[AvailabilityIndicator.UNKNOWN]}`}
    >
      {labels[availability] ?? "Unknown"}
    </span>
  );
}

// ---------------------------------------------------------------------------
// HotelCard
// ---------------------------------------------------------------------------

export interface HotelCardProps {
  hotel: HotelRecommendation;
  /** Currency code for price display, e.g. "INR" */
  currency?: string;
}

export function HotelCard({ hotel, currency = "INR" }: HotelCardProps) {
  const currencySymbol = currency === "INR" ? "₹" : currency;

  return (
    <article
      className="rounded-xl border border-white/5 bg-surface-900/60 p-4 transition-colors hover:border-brand-500/20 hover:bg-surface-900/80"
      aria-label={`Hotel: ${hotel.name}`}
    >
      {/* Header row */}
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h4 className="truncate text-sm font-semibold text-slate-100">{hotel.name}</h4>
            <StarRating stars={hotel.star_rating} />
          </div>
          <p className="mt-0.5 truncate text-xs text-slate-400">{hotel.address}</p>
        </div>

        {/* Price */}
        <div className="text-right">
          <p className="text-base font-bold text-brand-300">
            {currencySymbol}{Number(hotel.price_per_night).toLocaleString()}
            <span className="ml-1 text-xs font-normal text-slate-400">/night</span>
          </p>
          <p className="text-xs text-slate-500">
            Total: {currencySymbol}{Number(hotel.total_cost).toLocaleString()}
          </p>
        </div>
      </div>

      {/* Availability + rating row */}
      <div className="mt-2 flex flex-wrap items-center gap-2">
        <AvailabilityBadge availability={hotel.availability} />
        {hotel.rating > 0 && (
          <span className="flex items-center gap-1 text-xs text-slate-400">
            <svg className="h-3.5 w-3.5 text-accent-400" fill="currentColor" viewBox="0 0 20 20" aria-hidden="true">
              <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
            </svg>
            {hotel.rating.toFixed(1)} guest rating
          </span>
        )}
      </div>

      {/* Tags */}
      {hotel.tags.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1.5" role="list" aria-label="Hotel amenities">
          {hotel.tags.map((tag) => (
            <span
              key={tag}
              role="listitem"
              className="rounded-full bg-surface-800 px-2 py-0.5 text-xs text-slate-400"
            >
              {tag}
            </span>
          ))}
        </div>
      )}

      {/* AI Highlights */}
      {hotel.highlights.length > 0 && (
        <ul className="mt-3 space-y-1" aria-label="Hotel highlights">
          {hotel.highlights.map((h, idx) => (
            <li key={idx} className="flex items-start gap-2 text-xs text-slate-300">
              <svg className="mt-0.5 h-3 w-3 flex-shrink-0 text-brand-400" fill="currentColor" viewBox="0 0 20 20" aria-hidden="true">
                <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
              </svg>
              {h}
            </li>
          ))}
        </ul>
      )}

      {/* Booking link */}
      {hotel.booking_url && (
        <a
          href={hotel.booking_url}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-brand-400 transition-colors hover:text-brand-300"
          aria-label={`Book ${hotel.name}`}
        >
          Book now
          <svg className="h-3 w-3" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
          </svg>
        </a>
      )}
    </article>
  );
}
