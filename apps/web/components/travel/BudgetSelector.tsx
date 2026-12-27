/**
 * BudgetSelector — INR budget input with presets + slider + manual entry.
 *
 * Usage:
 *   <BudgetSelector value={budget} onChange={setBudget} />
 */

"use client";

import { useState, useId } from "react";
import { cn } from "@/lib/utils/cn";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function formatINR(value: number): string {
  if (value >= 100000) return `₹${(value / 100000).toFixed(value % 100000 === 0 ? 0 : 1)}L`;
  if (value >= 1000)   return `₹${(value / 1000).toFixed(value % 1000 === 0 ? 0 : 1)}K`;
  return `₹${value}`;
}

function formatFull(value: number): string {
  return `₹${value.toLocaleString("en-IN")}`;
}

// ---------------------------------------------------------------------------
// Config
// ---------------------------------------------------------------------------

const PRESETS = [
  { label: "₹10K",   value: 10000 },
  { label: "₹25K",   value: 25000 },
  { label: "₹50K",   value: 50000 },
  { label: "₹1L",    value: 100000 },
  { label: "Custom", value: -1 },
];

const MIN    = 2000;
const MAX    = 500000;
const STEP   = 1000;

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export interface BudgetSelectorProps {
  value: number;
  onChange: (value: number) => void;
  min?: number;
  max?: number;
  label?: string;
  helperText?: string;
  error?: string;
  className?: string;
}

export function BudgetSelector({
  value,
  onChange,
  min = MIN,
  max = MAX,
  label = "Total budget",
  helperText,
  error,
  className,
}: BudgetSelectorProps) {
  const id = useId();
  const hasError = Boolean(error);

  // Determine if current value matches a preset
  const activePreset = PRESETS.find((p) => p.value === value)?.label ?? "Custom";
  const isCustom = activePreset === "Custom";

  const [showManual, setShowManual] = useState(false);
  const [manualInput, setManualInput] = useState(String(value));

  function handlePreset(preset: typeof PRESETS[number]) {
    if (preset.value === -1) {
      setShowManual(true);
    } else {
      setShowManual(false);
      onChange(preset.value);
    }
  }

  function handleSlider(e: React.ChangeEvent<HTMLInputElement>) {
    onChange(Number(e.target.value));
    setManualInput(e.target.value);
  }

  function handleManualBlur() {
    const parsed = parseInt(manualInput.replace(/[^0-9]/g, ""), 10);
    if (!isNaN(parsed)) {
      const clamped = Math.max(min, Math.min(max, parsed));
      onChange(clamped);
      setManualInput(String(clamped));
    } else {
      setManualInput(String(value));
    }
  }

  const pct = ((value - min) / (max - min)) * 100;

  return (
    <div className={cn("flex flex-col gap-4", className)}>
      {/* Label + current value */}
      <div className="flex items-center justify-between">
        <label htmlFor={`${id}-slider`} className={cn("text-sm font-medium", hasError ? "text-danger-400" : "text-slate-300")}>
          {label}
        </label>
        <span className="rounded-lg border border-brand-500/30 bg-brand-600/10 px-3 py-1 text-sm font-bold text-brand-300">
          {formatFull(value)}
        </span>
      </div>

      {/* Preset buttons */}
      <div className="flex flex-wrap gap-2">
        {PRESETS.map((preset) => {
          const isActive = preset.value === -1 ? isCustom : value === preset.value;
          return (
            <button
              key={preset.label}
              type="button"
              onClick={() => handlePreset(preset)}
              className={cn(
                "rounded-lg border px-3 py-1.5 text-xs font-medium transition-all duration-150",
                isActive
                  ? "border-brand-500/50 bg-brand-600/20 text-brand-300"
                  : "border-white/10 bg-surface-800 text-slate-400 hover:border-white/20 hover:text-slate-200",
              )}
            >
              {preset.label}
            </button>
          );
        })}
      </div>

      {/* Slider */}
      <div className="relative pt-1">
        <input
          id={`${id}-slider`}
          type="range"
          min={min}
          max={max}
          step={STEP}
          value={value}
          onChange={handleSlider}
          aria-label={`Budget slider: ${formatFull(value)}`}
          className="h-1.5 w-full cursor-pointer appearance-none rounded-full bg-surface-700 accent-brand-500"
          style={{
            background: `linear-gradient(to right, rgb(99 102 241) ${pct}%, rgb(51 65 85) ${pct}%)`,
          }}
        />
        <div className="mt-1.5 flex justify-between text-xs text-slate-600">
          <span>{formatINR(min)}</span>
          <span>{formatINR(max)}</span>
        </div>
      </div>

      {/* Manual entry (shown when Custom is selected) */}
      {(showManual || isCustom) && (
        <div className="flex flex-col gap-1.5">
          <label htmlFor={`${id}-manual`} className="text-xs text-slate-400">
            Enter exact amount (₹)
          </label>
          <input
            id={`${id}-manual`}
            type="text"
            inputMode="numeric"
            value={manualInput}
            onChange={(e) => setManualInput(e.target.value)}
            onBlur={handleManualBlur}
            placeholder="e.g. 35000"
            className={cn(
              "w-full rounded-lg border bg-white/5 px-3 py-2 text-sm text-slate-100",
              "placeholder:text-slate-500 transition-colors duration-150",
              "focus:outline-none focus:ring-2",
              !hasError && "border-white/10 focus:border-brand-500/50 focus:ring-brand-500/20",
              hasError  && "border-danger-500/50 focus:ring-danger-500/20",
            )}
          />
        </div>
      )}

      {error && <p role="alert" className="text-xs text-danger-400">{error}</p>}
      {helperText && !error && <p className="text-xs text-slate-500">{helperText}</p>}
    </div>
  );
}
