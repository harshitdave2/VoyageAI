/**
 * EmptyItinerary — Empty / no-itinerary-yet state component.
 *
 * Handles three sub-states:
 *   - "none": Trip exists but no itinerary generated yet → prompt to generate
 *   - "generating": Generation is in progress → redirect notice
 *   - "failed": Generation failed → retry option
 *
 * Pure presentational.
 */

export type EmptyItineraryVariant = "none" | "generating" | "failed";

export interface EmptyItineraryProps {
  variant: EmptyItineraryVariant;
  destination?: string;
  onGenerate?: () => void;
  onViewGeneration?: () => void;
  onBack?: () => void;
}

export function EmptyItinerary({
  variant, destination, onGenerate, onViewGeneration, onBack,
}: EmptyItineraryProps) {
  if (variant === "generating") {
    return (
      <div className="animate-fade-in flex flex-col items-center justify-center rounded-2xl border border-brand-500/20 bg-brand-600/5 px-8 py-16 text-center">
        <div className="relative">
          <span className="text-6xl" role="img" aria-label="Generating">⚡</span>
          <span className="absolute -right-2 -top-2 flex h-5 w-5 items-center justify-center">
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-brand-400 opacity-75" />
            <span className="relative inline-flex h-3 w-3 rounded-full bg-brand-500" />
          </span>
        </div>

        <h2 className="mt-6 text-xl font-bold text-slate-100">
          Generating your itinerary…
        </h2>
        <p className="mt-2 max-w-sm text-sm text-slate-400">
          Your AI itinerary for {destination ?? "your trip"} is being created.
          This usually takes 30–90 seconds.
        </p>

        {onViewGeneration && (
          <button
            type="button"
            onClick={onViewGeneration}
            id="empty-view-generation-btn"
            className="mt-8 rounded-xl bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white shadow-elevation-1 transition-colors hover:bg-brand-500 focus-visible:outline-brand-400"
          >
            View generation progress
          </button>
        )}
      </div>
    );
  }

  if (variant === "failed") {
    return (
      <div className="animate-fade-in flex flex-col items-center justify-center rounded-2xl border border-danger-500/20 bg-danger-900/10 px-8 py-16 text-center">
        <span className="text-6xl" role="img" aria-label="Failed">😔</span>

        <h2 className="mt-6 text-xl font-bold text-slate-100">Generation failed</h2>
        <p className="mt-2 max-w-sm text-sm text-slate-400">
          We weren&apos;t able to create an itinerary for this trip.
          Please try generating again.
        </p>

        <div className="mt-8 flex flex-wrap justify-center gap-3">
          {onGenerate && (
            <button
              type="button"
              onClick={onGenerate}
              id="empty-retry-generate-btn"
              className="rounded-xl bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white shadow-elevation-1 transition-colors hover:bg-brand-500 focus-visible:outline-brand-400"
            >
              Try again
            </button>
          )}
          {onBack && (
            <button
              type="button"
              onClick={onBack}
              id="empty-failed-back-btn"
              className="rounded-xl border border-white/10 bg-surface-800 px-5 py-2.5 text-sm font-medium text-slate-300 transition-colors hover:bg-surface-700 focus-visible:outline-brand-400"
            >
              Back to Dashboard
            </button>
          )}
        </div>
      </div>
    );
  }

  // variant === "none"
  return (
    <div className="animate-fade-in flex flex-col items-center justify-center rounded-2xl border border-white/5 bg-surface-900/60 px-8 py-16 text-center">
      <span className="text-6xl" role="img" aria-label="No itinerary">🗺️</span>

      <h2 className="mt-6 text-xl font-bold text-slate-100">
        No itinerary yet
      </h2>
      <p className="mt-2 max-w-sm text-sm text-slate-400">
        Ready to plan your trip to {destination ?? "your destination"}?
        Let our AI create a personalized itinerary in seconds.
      </p>

      <div className="mt-8 flex flex-wrap justify-center gap-3">
        {onGenerate && (
          <button
            type="button"
            onClick={onGenerate}
            id="empty-generate-btn"
            className="rounded-xl bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white shadow-elevation-1 transition-colors hover:bg-brand-500 focus-visible:outline-brand-400"
          >
            ✨ Generate Itinerary
          </button>
        )}
        {onBack && (
          <button
            type="button"
            onClick={onBack}
            id="empty-back-btn"
            className="rounded-xl border border-white/10 bg-surface-800 px-5 py-2.5 text-sm font-medium text-slate-300 transition-colors hover:bg-surface-700 focus-visible:outline-brand-400"
          >
            Back to Dashboard
          </button>
        )}
      </div>
    </div>
  );
}
