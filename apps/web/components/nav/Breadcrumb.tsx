/**
 * Breadcrumb — accessible path navigation.
 *
 * Usage:
 *   <Breadcrumb
 *     items={[
 *       { label: "Dashboard", href: "/dashboard" },
 *       { label: "My Trips", href: "/trips" },
 *       { label: "Goa Trip" },   // current page — no href
 *     ]}
 *   />
 */

import Link from "next/link";
import { cn } from "@/lib/utils/cn";

export interface BreadcrumbItem {
  label: string;
  href?: string;
}

export interface BreadcrumbProps {
  items: BreadcrumbItem[];
  className?: string;
}

export function Breadcrumb({ items, className }: BreadcrumbProps) {
  return (
    <nav aria-label="Breadcrumb" className={cn("flex items-center", className)}>
      <ol className="flex flex-wrap items-center gap-1.5 text-sm">
        {items.map((item, idx) => {
          const isLast = idx === items.length - 1;
          return (
            <li key={idx} className="flex items-center gap-1.5">
              {isLast ? (
                <span
                  aria-current="page"
                  className="font-medium text-slate-200 truncate max-w-[180px] sm:max-w-none"
                >
                  {item.label}
                </span>
              ) : (
                <>
                  <Link
                    href={item.href ?? "#"}
                    className="text-slate-500 hover:text-slate-300 transition-colors truncate max-w-[120px] sm:max-w-none"
                  >
                    {item.label}
                  </Link>
                  {/* Separator */}
                  <svg
                    width="12"
                    height="12"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                    className="shrink-0 text-slate-600"
                  >
                    <polyline points="9 18 15 12 9 6" />
                  </svg>
                </>
              )}
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
