/**
 * BudgetPanel — Full budget breakdown panel for the itinerary.
 *
 * Renders:
 *   - Overall total vs. budget with feasibility indicator
 *   - Category progress bars (transport, hotel, food, activities, misc, buffer)
 *   - Per-day breakdown table (collapsible)
 *   - Price bucket badge
 *
 * Composes BudgetProgress and BudgetDayBreakdown.
 * Pure presentational.
 */

"use client";

import { useState } from "react";
import type { BudgetAllocation } from "@/lib/types";
import { BudgetBucket } from "@/lib/types";
import { BudgetProgress } from "./BudgetProgress";
import { BudgetDayBreakdown } from "./BudgetDayBreakdown";

// ---------------------------------------------------------------------------
// Price bucket badge
// ---------------------------------------------------------------------------

const BUCKET_STYLES: Record<string, string> = {
  [BudgetBucket.BUDGET]:    "bg-success-900/40 text-success-300 border-success-500/20",
  [BudgetBucket.MID_RANGE]: "bg-brand-900/40 text-brand-300 border-brand-500/20",
  [BudgetBucket.LUXURY]:    "bg-accent-300/10 text-accent-300 border-accent-500/20",
};

const BUCKET_LABELS: Record<string, string> = {
  [BudgetBucket.BUDGET]:    "Budget trip",
  [BudgetBucket.MID_RANGE]: "Mid-range trip",
  [BudgetBucket.LUXURY]:    "Luxury trip",
};

// ---------------------------------------------------------------------------
// BudgetPanel
// ---------------------------------------------------------------------------

export interface BudgetPanelProps {
  budget: BudgetAllocation;
  totalCostEstimate: string;
  currency?: string;
}

export function BudgetPanel({ budget, totalCostEstimate, currency = "INR" }: BudgetPanelProps) {
  const [showDayBreakdown, setShowDayBreakdown] = useState(false);
  const currencySymbol = currency === "INR" ? "₹" : currency;

  const totalBudget = Number(budget.total_budget);
  const totalCost   = Number(totalCostEstimate);

  return (
    <section
      className="rounded-2xl border border-white/5 bg-surface-900/70 p-5 shadow-elevation-1"
      aria-label="Budget breakdown"
    >
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-400">
          Budget Breakdown
        </h2>
        <span
          className={`rounded-full border px-2.5 py-1 text-xs font-medium ${BUCKET_STYLES[budget.price_bucket] ?? BUCKET_STYLES[BudgetBucket.MID_RANGE]}`}
        >
          {BUCKET_LABELS[budget.price_bucket] ?? budget.price_bucket}
        </span>
      </div>

      {/* Feasibility */}
      <div className="mt-3 flex items-center justify-between rounded-lg bg-surface-800/50 px-4 py-3">
        <div>
          <p className="text-xs text-slate-500">Estimated cost vs. budget</p>
          <p className="text-lg font-bold text-slate-100">
            {currencySymbol}{totalCost.toLocaleString()}
            <span className="ml-2 text-xs font-normal text-slate-400">
              / {currencySymbol}{totalBudget.toLocaleString()}
            </span>
          </p>
        </div>
        {budget.is_feasible ? (
          <span className="flex items-center gap-1.5 rounded-full bg-success-900/40 px-3 py-1.5 text-xs font-semibold text-success-300">
            <svg className="h-3.5 w-3.5" fill="currentColor" viewBox="0 0 20 20" aria-hidden="true">
              <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
            </svg>
            Feasible
          </span>
        ) : (
          <span className="flex items-center gap-1.5 rounded-full bg-danger-900/40 px-3 py-1.5 text-xs font-semibold text-danger-300">
            <svg className="h-3.5 w-3.5" fill="currentColor" viewBox="0 0 20 20" aria-hidden="true">
              <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
            </svg>
            Over budget
          </span>
        )}
      </div>

      {budget.feasibility_message && (
        <p className="mt-2 text-xs text-slate-500">{budget.feasibility_message}</p>
      )}

      {/* Category progress bars */}
      <div className="mt-4 space-y-3">
        <BudgetProgress
          label="Transport"
          amount={budget.transport_budget}
          total={totalBudget}
          currency={currency}
          variant="brand"
        />
        <BudgetProgress
          label="Hotel (per night)"
          amount={budget.hotel_per_night}
          total={totalBudget}
          currency={currency}
          variant="accent"
        />
        <BudgetProgress
          label="Food (per day)"
          amount={budget.food_per_day}
          total={totalBudget}
          currency={currency}
          variant="success"
        />
        <BudgetProgress
          label="Activities (per day)"
          amount={budget.activities_per_day}
          total={totalBudget}
          currency={currency}
          variant="warning"
        />
        <BudgetProgress
          label="Buffer"
          amount={budget.buffer_amount}
          total={totalBudget}
          currency={currency}
          variant="danger"
        />
      </div>

      {/* Per-day breakdown toggle */}
      {budget.daily_breakdown.length > 0 && (
        <div className="mt-4">
          <button
            type="button"
            onClick={() => setShowDayBreakdown((v) => !v)}
            aria-expanded={showDayBreakdown}
            className="flex items-center gap-1.5 text-xs font-medium text-slate-400 hover:text-slate-200 focus-visible:outline-brand-400"
          >
            <svg
              className={`h-3.5 w-3.5 transition-transform ${showDayBreakdown ? "rotate-90" : ""}`}
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
              aria-hidden="true"
            >
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
            </svg>
            {showDayBreakdown ? "Hide" : "Show"} day-by-day breakdown
          </button>

          {showDayBreakdown && (
            <div className="mt-3">
              <BudgetDayBreakdown breakdown={budget.daily_breakdown} currency={currency} />
            </div>
          )}
        </div>
      )}
    </section>
  );
}
