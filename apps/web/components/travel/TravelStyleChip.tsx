/**
 * TravelStyleChip — selectable style tag chip.
 *
 * Usage:
 *   <TravelStyleChip label="Adventure" emoji="🏔️" selected={…} onToggle={…} />
 */

"use client";

import { cn } from "@/lib/utils/cn";

export interface TravelStyleChipProps {
  label: string;
  emoji?: string;
  selected?: boolean;
  onToggle?: (selected: boolean) => void;
  disabled?: boolean;
  size?: "sm" | "md";
  className?: string;
}

export function TravelStyleChip({
  label,
  emoji,
  selected = false,
  onToggle,
  disabled = false,
  size = "md",
  className,
}: TravelStyleChipProps) {
  return (
    <button
      type="button"
      role="checkbox"
      aria-checked={selected}
      aria-label={label}
      disabled={disabled}
      onClick={() => onToggle?.(!selected)}
      className={cn(
        "chip select-none transition-all duration-150",
        size === "sm" ? "px-2.5 py-1 text-xs" : "px-3.5 py-1.5 text-sm",
        selected
          ? "border-brand-500/60 bg-brand-600/20 text-brand-300 shadow-sm shadow-brand-500/10"
          : "border-white/10 bg-surface-800/60 text-slate-400 hover:border-white/20 hover:text-slate-200",
        disabled && "cursor-not-allowed opacity-40",
        className,
      )}
    >
      {emoji && <span aria-hidden="true">{emoji}</span>}
      {label}
    </button>
  );
}
