import { TripStatus } from "@/lib/types";
import { cn } from "@/lib/utils/cn";

export interface TripStatusBadgeProps {
  status: TripStatus;
  className?: string;
}

const statusConfig: Record<TripStatus, { label: string; className: string }> = {
  pending: {
    label: "Draft",
    className: "bg-slate-800 text-slate-300 ring-slate-700",
  },
  generating: {
    label: "Generating",
    className: "bg-brand-900/50 text-brand-300 ring-brand-700/50 animate-pulse",
  },
  completed: {
    label: "Ready",
    className: "bg-emerald-900/50 text-emerald-300 ring-emerald-700/50",
  },
  failed: {
    label: "Failed",
    className: "bg-rose-900/50 text-rose-300 ring-rose-700/50",
  },
  archived: {
    label: "Archived",
    className: "bg-slate-800 text-slate-500 ring-slate-700/50",
  },
};

export function TripStatusBadge({ status, className }: TripStatusBadgeProps) {
  const config = statusConfig[status] || statusConfig.pending;

  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset",
        config.className,
        className
      )}
    >
      {config.label}
    </span>
  );
}
