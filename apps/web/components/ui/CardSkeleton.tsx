/**
 * CardSkeleton — trip card loading shimmer.
 * Used in dashboard list while Phase 9D data loads.
 */

import { Skeleton, SkeletonText, SkeletonAvatar } from "./Skeleton";
import { cn } from "@/lib/utils/cn";

export interface CardSkeletonProps {
  className?: string;
}

export function CardSkeleton({ className }: CardSkeletonProps) {
  return (
    <div
      aria-hidden="true"
      className={cn("rounded-2xl border border-white/5 bg-surface-900 p-5 space-y-4", className)}
    >
      {/* Image area */}
      <Skeleton className="h-36 w-full" rounded="lg" />
      {/* Title row */}
      <div className="flex items-start gap-3">
        <SkeletonAvatar size="sm" />
        <div className="flex-1 space-y-2">
          <Skeleton className="h-4 w-3/4" />
          <Skeleton className="h-3 w-1/2" />
        </div>
      </div>
      {/* Tags */}
      <div className="flex gap-2">
        <Skeleton className="h-5 w-16 rounded-full" />
        <Skeleton className="h-5 w-20 rounded-full" />
        <Skeleton className="h-5 w-14 rounded-full" />
      </div>
      {/* Footer */}
      <div className="flex items-center justify-between pt-1">
        <Skeleton className="h-3 w-24" />
        <Skeleton className="h-8 w-20 rounded-lg" />
      </div>
    </div>
  );
}
