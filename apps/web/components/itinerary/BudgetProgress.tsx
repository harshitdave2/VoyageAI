/**
 * BudgetProgress — Reusable labelled progress bar for budget categories.
 *
 * Pure presentational. Renders a labeled row with a filled progress bar
 * showing what fraction of a total budget category has been used.
 *
 * Designed for:
 *   - BudgetPanel category breakdown
 *   - PDF export embedding (static values, no animation needed)
 */

export interface BudgetProgressProps {
  label: string;
  amount: string | number;
  total: string | number;
  currency?: string;
  /** Accessible color variant */
  variant?: "brand" | "success" | "warning" | "danger" | "accent";
}

const VARIANT_COLORS = {
  brand:   "bg-brand-500",
  success: "bg-success-500",
  warning: "bg-warning-500",
  danger:  "bg-danger-500",
  accent:  "bg-accent-500",
} as const;

const VARIANT_TEXT = {
  brand:   "text-brand-400",
  success: "text-success-400",
  warning: "text-warning-400",
  danger:  "text-danger-400",
  accent:  "text-accent-400",
} as const;

export function BudgetProgress({
  label,
  amount,
  total,
  currency = "INR",
  variant = "brand",
}: BudgetProgressProps) {
  const currencySymbol = currency === "INR" ? "₹" : currency;
  const numAmount = Number(amount);
  const numTotal  = Number(total);
  const pct = numTotal > 0 ? Math.min((numAmount / numTotal) * 100, 100) : 0;

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-xs">
        <span className="font-medium text-slate-300">{label}</span>
        <span className={`font-semibold tabular-nums ${VARIANT_TEXT[variant]}`}>
          {currencySymbol}{numAmount.toLocaleString()}
          <span className="ml-1 font-normal text-slate-500">
            / {currencySymbol}{numTotal.toLocaleString()}
          </span>
        </span>
      </div>

      {/* Track */}
      <div
        className="h-2 w-full overflow-hidden rounded-full bg-surface-800"
        role="progressbar"
        aria-valuenow={Math.round(pct)}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={`${label}: ${Math.round(pct)}%`}
      >
        <div
          className={`h-full rounded-full transition-all duration-500 ${VARIANT_COLORS[variant]}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}
