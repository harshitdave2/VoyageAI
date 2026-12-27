/**
 * WizardStep4Budget — Total trip budget with live feasibility floor.
 *
 * Wraps BudgetSelector and shows the minimum required budget
 * computed from num_days × num_travelers × ₹500/person/day.
 */

"use client";

import { useState, useEffect } from "react";
import { BudgetSelector } from "@/components/travel/BudgetSelector";
import { useWizardStore, WIZARD_CONSTANTS } from "@/store";
import type { WizardFieldErrors } from "@/hooks/useWizardSubmit";

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

interface WizardStep4BudgetProps {
  fieldErrors?: WizardFieldErrors;
}

export function WizardStep4Budget({ fieldErrors = {} }: WizardStep4BudgetProps) {
  const storeBudget = useWizardStore((s) => s.total_budget);
  const num_days = useWizardStore((s) => s.num_days);
  const num_travelers = useWizardStore((s) => s.num_travelers);
  const setBudgetStore = useWizardStore((s) => s.setBudget);
  const completeStep = useWizardStore((s) => s.completeStep);
  const nextStep = useWizardStore((s) => s.nextStep);
  const prevStep = useWizardStore((s) => s.prevStep);

  const [budget, setBudget] = useState(storeBudget);

  // Sync from store on mount
  useEffect(() => {
    setBudget(storeBudget);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  function handleBudgetChange(val: number) {
    setBudget(val);
    setBudgetStore(val);
  }

  // Live minimum floor
  const minBudget = num_days ? WIZARD_CONSTANTS.MIN_DAILY_BUDGET_PER_PERSON * num_days * num_travelers : null;
  const storeBudgetError = minBudget && budget < minBudget 
    ? `Minimum budget for ${num_days} day${num_days === 1 ? "" : "s"} × ${num_travelers} traveler${num_travelers === 1 ? "" : "s"} is ₹${minBudget.toLocaleString("en-IN")}`
    : null;

  const budgetError =
    storeBudgetError ||
    fieldErrors.total_budget ||
    (budget < WIZARD_CONSTANTS.MIN_DAILY_BUDGET_PER_PERSON ? "Budget must be at least ₹500" : "");

  function handleNext() {
    setBudgetStore(budget);
    if (budgetError) return; // block if below minimum
    completeStep(3);
    nextStep();
  }

  // Compute budget allocation preview
  const perDay = num_days ? Math.round(budget / num_days) : null;
  const perPerson = num_travelers > 1 && perDay
    ? Math.round(perDay / num_travelers)
    : null;

  return (
    <div className="flex flex-col gap-8">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-white">What&apos;s your total budget?</h2>
        <p className="mt-1.5 text-sm text-slate-400">
          All-inclusive budget in Indian Rupees — accommodation, transport, food, and activities.
        </p>
      </div>

      {/* Minimum floor info */}
      {minBudget && (
        <div className={`flex items-start gap-3 rounded-xl border px-4 py-3 ${
          budget >= minBudget
            ? "border-emerald-500/20 bg-emerald-600/5"
            : "border-amber-500/20 bg-amber-600/5"
        }`}>
          <span aria-hidden="true" className="mt-0.5 text-lg">
            {budget >= minBudget ? "✅" : "⚠️"}
          </span>
          <div>
            <p className={`text-sm font-medium ${budget >= minBudget ? "text-emerald-300" : "text-amber-300"}`}>
              {budget >= minBudget
                ? "Budget looks good!"
                : `Minimum budget not met`}
            </p>
            <p className="mt-0.5 text-xs text-slate-500">
              Minimum for {num_days ?? 1} day{num_days === 1 ? "" : "s"} × {num_travelers} traveler{num_travelers === 1 ? "" : "s"}:{" "}
              <strong className="text-slate-400">₹{minBudget.toLocaleString("en-IN")}</strong>
              {" "}(₹{WIZARD_CONSTANTS.MIN_DAILY_BUDGET_PER_PERSON}/person/day minimum)
            </p>
          </div>
        </div>
      )}

      {/* Budget selector */}
      <BudgetSelector
        value={budget}
        onChange={handleBudgetChange}
        min={WIZARD_CONSTANTS.MIN_DAILY_BUDGET_PER_PERSON * (num_days ?? 1) * num_travelers}
        max={WIZARD_CONSTANTS.MAX_TOTAL_BUDGET}
        label="Total trip budget (INR)"
        error={budgetError || ""}
      />

      {/* Budget breakdown preview */}
      {perDay && !budgetError && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {[
            { label: "Transport", pct: 30 },
            { label: "Hotels", pct: 35 },
            { label: "Food", pct: 20 },
            { label: "Activities", pct: 10 },
          ].map(({ label, pct }) => (
            <div key={label} className="rounded-lg border border-white/5 bg-surface-800/50 px-3 py-3 text-center">
              <p className="text-xs text-slate-500">{label}</p>
              <p className="mt-1 text-sm font-semibold text-slate-200">
                ₹{Math.round(budget * pct / 100).toLocaleString("en-IN")}
              </p>
              <p className="text-xs text-slate-600">{pct}%</p>
            </div>
          ))}
        </div>
      )}

      {perDay && (
        <div className="flex flex-wrap gap-4 text-sm text-slate-500">
          <span>
            ≈ <strong className="text-slate-300">₹{perDay.toLocaleString("en-IN")}</strong> per day
          </span>
          {perPerson && (
            <span>
              ≈ <strong className="text-slate-300">₹{perPerson.toLocaleString("en-IN")}</strong> per person per day
            </span>
          )}
        </div>
      )}

      {/* Navigation */}
      <div className="flex items-center justify-between">
        <button
          id="wizard-step4-back"
          type="button"
          onClick={prevStep}
          className="btn btn-ghost gap-1.5"
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M19 12H5M12 19l-7-7 7-7" />
          </svg>
          Back
        </button>
        <button
          id="wizard-step4-next"
          type="button"
          onClick={handleNext}
          disabled={Boolean(budgetError)}
          className="btn btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
        >
          Continue — Preferences
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M5 12h14M12 5l7 7-7 7" />
          </svg>
        </button>
      </div>
    </div>
  );
}
