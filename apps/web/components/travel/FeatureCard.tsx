/**
 * FeatureCard — decorative card for travel feature highlights.
 * Used on marketing/info sections to showcase AI features.
 */

import { type ReactNode } from "react";
import { cn } from "@/lib/utils/cn";

export interface FeatureCardProps {
  icon: string | ReactNode;
  title: string;
  description: string;
  accent?: "brand" | "accent" | "success";
  className?: string;
}

const accentConfig = {
  brand:   { icon: "bg-brand-500/15 text-brand-400",   border: "border-brand-500/15" },
  accent:  { icon: "bg-accent-500/15 text-accent-400", border: "border-accent-500/15" },
  success: { icon: "bg-success-500/15 text-success-400", border: "border-success-500/15" },
} as const;

export function FeatureCard({
  icon,
  title,
  description,
  accent = "brand",
  className,
}: FeatureCardProps) {
  const cfg = accentConfig[accent];

  return (
    <div
      className={cn(
        "group flex flex-col gap-4 rounded-2xl border bg-surface-900 p-6",
        "transition-all duration-200 hover:bg-surface-800/60 hover:shadow-elevation-2",
        cfg.border,
        className,
      )}
    >
      {/* Icon */}
      <div className={cn("flex h-10 w-10 items-center justify-center rounded-xl text-lg", cfg.icon)}>
        {icon}
      </div>

      {/* Text */}
      <div>
        <h3 className="text-sm font-semibold text-slate-100">{title}</h3>
        <p className="mt-1.5 text-sm text-slate-500 leading-relaxed">{description}</p>
      </div>
    </div>
  );
}
