/**
 * MultiSelect — checkbox-list dropdown for multiple selection.
 *
 * Keyboard: Arrow up/down navigates options, Enter/Space toggles,
 * Escape closes the dropdown.
 *
 * Usage:
 *   <MultiSelect
 *     label="Interests"
 *     options={[{ value: "food", label: "Food" }, …]}
 *     value={selected}
 *     onChange={setSelected}
 *     placeholder="Select interests…"
 *   />
 */

"use client";

import { useState, useRef, useEffect, useId } from "react";
import { cn } from "@/lib/utils/cn";

export interface MultiSelectOption {
  value: string;
  label: string;
}

export interface MultiSelectProps {
  label?: string;
  options: MultiSelectOption[];
  value: string[];
  onChange: (value: string[]) => void;
  placeholder?: string;
  error?: string;
  helperText?: string;
  disabled?: boolean;
  className?: string;
}

export function MultiSelect({
  label,
  options,
  value,
  onChange,
  placeholder = "Select options…",
  error,
  helperText,
  disabled = false,
  className,
}: MultiSelectProps) {
  const [open, setOpen] = useState(false);
  const [focusedIndex, setFocusedIndex] = useState(0);
  const id = useId();
  const containerRef = useRef<HTMLDivElement>(null);
  const hasError = Boolean(error);

  // Close on outside click
  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  function toggle(optValue: string) {
    onChange(
      value.includes(optValue)
        ? value.filter((v) => v !== optValue)
        : [...value, optValue],
    );
  }

  function handleKeyDown(e: React.KeyboardEvent) {
    if (!open) {
      if (e.key === "Enter" || e.key === " " || e.key === "ArrowDown") {
        e.preventDefault();
        setOpen(true);
      }
      return;
    }
    switch (e.key) {
      case "Escape":
        setOpen(false);
        break;
      case "ArrowDown":
        e.preventDefault();
        setFocusedIndex((i) => Math.min(i + 1, options.length - 1));
        break;
      case "ArrowUp":
        e.preventDefault();
        setFocusedIndex((i) => Math.max(i - 1, 0));
        break;
      case "Enter":
      case " ":
        e.preventDefault();
        if (options[focusedIndex]) toggle(options[focusedIndex].value);
        break;
    }
  }

  const selectedLabels = value
    .map((v) => options.find((o) => o.value === v)?.label)
    .filter(Boolean) as string[];

  return (
    <div className={cn("flex flex-col gap-1.5", className)} ref={containerRef}>
      {label && (
        <span
          id={`${id}-label`}
          className={cn("text-sm font-medium", hasError ? "text-danger-400" : "text-slate-300")}
        >
          {label}
        </span>
      )}

      {/* Selected chips */}
      {selectedLabels.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {selectedLabels.map((lbl, i) => (
            <span
              key={value[i]}
              className="inline-flex items-center gap-1 rounded-full border border-brand-500/40 bg-brand-600/15 px-2.5 py-0.5 text-xs font-medium text-brand-300"
            >
              {lbl}
              <button
                type="button"
                aria-label={`Remove ${lbl}`}
                onClick={() => toggle(value[i])}
                className="text-brand-400 hover:text-brand-200 transition-colors"
              >
                <svg width="10" height="10" viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" aria-hidden="true">
                  <line x1="2" y1="2" x2="10" y2="10" />
                  <line x1="10" y1="2" x2="2" y2="10" />
                </svg>
              </button>
            </span>
          ))}
        </div>
      )}

      {/* Trigger */}
      <div className="relative">
        <button
          type="button"
          id={`${id}-trigger`}
          aria-haspopup="listbox"
          aria-expanded={open}
          aria-labelledby={label ? `${id}-label ${id}-trigger` : undefined}
          disabled={disabled}
          onKeyDown={handleKeyDown}
          onClick={() => setOpen((o) => !o)}
          className={cn(
            "flex w-full items-center justify-between rounded-lg border bg-surface-900 px-3 py-2 text-sm",
            "transition-colors duration-150 focus:outline-none focus:ring-2",
            !hasError && "border-white/10 focus:border-brand-500/50 focus:ring-brand-500/20",
            hasError  && "border-danger-500/50 focus:ring-danger-500/20",
            value.length > 0 ? "text-slate-100" : "text-slate-500",
            disabled && "cursor-not-allowed opacity-50",
          )}
        >
          <span>{value.length === 0 ? placeholder : `${value.length} selected`}</span>
          <svg
            width="14" height="14" viewBox="0 0 24 24" fill="none"
            stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"
            className={cn("text-slate-400 transition-transform duration-150", open && "rotate-180")}
            aria-hidden="true"
          >
            <polyline points="6 9 12 15 18 9" />
          </svg>
        </button>

        {/* Dropdown */}
        {open && (
          <ul
            role="listbox"
            aria-multiselectable="true"
            aria-labelledby={label ? `${id}-label` : undefined}
            onKeyDown={handleKeyDown}
            className="absolute z-50 mt-1 w-full rounded-lg border border-white/10 bg-surface-900 py-1 shadow-elevation-3 focus:outline-none"
            tabIndex={-1}
          >
            {options.map((opt, idx) => {
              const isSelected = value.includes(opt.value);
              return (
                <li
                  key={opt.value}
                  role="option"
                  aria-selected={isSelected}
                  className={cn(
                    "flex cursor-pointer items-center gap-3 px-3 py-2 text-sm transition-colors",
                    idx === focusedIndex ? "bg-surface-700" : "hover:bg-surface-800",
                    isSelected ? "text-slate-100" : "text-slate-400",
                  )}
                  onMouseEnter={() => setFocusedIndex(idx)}
                  onClick={() => toggle(opt.value)}
                >
                  {/* Checkbox visual */}
                  <span
                    aria-hidden="true"
                    className={cn(
                      "flex h-4 w-4 items-center justify-center rounded border transition-colors",
                      isSelected ? "border-brand-500 bg-brand-600" : "border-white/20",
                    )}
                  >
                    {isSelected && (
                      <svg width="10" height="10" viewBox="0 0 12 12" fill="none" stroke="white" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                        <polyline points="2 6 5 9 10 3" />
                      </svg>
                    )}
                  </span>
                  {opt.label}
                </li>
              );
            })}
          </ul>
        )}
      </div>

      {error && <p role="alert" className="text-xs text-danger-400">{error}</p>}
      {helperText && !error && <p className="text-xs text-slate-500">{helperText}</p>}
    </div>
  );
}
