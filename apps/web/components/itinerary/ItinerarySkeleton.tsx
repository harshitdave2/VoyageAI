/**
 * ItinerarySkeleton — Full-page loading skeleton for the itinerary page.
 *
 * Renders a shimmer placeholder matching the approximate layout of the
 * loaded itinerary page: hero, stats row, timeline + day cards.
 *
 * Pure presentational — no props required.
 */

export function ItinerarySkeleton() {
  return (
    <div className="animate-fade-in space-y-6" aria-busy="true" aria-label="Loading itinerary…">
      {/* Hero skeleton */}
      <div className="overflow-hidden rounded-2xl bg-surface-900/70 p-8">
        <div className="skeleton mb-3 h-3 w-24 rounded" />
        <div className="skeleton mb-2 h-10 w-2/3 rounded-lg" />
        <div className="mt-4 flex gap-6">
          {[80, 60, 70, 100].map((w, i) => (
            <div key={i} className={`skeleton h-4 rounded`} style={{ width: `${w}px` }} />
          ))}
        </div>
        <div className="mt-6 flex gap-3">
          <div className="skeleton h-9 w-28 rounded-xl" />
          <div className="skeleton h-9 w-28 rounded-xl" />
        </div>
      </div>

      {/* Stats row skeleton */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
        {Array.from({ length: 5 }).map((_, i) => (
          <div key={i} className="rounded-xl border border-white/5 bg-surface-900/60 p-4 space-y-2">
            <div className="skeleton h-6 w-6 rounded" />
            <div className="skeleton h-7 w-20 rounded" />
            <div className="skeleton h-3 w-16 rounded" />
          </div>
        ))}
      </div>

      {/* Main grid: sidebar + cards */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-4">
        {/* Sidebar */}
        <aside className="space-y-3 lg:col-span-1">
          <div className="rounded-2xl border border-white/5 bg-surface-900/70 p-3 space-y-2">
            <div className="skeleton h-3 w-20 rounded mb-3" />
            {Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="flex items-center gap-3 px-2 py-2">
                <div className="skeleton h-9 w-9 rounded-lg" />
                <div className="space-y-1.5">
                  <div className="skeleton h-3 w-14 rounded" />
                  <div className="skeleton h-2.5 w-20 rounded" />
                </div>
              </div>
            ))}
          </div>
        </aside>

        {/* Day cards */}
        <div className="space-y-4 lg:col-span-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <div key={i} className="overflow-hidden rounded-2xl border border-white/5 bg-surface-900/70 p-5">
              <div className="flex items-center gap-4">
                <div className="skeleton h-12 w-12 rounded-xl" />
                <div className="flex-1 space-y-2">
                  <div className="skeleton h-5 w-48 rounded" />
                  <div className="skeleton h-3 w-32 rounded" />
                  <div className="flex gap-3">
                    {[50, 60, 70].map((w, j) => (
                      <div key={j} className="skeleton h-3 rounded" style={{ width: `${w}px` }} />
                    ))}
                  </div>
                </div>
                <div className="skeleton h-5 w-20 rounded" />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
