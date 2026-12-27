/**
 * DayCard — Expandable day card for the itinerary view.
 *
 * Orchestrates the presentation of a single DayPlan:
 *   - Collapsed: day number, date, title, theme, estimated cost, quick icon row
 *   - Expanded: hotel, transport, meals section, attractions section, activities timeline
 *
 * Design directive (Phase 9I): Decomposed into small, reusable sub-components
 * so that PDF export, sharing, printing, and mobile layouts can compose
 * them independently without refactoring.
 *
 * Pure presentational — no API calls, no Zustand.
 */

"use client";

import { useState, useCallback, useId } from "react";
import type { DayPlan } from "@/lib/types";
import { HotelCard } from "./HotelCard";
import { TransportCard } from "./TransportCard";
import { MealCard } from "./MealCard";
import { ActivityCard } from "./ActivityCard";
import { DayActivities } from "./DayActivities";

// ---------------------------------------------------------------------------
// DayCardHeader — always visible, controls expand/collapse
// ---------------------------------------------------------------------------

interface DayCardHeaderProps {
  day: number;
  date: string;
  title: string;
  theme: string;
  estimatedCost: string;
  currency: string;
  isExpanded: boolean;
  hasHotel: boolean;
  hasTransport: boolean;
  mealCount: number;
  attractionCount: number;
  onToggle: () => void;
  panelId: string;
}

function DayCardHeader({
  day, date, title, theme, estimatedCost, currency,
  isExpanded, hasHotel, hasTransport, mealCount, attractionCount,
  onToggle, panelId,
}: DayCardHeaderProps) {
  const currencySymbol = currency === "INR" ? "₹" : currency;

  const formatted = new Date(date + "T00:00:00").toLocaleDateString("en-IN", {
    weekday: "short",
    day: "numeric",
    month: "short",
  });

  return (
    <button
      type="button"
      onClick={onToggle}
      aria-expanded={isExpanded}
      aria-controls={panelId}
      className="group w-full text-left focus-visible:outline-brand-400"
    >
      <div className="flex items-center gap-4 p-5">
        {/* Day number badge */}
        <div className="flex h-12 w-12 flex-shrink-0 flex-col items-center justify-center rounded-xl bg-brand-600/20 ring-1 ring-brand-500/30">
          <span className="text-xs font-medium uppercase text-brand-400">Day</span>
          <span className="text-lg font-bold leading-none text-brand-300">{day}</span>
        </div>

        {/* Title + metadata */}
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-base font-semibold text-slate-100 group-hover:text-white">
              {title}
            </h3>
            <span className="rounded-full bg-surface-800 px-2 py-0.5 text-xs text-slate-400">
              {theme}
            </span>
          </div>
          <p className="mt-0.5 text-sm text-slate-400">{formatted}</p>

          {/* Quick-glance icon row */}
          <div className="mt-1.5 flex flex-wrap items-center gap-3 text-xs text-slate-500">
            {hasHotel      && <span title="Hotel included">🏨 Hotel</span>}
            {hasTransport  && <span title="Transport included">🚌 Transport</span>}
            {mealCount > 0 && <span title={`${mealCount} meals`}>🍽️ {mealCount} meal{mealCount !== 1 ? "s" : ""}</span>}
            {attractionCount > 0 && <span title={`${attractionCount} attractions`}>📍 {attractionCount} sight{attractionCount !== 1 ? "s" : ""}</span>}
          </div>
        </div>

        {/* Daily cost + chevron */}
        <div className="flex flex-shrink-0 flex-col items-end gap-1">
          <span className="text-sm font-bold text-brand-300">
            {currencySymbol}{Number(estimatedCost).toLocaleString()}
          </span>
          <span className="text-xs text-slate-500">est.</span>
          <svg
            className={`mt-1 h-4 w-4 text-slate-400 transition-transform duration-200 group-hover:text-slate-200 ${isExpanded ? "rotate-180" : ""}`}
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </div>
      </div>
    </button>
  );
}

