/**
 * Switch — toggle switch using button[role="switch"].
 *
 * Usage:
 *   <Switch id="notifications" label="Email notifications" checked={on} onChange={setOn} />
 */

"use client";

import { cn } from "@/lib/utils/cn";

export interface SwitchProps {
  id?: string;
  label?: string;
  description?: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
  disabled?: boolean;
  size?: "sm" | "md";
  className?: string;
}

export function Switch({
  id,
  label,
  description,
  checked,
  onChange,
  disabled = false,
  size = "md",
  className,
}: SwitchProps) {
  const trackSize = size === "sm" ? "h-5 w-9" : "h-6 w-11";
  const thumbSize = size === "sm" ? "h-3.5 w-3.5" : "h-4 w-4";
  const thumbTranslate = size === "sm"
    ? checked ? "translate-x-4" : "translate-x-0.5"
    : checked ? "translate-x-5" : "translate-x-1";

  return (
    <div className={cn("flex items-start gap-3", className)}>
      <button
        id={id}
        type="button"
        role="switch"
        aria-checked={checked}
        aria-describedby={description ? `${id}-desc` : undefined}
        disabled={disabled}
        onClick={() => onChange(!checked)}
        className={cn(
          "relative inline-flex shrink-0 items-center rounded-full border-2 border-transparent",
          "transition-colors duration-200 ease-in-out",
          "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500",
          "focus-visible:ring-offset-2 focus-visible:ring-offset-surface-950",
          trackSize,
          checked ? "bg-brand-600" : "bg-surface-700",
          disabled && "cursor-not-allowed opacity-40",
        )}
      >
        <span
          aria-hidden="true"
          className={cn(
            "inline-block rounded-full bg-white shadow-sm",
            "transition-transform duration-200 ease-in-out",
            thumbSize,
            thumbTranslate,
          )}
        />
      </button>

      {(label || description) && (
        <div className="min-w-0">
          {label && (
            <label
              htmlFor={id}
              className={cn(
                "text-sm font-medium cursor-pointer",
                disabled ? "text-slate-500 cursor-not-allowed" : "text-slate-200",
              )}
            >
              {label}
            </label>
          )}
          {description && (
            <p id={`${id}-desc`} className="mt-0.5 text-xs text-slate-500">{description}</p>
          )}
        </div>
      )}
    </div>
  );
}
