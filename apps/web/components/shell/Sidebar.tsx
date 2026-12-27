/**
 * Sidebar — persistent desktop sidebar.
 *
 * Two modes controlled by `collapsed` prop:
 *   expanded  → 240px, shows icon + label + user section
 *   collapsed → 64px, icon-only rail with tooltip labels
 *
 * Active route detected via usePathname().
 * Collapse toggled via useUiStore().toggleSidebarCollapsed().
 */

"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils/cn";
import { useUiStore } from "@/store/ui.store";
import { UserMenu } from "./UserMenu";
import { ROUTES } from "@/routes";

// ---------------------------------------------------------------------------
// Inline icons
// ---------------------------------------------------------------------------

function HomeIcon({ className }: { className?: string }) {
  return (
    <svg className={className} width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
      <polyline points="9 22 9 12 15 12 15 22" />
    </svg>
  );
}

function SparklesIcon({ className }: { className?: string }) {
  return (
    <svg className={className} width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M12 3l1.9 5.8 5.6.5-4.3 3.7 1.4 5.6L12 15.4l-4.6 3.2 1.4-5.6L4.5 9.3l5.6-.5z" />
      <path d="M19 3v4M21 5h-4M3 18v3M4.5 19.5h-3" />
    </svg>
  );
}

function UserIcon({ className }: { className?: string }) {
  return (
    <svg className={className} width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
      <circle cx="12" cy="7" r="4" />
    </svg>
  );
}

function ChevronLeftIcon({ className }: { className?: string }) {
  return (
    <svg className={className} width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <polyline points="15 18 9 12 15 6" />
    </svg>
  );
}

// ---------------------------------------------------------------------------
// Nav items config
// ---------------------------------------------------------------------------

const NAV_ITEMS = [
  { href: ROUTES.DASHBOARD, label: "Dashboard", Icon: HomeIcon },
  { href: ROUTES.PLAN,      label: "Plan a Trip", Icon: SparklesIcon },
  { href: ROUTES.PROFILE,   label: "Profile",   Icon: UserIcon },
] as const;

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

interface SidebarProps {
  collapsed?: boolean;
  className?: string;
}

export function Sidebar({ collapsed = false, className }: SidebarProps) {
  const pathname = usePathname();
  const { toggleSidebarCollapsed } = useUiStore();

  return (
    <aside
      aria-label="Main navigation"
      className={cn(
        "relative flex h-full flex-col border-r border-white/5 bg-surface-900",
        "transition-all duration-300 ease-in-out",
        collapsed ? "w-16" : "w-60",
        className,
      )}
    >
      {/* ── Logo ──────────────────────────────────────────────────── */}
      <div className={cn("flex h-14 shrink-0 items-center border-b border-white/5", collapsed ? "justify-center px-0" : "px-5")}>
        <Link href={ROUTES.DASHBOARD} className="flex items-center gap-2.5 min-w-0">
          {/* Logo mark */}
          <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-brand-500 to-brand-700 shadow-brand-glow text-white text-xs font-bold">
            V
          </span>
          {!collapsed && (
            <span className="text-sm font-bold tracking-tight text-slate-100 truncate">
              Voyage<span className="text-gradient">AI</span>
            </span>
          )}
        </Link>
      </div>

      {/* ── Navigation ────────────────────────────────────────────── */}
      <nav aria-label="Primary" className="flex flex-1 flex-col gap-1 overflow-y-auto px-2 py-4">
        {NAV_ITEMS.map(({ href, label, Icon }) => {
          const isActive = pathname === href || (href !== ROUTES.DASHBOARD && pathname.startsWith(href));
          return (
            <Link
              key={href}
              href={href}
              aria-current={isActive ? "page" : undefined}
              title={collapsed ? label : undefined}
              className={cn(
                "sidebar-item group relative",
                collapsed ? "justify-center px-0 py-2.5" : "px-3 py-2",
                isActive && "sidebar-item-active",
              )}
            >
              <Icon className={cn("shrink-0 transition-colors", isActive ? "text-brand-400" : "text-slate-500 group-hover:text-slate-300")} />
              {!collapsed && (
                <span className="truncate">{label}</span>
              )}
              {/* Tooltip on rail */}
              {collapsed && (
                <span className="pointer-events-none absolute left-14 z-50 hidden rounded-md bg-surface-800 px-2.5 py-1 text-xs font-medium text-slate-100 shadow-elevation-2 group-hover:block whitespace-nowrap border border-white/10">
                  {label}
                </span>
              )}
            </Link>
          );
        })}
      </nav>

      {/* ── User section ──────────────────────────────────────────── */}
      <div className="shrink-0 border-t border-white/5 p-2">
        <UserMenu collapsed={collapsed} />
      </div>

      {/* ── Collapse toggle ───────────────────────────────────────── */}
      <button
        type="button"
        aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        onClick={toggleSidebarCollapsed}
        className={cn(
          "absolute -right-3 top-[72px] flex h-6 w-6 items-center justify-center",
          "rounded-full border border-white/10 bg-surface-800 text-slate-400",
          "shadow-elevation-1 transition-colors hover:bg-surface-700 hover:text-slate-200",
          "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500",
          "z-10",
        )}
      >
        <ChevronLeftIcon className={cn("transition-transform duration-300", collapsed && "rotate-180")} />
      </button>
    </aside>
  );
}
