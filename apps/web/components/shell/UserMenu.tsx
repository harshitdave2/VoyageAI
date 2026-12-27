/**
 * UserMenu — avatar button + dropdown in the sidebar footer.
 *
 * Shows user name / email from auth store.
 * Actions: Profile, Sign out.
 */

"use client";

import { useState, useRef, useEffect } from "react";
import Link from "next/link";
import { cn } from "@/lib/utils/cn";
import { useAuth } from "@/hooks/useAuth";
import { ROUTES } from "@/routes";

function LogOutIcon() {
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
      <polyline points="16 17 21 12 16 7" />
      <line x1="21" y1="12" x2="9" y2="12" />
    </svg>
  );
}

function UserCircleIcon() {
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
      <circle cx="12" cy="7" r="4" />
    </svg>
  );
}

interface UserMenuProps {
  collapsed?: boolean;
}

export function UserMenu({ collapsed = false }: UserMenuProps) {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  // Close on outside click
  useEffect(() => {
    function handler(e: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, []);

  // Close on Escape
  useEffect(() => {
    function handler(e: KeyboardEvent) {
      if (e.key === "Escape") setOpen(false);
    }
    document.addEventListener("keydown", handler);
    return () => document.removeEventListener("keydown", handler);
  }, []);

  const initials = user?.full_name
    ? user.full_name.split(" ").map((n) => n[0]).slice(0, 2).join("").toUpperCase()
    : "?";

  return (
    <div className="relative" ref={menuRef}>
      <button
        type="button"
        id="user-menu-button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label="User menu"
        onClick={() => setOpen((o) => !o)}
        title={collapsed ? (user?.full_name ?? "Account") : undefined}
        className={cn(
          "flex w-full items-center gap-3 rounded-lg p-2 transition-colors",
          "hover:bg-surface-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500",
          collapsed && "justify-center",
        )}
      >
        {/* Avatar */}
        <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-brand-700 text-xs font-bold text-white">
          {initials}
        </span>

        {!collapsed && (
          <span className="flex min-w-0 flex-col text-left">
            <span className="truncate text-xs font-medium text-slate-200">
              {user?.full_name ?? "Loading…"}
            </span>
            <span className="truncate text-xs text-slate-500">
              {user?.email ?? ""}
            </span>
          </span>
        )}
      </button>

      {/* Dropdown */}
      {open && (
        <div
          role="menu"
          aria-labelledby="user-menu-button"
          className={cn(
            "absolute z-50 min-w-[180px] rounded-xl border border-white/10 bg-surface-800",
            "shadow-elevation-3 py-1",
            collapsed ? "bottom-0 left-14" : "bottom-full left-0 mb-1 w-full",
          )}
        >
          {user && (
            <div className="border-b border-white/5 px-3 py-2">
              <p className="text-xs font-medium text-slate-200 truncate">{user.full_name}</p>
              <p className="text-xs text-slate-500 truncate">{user.email}</p>
            </div>
          )}

          <Link
            href={ROUTES.PROFILE}
            role="menuitem"
            className="flex items-center gap-2.5 px-3 py-2 text-sm text-slate-300 hover:bg-surface-700 hover:text-slate-100 transition-colors"
            onClick={() => setOpen(false)}
          >
            <UserCircleIcon />
            Profile
          </Link>

          <button
            type="button"
            role="menuitem"
            className="flex w-full items-center gap-2.5 px-3 py-2 text-sm text-slate-300 hover:bg-surface-700 hover:text-danger-400 transition-colors"
            onClick={() => { setOpen(false); logout(); }}
          >
            <LogOutIcon />
            Sign out
          </button>
        </div>
      )}
    </div>
  );
}
