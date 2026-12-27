/**
 * Alert — inline feedback component.
 *
 * Used for form-level errors, success confirmations, and informational
 * messages. Not for toast notifications (those come in Phase 9C).
 *
 * Usage:
 *   <Alert variant="error" title="Something went wrong">
 *     Please check your connection and try again.
 *   </Alert>
 *
 * Accessibility: uses role="alert" for error/warning so screen readers
 * announce immediately. Info/success use role="status" for polite announcements.
 */

import { type ReactNode } from "react";
import { cn } from "@/lib/utils/cn";

// ---------------------------------------------------------------------------
// Variant config
// ---------------------------------------------------------------------------

const variantConfig = {
  info: {
    container: "border-brand-500/30 bg-brand-500/10 text-brand-200",
    icon: "ℹ️",
    role: "status" as const,
  },
  success: {
    container: "border-emerald-500/30 bg-emerald-500/10 text-emerald-200",
    icon: "✓",
    role: "status" as const,
  },
  warning: {
    container: "border-amber-500/30 bg-amber-500/10 text-amber-200",
    icon: "⚠",
    role: "alert" as const,
  },
  error: {
    container: "border-red-500/30 bg-red-500/10 text-red-300",
    icon: "✕",
    role: "alert" as const,
  },
} as const;

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export interface AlertProps {
  variant?: keyof typeof variantConfig;
  title?: string;
  children?: ReactNode;
  className?: string;
}

/** Union of allowed Alert variants. */
export type AlertVariant = keyof typeof variantConfig;


export function Alert({
  variant = "info",
  title,
  children,
  className,
}: AlertProps) {
  const config = variantConfig[variant];

  return (
    <div
      role={config.role}
      aria-live={config.role === "alert" ? "assertive" : "polite"}
      className={cn(
        "flex items-start gap-3 rounded-lg border px-4 py-3 text-sm",
        config.container,
        className,
      )}
    >
      <span aria-hidden="true" className="mt-0.5 shrink-0 font-medium">
        {config.icon}
      </span>
      <div className="min-w-0">
        {title && <p className="font-semibold">{title}</p>}
        {children && (
          <p className={cn(title ? "mt-0.5 opacity-90" : "")}>{children}</p>
        )}
      </div>
    </div>
  );
}
