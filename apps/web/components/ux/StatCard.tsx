/**
 * StatCard — reusable metric display card.
 *
 * Renders a key metric with icon, value, label, and optional trend.
 * Used on Dashboard and other summary views for visual density.
 *
 * Usage:
 *   <StatCard
 *     icon="✈️"
 *     value={12}
 *     label="Total Trips"
 *     trend={{ direction: "up", value: "+3 this month" }}
 *     accent="brand"
 *   />
 */

import { cn } from "@/lib/utils/cn";

export interface StatCardTrend {
  direction: "up" | "down" | "neutral";
  value: string;
}

export interface StatCardProps {
  icon: string;
  value: string | number;
  label: string;
  trend?: StatCardTrend;
  accent?: "brand" | "success" | "warning" | "danger" | "neutral";
  className?: string;
}

const ACCENT_CLASSES: Record<NonNullable<StatCardProps["accent"]>, string> = {
  brand:   "bg-brand-600/10 border-brand-500/20 text-brand-300",
  success: "bg-success-600/10 border-success-500/20 text-success-300",
  warning: "bg-warning-600/10 border-warning-500/20 text-warning-300",
  danger:  "bg-danger-600/10 border-danger-500/20 text-danger-300",
  neutral: "bg-surface-800/60 border-white/8 text-slate-400",
};

const TREND_COLOR: Record<StatCardTrend["direction"], string> = {
  up:      "text-success-400",
  down:    "text-danger-400",
  neutral: "text-slate-500",
};

export function StatCard({
  icon,
  value,
  label,
  trend,
  accent = "neutral",
  className,
}: StatCardProps) {
  return (
    <div
      className={cn(
        "flex items-start gap-3 rounded-xl border p-4 transition-colors",
        ACCENT_CLASSES[accent],
        className,
      )}
    >
      {/* Icon */}
      <span
        className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-white/5 text-lg"
        aria-hidden="true"
      >
        {icon}
      </span>

      {/* Content */}
      <div className="min-w-0">
        <p className="text-2xl font-bold tabular-nums text-slate-100">
          {value}
        </p>
        <p className="mt-0.5 text-xs font-medium text-slate-400">{label}</p>
        {trend && (
          <p className={cn("mt-1 text-xs", TREND_COLOR[trend.direction])}>
            {trend.value}
          </p>
        )}
      </div>
    </div>
  );
}
