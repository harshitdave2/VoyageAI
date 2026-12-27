/**
 * WizardStep5Preferences — Travel preferences collection.
 *
 * Fields:
 *   - transport_modes: TravelStyleChip multi-select (at least 1 required)
 *   - interests: TagSelector (optional)
 *   - dietary: MultiSelect with conflict detection
 *   - pace: RadioGroup (relaxed / moderate / packed)
 *   - preferred_seat_class: Select (optional)
 *   - mobility_notes: Textarea (optional, max 500 chars)
 */

"use client";

import { useState, useEffect } from "react";
import { TravelStyleChip } from "@/components/travel/TravelStyleChip";
import { TagSelector } from "@/components/travel/TagSelector";
import { MultiSelect } from "@/components/ui/MultiSelect";
import { RadioGroup } from "@/components/ui/RadioGroup";
import { Select } from "@/components/ui/Select";
import { Textarea } from "@/components/common/Textarea";
import { useWizardStore } from "@/store";
import type { WizardFieldErrors } from "@/hooks/useWizardSubmit";

// ---------------------------------------------------------------------------
// Config — mirrors backend enums exactly
// ---------------------------------------------------------------------------

const TRANSPORT_MODES = [
  { value: "train",  label: "Train",  emoji: "🚂" },
  { value: "flight", label: "Flight", emoji: "✈️" },
  { value: "bus",    label: "Bus",    emoji: "🚌" },
  { value: "car",    label: "Car",    emoji: "🚗" },
  { value: "metro",  label: "Metro",  emoji: "🚇" },
  { value: "auto",   label: "Auto",   emoji: "🛺" },
  { value: "walk",   label: "Walk",   emoji: "🚶" },
];

const INTERESTS = [
  { value: "photography",  label: "Photography",  emoji: "📸" },
  { value: "heritage",     label: "Heritage",     emoji: "🏛️" },
  { value: "adventure",    label: "Adventure",    emoji: "🧗" },
  { value: "food",         label: "Food",         emoji: "🍜" },
  { value: "nature",       label: "Nature",       emoji: "🌿" },
  { value: "spirituality", label: "Spirituality", emoji: "🕌" },
  { value: "shopping",     label: "Shopping",     emoji: "🛍️" },
  { value: "art",          label: "Art",          emoji: "🎨" },
  { value: "wildlife",     label: "Wildlife",     emoji: "🦁" },
  { value: "beach",        label: "Beach",        emoji: "🏖️" },
  { value: "nightlife",    label: "Nightlife",    emoji: "🌃" },
];

const DIETARY_OPTIONS = [
  { value: "vegetarian",    label: "Vegetarian" },
  { value: "vegan",         label: "Vegan" },
  { value: "jain",          label: "Jain" },
  { value: "halal",         label: "Halal" },
  { value: "non_vegetarian",label: "Non-Vegetarian" },
  { value: "gluten_free",   label: "Gluten-Free" },
  { value: "dairy_free",    label: "Dairy-Free" },
];

const PACE_OPTIONS = [
  {
    value: "relaxed",
    label: "😌 Relaxed",
    description: "2–3 activities per day, long breaks, no rushing",
  },
  {
    value: "moderate",
    label: "🚶 Moderate",
    description: "3–5 activities, balanced exploration (recommended)",
  },
  {
    value: "packed",
    label: "⚡ Packed",
    description: "5+ activities, early starts, maximise sightseeing",
  },
];

const SEAT_CLASS_OPTIONS = [
  { value: "",         label: "No preference (cheapest available)" },
  { value: "SL",       label: "Sleeper Class (IR)" },
  { value: "3A",       label: "3rd AC (IR)" },
  { value: "2A",       label: "2nd AC (IR)" },
  { value: "1A",       label: "1st AC (IR)" },
  { value: "CC",       label: "AC Chair Car (IR)" },
  { value: "economy",  label: "Economy (Flight)" },
  { value: "business", label: "Business (Flight)" },
  { value: "seater",   label: "Seater (Bus)" },
  { value: "sleeper_bus", label: "Sleeper Bus" },
  { value: "volvo",    label: "Volvo/AC Bus" },
];

