/**
 * GenerationSkeleton — full-page loading skeleton.
 *
 * Rendered when state is "idle" or "starting" (before first chunk arrives).
 * Mirrors the exact layout of the fully-loaded page to prevent layout shift.
 *
 * Uses the `skeleton` CSS class from globals.css for the shimmer animation.
 */

"use client";

// ---------------------------------------------------------------------------
// Skeleton sub-components
// ---------------------------------------------------------------------------

function SkeletonHeader() {
  return (
    <div className="flex items-start justify-between gap-4">
      <div className="flex-1 space-y-2">
        <div className="skeleton h-7 w-48 rounded-lg" />
        <div className="skeleton h-4 w-64 rounded" />
      </div>
      <div className="skeleton h-9 w-24 rounded-xl" />
    </div>
  );
}

function SkeletonCard({ rows = 4 }: { rows?: number }) {
  return (
    <div className="rounded-2xl border border-white/5 bg-surface-900 p-5 sm:p-6 space-y-3">
      <div className="skeleton h-3 w-24 rounded" />
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="flex items-center gap-3">
          <div className="skeleton h-4 w-4 shrink-0 rounded" />
          <div className="skeleton h-3.5 rounded" style={{ width: `${50 + (i % 3) * 15}%` }} />
        </div>
      ))}
    </div>
  );
}

function SkeletonProgress() {
  return (
    <div className="rounded-2xl border border-white/5 bg-surface-900 p-5 sm:p-6">
      <div className="flex items-center justify-between mb-3">
        <div className="skeleton h-4 w-36 rounded" />
        <div className="skeleton h-7 w-12 rounded" />
      </div>
      <div className="skeleton h-2.5 w-full rounded-full" />
      <div className="skeleton h-3.5 w-48 mt-2 rounded" />
    </div>
  );
}

function SkeletonTimeline() {
  return (
    <div className="rounded-2xl border border-white/5 bg-surface-900 p-5 sm:p-6">
      <div className="skeleton h-3 w-32 mb-4 rounded" />
      <div className="space-y-3">
        {Array.from({ length: 10 }).map((_, i) => (
          <div key={i} className="flex items-center gap-3">
            <div className="skeleton h-7 w-7 shrink-0 rounded-full" />
            <div className="skeleton h-3.5 rounded" style={{ width: `${60 + (i % 4) * 10}%` }} />
          </div>
        ))}
      </div>
    </div>
  );
}

function SkeletonDayCard() {
  return (
    <div className="rounded-2xl border border-white/5 bg-surface-900 p-5 sm:p-6">
      <div className="flex justify-between items-start pb-4 border-b border-white/5">
        <div className="space-y-1.5">
          <div className="skeleton h-3 w-12 rounded" />
          <div className="skeleton h-5 w-40 rounded" />
          <div className="skeleton h-3.5 w-28 rounded" />
        </div>
        <div className="skeleton h-6 w-16 rounded" />
      </div>
      <div className="mt-4 space-y-4">
        <div className="space-y-1.5">
          <div className="skeleton h-3 w-16 rounded" />
          <div className="skeleton h-4 w-48 rounded" />
        </div>
        <div className="space-y-1.5">
          <div className="skeleton h-3 w-20 rounded" />
          <div className="skeleton h-4 w-56 rounded" />
          <div className="skeleton h-4 w-40 rounded" />
          <div className="skeleton h-4 w-52 rounded" />
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Main skeleton
// ---------------------------------------------------------------------------

export function GenerationSkeleton() {
  return (
    <div
      aria-label="Loading generation interface"
      aria-busy="true"
      className="space-y-6"
    >
      <SkeletonHeader />

      {/* Two-column grid matching the full layout */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Left column */}
        <div className="space-y-6 lg:col-span-1">
          <SkeletonCard rows={5} />
          <SkeletonProgress />
          <SkeletonTimeline />
        </div>

        {/* Right column */}
        <div className="space-y-6 lg:col-span-2">
          <SkeletonCard rows={3} />
          <div className="text-center py-8 text-slate-600 text-sm">
            Waiting for AI to generate your itinerary…
          </div>
          <SkeletonDayCard />
          <SkeletonDayCard />
        </div>
      </div>
    </div>
  );
}
