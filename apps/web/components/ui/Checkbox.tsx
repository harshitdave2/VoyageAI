/**
 * Checkbox — accessible custom-styled checkbox.
 *
 * Renders a visually custom checkbox that is still backed by a native
 * <input type="checkbox"> for full a11y support.
 *
 * Usage:
 *   <Checkbox id="tos" label="I agree to the terms" checked={agreed} onChange={…} />
 *   <Checkbox id="all" label="Select all" indeterminate={someChecked} />
 */

"use client";

import { type InputHTMLAttributes, forwardRef, useEffect, useRef } from "react";
import { cn } from "@/lib/utils/cn";

export interface CheckboxProps extends Omit<InputHTMLAttributes<HTMLInputElement>, "type"> {
  label?: string;
  description?: string;
  indeterminate?: boolean;
  error?: string;
}

export const Checkbox = forwardRef<HTMLInputElement, CheckboxProps>(
  function Checkbox(
    { id, label, description, indeterminate = false, error, disabled, className, ...rest },
    ref,
  ) {
    const internalRef = useRef<HTMLInputElement>(null);
    const resolvedRef = (ref as React.RefObject<HTMLInputElement>) ?? internalRef;

    useEffect(() => {
      if (resolvedRef.current) {
        resolvedRef.current.indeterminate = indeterminate;
      }
    }, [indeterminate, resolvedRef]);

    return (
      <div className={cn("flex items-start gap-3", className)}>
        <div className="relative flex h-5 w-5 shrink-0 items-center justify-center mt-0.5">
          <input
            ref={resolvedRef}
            id={id}
            type="checkbox"
            disabled={disabled}
            aria-describedby={description ? `${id}-desc` : undefined}
            className={cn(
              "peer h-5 w-5 appearance-none rounded border border-white/20 bg-white/5",
              "checked:border-brand-500 checked:bg-brand-600",
              "indeterminate:border-brand-500 indeterminate:bg-brand-600",
              "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2 focus-visible:ring-offset-surface-950",
              "transition-colors duration-150 cursor-pointer",
              disabled && "cursor-not-allowed opacity-40",
            )}
            {...rest}
          />
          {/* Check mark */}
          <svg
            className="pointer-events-none absolute h-3 w-3 text-white opacity-0 peer-checked:opacity-100 transition-opacity"
            viewBox="0 0 12 12"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.5"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <polyline points="2 6 5 9 10 3" />
          </svg>
          {/* Indeterminate dash */}
          <svg
            className="pointer-events-none absolute h-3 w-3 text-white opacity-0 peer-indeterminate:opacity-100 transition-opacity"
            viewBox="0 0 12 12"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.5"
            strokeLinecap="round"
            aria-hidden="true"
          >
            <line x1="2.5" y1="6" x2="9.5" y2="6" />
          </svg>
        </div>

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

        {error && (
          <p role="alert" className="mt-1 text-xs text-danger-400">{error}</p>
        )}
      </div>
    );
  },
);
