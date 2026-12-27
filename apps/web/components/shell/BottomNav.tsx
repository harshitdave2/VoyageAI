/**
 * BottomNav — mobile bottom tab bar (hidden md+).
 * Four tabs: Home, Plan, Trips, Profile.
 * Active tab uses brand color indicator.
 */

"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils/cn";
import { ROUTES } from "@/routes";

function HomeIcon({ className }: { className?: string }) {
  return <svg className={className} width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>;
}
function SparklesIcon({ className }: { className?: string }) {
  return <svg className={className} width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M12 3l1.9 5.8 5.6.5-4.3 3.7 1.4 5.6L12 15.4l-4.6 3.2 1.4-5.6L4.5 9.3l5.6-.5z"/><path d="M19 3v4M21 5h-4M3 18v3M4.5 19.5h-3"/></svg>;
}
function UserIcon({ className }: { className?: string }) {
  return <svg className={className} width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>;
}

const TABS = [
  { href: ROUTES.DASHBOARD, label: "Home",    Icon: HomeIcon },
  { href: ROUTES.PLAN,      label: "Plan",    Icon: SparklesIcon },
  { href: ROUTES.PROFILE,   label: "Profile", Icon: UserIcon },
] as const;

interface BottomNavProps {
  className?: string;
}

export function BottomNav({ className }: BottomNavProps) {
  const pathname = usePathname();

  return (
    <nav
      aria-label="Mobile navigation"
      className={cn(
        "flex h-[60px] items-stretch border-t border-white/5 bg-surface-950/95 backdrop-blur-md",
        className,
      )}
    >
      {TABS.map(({ href, label, Icon }) => {
        const isActive = pathname === href || (href !== ROUTES.DASHBOARD && pathname.startsWith(href));
        return (
          <Link
            key={href}
            href={href}
            aria-current={isActive ? "page" : undefined}
            className={cn(
              "flex flex-1 flex-col items-center justify-center gap-0.5 py-2 text-xs font-medium transition-colors",
              isActive ? "text-brand-400" : "text-slate-500 hover:text-slate-300",
            )}
          >
            {/* Active indicator dot */}
            <span className={cn("mb-0.5 h-0.5 w-5 rounded-full transition-all", isActive ? "bg-brand-400" : "bg-transparent")} aria-hidden="true" />
            <Icon className={isActive ? "text-brand-400" : undefined} />
            <span>{label}</span>
          </Link>
        );
      })}
    </nav>
  );
}
