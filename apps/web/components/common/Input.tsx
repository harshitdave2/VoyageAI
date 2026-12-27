/**
 * Input — accessible text input primitive.
 *
 * Provides consistent styling for all text input fields in the application.
 * Supports labels, helper text, and error messages out of the box.
 *
 * Phase 9C: Design system tokens will replace inline Tailwind classes here.
 *
 * Usage:
 *   <Input
 *     id="email"
 *     label="Email address"
 *     type="email"
 *     placeholder="you@example.com"
 *     error="Please enter a valid email"
 *   />
 *
 *   // Controlled:
 *   <Input
 *     id="search"
 *     value={query}
 *     onChange={(e) => setQuery(e.target.value)}
 *   />
 */

import { type InputHTMLAttributes, forwardRef } from "react";
import { cn } from "@/lib/utils/cn";

// ---------------------------------------------------------------------------
// Props
// ---------------------------------------------------------------------------

export interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  /** Accessible label rendered above the input. */
  label?: string;
  /** Helper text rendered below the input (hidden when error is set). */
  helperText?: string;
  /** Error message — replaces helperText and applies error styles. */
  error?: string;
  /** Set to true when the input is in a loading/disabled state. */
  isLoading?: boolean;
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

/**
 * Accessible text input with integrated label, helper text, and error display.
 *
 * Uses React.forwardRef so parent forms can call .focus() programmatically
 * and react-hook-form can register it correctly.
 */
export const Input = forwardRef<HTMLInputElement, InputProps>(
  function Input(
    {
      id,
      label,
      helperText,
      error,
      isLoading = false,
      disabled,
      className,
      ...rest
    },
    ref,
  ) {
    const isDisabled = disabled || isLoading;
    const hasError = Boolean(error);

    return (
      <div className="flex flex-col gap-1.5">
        {/* Label */}
        {label && (
          <label
            htmlFor={id}
            className={cn(
              "text-sm font-medium",
              hasError ? "text-red-400" : "text-slate-300",
            )}
          >
            {label}
          </label>
        )}

        {/* Input */}
        <input
          ref={ref}
          id={id}
          disabled={isDisabled}
          aria-invalid={hasError}
          aria-describedby={
            error
              ? `${id}-error`
              : helperText
                ? `${id}-helper`
                : undefined
          }
          className={cn(
            // Base styles
            "w-full rounded-lg border bg-white/5 px-3 py-2 text-sm text-slate-100",
            "placeholder:text-slate-500",
            "transition-colors duration-150",
            "focus:outline-none focus:ring-2",
            // Normal state
            !hasError && [
              "border-white/10",
              "focus:border-indigo-500/50 focus:ring-indigo-500/20",
            ],
            // Error state
            hasError && [
              "border-red-500/50",
              "focus:border-red-500/70 focus:ring-red-500/20",
            ],
            // Disabled state
            isDisabled && "cursor-not-allowed opacity-50",
            className,
          )}
          {...rest}
        />

        {/* Error message */}
        {error && (
          <p
            id={`${id}-error`}
            role="alert"
            className="text-xs text-red-400"
          >
            {error}
          </p>
        )}

        {/* Helper text (hidden when error is shown) */}
        {helperText && !error && (
          <p id={`${id}-helper`} className="text-xs text-slate-500">
            {helperText}
          </p>
        )}
      </div>
    );
  },
);
