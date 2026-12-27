/**
 * BudgetDayBreakdown — Per-day budget table.
 *
 * Renders the daily_breakdown array from BudgetAllocation as a
 * readable table with subtotals per category.
 *
 * Pure presentational.
 */

import type { BudgetAllocation } from "@/lib/types";

export interface BudgetDayBreakdownProps {
  breakdown: BudgetAllocation["daily_breakdown"];
  currency?: string;
}

export function BudgetDayBreakdown({ breakdown, currency = "INR" }: BudgetDayBreakdownProps) {
  if (breakdown.length === 0) return null;

  const currencySymbol = currency === "INR" ? "₹" : currency;

  const fmt = (v: string | number) => `${currencySymbol}${Number(v).toLocaleString()}`;

  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[480px] text-xs" aria-label="Daily budget breakdown">
        <thead>
          <tr className="border-b border-white/5 text-left text-slate-500">
            <th className="pb-2 pr-3 font-medium" scope="col">Day</th>
            <th className="pb-2 pr-3 font-medium" scope="col">Transport</th>
            <th className="pb-2 pr-3 font-medium" scope="col">Hotel</th>
            <th className="pb-2 pr-3 font-medium" scope="col">Food</th>
            <th className="pb-2 pr-3 font-medium" scope="col">Activities</th>
            <th className="pb-2 pr-3 font-medium" scope="col">Misc</th>
            <th className="pb-2 font-semibold text-slate-300" scope="col">Total</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-white/5">
          {breakdown.map((row) => (
            <tr key={row.day} className="text-slate-400 hover:bg-surface-800/30">
              <td className="py-2 pr-3 font-medium text-slate-300">Day {row.day}</td>
              <td className="py-2 pr-3">{fmt(row.transport)}</td>
              <td className="py-2 pr-3">{fmt(row.hotel)}</td>
              <td className="py-2 pr-3">{fmt(row.food)}</td>
              <td className="py-2 pr-3">{fmt(row.activities)}</td>
              <td className="py-2 pr-3">{fmt(row.misc)}</td>
              <td className="py-2 font-semibold text-brand-300">{fmt(row.total)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
