/**
 * TransportCard — Transport decision presentation component.
 *
 * Pure presentational — renders a TransportDecision including mode,
 * provider, seat class, departure/arrival times, duration, cost, and
 * the AI reasoning for the selection.
 */

import type { TransportDecision } from "@/lib/types";
import { TransportMode } from "@/lib/types";

// ---------------------------------------------------------------------------
// Mode icon map
// ---------------------------------------------------------------------------

const MODE_ICONS: Record<string, string> = {
  [TransportMode.TRAIN]:  "🚂",
  [TransportMode.FLIGHT]: "✈️",
  [TransportMode.BUS]:    "🚌",
  [TransportMode.CAR]:    "🚗",
  [TransportMode.METRO]:  "🚇",
  [TransportMode.AUTO]:   "🛺",
  [TransportMode.WALK]:   "🚶",
};

const MODE_LABELS: Record<string, string> = {
  [TransportMode.TRAIN]:  "Train",
  [TransportMode.FLIGHT]: "Flight",
  [TransportMode.BUS]:    "Bus",
  [TransportMode.CAR]:    "Car",
  [TransportMode.METRO]:  "Metro",
  [TransportMode.AUTO]:   "Auto-rickshaw",
  [TransportMode.WALK]:   "Walking",
};

function formatDuration(minutes: number): string {
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  if (h === 0) return `${m}m`;
  if (m === 0) return `${h}h`;
  return `${h}h ${m}m`;
}

// ---------------------------------------------------------------------------
// TransportCard
// ---------------------------------------------------------------------------

export interface TransportCardProps {
  transport: TransportDecision;
  /** Label e.g. "Outbound journey" or "Day 2 local transport" */
  label?: string;
  currency?: string;
}

export function TransportCard({ transport, label, currency = "INR" }: TransportCardProps) {
  const opt    = transport.selected_option;
  const seatCl = transport.selected_seat_class;
  const icon   = MODE_ICONS[opt.mode] ?? "🚌";
  const modeLabel = MODE_LABELS[opt.mode] ?? opt.mode;
  const currencySymbol = currency === "INR" ? "₹" : currency;

  return (
    <article
      className="rounded-xl border border-white/5 bg-surface-900/60 p-4 transition-colors hover:border-brand-500/20"
      aria-label={`${label ?? "Transport"}: ${modeLabel} by ${opt.provider_name}`}
    >
      {/* Header */}
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="text-xl" role="img" aria-label={modeLabel}>{icon}</span>
          <div>
            {label && <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>}
            <p className="text-sm font-semibold text-slate-100">
              {opt.provider_name}
              {opt.provider_code && (
                <span className="ml-1.5 text-xs text-slate-400">({opt.provider_code})</span>
              )}
            </p>
          </div>
        </div>

        {/* Total cost */}
        <div className="text-right">
          <p className="text-base font-bold text-brand-300">
            {currencySymbol}{Number(transport.total_cost).toLocaleString()}
          </p>
          <p className="text-xs text-slate-500">
            {currencySymbol}{Number(transport.cost_per_person).toLocaleString()} / person
          </p>
        </div>
      </div>

      {/* Journey row: origin → destination with times */}
      <div className="mt-3 flex items-center gap-3">
        {/* Departure */}
        <div className="text-center">
          <p className="text-lg font-bold tabular-nums text-slate-100">{opt.departure_time}</p>
          <p className="max-w-[100px] truncate text-xs text-slate-400">{opt.origin}</p>
        </div>

        {/* Duration + line */}
        <div className="flex flex-1 flex-col items-center gap-1">
          <p className="text-xs text-slate-500">{formatDuration(opt.duration_minutes)}</p>
          <div className="relative h-px w-full bg-surface-700">
            <div className="absolute inset-y-0 left-0 w-1/3 bg-brand-500/50" />
            <div
              className="absolute -top-1 left-1/2 -translate-x-1/2 text-xs"
              aria-hidden="true"
            >
              ✈
            </div>
          </div>
          {opt.is_overnight && (
            <span className="rounded-full bg-surface-800 px-1.5 py-0.5 text-xs text-slate-400">
              Overnight
            </span>
          )}
        </div>

        {/* Arrival */}
        <div className="text-center">
          <p className="text-lg font-bold tabular-nums text-slate-100">{opt.arrival_time}</p>
          <p className="max-w-[100px] truncate text-xs text-slate-400">{opt.destination}</p>
        </div>
      </div>

      {/* Seat class */}
      <div className="mt-2 flex flex-wrap items-center gap-2">
        <span className="rounded-full bg-brand-600/15 px-2 py-0.5 text-xs font-medium text-brand-300">
          {seatCl.display_name}
        </span>
        <span className="text-xs text-slate-500">
          Availability: <span className="capitalize">{seatCl.availability}</span>
        </span>
      </div>

      {/* AI reason */}
      {transport.reason && (
        <p className="mt-3 text-xs italic text-slate-400">
          <span className="not-italic font-medium text-brand-400">AI pick: </span>
          {transport.reason}
        </p>
      )}

      {/* Booking link */}
      {opt.booking_url && (
        <a
          href={opt.booking_url}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-brand-400 hover:text-brand-300"
          aria-label={`Book ${modeLabel} ticket`}
        >
          Book ticket
          <svg className="h-3 w-3" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
          </svg>
        </a>
      )}
    </article>
  );
}
