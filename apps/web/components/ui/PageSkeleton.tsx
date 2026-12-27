/**
 * PageSkeleton — full page loading shimmer.
 * Mirrors the shell layout: sidebar + content area.
 * Used as Suspense fallback for entire route segments.
 */

import { Skeleton, SkeletonText } from "./Skeleton";

export function PageSkeleton() {
  return (
    <div aria-hidden="true" aria-label="Loading page" className="animate-pulse space-y-6 p-6">
      {/* Breadcrumb */}
      <div className="flex items-center gap-2">
        <Skeleton className="h-3 w-16" />
        <Skeleton className="h-3 w-3 rounded-full" />
        <Skeleton className="h-3 w-24" />
      </div>

      {/* Page title */}
      <div className="space-y-2">
        <Skeleton className="h-7 w-48" rounded="lg" />
        <Skeleton className="h-4 w-72" />
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="rounded-2xl border border-white/5 bg-surface-900 p-4 space-y-2">
            <Skeleton className="h-6 w-6 rounded-lg" />
            <Skeleton className="h-5 w-12" />
            <Skeleton className="h-3 w-20" />
          </div>
        ))}
      </div>

      {/* Content cards */}
      <div className="space-y-3">
        <Skeleton className="h-4 w-24" />
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <div key={i} className="rounded-2xl border border-white/5 bg-surface-900 p-5 space-y-3">
              <Skeleton className="h-32 w-full" rounded="lg" />
              <SkeletonText lines={2} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
