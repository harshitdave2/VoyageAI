/**
 * TagSelector — multi-chip tag picker for interests/preferences.
 *
 * Usage:
 *   const TAGS = ["Food", "History", "Nature", "Photography", "Nightlife"];
 *
 *   <TagSelector
 *     label="Interests"
 *     options={TAGS}
 *     value={selected}
 *     onChange={setSelected}
 *   />
 */

"use client";

import { cn } from "@/lib/utils/cn";
import { TravelStyleChip } from "./TravelStyleChip";

export interface TagSelectorOption {
  value: string;
  label: string;
  emoji?: string;
}

export interface TagSelectorProps {
  label?: string;
  options: (string | TagSelectorOption)[];
  value: string[];
  onChange: (value: string[]) => void;
  max?: number;
  error?: string;
  helperText?: string;
  className?: string;
}

export function TagSelector({
  label,
  options,
  value,
  onChange,
  max,
  error,
  helperText,
  className,
}: TagSelectorProps) {
  const hasError = Boolean(error);

  function toggle(optValue: string) {
    if (value.includes(optValue)) {
      onChange(value.filter((v) => v !== optValue));
    } else {
      if (max && value.length >= max) return;
      onChange([...value, optValue]);
    }
  }

  const normalizedOptions: TagSelectorOption[] = options.map((o) =>
    typeof o === "string" ? { value: o, label: o } : o,
  );

  return (
    <div className={cn("flex flex-col gap-2", className)}>
      {(label || max) && (
        <div className="flex items-center justify-between">
          {label && (
            <span className={cn("text-sm font-medium", hasError ? "text-danger-400" : "text-slate-300")}>
              {label}
            </span>
          )}
          {max && (
            <span className="text-xs text-slate-500">
              {value.length}/{max} selected
            </span>
          )}
        </div>
      )}

      <div className="flex flex-wrap gap-2" role="group" aria-label={label ?? "Tag selector"}>
        {normalizedOptions.map((opt) => {
          const isSelected = value.includes(opt.value);
          const atMax = !isSelected && Boolean(max) && value.length >= max!;
          return (
            <TravelStyleChip
              key={opt.value}
              label={opt.label}
              emoji={opt.emoji}
              selected={isSelected}
              disabled={atMax}
              onToggle={() => toggle(opt.value)}
            />
          );
        })}
      </div>

      {error && <p role="alert" className="text-xs text-danger-400">{error}</p>}
      {helperText && !error && <p className="text-xs text-slate-500">{helperText}</p>}
    </div>
  );
}
