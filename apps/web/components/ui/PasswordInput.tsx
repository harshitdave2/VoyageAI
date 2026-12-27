/**
 * PasswordInput — Input with show/hide toggle.
 * Inline SVG icons — no external icon library required.
 */

"use client";

import { useState, forwardRef } from "react";
import { Input, type InputProps } from "@/components/common/Input";
import { cn } from "@/lib/utils/cn";

export type PasswordInputProps = Omit<InputProps, "type">;

export const PasswordInput = forwardRef<HTMLInputElement, PasswordInputProps>(
  function PasswordInput({ className, disabled, isLoading, ...rest }, ref) {
    const [visible, setVisible] = useState(false);

    return (
      <div className="relative">
        <Input
          ref={ref}
          type={visible ? "text" : "password"}
          disabled={disabled}
          isLoading={isLoading}
          className={cn("pr-10", className)}
          {...rest}
        />
        <button
          type="button"
          aria-label={visible ? "Hide password" : "Show password"}
          onClick={() => setVisible((v) => !v)}
          disabled={disabled || isLoading}
          className={cn(
            "absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 transition-colors",
            "hover:text-slate-200 focus-visible:outline-none focus-visible:ring-2",
            "focus-visible:ring-brand-500 rounded",
            // When there's a label, offset to align with the input field not the wrapper
            rest.label && "top-[calc(50%+11px)]",
            (disabled || isLoading) && "cursor-not-allowed opacity-40",
          )}
        >
          {visible ? (
            /* Eye-off icon */
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94" />
              <path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19" />
              <line x1="1" y1="1" x2="23" y2="23" />
            </svg>
          ) : (
            /* Eye icon */
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
              <circle cx="12" cy="12" r="3" />
            </svg>
          )}
        </button>
      </div>
    );
  },
);
