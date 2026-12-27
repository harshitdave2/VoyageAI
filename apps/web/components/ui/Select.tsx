/**
 * Select — styled native select with chevron decoration.
 *
 * Uses the native <select> for maximum accessibility.
 * Styled with a custom chevron to override OS defaults.
 *
 * Usage:
 *   <Select
 *     id="duration"
 *     label="Trip duration"
 *     options={[{ value: "3", label: "3 days" }, { value: "7", label: "7 days" }]}
 *     value={duration}
 *     onChange={(e) => setDuration(e.target.value)}
 *   />
 */

"use client";

import { type SelectHTMLAttributes, forwardRef } from "react";
import { cn } from "@/lib/utils/cn";

export interface SelectOption {
  value: string;
  label: string;
  disabled?: boolean;
}

export interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
  helperText?: string;
  error?: string;
  options: SelectOption[];
  placeholder?: string;
}

export const Select = forwardRef<HTMLSelectElement, SelectProps>(
  function Select(
    { id, label, helperText, error, options, placeholder, disabled, className, ...rest },
    ref,
  ) {
    const hasError = Boolean(error);

    return (
      <div className="flex flex-col gap-1.5">
        {label && (
          <label
            htmlFor={id}
            className={cn("text-sm font-medium", hasError ? "text-danger-400" : "text-slate-300")}
          >
            {label}
          </label>
        )}

        <div className="relative">
          <select
            ref={ref}
            id={id}
            disabled={disabled}
            aria-invalid={hasError}
            aria-describedby={error ? `${id}-error` : helperText ? `${id}-helper` : undefined}
            className={cn(
              "w-full appearance-none rounded-lg border bg-surface-900 px-3 py-2 text-sm text-slate-100",
              "pr-9 transition-colors duration-150",
              "focus:outline-none focus:ring-2",
              !hasError && "border-white/10 focus:border-brand-500/50 focus:ring-brand-500/20",
              hasError  && "border-danger-500/50 focus:border-danger-500/70 focus:ring-danger-500/20",
              disabled && "cursor-not-allowed opacity-50",
              className,
            )}
            {...rest}
          >
            {placeholder && (
              <option value="" disabled>{placeholder}</option>
            )}
            {options.map((opt) => (
              <option key={opt.value} value={opt.value} disabled={opt.disabled}>
                {opt.label}
              </option>
            ))}
          </select>

          {/* Chevron */}
          <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400" aria-hidden="true">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <polyline points="6 9 12 15 18 9" />
            </svg>
          </span>
        </div>

        {error && (
          <p id={`${id}-error`} role="alert" className="text-xs text-danger-400">{error}</p>
        )}
        {helperText && !error && (
          <p id={`${id}-helper`} className="text-xs text-slate-500">{helperText}</p>
        )}
      </div>
    );
  },
);
