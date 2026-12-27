/**
 * WizardStep2Dates — Departure date, optional return date, and trip length.
 *
 * Logic:
 *   - When return_date is set: num_days is auto-computed and displayed read-only
 *   - When return_date is cleared: num_days becomes a Select (1–30)
 *   - departure_date must be today or future
 *   - return_date must be after departure_date
 */

"use client";

import { useState, useEffect } from "react";
import { Select } from "@/components/ui/Select";
import { useWizardStore, WIZARD_CONSTANTS } from "@/store";
import { cn } from "@/lib/utils/cn";
import type { WizardFieldErrors } from "@/hooks/useWizardSubmit";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function todayISO(): string {
  return new Date().toISOString().split("T")[0];
}

function computeNumDays(dep: string, ret: string): number {
  const d1 = new Date(dep);
  const d2 = new Date(ret);
  return Math.max(1, Math.round((d2.getTime() - d1.getTime()) / (1000 * 60 * 60 * 24)));
}

// ---------------------------------------------------------------------------
// Days options (1–30)
// ---------------------------------------------------------------------------

const DAY_OPTIONS = Array.from({ length: WIZARD_CONSTANTS.MAX_TRIP_DAYS }, (_, i) => ({
  value: String(i + 1),
  label: i === 0 ? "1 day" : `${i + 1} days`,
}));

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

interface WizardStep2DatesProps {
  fieldErrors?: WizardFieldErrors;
}

