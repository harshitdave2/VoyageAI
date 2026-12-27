/**
 * Plan page — Trip Planning Wizard (Phase 9G).
 *
 * Single-page wizard. All step state lives in Zustand (wizard.store.ts),
 * persisted to sessionStorage for draft recovery.
 *
 * Layout:
 *   Left column: Stepper (top) + active step form
 *   Right column: Feature highlights sidebar (desktop)
 *
 * Architecture:
 *   - This is a Client Component (wizard requires state/events)
 *   - Metadata is in layout.tsx (server-side) — not here
 *   - Step components each read/write wizard store via useWizard()
 *   - Submit logic is encapsulated in useWizardSubmit()
 */

"use client";

import { useState, useMemo } from "react";
import { Stepper, type Step, type StepState } from "@/components/nav/Stepper";
import { Card } from "@/components/common/Card";
import { FeatureCard } from "@/components/travel/FeatureCard";
import {
  WizardStep1Route,
  WizardStep2Dates,
  WizardStep3Travelers,
  WizardStep4Budget,
  WizardStep5Preferences,
  WizardStep6Review,
} from "@/components/wizard";
import { useWizardStore, WIZARD_STEPS } from "@/store";

// ---------------------------------------------------------------------------
// Feature sidebar content
// ---------------------------------------------------------------------------

const FEATURES = [
  {
    icon: "✈️",
    title: "Smart Routing",
    description: "Add stops in order. Compare travel times and departure options for each leg.",
    accent: "brand" as const,
  },
  {
    icon: "🏨",
    title: "Curated Hotels",
    description: "See suggested areas, room types and a nightly budget for your group.",
    accent: "accent" as const,
  },
  {
    icon: "🍛",
    title: "Local Eats",
    description: "Explore restaurant ideas and check menus for your dietary needs.",
    accent: "success" as const,
  },
  {
    icon: "⚡",
    title: "Live in Seconds",
    description: "Your full itinerary streams to the screen as AI builds it.",
    accent: "brand" as const,
  },
];

// ---------------------------------------------------------------------------
// Step component map
// ---------------------------------------------------------------------------

function ActiveStep({ fieldErrors }: { fieldErrors?: Record<string, string> }) {
  const currentStep = useWizardStore((s) => s.currentStep);
  switch (currentStep) {
    case 0: return <WizardStep1Route fieldErrors={fieldErrors} />;
    case 1: return <WizardStep2Dates fieldErrors={fieldErrors} />;
    case 2: return <WizardStep3Travelers fieldErrors={fieldErrors} />;
    case 3: return <WizardStep4Budget fieldErrors={fieldErrors} />;
    case 4: return <WizardStep5Preferences fieldErrors={fieldErrors} />;
    case 5: return <WizardStep6Review />;
    default: return null;
  }
}

// ---------------------------------------------------------------------------
// Wizard controller
// ---------------------------------------------------------------------------

