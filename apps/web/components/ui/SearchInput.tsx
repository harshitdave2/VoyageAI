/**
 * SearchInput — Input with prefix search icon and clearable X button.
 *
 * Usage:
 *   <SearchInput
 *     value={query}
 *     onChange={(e) => setQuery(e.target.value)}
 *     onClear={() => setQuery("")}
 *     placeholder="Search trips…"
 *   />
 */

"use client";

import { forwardRef } from "react";
import { cn } from "@/lib/utils/cn";
import { type InputHTMLAttributes } from "react";

export interface SearchInputProps extends InputHTMLAttributes<HTMLInputElement> {
  /** Called when the clear (×) button is pressed. */
  onClear?: () => void;
  label?: string;
  error?: string;
}

export const SearchInput = forwardRef<HTMLInputElement, SearchInputProps>(
  function SearchInput({ className, value, onClear, label, error, disabled, ...rest }, ref) {
    const hasValue = Boolean(value);
    const hasError = Boolean(error);

    return (
      <div className="flex flex-col gap-1.5">
        {label && (
          <label className={cn("text-sm font-medium", hasError ? "text-danger-400" : "text-slate-300")}>
            {rest.id && <span className="sr-only">{label}</span>}
            {label}
          </label>
        )}

        <div className="relative">
          {/* Search icon */}
          <span className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" aria-hidden="true">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <circle cx="11" cy="11" r="8" />
              <line x1="21" y1="21" x2="16.65" y2="16.65" />
            </svg>
          </span>

          <input
            ref={ref}
            type="search"
            value={value}
            disabled={disabled}
            aria-invalid={hasError}
            aria-describedby={error ? `${rest.id}-error` : undefined}
            className={cn(
              "w-full rounded-lg border bg-white/5 py-2 pl-9 pr-3 text-sm text-slate-100",
              "placeholder:text-slate-500 transition-colors duration-150",
              "focus:outline-none focus:ring-2",
              !hasError && "border-white/10 focus:border-brand-500/50 focus:ring-brand-500/20",
              hasError  && "border-danger-500/50 focus:border-danger-500/70 focus:ring-danger-500/20",
              hasValue && "pr-9",
              disabled && "cursor-not-allowed opacity-50",
              // Remove native search input chrome
              "[&::-webkit-search-cancel-button]:hidden",
              className,
            )}
            {...rest}
          />

          {/* Clear button */}
          {hasValue && onClear && !disabled && (
            <button
              type="button"
              aria-label="Clear search"
              onClick={onClear}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-200 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 rounded"
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" aria-hidden="true">
                <line x1="18" y1="6" x2="6" y2="18" />
                <line x1="6" y1="6" x2="18" y2="18" />
              </svg>
            </button>
          )}
        </div>

        {error && (
          <p id={`${rest.id}-error`} role="alert" className="text-xs text-danger-400">{error}</p>
        )}
      </div>
    );
  },
);
