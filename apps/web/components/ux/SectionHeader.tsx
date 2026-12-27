/**
 * SectionHeader — lightweight section divider with title and description.
 *
 * Provides visual hierarchy between content groups on dense pages.
 *
 * Usage:
 *   <SectionHeader title="Recent Trips" description="Sorted by date" />
 */

import { cn } from "@/lib/utils/cn";

export interface SectionHeaderProps {
  title: string;
  description?: string;
  /** Optional right-aligned secondary content */
  aside?: React.ReactNode;
  className?: string;
}

export function SectionHeader({
  title,
  description,
  aside,
  className,
}: SectionHeaderProps) {
  return (
    <div
      className={cn(
        "flex items-end justify-between gap-4 border-b border-white/6 pb-3",
        className,
      )}
    >
      <div>
        <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-400">
          {title}
        </h2>
        {description && (
          <p className="mt-0.5 text-xs text-slate-600">{description}</p>
        )}
      </div>
      {aside && <div className="shrink-0">{aside}</div>}
    </div>
  );
}
