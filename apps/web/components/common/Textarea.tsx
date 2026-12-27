/**
 * Textarea — styled multi-line text input.
 *
 * Usage:
 *   <Textarea
 *     id="notes"
 *     label="Accessibility requirements"
 *     placeholder="e.g. Wheelchair accessible…"
 *     value={notes}
 *     onChange={(e) => setNotes(e.target.value)}
 *     rows={3}
 *     maxLength={500}
 *   />
 */

"use client";

import { type TextareaHTMLAttributes, forwardRef } from "react";
import { cn } from "@/lib/utils/cn";

export interface TextareaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
  helperText?: string;
  error?: string;
}

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(
  function Textarea({ id, label, helperText, error, disabled, className, ...rest }, ref) {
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

        <textarea
          ref={ref}
          id={id}
          disabled={disabled}
          aria-invalid={hasError}
          aria-describedby={
            error ? `${id}-error` : helperText ? `${id}-helper` : undefined
          }
          className={cn(
            "w-full resize-y rounded-lg border bg-white/5 px-3 py-2 text-sm text-slate-100",
            "placeholder:text-slate-500 transition-colors duration-150",
            "focus:outline-none focus:ring-2",
            !hasError && "border-white/10 focus:border-brand-500/50 focus:ring-brand-500/20",
            hasError  && "border-danger-500/50 focus:border-danger-500/70 focus:ring-danger-500/20",
            disabled && "cursor-not-allowed opacity-50",
            className,
          )}
          {...rest}
        />

        {error && (
          <p id={`${id}-error`} role="alert" className="text-xs text-danger-400">
            {error}
          </p>
        )}
        {helperText && !error && (
          <p id={`${id}-helper`} className="text-xs text-slate-500">
            {helperText}
          </p>
        )}
      </div>
    );
  },
);
