/**
 * EmptyState — polished empty/zero-data display.
 *
 * Used when a list has no items, a query returns nothing, or a feature
 * is not yet active. Designed to be informative and provide a clear
 * next action rather than just a blank region.
 *
 * Usage:
 *   <EmptyState
 *     icon="✈️"
 *     title="No trips yet"
 *     description="Plan your first AI-powered Indian adventure."
 *     action={<Link href="/plan" className="btn btn-primary">Plan a trip</Link>}
 *   />
 */

import type { ReactNode } from "react";
import { cn } from "@/lib/utils/cn";

export interface EmptyStateProps {
  /** Large emoji or icon character displayed prominently */
  icon?: string;
  title: string;
  description?: string;
  /** Optional CTA button/link rendered below the description */
  action?: ReactNode;
  /** Secondary hint shown in smaller text below the action */
  hint?: string;
  className?: string;
  /** Compact mode for use inside smaller containers */
  compact?: boolean;
}

export function EmptyState({
  icon,
  title,
  description,
  action,
  hint,
  className,
  compact = false,
}: EmptyStateProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center text-center",
        compact ? "py-10 px-4" : "py-16 px-6",
        "rounded-2xl border border-white/5 bg-surface-900/40",
        className,
      )}
    >
      {icon && (
        <span
          className={cn(
            "mb-4 block select-none",
            compact ? "text-3xl" : "text-5xl",
          )}
          aria-hidden="true"
        >
          {icon}
        </span>
      )}

      <h3
        className={cn(
          "font-semibold text-slate-200",
          compact ? "text-base" : "text-lg",
        )}
      >
        {title}
      </h3>

      {description && (
        <p
          className={cn(
            "mt-2 max-w-sm text-slate-500",
            compact ? "text-xs" : "text-sm",
          )}
        >
          {description}
        </p>
      )}

      {action && <div className="mt-6">{action}</div>}

      {hint && (
        <p className="mt-3 text-xs text-slate-600">{hint}</p>
      )}
    </div>
  );
}
