/**
 * WizardSkeleton — multi-step wizard loading shimmer.
 * Mirrors the Stepper + form layout used in Phase 9G.
 */

import { Skeleton } from "./Skeleton";

export function WizardSkeleton() {
  return (
    <div aria-hidden="true" className="space-y-8">
      {/* Stepper */}
      <div className="flex items-center gap-0">
        {Array.from({ length: 5 }).map((_, i) => (
          <div key={i} className="flex items-center flex-1 last:flex-none">
            <Skeleton className="h-8 w-8 rounded-full shrink-0" />
            {i < 4 && <Skeleton className="h-0.5 flex-1 mx-1" rounded="sm" />}
          </div>
        ))}
      </div>

      {/* Form card */}
      <div className="rounded-2xl border border-white/5 bg-surface-900 p-6 space-y-6">
        {/* Section heading */}
        <div className="space-y-1.5">
          <Skeleton className="h-5 w-40" />
          <Skeleton className="h-3 w-64" />
        </div>

        {/* Form fields */}
        {Array.from({ length: 3 }).map((_, i) => (
          <div key={i} className="space-y-2">
            <Skeleton className="h-3.5 w-28" />
            <Skeleton className="h-10 w-full rounded-lg" />
          </div>
        ))}

        {/* Radio group */}
        <div className="space-y-2">
          <Skeleton className="h-3.5 w-24" />
          <div className="grid grid-cols-2 gap-3">
            {Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-14 w-full rounded-xl" />
            ))}
          </div>
        </div>
      </div>

      {/* Footer actions */}
      <div className="flex items-center justify-between">
        <Skeleton className="h-10 w-24 rounded-lg" />
        <Skeleton className="h-10 w-32 rounded-lg" />
      </div>
    </div>
  );
}
