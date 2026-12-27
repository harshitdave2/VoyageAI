/**
 * Spinner — accessible loading indicator.
 *
 * Usage:
 *   <Spinner />
 *   <Spinner size="lg" label="Loading trips..." />
 *
 * Phase 9C: Integrate into Button (loading state) and Suspense boundaries.
 */

import { cn } from "@/lib/utils/cn";

const sizeClasses = {
  sm: "h-4 w-4 border-2",
  md: "h-6 w-6 border-2",
  lg: "h-10 w-10 border-[3px]",
} as const;

export interface SpinnerProps {
  size?: keyof typeof sizeClasses;
  /** Accessible label announced to screen readers. */
  label?: string;
  className?: string;
}

export function Spinner({
  size = "md",
  label = "Loading…",
  className,
}: SpinnerProps) {
  return (
    <div
      role="status"
      aria-label={label}
      className={cn("inline-flex items-center justify-center", className)}
    >
      <div
        aria-hidden="true"
        className={cn(
          "animate-spin rounded-full",
          "border-white/20 border-t-brand-400",
          sizeClasses[size],
        )}
      />
      <span className="sr-only">{label}</span>
    </div>
  );
}
