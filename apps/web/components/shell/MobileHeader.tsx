/**
 * MobileHeader — sticky top bar shown only on mobile (hidden md+).
 * Contains: hamburger menu, logo, and user avatar trigger.
 */

"use client";

import Link from "next/link";
import { cn } from "@/lib/utils/cn";
import { useUiStore } from "@/store/ui.store";
import { useAuth } from "@/hooks/useAuth";
import { ROUTES } from "@/routes";

function MenuIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <line x1="3" y1="12" x2="21" y2="12" />
      <line x1="3" y1="6"  x2="21" y2="6"  />
      <line x1="3" y1="18" x2="21" y2="18" />
    </svg>
  );
}

interface MobileHeaderProps {
  className?: string;
}

export function MobileHeader({ className }: MobileHeaderProps) {
  const { toggleSidebar } = useUiStore();
  const { user } = useAuth();

  const initials = user?.full_name
    ? user.full_name.split(" ").map((n) => n[0]).slice(0, 2).join("").toUpperCase()
    : "?";

  return (
    <header
      className={cn(
        "sticky top-0 z-30 flex h-14 items-center justify-between",
        "border-b border-white/5 bg-surface-950/90 px-4 backdrop-blur-md",
        className,
      )}
    >
      {/* Hamburger */}
      <button
        type="button"
        id="mobile-menu-button"
        aria-label="Open navigation menu"
        onClick={toggleSidebar}
        className="rounded-lg p-2 text-slate-400 hover:bg-surface-800 hover:text-slate-200 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500"
      >
        <MenuIcon />
      </button>

      {/* Logo */}
      <Link href={ROUTES.DASHBOARD} className="text-sm font-bold tracking-tight text-slate-100">
        Voyage<span className="text-gradient">AI</span>
      </Link>

      {/* Avatar */}
      <Link
        href={ROUTES.PROFILE}
        aria-label="Go to profile"
        className="flex h-8 w-8 items-center justify-center rounded-full bg-brand-700 text-xs font-bold text-white hover:bg-brand-600 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500"
      >
        {initials}
      </Link>
    </header>
  );
}
