/**
 * WizardStep1Route — Origin and destination city inputs.
 *
 * Validates:
 *   - Both fields required (min 2 chars)
 *   - Origin ≠ Destination (case-insensitive)
 *
 * On valid "Next": calls wizard.completeStep(0) + wizard.nextStep()
 */

"use client";

import { useState, useEffect } from "react";
import { Input } from "@/components/common/Input";
import { useWizardStore } from "@/store";
import type { WizardFieldErrors } from "@/hooks/useWizardSubmit";

// ---------------------------------------------------------------------------
// Props
// ---------------------------------------------------------------------------

interface WizardStep1RouteProps {
  /** External field errors from submit attempt (422 from server). */
  fieldErrors?: WizardFieldErrors;
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export function WizardStep1Route({ fieldErrors = {} }: WizardStep1RouteProps) {
  const origin_city = useWizardStore((s) => s.origin_city);
  const destination_city = useWizardStore((s) => s.destination_city);
  const setRoute = useWizardStore((s) => s.setRoute);
  const completeStep = useWizardStore((s) => s.completeStep);
  const nextStep = useWizardStore((s) => s.nextStep);

  const [origin, setOrigin] = useState(origin_city);
  const [destination, setDestination] = useState(destination_city);
  const [touched, setTouched] = useState({ origin: false, destination: false });
  const [localErrors, setLocalErrors] = useState<Record<string, string>>({});

  // Sync from store on mount (draft restore)
  useEffect(() => {
    setOrigin(origin_city);
    setDestination(destination_city);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  function validate(o: string, d: string): Record<string, string> {
    const errors: Record<string, string> = {};
    if (!o.trim() || o.trim().length < 2) errors.origin = "Origin city is required (min 2 characters)";
    if (!d.trim() || d.trim().length < 2) errors.destination = "Destination city is required (min 2 characters)";
    if (o.trim() && d.trim() && o.trim().toLowerCase() === d.trim().toLowerCase()) {
      errors.destination = "Origin and destination cannot be the same city";
    }
    return errors;
  }

  function handleBlurOrigin() {
    setTouched((t) => ({ ...t, origin: true }));
    const errs = validate(origin, destination);
    setLocalErrors(errs);
    setRoute(origin, destination);
  }

  function handleBlurDestination() {
    setTouched((t) => ({ ...t, destination: true }));
    const errs = validate(origin, destination);
    setLocalErrors(errs);
    setRoute(origin, destination);
  }

  function handleNext() {
    const all = { origin: true, destination: true };
    setTouched(all);
    const errs = validate(origin, destination);
    setLocalErrors(errs);
    if (Object.keys(errs).length > 0) return;
    setRoute(origin, destination);
    completeStep(0);
    nextStep();
  }

  const originError =
    (touched.origin && localErrors.origin) || fieldErrors.origin_city || "";
  const destinationError =
    (touched.destination && localErrors.destination) || fieldErrors.destination_city || "";

  return (
    <div className="flex flex-col gap-8">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-white">Where are you going?</h2>
        <p className="mt-1.5 text-sm text-slate-400">
          Enter your departure city and your dream destination.
        </p>
      </div>

      {/* Fields */}
      <div className="flex flex-col gap-5">
        {/* Origin */}
        <div className="relative">
          <div className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 mt-3" aria-hidden="true">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <circle cx="12" cy="12" r="3" />
              <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83" />
            </svg>
          </div>
          <Input
            id="origin_city"
            label="From"
            placeholder="e.g. Mumbai"
            value={origin}
            onChange={(e) => setOrigin(e.target.value)}
            onBlur={handleBlurOrigin}
            error={originError}
            autoComplete="off"
            className="pl-10"
          />
        </div>

        {/* Arrow connector */}
        <div className="flex items-center gap-3 px-2">
          <div className="h-px flex-1 bg-white/10" />
          <span className="text-slate-500" aria-hidden="true">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 5v14M19 12l-7 7-7-7" />
            </svg>
          </span>
          <div className="h-px flex-1 bg-white/10" />
        </div>

        {/* Destination */}
        <div className="relative">
          <div className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-brand-400 mt-3" aria-hidden="true">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
              <path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z" />
            </svg>
          </div>
          <Input
            id="destination_city"
            label="To"
            placeholder="e.g. Goa"
            value={destination}
            onChange={(e) => setDestination(e.target.value)}
            onBlur={handleBlurDestination}
            error={destinationError}
            autoComplete="off"
            className="pl-10"
          />
        </div>
      </div>

      {/* Popular destinations hint */}
      <div>
        <p className="mb-2 text-xs font-medium uppercase tracking-wider text-slate-600">
          Popular destinations
        </p>
        <div className="flex flex-wrap gap-2">
          {["Goa", "Manali", "Jaipur", "Udaipur", "Ooty", "Munnar", "Darjeeling"].map((city) => (
            <button
              key={city}
              type="button"
              onClick={() => {
                setDestination(city);
                setRoute(origin, city);
              }}
              className="rounded-full border border-white/10 bg-surface-800 px-3 py-1 text-xs text-slate-400 hover:border-white/20 hover:text-slate-200 transition-colors"
            >
              {city}
            </button>
          ))}
        </div>
      </div>

      {/* Next */}
      <div className="flex justify-end">
        <button
          id="wizard-step1-next"
          type="button"
          onClick={handleNext}
          className="btn btn-primary"
        >
          Continue — Dates
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M5 12h14M12 5l7 7-7 7" />
          </svg>
        </button>
      </div>
    </div>
  );
}
