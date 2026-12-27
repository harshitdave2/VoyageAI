/**
 * RadioGroup — accessible group of radio buttons.
 *
 * Usage:
 *   <RadioGroup
 *     label="Trip type"
 *     name="tripType"
 *     value={type}
 *     onChange={setType}
 *     options={[
 *       { value: "solo",  label: "Solo", description: "Just me" },
 *       { value: "group", label: "Group" },
 *     ]}
 *   />
 */

"use client";

import { cn } from "@/lib/utils/cn";

export interface RadioOption {
  value: string;
  label: string;
  description?: string;
  disabled?: boolean;
}

export interface RadioGroupProps {
  name: string;
  label?: string;
  options: RadioOption[];
  value?: string;
  onChange?: (value: string) => void;
  error?: string;
  helperText?: string;
  /** "vertical" (default) or "horizontal" */
  orientation?: "vertical" | "horizontal";
  className?: string;
}

export function RadioGroup({
  name,
  label,
  options,
  value,
  onChange,
  error,
  helperText,
  orientation = "vertical",
  className,
}: RadioGroupProps) {
  return (
    <fieldset className={cn("border-none p-0 m-0", className)}>
      {label && (
        <legend className={cn("mb-3 text-sm font-medium", error ? "text-danger-400" : "text-slate-300")}>
          {label}
        </legend>
      )}

      <div
        role="radiogroup"
        className={cn(
          "flex gap-3",
          orientation === "vertical" ? "flex-col" : "flex-row flex-wrap",
        )}
      >
        {options.map((opt) => {
          const isChecked = value === opt.value;
          return (
            <label
              key={opt.value}
              className={cn(
                "flex items-start gap-3 rounded-lg border p-3 cursor-pointer transition-colors duration-150",
                isChecked
                  ? "border-brand-500/50 bg-brand-600/10"
                  : "border-white/10 hover:border-white/20 hover:bg-white/5",
                opt.disabled && "cursor-not-allowed opacity-40",
              )}
            >
              {/* Hidden native radio */}
              <input
                type="radio"
                name={name}
                value={opt.value}
                checked={isChecked}
                disabled={opt.disabled}
                onChange={() => onChange?.(opt.value)}
                className="sr-only"
              />

              {/* Custom radio visual */}
              <span
                aria-hidden="true"
                className={cn(
                  "mt-0.5 h-4 w-4 shrink-0 rounded-full border-2 transition-colors duration-150 flex items-center justify-center",
                  isChecked ? "border-brand-400" : "border-white/30",
                )}
              >
                {isChecked && (
                  <span className="h-1.5 w-1.5 rounded-full bg-brand-400" />
                )}
              </span>

              <span className="min-w-0">
                <span className={cn("block text-sm font-medium", isChecked ? "text-slate-100" : "text-slate-300")}>
                  {opt.label}
                </span>
                {opt.description && (
                  <span className="mt-0.5 block text-xs text-slate-500">{opt.description}</span>
                )}
              </span>
            </label>
          );
        })}
      </div>

      {error && <p role="alert" className="mt-2 text-xs text-danger-400">{error}</p>}
      {helperText && !error && <p className="mt-2 text-xs text-slate-500">{helperText}</p>}
    </fieldset>
  );
}
