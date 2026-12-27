/**
 * Button — primary interactive primitive.
 *
 * Phase 9C: Extended with isLoading state, iconLeft/iconRight slots,
 * and a new "link" variant. All button styles live here — never write
 * ad-hoc Tailwind button classes in pages or features.
 *
 * Usage:
 *   <Button variant="primary" size="md" onClick={handleSave}>Save</Button>
 *   <Button variant="secondary" isLoading>Saving…</Button>
 *   <Button iconLeft={<PlusIcon />}>Add trip</Button>
 *   <Button variant="link" href="/dashboard">Back</Button>
 */

"use client";

import { type ButtonHTMLAttributes, type ReactNode, forwardRef } from "react";
import { cn } from "@/lib/utils/cn";
import { Spinner } from "@/components/common/Spinner";

// ---------------------------------------------------------------------------
// Variant and size maps
// ---------------------------------------------------------------------------

const variantClasses = {
  primary:
    "bg-brand-600 text-white shadow-elevation-1 shadow-brand-500/20 hover:bg-brand-500 active:bg-brand-700",
  secondary:
    "border border-white/10 bg-surface-800 text-slate-300 hover:bg-surface-700 hover:text-slate-100",
  ghost:
    "text-slate-400 hover:bg-white/5 hover:text-slate-100",
  danger:
    "bg-danger-600 text-white hover:bg-danger-500 active:bg-danger-700",
  success:
    "bg-success-600 text-white hover:bg-success-500 active:bg-success-700",
  link:
    "text-brand-400 hover:text-brand-300 underline-offset-4 hover:underline p-0 h-auto",
} as const;

const sizeClasses = {
  xs: "h-7  px-2.5 text-xs",
  sm: "h-8  px-3   text-xs",
  md: "h-10 px-4   text-sm",
  lg: "h-12 px-6   text-base",
} as const;

// ---------------------------------------------------------------------------
// Props
// ---------------------------------------------------------------------------

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: keyof typeof variantClasses;
  size?: keyof typeof sizeClasses;
  /** Show inline spinner and disable the button. */
  isLoading?: boolean;
  /** Loading label announced to screen readers. */
  loadingLabel?: string;
  /** Icon rendered before children. */
  iconLeft?: ReactNode;
  /** Icon rendered after children. */
  iconRight?: ReactNode;
  /** Fill the full width of its container. */
  fullWidth?: boolean;
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  (
    {
      className,
      variant = "primary",
      size = "md",
      disabled,
      isLoading = false,
      loadingLabel = "Loading…",
      iconLeft,
      iconRight,
      fullWidth = false,
      children,
      ...props
    },
    ref,
  ) => {
    const isDisabled = disabled || isLoading;
    const isLink = variant === "link";

    return (
      <button
        ref={ref}
        disabled={isDisabled}
        aria-disabled={isDisabled}
        aria-busy={isLoading}
        className={cn(
          // Base
          "inline-flex items-center justify-center gap-2 rounded-lg font-medium",
          "transition-all duration-150",
          "focus-visible:outline-none focus-visible:ring-2",
          "focus-visible:ring-brand-500 focus-visible:ring-offset-2",
          "focus-visible:ring-offset-surface-950",
          "select-none",
          // Disabled
          "disabled:cursor-not-allowed disabled:opacity-40",
          // Link variant skips size classes (no height/padding)
          !isLink && sizeClasses[size],
          variantClasses[variant],
          fullWidth && "w-full",
          className,
        )}
        {...props}
      >
        {/* Leading icon or loading spinner */}
        {isLoading ? (
          <Spinner size="sm" label={loadingLabel} className="shrink-0" />
        ) : (
          iconLeft && <span aria-hidden="true" className="shrink-0">{iconLeft}</span>
        )}

        {/* Main content */}
        {children}

        {/* Trailing icon (hidden while loading) */}
        {!isLoading && iconRight && (
          <span aria-hidden="true" className="shrink-0">{iconRight}</span>
        )}
      </button>
    );
  },
);

Button.displayName = "Button";
