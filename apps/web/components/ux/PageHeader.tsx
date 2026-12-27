/**
 * PageHeader — reusable page-level header component.
 *
 * Renders a consistent title + description block with an optional
 * action slot (e.g., a CTA button). Used across all app pages to
 * achieve consistent visual hierarchy.
 *
 * Usage:
 *   <PageHeader
 *     title="My Trips"
 *     description="Your AI-powered itineraries appear here."
 *     action={<Link href="/plan">Plan a trip</Link>}
 *   />
 */

import type { ReactNode } from "react";
import { cn } from "@/lib/utils/cn";

export interface PageHeaderProps {
  title: string;
  description?: string;
  /** Optional slot for a right-aligned action (button, link, badge, etc.) */
  action?: ReactNode;
  className?: string;
  /** Reduce heading size for sub-sections */
  size?: "lg" | "md";
}

export function PageHeader({
  title,
  description,
  action,
  className,
  size = "lg",
}: PageHeaderProps) {
  return (
    <div
      className={cn(
        "flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between",
        className,
      )}
    >
      <div className="min-w-0">
        <h1
          className={cn(
            "font-bold text-slate-100",
            size === "lg" ? "text-2xl" : "text-xl",
          )}
        >
          {title}
        </h1>
        {description && (
          <p className="mt-1 text-sm text-slate-400 leading-relaxed">
            {description}
          </p>
        )}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}
