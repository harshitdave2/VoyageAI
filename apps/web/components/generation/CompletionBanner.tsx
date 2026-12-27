/**
 * CompletionBanner — shown when DoneChunk is received.
 *
 * Displays a full-width success banner:
 *   ✓ Generation Complete
 *   "Opening your itinerary…"
 *
 * The parent page handles the actual navigation; this component
 * receives a callback to fire at the right moment and shows a
 * countdown animation.
 *
 * Animates in with fade-in from below.
 */

"use client";

import { useEffect, useState } from "react";

// ---------------------------------------------------------------------------
// Props
// ---------------------------------------------------------------------------

export interface CompletionBannerProps {
  /** Called after the countdown delay to trigger navigation. */
  onNavigate: () => void;
  /** Delay in milliseconds before calling onNavigate. Default: 2000ms. */
  delayMs?: number;
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export function CompletionBanner({
  onNavigate,
  delayMs = 2000,
}: CompletionBannerProps) {
  const [countdown, setCountdown] = useState(Math.ceil(delayMs / 1000));

  useEffect(() => {
    // Tick the countdown every second
    const tick = setInterval(() => {
      setCountdown((prev) => {
        if (prev <= 1) {
          clearInterval(tick);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    // Navigate after the full delay
    const nav = setTimeout(onNavigate, delayMs);

    return () => {
      clearInterval(tick);
      clearTimeout(nav);
    };
  }, [onNavigate, delayMs]);

  return (
    <div
      role="status"
      aria-live="assertive"
      aria-atomic="true"
      aria-label="Itinerary generation complete. Navigating to your itinerary."
      className="animate-fade-in motion-reduce:animate-none"
    >
      {/* Main success panel */}
      <div className="relative overflow-hidden rounded-2xl border border-success-600/30 bg-gradient-to-br from-success-900/50 via-success-900/30 to-surface-900 p-8 text-center shadow-elevation-3">
        {/* Decorative glow */}
        <div
          aria-hidden="true"
          className="absolute inset-0 rounded-2xl bg-success-500/5 blur-xl"
        />

        <div className="relative z-10 space-y-4">
          {/* Check icon */}
          <div
            aria-hidden="true"
            className="mx-auto flex h-16 w-16 items-center justify-center rounded-full border-2 border-success-500/40 bg-success-900/60 text-3xl"
          >
            ✓
          </div>

          {/* Headline */}
          <h2 className="text-xl font-bold text-success-300">
            Generation Complete!
          </h2>
          <p className="text-sm text-slate-300">
            Your personalised itinerary is ready.
          </p>

          {/* Navigation countdown */}
          <p className="text-sm text-slate-400">
            Opening your itinerary{countdown > 0 ? ` in ${countdown}s` : "…"}
          </p>

          {/* Animated progress bar to 100% */}
          <div className="mx-auto max-w-xs">
            <div className="h-1.5 w-full overflow-hidden rounded-full bg-success-900/40">
              <div
                aria-hidden="true"
                className="h-1.5 rounded-full bg-gradient-to-r from-success-600 to-success-400 transition-all duration-700"
                style={{ width: "100%" }}
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