export default function PlanPage() {
  const currentStep = useWizardStore((s) => s.currentStep);
  const completedSteps = useWizardStore((s) => s.completedSteps);
  const reset = useWizardStore((s) => s.reset);
  
  const hasDraft = useWizardStore((s) => 
    s.origin_city.trim() !== "" ||
    s.destination_city.trim() !== "" ||
    s.departure_date !== null ||
    s.total_budget !== 25000 ||
    s.num_travelers !== 1
  );

  const [showDraftPrompt, setShowDraftPrompt] = useState(hasDraft);

  // Build Stepper steps from wizard state
  const stepperSteps = useMemo<Step[]>(() => {
    return WIZARD_STEPS.map((s) => {
      let state: StepState = "pending";
      if (completedSteps.includes(s.index)) state = "complete";
      if (currentStep === s.index) state = "active";
      return {
        id: s.id,
        label: s.label,
        description: s.description,
        state,
      };
    });
  }, [currentStep, completedSteps]);

  // Overall progress percentage
  const progressPct = Math.round((completedSteps.length / WIZARD_STEPS.length) * 100);

  return (
    <div className="animate-fade-in space-y-6">
      {/* ── Draft Recovery Prompt ──────────────────────────────────────── */}
      {showDraftPrompt && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-surface-950/80 backdrop-blur-sm px-4">
          <Card padding="lg" className="w-full max-w-md border-brand-500/20 shadow-2xl">
            <h2 className="text-xl font-bold text-white mb-2">Resume your trip planning?</h2>
            <p className="text-slate-400 mb-6">We found an unfinished trip draft. Would you like to continue where you left off or start fresh?</p>
            <div className="flex flex-col gap-3 sm:flex-row sm:justify-end">
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => {
                  reset();
                  setShowDraftPrompt(false);
                }}
              >
                Start Fresh
              </button>
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => setShowDraftPrompt(false)}
              >
                Continue Planning
              </button>
            </div>
          </Card>
        </div>
      )}

      {/* ── Page header ──────────────────────────────────────────────── */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Plan a Trip</h1>
          <p className="mt-1 text-sm text-slate-400">
            Tell AI where you want to go — get a full itinerary in seconds.
          </p>
        </div>

        {/* Progress badge */}
        {progressPct > 0 && progressPct < 100 && (
          <div className="shrink-0 rounded-full border border-brand-500/30 bg-brand-600/10 px-3 py-1 text-xs font-medium text-brand-300">
            {progressPct}% complete
          </div>
        )}
      </div>

      {/* ── Main layout ──────────────────────────────────────────────── */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1fr_320px]">
        {/* Left column: Stepper + active step */}
        <div className="space-y-5">
          {/* Stepper */}
          <Card padding="md">
            <Stepper steps={stepperSteps} orientation="horizontal" />
          </Card>

          {/* Active step form */}
          <Card padding="lg">
            <ActiveStep />
          </Card>
        </div>

        {/* Right column: Feature highlights + tips */}
        <aside className="hidden lg:flex lg:flex-col lg:gap-4">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            What you get
          </h2>
          {FEATURES.map((f) => (
            <FeatureCard key={f.title} {...f} />
          ))}

          {/* Step-specific tips */}
          <StepTip currentStep={currentStep} />
        </aside>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Step-specific tips sidebar component
// ---------------------------------------------------------------------------

function StepTip({ currentStep }: { currentStep: number }) {
  const tips: Record<number, { emoji: string; title: string; body: string }> = {
    0: {
      emoji: "🗺️",
      title: "City names",
      body: "Type a city or state to see suggestions. Use the arrows to change the order and add your home city last for a round trip.",
    },
    1: {
      emoji: "📅",
      title: "Flexible dates?",
      body: "Set only the departure date and choose a duration instead. Great for open-ended adventures.",
    },
    2: {
      emoji: "👥",
      title: "Group trips",
      body: "For groups of 4+, budget hotels may work out cheaper than hostels per-person. Mid-range wins for families.",
    },
    3: {
      emoji: "💰",
      title: "Budget tips",
      body: "VoyageAI splits your budget: 35% hotels, 30% transport, 20% food, 10% activities. You'll see the breakdown on your itinerary.",
    },
    4: {
      emoji: "🎯",
      title: "Travel interests",
      body: "Adding interests helps AI rank attractions for you. Leave it empty and AI picks the most popular spots for the destination.",
    },
    5: {
      emoji: "✅",
      title: "Almost there!",
      body: "Review everything before submitting. Once you hit 'Plan My Trip', AI starts generating your itinerary — this takes 30–60 seconds.",
    },
  };

  const tip = tips[currentStep];
  if (!tip) return null;

  return (
    <div className="rounded-xl border border-white/8 bg-surface-800/40 p-4">
      <div className="mb-2 flex items-center gap-2">
        <span className="text-xl" aria-hidden="true">{tip.emoji}</span>
        <h3 className="text-sm font-semibold text-slate-300">{tip.title}</h3>
      </div>
      <p className="text-xs leading-relaxed text-slate-500">{tip.body}</p>
    </div>
  );
}
