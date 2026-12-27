/**
 * AppShell — authenticated application shell.
 *
 * Composes Sidebar (desktop), MobileSidebar (drawer), MobileHeader,
 * BottomNav, and Toaster into a single layout primitive.
 *
 * Mount once in app/(app)/layout.tsx.
 * All authenticated routes are rendered as children.
 *
 * Responsive strategy:
 *   md+   → persistent sidebar (240px expanded / 64px rail) + no bottom nav
 *   <md   → top mobile header + bottom tab nav + drawer sidebar
 */

"use client";

import { useEffect } from "react";
import { usePathname } from "next/navigation";
import { useAuthStore } from "@/store/auth.store";
import { useUiStore } from "@/store/ui.store";
import { Sidebar } from "./Sidebar";
import { MobileSidebar } from "./MobileSidebar";
import { MobileHeader } from "./MobileHeader";
import { BottomNav } from "./BottomNav";
import { Toaster } from "@/components/ui/Toaster";
import { PlannerNotice } from "./PlannerNotice";

interface AppShellProps {
  children: React.ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  const { sidebarOpen, sidebarCollapsed, setSidebarOpen } = useUiStore();
  const pathname = usePathname();
  const loadingSession = useAuthStore((s) => s.isLoading);

  // Close mobile drawer on route change
  useEffect(() => {
    setSidebarOpen(false);
  }, [pathname, setSidebarOpen]);

  // A direct /generate visit must wait for cookie refresh before opening SSE.
  if (loadingSession) {
    return <main role="status" className="grid min-h-screen place-items-center bg-surface-950 text-slate-200">Opening your trips…</main>;
  }

  return (
    <div className="flex h-screen overflow-hidden bg-surface-950">
      {/* ── Desktop sidebar ──────────────────────────────────────── */}
      <div className="hidden md:flex md:flex-shrink-0">
        <Sidebar collapsed={sidebarCollapsed} />
      </div>

      {/* ── Mobile drawer ────────────────────────────────────────── */}
      <MobileSidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      {/* ── Main content column ──────────────────────────────────── */}
      <div className="flex flex-1 flex-col overflow-hidden">
        {/* Mobile-only top bar */}
        <MobileHeader className="md:hidden" />

        {/* Scrollable content */}
        <main
          id="main-content"
          className="flex-1 overflow-y-auto bg-surface-950"
          tabIndex={-1}
        >
          <div className="mx-auto max-w-7xl px-4 py-6 md:px-6 lg:px-8 pb-20 md:pb-8">
            <PlannerNotice />
            {children}
          </div>
        </main>

        {/* Mobile-only bottom nav */}
        <BottomNav className="md:hidden" />
      </div>

      {/* ── Global toast notifications ────────────────────────────── */}
      <Toaster />
    </div>
  );
}
