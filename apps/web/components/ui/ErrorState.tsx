/**
 * ErrorState — centered error display with retry action.
 * Used as React error boundary fallback and in async error states.
 */

import { type ReactNode } from "react";
import { cn } from "@/lib/utils/cn";

export interface ErrorStateProps {
  title?: string;
  description?: string;
  action?: ReactNode;
  className?: string;
}

export function ErrorState({
  title = "Something went wrong",
  description = "An unexpected error occurred. Please try again.",
  action,
  className,
}: ErrorStateProps) {
  return (
    <div
      role="alert"
      className={cn(
        "flex flex-col items-center justify-center rounded-2xl border border-danger-500/20",
        "bg-danger-900/10 px-8 py-16 text-center",
        className,
      )}
    >
      <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-danger-500/10 text-danger-400" aria-hidden="true">
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <circle cx="12" cy="12" r="10" />
          <line x1="12" y1="8" x2="12" y2="12" />
          <line x1="12" y1="16" x2="12.01" y2="16" />
        </svg>
      </div>
      <h2 className="text-base font-semibold text-slate-200">{title}</h2>
      <p className="mt-2 max-w-sm text-sm text-slate-500">{description}</p>
      {action && <div className="mt-6">{action}</div>}
    </div>
  );
}

// ---------------------------------------------------------------------------
// RetryState — compact inline version with countdown placeholder
// ---------------------------------------------------------------------------

export interface RetryStateProps {
  message?: string;
  onRetry?: () => void;
  className?: string;
}

export function RetryState({
  message = "Failed to load. Please try again.",
  onRetry,
  className,
}: RetryStateProps) {
  return (
    <div
      role="alert"
      className={cn(
        "flex items-center gap-3 rounded-lg border border-danger-500/20 bg-danger-900/10 px-4 py-3",
        className,
      )}
    >
      <span className="shrink-0 text-danger-400" aria-hidden="true">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <circle cx="12" cy="12" r="10" />
          <line x1="12" y1="8" x2="12" y2="12" />
          <line x1="12" y1="16" x2="12.01" y2="16" />
        </svg>
      </span>
      <p className="flex-1 text-sm text-slate-400">{message}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="shrink-0 text-sm font-medium text-brand-400 hover:text-brand-300 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 rounded"
        >
          Retry
        </button>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// NotFoundState — 404-style missing resource state
// ---------------------------------------------------------------------------

export interface NotFoundStateProps {
  title?: string;
  description?: string;
  action?: ReactNode;
  className?: string;
}

export function NotFoundState({
  title = "Not found",
  description = "The resource you're looking for doesn't exist or has been removed.",
  action,
  className,
}: NotFoundStateProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center rounded-2xl border border-white/5 px-8 py-16 text-center",
        className,
      )}
    >
      <div className="mb-4 text-5xl" aria-hidden="true">🔍</div>
      <h2 className="text-base font-semibold text-slate-200">{title}</h2>
      <p className="mt-2 max-w-sm text-sm text-slate-500">{description}</p>
      {action && <div className="mt-6">{action}</div>}
    </div>
  );
}
