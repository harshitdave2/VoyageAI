/**
 * Skeleton — shimmer loading placeholders.
 *
 * Three exports:
 *   Skeleton       — base rectangular shimmer block
 *   SkeletonText   — multi-line paragraph shimmer
 *   SkeletonAvatar — circular avatar shimmer
 *
 * Usage:
 *   <Skeleton className="h-8 w-48" />
 *   <SkeletonText lines={3} />
 *   <SkeletonAvatar size="lg" />
 */

import { cn } from "@/lib/utils/cn";

// ---------------------------------------------------------------------------
// Base skeleton
// ---------------------------------------------------------------------------

export interface SkeletonProps {
  className?: string;
  rounded?: "sm" | "md" | "lg" | "full";
}

export function Skeleton({ className, rounded = "md" }: SkeletonProps) {
  const roundedClass = {
    sm:   "rounded",
    md:   "rounded-lg",
    lg:   "rounded-xl",
    full: "rounded-full",
  }[rounded];

  return (
    <div
      aria-hidden="true"
      className={cn("skeleton", roundedClass, className)}
    />
  );
}

// ---------------------------------------------------------------------------
// Text skeleton — multiple lines
// ---------------------------------------------------------------------------

export interface SkeletonTextProps {
  lines?: number;
  className?: string;
}

export function SkeletonText({ lines = 3, className }: SkeletonTextProps) {
  return (
    <div aria-hidden="true" className={cn("flex flex-col gap-2", className)}>
      {Array.from({ length: lines }).map((_, i) => (
        <Skeleton
          key={i}
          className={cn(
            "h-4",
            i === lines - 1 && lines > 1 ? "w-3/4" : "w-full",
          )}
        />
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Avatar skeleton — circle
// ---------------------------------------------------------------------------

const avatarSizes = {
  sm: "h-8  w-8",
  md: "h-10 w-10",
  lg: "h-12 w-12",
  xl: "h-16 w-16",
} as const;

export interface SkeletonAvatarProps {
  size?: keyof typeof avatarSizes;
  className?: string;
}

export function SkeletonAvatar({ size = "md", className }: SkeletonAvatarProps) {
  return (
    <Skeleton rounded="full" className={cn(avatarSizes[size], "shrink-0", className)} />
  );
}
