/**
 * Stepper — linear step progress indicator.
 *
 * States per step: "pending" | "active" | "complete" | "error" | "processing"
 *
 * Usage:
 *   <Stepper
 *     steps={[
 *       { id: "dest",   label: "Destination", state: "complete" },
 *       { id: "dates",  label: "Dates",       state: "active" },
 *       { id: "budget", label: "Budget",      state: "pending" },
 *     ]}
 *   />
 */

import { cn } from "@/lib/utils/cn";

export type StepState = "pending" | "active" | "complete" | "error" | "processing";

export interface Step {
  id: string;
  label: string;
  state: StepState;
  description?: string;
}

export interface StepperProps {
  steps: Step[];
  /** "horizontal" (default) or "vertical" */
  orientation?: "horizontal" | "vertical";
  className?: string;
}

// ---------------------------------------------------------------------------
// Icons
// ---------------------------------------------------------------------------

function CheckIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <polyline points="20 6 9 17 4 12" />
    </svg>
  );
}

function XIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" aria-hidden="true">
      <line x1="18" y1="6" x2="6" y2="18" /><line x1="6" y1="6" x2="18" y2="18" />
    </svg>
  );
}

function SpinnerRingIcon() {
  return (
    <svg className="animate-spin" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" aria-hidden="true">
      <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83" />
    </svg>
  );
}

// ---------------------------------------------------------------------------
// Step circle visual config
// ---------------------------------------------------------------------------

const circleConfig: Record<StepState, { bg: string; text: string; ring: string }> = {
  pending:    { bg: "bg-surface-800",   text: "text-slate-500",  ring: "ring-2 ring-surface-700" },
  active:     { bg: "bg-brand-600",     text: "text-white",      ring: "ring-2 ring-brand-400 ring-offset-2 ring-offset-surface-950" },
  complete:   { bg: "bg-success-600",   text: "text-white",      ring: "" },
  error:      { bg: "bg-danger-600",    text: "text-white",      ring: "ring-2 ring-danger-400 ring-offset-2 ring-offset-surface-950" },
  processing: { bg: "bg-brand-600",     text: "text-white",      ring: "ring-2 ring-brand-400/50 ring-offset-2 ring-offset-surface-950" },
};

const connectorConfig: Record<StepState, string> = {
  pending:    "bg-surface-700",
  active:     "bg-surface-700",
  complete:   "bg-success-500",
  error:      "bg-danger-500",
  processing: "bg-brand-500",
};

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export function Stepper({ steps, orientation = "horizontal", className }: StepperProps) {
  if (orientation === "vertical") {
    return (
      <ol aria-label="Progress steps" className={cn("flex flex-col gap-0", className)}>
        {steps.map((step, i) => {
          const cfg = circleConfig[step.state];
          const isLast = i === steps.length - 1;
          return (
            <li key={step.id} className="flex gap-4">
              {/* Circle + connector column */}
              <div className="flex flex-col items-center">
                <div className={cn("flex h-8 w-8 shrink-0 items-center justify-center rounded-full transition-all duration-200", cfg.bg, cfg.text, cfg.ring)}>
                  {step.state === "complete"   && <CheckIcon />}
                  {step.state === "error"      && <XIcon />}
                  {step.state === "processing" && <SpinnerRingIcon />}
                  {(step.state === "pending" || step.state === "active") && (
                    <span className="text-xs font-bold">{i + 1}</span>
                  )}
                </div>
                {!isLast && (
                  <div className={cn("mt-1 w-0.5 flex-1 min-h-[24px] rounded-full transition-colors duration-300", connectorConfig[step.state])} />
                )}
              </div>
              {/* Label column */}
              <div className="pb-6 pt-1 min-w-0">
                <p className={cn("text-sm font-medium", step.state === "active" || step.state === "processing" ? "text-slate-100" : step.state === "complete" ? "text-success-400" : step.state === "error" ? "text-danger-400" : "text-slate-500")}>
                  {step.label}
                </p>
                {step.description && (
                  <p className="mt-0.5 text-xs text-slate-500">{step.description}</p>
                )}
              </div>
            </li>
          );
        })}
      </ol>
    );
  }

  // Horizontal
  return (
    <ol aria-label="Progress steps" className={cn("flex items-center gap-0", className)}>
      {steps.map((step, i) => {
        const cfg = circleConfig[step.state];
        const isLast = i === steps.length - 1;
        return (
          <li key={step.id} className={cn("flex items-center", !isLast && "flex-1")}>
            {/* Step */}
            <div className="flex flex-col items-center gap-1.5">
              <div className={cn("flex h-8 w-8 shrink-0 items-center justify-center rounded-full transition-all duration-200", cfg.bg, cfg.text, cfg.ring)}>
                {step.state === "complete"   && <CheckIcon />}
                {step.state === "error"      && <XIcon />}
                {step.state === "processing" && <SpinnerRingIcon />}
                {(step.state === "pending" || step.state === "active") && (
                  <span className="text-xs font-bold">{i + 1}</span>
                )}
              </div>
              <span className={cn("hidden text-xs font-medium sm:block whitespace-nowrap",
                step.state === "active" || step.state === "processing" ? "text-slate-200" :
                step.state === "complete" ? "text-success-400" :
                step.state === "error" ? "text-danger-400" : "text-slate-500"
              )}>
                {step.label}
              </span>
            </div>

            {/* Connector line */}
            {!isLast && (
              <div className={cn("mx-2 h-0.5 flex-1 rounded-full transition-colors duration-300", connectorConfig[step.state])} />
            )}
          </li>
        );
      })}
    </ol>
  );
}