// ---------------------------------------------------------------------------
// DayCardBody — the expanded content
// ---------------------------------------------------------------------------

interface DayCardBodyProps {
  plan: DayPlan;
  currency: string;
  panelId: string;
}

function DayCardBody({ plan, currency, panelId }: DayCardBodyProps) {
  return (
    <div id={panelId} role="region" aria-label={`Day ${plan.day} details`}>
      <div className="space-y-5 border-t border-white/5 px-5 pb-5 pt-4">

        {/* AI notes */}
        {plan.ai_notes && (
          <div className="rounded-lg border border-brand-500/20 bg-brand-600/5 p-3">
            <p className="text-xs">
              <span className="font-semibold text-brand-400">AI notes: </span>
              <span className="text-slate-300">{plan.ai_notes}</span>
            </p>
          </div>
        )}

        {/* Hotel */}
        {plan.hotel && (
          <section aria-label="Hotel">
            <h4 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
              <span aria-hidden="true">🏨</span> Accommodation
            </h4>
            <HotelCard hotel={plan.hotel} currency={currency} />
          </section>
        )}

        {/* Day-level transport */}
        {plan.transport && (
          <section aria-label="Day transport">
            <h4 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
              <span aria-hidden="true">🚌</span> Transport
            </h4>
            <TransportCard transport={plan.transport} currency={currency} />
          </section>
        )}

        {/* Meals */}
        {plan.meals.length > 0 && (
          <section aria-label="Meals">
            <h4 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
              <span aria-hidden="true">🍽️</span> Meals ({plan.meals.length})
            </h4>
            <div className="grid gap-3 sm:grid-cols-1 lg:grid-cols-2">
              {plan.meals.map((restaurant, i) => (
                <MealCard key={`${restaurant.catalogue_id}-${i}`} restaurant={restaurant} currency={currency} />
              ))}
            </div>
          </section>
        )}

        {/* Attractions */}
        {plan.attractions.length > 0 && (
          <section aria-label="Attractions">
            <h4 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
              <span aria-hidden="true">📍</span> Attractions ({plan.attractions.length})
            </h4>
            <div className="grid gap-3 sm:grid-cols-1 lg:grid-cols-2">
              {plan.attractions.map((attraction, i) => (
                <ActivityCard key={`${attraction.catalogue_id}-${i}`} attraction={attraction} currency={currency} />
              ))}
            </div>
          </section>
        )}

        {/* Ordered activities timeline */}
        {plan.activities.length > 0 && (
          <DayActivities activities={plan.activities} currency={currency} />
        )}

      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// DayCard — public component
// ---------------------------------------------------------------------------

export interface DayCardProps {
  plan: DayPlan;
  currency?: string;
  /** Whether the card starts expanded. Defaults to false. */
  defaultExpanded?: boolean;
}

export function DayCard({ plan, currency = "INR", defaultExpanded = false }: DayCardProps) {
  const [isExpanded, setIsExpanded] = useState(defaultExpanded);
  const panelId = useId();

  const handleToggle = useCallback(() => {
    setIsExpanded((prev) => !prev);
  }, []);

  return (
    <article
      id={`day-card-${plan.day}`}
      className="overflow-hidden rounded-2xl border border-white/5 bg-surface-900/70 shadow-elevation-2 transition-all duration-200 hover:border-brand-500/15 hover:shadow-elevation-3"
    >
      <DayCardHeader
        day={plan.day}
        date={plan.date}
        title={plan.title}
        theme={plan.theme}
        estimatedCost={plan.estimated_daily_cost}
        currency={currency}
        isExpanded={isExpanded}
        hasHotel={plan.hotel !== null}
        hasTransport={plan.transport !== null}
        mealCount={plan.meals.length}
        attractionCount={plan.attractions.length}
        onToggle={handleToggle}
        panelId={panelId}
      />

      {isExpanded && (
        <DayCardBody
          plan={plan}
          currency={currency}
          panelId={panelId}
        />
      )}
    </article>
  );
}
