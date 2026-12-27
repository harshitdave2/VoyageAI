/**
 * InfoPanel — contextual supporting information panel.
 *
 * Used as a sidebar alongside main content to display tips, context,
 * feature highlights, or summary data. Keeps pages information-dense
 * without cluttering the main flow.
 *
 * Usage:
 *   <InfoPanel title="💡 Tips" items={[{ label: "Tip 1", body: "..." }]} />
 */

import { cn } from "@/lib/utils/cn";

export interface InfoPanelItem {
  label: string;
  body: string;
  icon?: string;
}

export interface InfoPanelProps {
  title?: string;
  items: InfoPanelItem[];
  className?: string;
  variant?: "default" | "brand" | "subtle";
}

const VARIANT_CLASSES = {
  default: "border-white/8 bg-surface-800/40",
  brand:   "border-brand-500/20 bg-brand-600/5",
  subtle:  "border-white/5 bg-surface-900/30",
};

export function InfoPanel({
  title,
  items,
  className,
  variant = "default",
}: InfoPanelProps) {
  return (
    <div
      className={cn(
        "rounded-xl border p-4",
        VARIANT_CLASSES[variant],
        className,
      )}
    >
      {title && (
        <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
          {title}
        </p>
      )}
      <ul className="space-y-3">
        {items.map((item, i) => (
          <li key={i} className="flex gap-2.5">
            {item.icon && (
              <span className="mt-0.5 shrink-0 text-base" aria-hidden="true">
                {item.icon}
              </span>
            )}
            <div>
              <p className="text-xs font-semibold text-slate-300">
                {item.label}
              </p>
              <p className="mt-0.5 text-xs leading-relaxed text-slate-500">
                {item.body}
              </p>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
