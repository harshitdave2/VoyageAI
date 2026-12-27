/**
 * WizardStep6Review — Full trip summary with edit links and submit button.
 *
 * Displays all wizard state in readonly sections.
 * Each section has an "Edit" link that navigates back to that step.
 *
 * Submit flow:
 *   - Calls useWizardSubmit().submit()
 *   - On success: navigates to /trips/{id}/generate (handled by submit hook)
 *   - On error: shows inline error or navigates to offending step
 */

"use client";

import { useEffect } from "react";
import { Spinner } from "@/components/common/Spinner";
import { useWizard } from "@/hooks";
import { useWizardSubmit, validateWizardState } from "@/hooks/useWizardSubmit";
import type { WizardStepIndex } from "@/store";

// ---------------------------------------------------------------------------
// Review section component
// ---------------------------------------------------------------------------

function ReviewSection({
  title,
  step,
  children,
  onEdit,
}: {
  title: string;
  step: WizardStepIndex;
  children: React.ReactNode;
  onEdit: (step: WizardStepIndex) => void;
}) {
  return (
    <div className="rounded-xl border border-white/8 bg-surface-800/50 px-5 py-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-400">
          {title}
        </h3>
        <button
          type="button"
          onClick={() => onEdit(step)}
          className="text-xs font-medium text-brand-400 hover:text-brand-300 transition-colors"
        >
          Edit
        </button>
      </div>
      {children}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Label-value row
// ---------------------------------------------------------------------------

function Row({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-start sm:gap-3 py-1">
      <span className="w-40 shrink-0 text-sm font-medium text-slate-500">{label}</span>
      <span className="text-sm font-medium text-slate-200">{value}</span>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Main component
// ---------------------------------------------------------------------------

export function WizardStep6Review() {
  const wizard = useWizard();
  const { submit, isSubmitting, submitError } = useWizardSubmit();
  const prefs = wizard.preferences;

  useEffect(() => {
    const { errorStep } = validateWizardState(wizard);
    if (errorStep !== null && errorStep < 5) {
      wizard.goToStep(errorStep);
    }
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  function formatDate(iso: string | null): string {
    if (!iso) return "—";
    return new Date(iso + "T00:00:00").toLocaleDateString("en-IN", {
      day: "numeric",
      month: "long",
      year: "numeric",
    });
  }

  function formatBudget(amount: number): string {
    return `₹${amount.toLocaleString("en-IN")}`;
  }

  const ACCOMMODATION_LABELS: Record<string, string> = {
    hostel: "Hostel",
    budget: "Budget",
    mid_range: "Mid-Range",
    boutique: "Boutique",
    luxury: "Luxury",
  };

  const PACE_LABELS: Record<string, string> = {
    relaxed: "Relaxed",
    moderate: "Moderate",
    packed: "Packed",
  };

  const SEAT_LABELS: Record<string, string> = {
    "": "No preference",
    SL: "Sleeper (IR)", "3A": "3rd AC (IR)", "2A": "2nd AC (IR)",
    "1A": "1st AC (IR)", CC: "AC Chair Car (IR)",
    economy: "Economy", business: "Business",
    seater: "Seater (Bus)", sleeper_bus: "Sleeper Bus", volvo: "Volvo Bus",
  };

  return (
    <div className="flex flex-col gap-6">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-white">Review your trip</h2>
        <p className="mt-1.5 text-sm text-slate-400">
          Everything look good? Hit the button below and we&apos;ll start building your itinerary.
        </p>
      </div>

      {/* Section: Route */}
      <ReviewSection title="Route" step={0} onEdit={wizard.goToStep}>
        <div className="flex flex-col gap-2">
          <Row label="From" value={wizard.origin_city || "—"} />
          <Row label="To" value={[wizard.destination_city,...(wizard.additional_destinations??[])].join(" → ") || "—"} />
          {!!wizard.stop_days?.length && <Row label="Days per stop" value={wizard.stop_days.join(" / ")} />}
          <Row label="Leave around" value={(wizard.preferred_departure || "08:00")+" IST"} />
        </div>
      </ReviewSection>

      {/* Section: Dates */}
      <ReviewSection title="Dates" step={1} onEdit={wizard.goToStep}>
        <div className="flex flex-col gap-2">
          <Row label="Departure" value={formatDate(wizard.departure_date)} />
          {wizard.return_date ? (
            <Row label="Return" value={formatDate(wizard.return_date)} />
          ) : null}
          <Row
            label="Duration"
            value={
              wizard.num_days
                ? `${wizard.num_days} day${wizard.num_days === 1 ? "" : "s"}`
                : "—"
            }
          />
        </div>
      </ReviewSection>

      {/* Section: Travelers */}
      <ReviewSection title="Travelers" step={2} onEdit={wizard.goToStep}>
        <div className="flex flex-col gap-2">
          <Row
            label="Travelers"
            value={`${wizard.num_travelers} ${wizard.num_travelers === 1 ? "person" : "people"}`}
          />
          <Row
            label="Accommodation"
            value={ACCOMMODATION_LABELS[prefs.accommodation_style] ?? prefs.accommodation_style}
          />
        </div>
      </ReviewSection>

      {/* Section: Budget */}
      <ReviewSection title="Budget" step={3} onEdit={wizard.goToStep}>
        <div className="flex flex-col gap-2">
          <Row label="Total" value={formatBudget(wizard.total_budget)} />
          {wizard.num_days && (
            <Row
              label="Per day"
              value={formatBudget(Math.round(wizard.total_budget / wizard.num_days))}
            />
          )}
        </div>
      </ReviewSection>

      {/* Section: Preferences */}
      <ReviewSection title="Preferences" step={4} onEdit={wizard.goToStep}>
        <div className="flex flex-col gap-2">
          <Row
            label="Transport"
            value={
              <div className="flex flex-wrap gap-1.5">
                {prefs.transport_modes.map((m) => (
                  <span
                    key={m}
                    className="rounded-full border border-white/10 bg-surface-700 px-2.5 py-0.5 text-xs capitalize"
                  >
                    {m}
                  </span>
                ))}
              </div>
            }
          />
          <Row label="Pace" value={PACE_LABELS[prefs.pace] ?? prefs.pace} />
          {prefs.interests.length > 0 && (
            <Row
              label="Interests"
              value={
                <div className="flex flex-wrap gap-1.5">
                  {prefs.interests.map((i) => (
                    <span
                      key={i}
                      className="rounded-full border border-brand-500/30 bg-brand-600/10 px-2.5 py-0.5 text-xs capitalize text-brand-300"
                    >
                      {i}
                    </span>
                  ))}
                </div>
              }
            />
          )}
          {prefs.dietary.length > 0 && (
            <Row
              label="Dietary"
              value={prefs.dietary.map((d) => d.replace("_", " ")).join(", ")}
            />
          )}
          {prefs.preferred_seat_class && (
            <Row
              label="Seat class"
              value={SEAT_LABELS[prefs.preferred_seat_class] ?? prefs.preferred_seat_class}
            />
          )}
          {prefs.mobility_notes && (
            <Row label="Mobility" value={prefs.mobility_notes} />
          )}
        </div>
      </ReviewSection>

      {/* Server error */}
      {submitError && (
        <div
          role="alert"
          className="rounded-xl border border-danger-500/30 bg-danger-600/10 px-4 py-3 text-sm text-danger-300"
        >
          <strong>Something went wrong:</strong> {submitError}
        </div>
      )}

      {/* Navigation */}
      <div className="flex items-center justify-between">
        <button
          id="wizard-step6-back"
          type="button"
          onClick={wizard.prevStep}
          disabled={isSubmitting}
          className="btn btn-ghost gap-1.5 disabled:opacity-50"
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M19 12H5M12 19l-7-7 7-7" />
          </svg>
          Back
        </button>

        <button
          id="wizard-submit"
          type="button"
          onClick={submit}
          disabled={isSubmitting}
          className="btn btn-primary gap-2 disabled:opacity-70 disabled:cursor-wait min-w-[180px] justify-center"
          aria-label="Submit and generate itinerary"
        >
          {isSubmitting ? (
            <>
              <Spinner size="sm" />
              <span>Creating trip…</span>
            </>
          ) : (
            <>
              <span>🚀 Plan My Trip</span>
            </>
          )}
        </button>
      </div>

      {/* Processing hint */}
      {isSubmitting && (
        <p className="text-center text-xs text-slate-500 animate-pulse">
          Creating your trip and starting itinerary generation…
        </p>
      )}
    </div>
  );
}
