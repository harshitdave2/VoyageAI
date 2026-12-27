/**
 * EmptyState — empty list / zero-result placeholder.
 *
 * Usage:
 *   <EmptyState
 *     icon="🗺️"
 *     title="No trips planned yet"
 *     description="Start by planning your first AI-powered itinerary."
 *     action={<Button onClick={startWizard}>Plan a trip</Button>}
 *   />
 *   <EmptyState variant="dashed" title="No results" description="Try a different search." />
 */

import { type ReactNode } from "react";
import { cn } from "@/lib/utils/cn";

export interface EmptyStateProps {
  icon?: string | ReactNode;
  title: string;
  description?: string;
  action?: ReactNode;
  /** "default" = solid border; "dashed" = dashed border (used in dashboard) */
  variant?: "default" | "dashed";
  className?: string;
}

export function EmptyState({
  icon,
  title,
  description,
  action,
  variant = "default",
  className,
}: EmptyStateProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center rounded-2xl py-16 px-8 text-center",
        variant === "default" && "border border-white/5 bg-surface-900/40",
        variant === "dashed" && "border border-dashed border-white/10",
        className,
      )}
    >
      {icon && (
        <div className="mb-5 text-4xl" aria-hidden="true">
          {icon}
        </div>
      )}

      <h2 className="text-base font-semibold text-slate-200">{title}</h2>

      {description && (
        <p className="mt-2 max-w-sm text-sm text-slate-500">{description}</p>
      )}

      {action && (
        <div className="mt-6">{action}</div>
      )}
    </div>
  );
}
