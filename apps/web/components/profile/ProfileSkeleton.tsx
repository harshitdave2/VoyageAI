"use client";

import { Card } from "@/components/common/Card";
import { Skeleton, SkeletonAvatar, SkeletonText } from "@/components/ui/Skeleton";

export function ProfileSkeleton() {
  return (
    <div className="space-y-8 animate-pulse" aria-busy="true" aria-label="Loading profile">
      {/* Header skeleton */}
      <div>
        <SkeletonText lines={2} />
      </div>

      {/* Avatar card skeleton */}
      <Card padding="md">
        <div className="flex flex-col items-center gap-4 sm:flex-row sm:items-start sm:gap-6">
          <SkeletonAvatar size="lg" />
          <div className="space-y-2 w-full max-w-xs">
            <Skeleton className="h-6 w-3/4 rounded" />
            <Skeleton className="h-4 w-1/2 rounded" />
            <Skeleton className="h-5 w-1/3 rounded-full" />
          </div>
        </div>
      </Card>

      {/* Tabs / Card skeleton */}
      <Card padding="md" className="space-y-4">
        <Skeleton className="h-6 w-1/4 rounded" />
        <Skeleton className="h-10 w-full rounded-lg" />
        <Skeleton className="h-10 w-full rounded-lg" />
        <Skeleton className="h-10 w-full rounded-lg" />
      </Card>
    </div>
  );
}
