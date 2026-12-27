/**
 * WizardStep3Travelers — Number of travelers and accommodation style.
 *
 * Fields:
 *   - num_travelers: 1–12 (Select)
 *   - accommodation_style: RadioGroup with 5 options
 */

"use client";

import { useState, useEffect } from "react";
import { Select } from "@/components/ui/Select";
import { RadioGroup } from "@/components/ui/RadioGroup";
import { useWizardStore, WIZARD_CONSTANTS } from "@/store";
import type { WizardFieldErrors } from "@/hooks/useWizardSubmit";

// ---------------------------------------------------------------------------
// Config
// ---------------------------------------------------------------------------

const TRAVELER_OPTIONS = Array.from(
  { length: WIZARD_CONSTANTS.MAX_TRAVELERS },
  (_, i) => ({
    value: String(i + 1),
    label: i === 0 ? "Just me (solo)" : i === 1 ? "2 travelers" : `${i + 1} travelers`,
  })
);

const ACCOMMODATION_OPTIONS = [
  {
    value: "hostel",
    label: "🛏️ Hostel",
    description: "Dormitory / backpacker — budget-friendly, social vibe",
  },
  {
    value: "budget",
    label: "🏠 Budget",
    description: "1–2 star hotel or guesthouse — clean and affordable",
  },
  {
    value: "mid_range",
    label: "🏨 Mid-Range",
    description: "3-star hotel — comfortable, good value for money",
  },
  {
    value: "boutique",
    label: "🏰 Boutique",
    description: "Design or heritage property — unique, curated stays",
  },
  {
    value: "luxury",
    label: "⭐ Luxury",
    description: "4–5 star hotel or resort — premium amenities",
  },
];

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

interface WizardStep3TravelersProps {
  fieldErrors?: WizardFieldErrors;
}

export function WizardStep3Travelers({ fieldErrors = {} }: WizardStep3TravelersProps) {
  const storeNumTravelers = useWizardStore((s) => s.num_travelers);
  const storeStyle = useWizardStore((s) => s.preferences.accommodation_style);
  const setTravelersStore = useWizardStore((s) => s.setTravelers);
  const setAccommodationStyle = useWizardStore((s) => s.setAccommodationStyle);
  const completeStep = useWizardStore((s) => s.completeStep);
  const nextStep = useWizardStore((s) => s.nextStep);
  const prevStep = useWizardStore((s) => s.prevStep);

  const [numTravelers, setNumTravelers] = useState(storeNumTravelers);
  const [style, setStyle] = useState(storeStyle);

  // Sync from store on mount
  useEffect(() => {
    setNumTravelers(storeNumTravelers);
    setStyle(storeStyle);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  function handleTravelersChange(v: string) {
    const n = parseInt(v, 10);
    setNumTravelers(n);
    setTravelersStore(n);
  }

  function handleStyleChange(v: string) {
    setStyle(v);
    setAccommodationStyle(v);
  }

  function handleNext() {
    setTravelersStore(numTravelers);
    setAccommodationStyle(style);
    completeStep(2);
    nextStep();
  }

  return (
    <div className="flex flex-col gap-8">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-white">Who&apos;s coming along?</h2>
        <p className="mt-1.5 text-sm text-slate-400">
          Tell us your group size and preferred accommodation level.
        </p>
      </div>

      {/* Traveler count */}
      <div className="max-w-xs">
        <Select
          id="num_travelers"
          label="Number of travelers"
          options={TRAVELER_OPTIONS}
          value={String(numTravelers)}
          onChange={(e) => handleTravelersChange(e.target.value)}
          error={fieldErrors.num_travelers}
        />
      </div>

      {/* Traveler count visual */}
      <div className="flex gap-2">
        {Array.from({ length: Math.min(numTravelers, 12) }, (_, i) => (
          <div
            key={i}
            className="flex h-9 w-9 items-center justify-center rounded-full border border-brand-500/30 bg-brand-600/10 text-sm text-brand-300 transition-all duration-200"
            aria-hidden="true"
          >
            {["🧑", "👩", "👨", "🧒", "👧", "🧓", "👴", "👵", "🧔", "🧕", "🙎", "🙍"][i] ?? "👤"}
          </div>
        ))}
        {numTravelers > 12 && (
          <div className="flex h-9 items-center px-2 text-xs text-slate-500">
            +{numTravelers - 12}
          </div>
        )}
      </div>

      {/* Accommodation style */}
      <RadioGroup
        name="accommodation_style"
        label="Accommodation style"
        value={style}
        onChange={handleStyleChange}
        options={ACCOMMODATION_OPTIONS}
        orientation="vertical"
        error={fieldErrors["preferences.accommodation_style"]}
      />

      {/* Navigation */}
      <div className="flex items-center justify-between">
        <button
          id="wizard-step3-back"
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
          id="wizard-step3-next"
          type="button"
          onClick={handleNext}
          className="btn btn-primary"
        >
          Continue — Budget
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M5 12h14M12 5l7 7-7 7" />
          </svg>
        </button>
      </div>
    </div>
  );
}