const DIETARY_INCOMPATIBLE_PAIRS = [
  ["vegan", "non_vegetarian"],
  ["jain", "non_vegetarian"],
  ["vegetarian", "non_vegetarian"],
];

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

interface WizardStep5PreferencesProps {
  fieldErrors?: WizardFieldErrors;
}

export function WizardStep5Preferences({ fieldErrors = {} }: WizardStep5PreferencesProps) {
  const prefs = useWizardStore((s) => s.preferences);
  const toggleTransportMode = useWizardStore((s) => s.toggleTransportMode);
  const preferred = useWizardStore(s=>s.preferred_departure);
  const setPreferred = useWizardStore(s=>s.setPreferredDeparture);
  const setInterests = useWizardStore((s) => s.setInterests);
  const setDietary = useWizardStore((s) => s.setDietary);
  const setPace = useWizardStore((s) => s.setPace);
  const setSeatClass = useWizardStore((s) => s.setSeatClass);
  const setMobilityNotes = useWizardStore((s) => s.setMobilityNotes);
  const completeStep = useWizardStore((s) => s.completeStep);
  const nextStep = useWizardStore((s) => s.nextStep);
  const prevStep = useWizardStore((s) => s.prevStep);

  const [errors, setErrors] = useState<Record<string, string>>({});
  const [showMobilityNotes, setShowMobilityNotes] = useState(
    Boolean(prefs.mobility_notes)
  );

  useEffect(() => {
    setShowMobilityNotes(Boolean(prefs.mobility_notes));
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // Validate transport_modes + dietary on change
  function validateCurrent(modes: string[], dietary: string[]): Record<string, string> {
    const errs: Record<string, string> = {};
    if (modes.length === 0) {
      errs.transport_modes = "Select at least one transport mode";
    }
    const dietSet = new Set(dietary);
    for (const [a, b] of DIETARY_INCOMPATIBLE_PAIRS) {
      if (dietSet.has(a) && dietSet.has(b)) {
        errs.dietary = `Contradictory dietary choices: ${a.replace("_", " ")} and ${b.replace("_", " ")} cannot both apply`;
        break;
      }
    }
    return errs;
  }

  function handleNext() {
    const errs = validateCurrent(prefs.transport_modes, prefs.dietary);
    if (prefs.mobility_notes && prefs.mobility_notes.length > 500) {
      errs.mobility_notes = "Mobility notes must be 500 characters or fewer";
    }
    setErrors(errs);
    if (Object.keys(errs).length > 0) return;
    completeStep(4);
    nextStep();
  }

  const transportError =
    errors.transport_modes || fieldErrors["preferences.transport_modes"] || "";
  const dietaryError =
    errors.dietary || fieldErrors["preferences.dietary"] || "";

  return (
    <div className="flex flex-col gap-8">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-white">How do you like to travel?</h2>
        <p className="mt-1.5 text-sm text-slate-400">
          Customize your trip to match your style. All fields except transport are optional.
        </p>
      </div>

      {/* Transport modes */}
      <div className="flex flex-col gap-3">
        <div className="flex items-center justify-between">
          <label className={`text-sm font-medium ${transportError ? "text-danger-400" : "text-slate-300"}`}>
            Transport modes <span className="text-danger-400">*</span>
          </label>
          <span className="text-xs text-slate-500">{prefs.transport_modes.length} selected</span>
        </div>
        <div className="flex flex-wrap gap-2" role="group" aria-label="Transport modes">
          {TRANSPORT_MODES.map((mode) => (
            <TravelStyleChip
              key={mode.value}
              label={mode.label}
              emoji={mode.emoji}
              selected={prefs.transport_modes.includes(mode.value)}
              onToggle={() => {
                toggleTransportMode(mode.value);
                // Re-validate after toggle
                const nextModes = prefs.transport_modes.includes(mode.value)
                  ? prefs.transport_modes.filter((m) => m !== mode.value)
                  : [...prefs.transport_modes, mode.value];
                setErrors((e) => ({ ...e, ...validateCurrent(nextModes, prefs.dietary) }));
              }}
            />
          ))}
        </div>
        <label className="flex flex-wrap items-center justify-between gap-3 text-sm text-slate-200">Preferred departure time (IST)
        <input type="time" className="rounded-xl bg-surface-800 p-3" value={preferred} onChange={e=>setPreferred(e.target.value || "08:00")}/></label>
        <p className="text-xs text-slate-400">Compare the quickest option with the closest departure on each leg.</p>
        {transportError && (
          <p role="alert" className="text-xs text-danger-400">{transportError}</p>
        )}
      </div>

      <TagSelector
        label="Travel interests"
        options={INTERESTS}
        value={prefs.interests}
        onChange={setInterests}
        helperText="Leave empty to let AI recommend popular attractions"
      />

      {/* Dietary */}
      <MultiSelect
        label="Dietary preferences"
        options={DIETARY_OPTIONS}
        value={prefs.dietary}
        onChange={(v) => {
          setDietary(v);
          setErrors((e) => ({ ...e, ...validateCurrent(prefs.transport_modes, v) }));
        }}
        placeholder="No restrictions (default)"
        error={dietaryError}
        helperText="Select all that apply. Leave empty for no restrictions."
      />

      {/* Pace */}
      <RadioGroup
        name="pace"
        label="Travel pace"
        value={prefs.pace}
        onChange={setPace}
        options={PACE_OPTIONS}
        orientation="vertical"
      />

      {/* Seat class */}
      <div className="max-w-sm">
        <Select
          id="seat_class"
          label="Preferred seat class"
          options={SEAT_CLASS_OPTIONS}
          value={prefs.preferred_seat_class ?? ""}
          onChange={(e) => setSeatClass(e.target.value || null)}
          helperText="For trains and flights. Leave empty for cheapest available."
        />
      </div>

      {/* Mobility notes toggle */}
      <div className="flex flex-col gap-3">
        <button
          type="button"
          onClick={() => setShowMobilityNotes((v) => !v)}
          className="flex items-center gap-2 text-sm text-slate-400 hover:text-slate-200 transition-colors w-fit"
        >
          <span
            aria-hidden="true"
            className={`flex h-4 w-4 items-center justify-center rounded border transition-colors ${
              showMobilityNotes ? "border-brand-500 bg-brand-600" : "border-white/20"
            }`}
          >
            {showMobilityNotes && (
              <svg width="10" height="10" viewBox="0 0 12 12" fill="none" stroke="white" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <polyline points="2 6 5 9 10 3" />
              </svg>
            )}
          </span>
          I have accessibility or mobility requirements
        </button>

        {showMobilityNotes && (
          <Textarea
            id="mobility_notes"
            label="Accessibility requirements"
            placeholder="e.g. Wheelchair accessible, ground floor hotel, no stairs…"
            value={prefs.mobility_notes ?? ""}
            onChange={(e) => setMobilityNotes(e.target.value || null)}
            maxLength={500}
            rows={3}
            helperText={`${(prefs.mobility_notes ?? "").length}/500 characters`}
            error={errors.mobility_notes || fieldErrors["preferences.mobility_notes"]}
          />
        )}
      </div>

      {/* Navigation */}
      <div className="flex items-center justify-between">
        <button
          id="wizard-step5-back"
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
          id="wizard-step5-next"
          type="button"
          onClick={handleNext}
          className="btn btn-primary"
        >
          Review & Confirm
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M5 12h14M12 5l7 7-7 7" />
          </svg>
        </button>
      </div>
    </div>
  );
}