export function WizardStep2Dates({ fieldErrors = {} }: WizardStep2DatesProps) {
  const cities = [useWizardStore(s=>s.destination_city), ...useWizardStore(s=>s.additional_destinations)];
  const savedDays = useWizardStore(s=>s.stop_days);
  const setStopDays = useWizardStore(s=>s.setStopDays);
  const departure_date = useWizardStore((s) => s.departure_date);
  const return_date = useWizardStore((s) => s.return_date);
  const wizardNumDays = useWizardStore((s) => s.num_days);
  const setDates = useWizardStore((s) => s.setDates);
  const completeStep = useWizardStore((s) => s.completeStep);
  const nextStep = useWizardStore((s) => s.nextStep);
  const prevStep = useWizardStore((s) => s.prevStep);

  const [departure, setDeparture] = useState(departure_date ?? "");
  const [returnDate, setReturnDate] = useState(return_date ?? "");
  const [numDays, setNumDays] = useState<number>(wizardNumDays ?? 3);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [touched, setTouched] = useState({ departure: false, returnDate: false });

  // Sync from store on mount
  useEffect(() => {
    setDeparture(departure_date ?? "");
    setReturnDate(return_date ?? "");
    setNumDays(wizardNumDays ?? 3);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // Auto-compute num_days when both dates set
  useEffect(() => {
    if (departure && returnDate) {
      const computed = computeNumDays(departure, returnDate);
      setNumDays(computed);
    }
  }, [departure, returnDate]);

  function validate(dep: string, ret: string, days: number): Record<string, string> {
    const errs: Record<string, string> = {};
    const today = todayISO();
    if (!dep) {
      errs.departure_date = "Departure date is required";
    } else if (dep < today) {
      errs.departure_date = "Departure date cannot be in the past";
    }
    if (ret && dep && ret <= dep) {
      errs.return_date = "Return date must be after departure date";
    }
    if (!ret && (!days || days < 1 || days > WIZARD_CONSTANTS.MAX_TRIP_DAYS)) {
      errs.num_days = `Trip must be between 1 and ${WIZARD_CONSTANTS.MAX_TRIP_DAYS} days`;
    }
    if (days < cities.length) errs.num_days = "Allow at least one day per destination.";
    if (days > WIZARD_CONSTANTS.MAX_TRIP_DAYS) errs.num_days = "Shorten your trip to " + WIZARD_CONSTANTS.MAX_TRIP_DAYS + " days or less.";
    return errs;
  }

  function syncStore(dep: string, ret: string, days: number) {
    setDates({
      departure_date: dep || null,
      return_date: ret || null,
      num_days: days,
    });
  }

  function handleDepartureChange(v: string) {
    setDeparture(v);
    setTouched((t) => ({ ...t, departure: true }));
    const computedDays = returnDate ? computeNumDays(v, returnDate) : numDays;
    syncStore(v, returnDate, computedDays);
    setErrors(validate(v, returnDate, computedDays));
  }

  function handleReturnChange(v: string) {
    setReturnDate(v);
    setTouched((t) => ({ ...t, returnDate: true }));
    const computedDays = v && departure ? computeNumDays(departure, v) : numDays;
    if (v && departure) setNumDays(computedDays);
    syncStore(departure, v, computedDays);
    setErrors(validate(departure, v, computedDays));
  }

  function handleNumDaysChange(v: string) {
    const d = parseInt(v, 10);
    setNumDays(d);
    syncStore(departure, "", d);
    setErrors(validate(departure, "", d));
  }

  function clearReturn() {
    setReturnDate("");
    syncStore(departure, "", numDays);
  }

  function handleNext() {
    const computedDays = returnDate && departure ? computeNumDays(departure, returnDate) : numDays;
    const errs = validate(departure, returnDate, computedDays);
    setTouched({ departure: true, returnDate: true });
    setErrors(errs);
    if (Object.keys(errs).length > 0) return;
    syncStore(departure, returnDate, computedDays);
    setStopDays(cities.length>1 ? split : []);
    completeStep(1);
    nextStep();
  }

  const hasReturnDate = returnDate.length > 0;
  const computedDuration = departure && returnDate ? computeNumDays(departure, returnDate) : numDays;

  const split = savedDays.length === cities.length && savedDays.reduce((sum,n)=>sum+n,0)===computedDuration
    ? savedDays : cities.map((_,i)=>Math.floor(computedDuration/cities.length)+Number(i<computedDuration%cities.length));
  function move(i:number,change:number){
    const next = split.slice();
    const j = next.findIndex((d,k)=>k!==i && (change<0 || d>1));
    if(j<0 || next[i]+change<1) return;
    next[i]+=change;
    next[j]-=change;
    setStopDays(next);
  }
  return (
    <div className="flex flex-col gap-8">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-white">When are you travelling?</h2>
        <p className="mt-1.5 text-sm text-slate-400">
          Pick your dates or enter the trip duration.
        </p>
      </div>

      {/* Date fields */}
      <div className="grid gap-5 sm:grid-cols-2">
        {/* Departure */}
        <div className="flex flex-col gap-1.5">
          <label htmlFor="departure_date" className={cn("text-sm font-medium", (touched.departure && errors.departure_date) || fieldErrors.departure_date ? "text-danger-400" : "text-slate-300")}>
            Departure date
          </label>
          <input
            id="departure_date"
            type="date"
            min={todayISO()}
            value={departure}
            onChange={(e) => handleDepartureChange(e.target.value)}
            className={cn(
              "w-full rounded-lg border bg-surface-900 px-3 py-2 text-sm text-slate-100",
              "focus:outline-none focus:ring-2 transition-colors duration-150",
              ((touched.departure && errors.departure_date) || fieldErrors.departure_date)
                ? "border-danger-500/50 focus:ring-danger-500/20"
                : "border-white/10 focus:border-brand-500/50 focus:ring-brand-500/20"
            )}
          />
          {((touched.departure && errors.departure_date) || fieldErrors.departure_date) && (
            <p role="alert" className="text-xs text-danger-400">
              {errors.departure_date || fieldErrors.departure_date}
            </p>
          )}
        </div>

        {/* Return date */}
        <div className="flex flex-col gap-1.5">
          <div className="flex items-center justify-between">
            <label htmlFor="return_date" className={cn("text-sm font-medium", errors.return_date || fieldErrors.return_date ? "text-danger-400" : "text-slate-300")}>
              Return date
              <span className="ml-1 text-xs text-slate-500">(optional)</span>
            </label>
            {hasReturnDate && (
              <button type="button" onClick={clearReturn} className="text-xs text-slate-500 hover:text-slate-300 transition-colors">
                Clear
              </button>
            )}
          </div>
          <input
            id="return_date"
            type="date"
            min={departure || todayISO()}
            value={returnDate}
            onChange={(e) => handleReturnChange(e.target.value)}
            className={cn(
              "w-full rounded-lg border bg-surface-900 px-3 py-2 text-sm text-slate-100",
              "focus:outline-none focus:ring-2 transition-colors duration-150",
              (errors.return_date || fieldErrors.return_date)
                ? "border-danger-500/50 focus:ring-danger-500/20"
                : "border-white/10 focus:border-brand-500/50 focus:ring-brand-500/20"
            )}
          />
          {(errors.return_date || fieldErrors.return_date) && (
            <p role="alert" className="text-xs text-danger-400">
              {errors.return_date || fieldErrors.return_date}
            </p>
          )}
        </div>
      </div>

      {/* Duration — computed (with return_date) or manual select (without) */}
      {hasReturnDate ? (
        <div className="flex items-center gap-3 rounded-xl border border-brand-500/20 bg-brand-600/5 px-4 py-3">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="shrink-0 text-brand-400" aria-hidden="true">
            <rect x="3" y="4" width="18" height="18" rx="2" ry="2" />
            <line x1="16" y1="2" x2="16" y2="6" />
            <line x1="8" y1="2" x2="8" y2="6" />
            <line x1="3" y1="10" x2="21" y2="10" />
          </svg>
          <div>
            <p className="text-sm font-medium text-slate-200">
              {computedDuration} day{computedDuration === 1 ? "" : "s"}
            </p>
            <p className="text-xs text-slate-500">Computed from your selected dates</p>
          </div>
        </div>
      ) : (
        <Select
          id="num_days"
          label="Trip duration"
          helperText="How many days will you be travelling?"
          options={DAY_OPTIONS}
          value={String(numDays)}
          onChange={(e) => handleNumDaysChange(e.target.value)}
          error={errors.num_days || fieldErrors.num_days}
        />
      )}

      {hasReturnDate && errors.num_days && <p role="alert" className="text-amber-300">{errors.num_days}</p>}
      {cities.length>1 && computedDuration>=cities.length && <section className="allocation">
        <h3>Days at each stop</h3>
        <p>Travel time counts toward each stop. Move a day between cities or <button onClick={()=>setStopDays([])}>split evenly</button>.</p>
        {cities.map((city,i)=><div className="stop-count" key={i}><strong>{city}</strong>
        <button aria-label={"Remove a day from "+city} disabled={split[i]<=1} onClick={()=>move(i,-1)}>−</button>
        <span>{split[i]}d</span>
        <button aria-label={"Add a day to "+city} disabled={split[i]>=computedDuration-cities.length+1} onClick={()=>move(i,1)}>+</button></div>)}
      </section>}
      {/* Navigation */}
      <div className="flex items-center justify-between">
        <button
          id="wizard-step2-back"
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
          id="wizard-step2-next"
          type="button"
          onClick={handleNext}
          className="btn btn-primary"
        >
          Continue — Travelers
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M5 12h14M12 5l7 7-7 7" />
          </svg>
        </button>
      </div>
    </div>
  );
}
