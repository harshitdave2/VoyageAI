/**
 * ItineraryError — Error state display for the itinerary page.
 *
 * Handles four error variants:
 *   - not_found: The itinerary or trip doesn't exist
 *   - forbidden: The user doesn't own this trip
 *   - network: API unreachable
 *   - unexpected: Any other error
 *
 * Pure presentational — takes an ApiError and renders an appropriate
 * message with recovery actions.
 */

import type { ApiError } from "@/lib/api";

// ---------------------------------------------------------------------------
// Error variant config
// ---------------------------------------------------------------------------

interface ErrorConfig {
  icon: string;
  title: string;
  description: string;
  primaryAction?: string;
  secondaryAction?: string;
}

function getErrorConfig(error: ApiError | null): ErrorConfig {
  const code = error?.code ?? "unexpected";

  switch (code) {
    case "not_found":
      return {
        icon: "🗺️",
        title: "Itinerary not found",
        description:
          "This itinerary doesn't exist or may have been deleted. Try generating a new one.",
        primaryAction: "Generate New Itinerary",
        secondaryAction: "Back to Dashboard",
      };
    case "forbidden":
      return {
        icon: "🔒",
        title: "Access denied",
        description:
          "You don't have permission to view this itinerary. It may belong to another account.",
        primaryAction: undefined,
        secondaryAction: "Back to Dashboard",
      };
    case "network_error":
    case "timeout":
      return {
        icon: "📡",
        title: "Connection error",
        description:
          "Unable to reach the server. Check your internet connection and try again.",
        primaryAction: "Retry",
        secondaryAction: "Back to Dashboard",
      };
    default:
      return {
        icon: "⚠️",
        title: "Something went wrong",
        description:
          error?.message ?? "An unexpected error occurred. Please try again or contact support.",
        primaryAction: "Retry",
        secondaryAction: "Back to Dashboard",
      };
  }
}

// ---------------------------------------------------------------------------
// ItineraryError
// ---------------------------------------------------------------------------

export interface ItineraryErrorProps {
  error: ApiError | null;
  /** Called for primary CTA (Retry / Generate) */
  onPrimary?: () => void;
  /** Called for secondary CTA (Back to Dashboard) */
  onSecondary?: () => void;
}

export function ItineraryError({ error, onPrimary, onSecondary }: ItineraryErrorProps) {
  const config = getErrorConfig(error);

  return (
    <div
      role="alert"
      aria-live="assertive"
      className="animate-fade-in flex flex-col items-center justify-center rounded-2xl border border-danger-500/20 bg-danger-900/10 px-8 py-16 text-center"
    >
      <span className="text-6xl" role="img" aria-hidden="true">{config.icon}</span>

      <h2 className="mt-6 text-xl font-bold text-slate-100">{config.title}</h2>
      <p className="mt-2 max-w-sm text-sm text-slate-400">{config.description}</p>

      {error?.code && (
        <p className="mt-2 text-xs text-slate-600">
          Error code: <code className="font-mono">{error.code}</code>
        </p>
      )}

      <div className="mt-8 flex flex-wrap justify-center gap-3">
        {config.primaryAction && onPrimary && (
          <button
            type="button"
            onClick={onPrimary}
            id="itinerary-error-primary-btn"
            className="rounded-xl bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white shadow-elevation-1 transition-colors hover:bg-brand-500 focus-visible:outline-brand-400"
          >
            {config.primaryAction}
          </button>
        )}
        {config.secondaryAction && onSecondary && (
          <button
            type="button"
            onClick={onSecondary}
            id="itinerary-error-secondary-btn"
            className="rounded-xl border border-white/10 bg-surface-800 px-5 py-2.5 text-sm font-medium text-slate-300 transition-colors hover:bg-surface-700 focus-visible:outline-brand-400"
          >
            {config.secondaryAction}
          </button>
        )}
      </div>
    </div>
  );
}
