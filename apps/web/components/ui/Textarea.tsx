/**
 * Textarea — accessible multiline text input primitive.
 *
 * Same API contract as Input: label, helperText, error, isLoading, forwardRef.
 * Optional autoResize grows the textarea to fit its content.
 */

"use client";

import { type TextareaHTMLAttributes, forwardRef, useEffect, useRef, useCallback } from "react";
import { cn } from "@/lib/utils/cn";

export interface TextareaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
  helperText?: string;
  error?: string;
  isLoading?: boolean;
  /** Grow textarea height to fit content automatically. */
  autoResize?: boolean;
}

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(
  function Textarea(
    { id, label, helperText, error, isLoading = false, disabled, autoResize = false, className, onChange, ...rest },
    ref,
  ) {
    const internalRef = useRef<HTMLTextAreaElement>(null);
    const resolvedRef = (ref as React.RefObject<HTMLTextAreaElement>) ?? internalRef;

    const isDisabled = disabled || isLoading;
    const hasError   = Boolean(error);

    const resize = useCallback(() => {
      const el = resolvedRef.current;
      if (!el || !autoResize) return;
      el.style.height = "auto";
      el.style.height = `${el.scrollHeight}px`;
    }, [autoResize, resolvedRef]);

    useEffect(() => { resize(); }, [resize]);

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
          ref={resolvedRef}
          id={id}
          disabled={isDisabled}
          aria-invalid={hasError}
          aria-describedby={error ? `${id}-error` : helperText ? `${id}-helper` : undefined}
          rows={3}
          onChange={(e) => {
            resize();
            onChange?.(e);
          }}
          className={cn(
            "w-full resize-none rounded-lg border bg-white/5 px-3 py-2.5 text-sm text-slate-100",
            "placeholder:text-slate-500 transition-colors duration-150",
            "focus:outline-none focus:ring-2",
            !hasError && "border-white/10 focus:border-brand-500/50 focus:ring-brand-500/20",
            hasError  && "border-danger-500/50 focus:border-danger-500/70 focus:ring-danger-500/20",
            isDisabled && "cursor-not-allowed opacity-50",
            autoResize && "overflow-hidden",
            className,
          )}
          {...rest}
        />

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
