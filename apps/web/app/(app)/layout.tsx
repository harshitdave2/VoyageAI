/**
 * Authenticated app shell layout — Phase 9C.
 *
 * Replaced minimal Phase 9A top-bar with full AppShell:
 *   - Desktop: 240px persistent sidebar + scrollable content
 *   - Mobile: bottom nav + drawer sidebar + sticky header
 *   - Toaster mounted globally
 *
 * The (app) route group name is invisible in URLs.
 * Auth is enforced by middleware.ts (Layer 1) and AuthProvider (Layer 2).
 */

import type { Metadata } from "next";
import { AppShell } from "@/components/shell";

export const metadata: Metadata = {
  title: {
    template: "%s | VoyageAI",
    default: "Dashboard | VoyageAI",
  },
};

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return <AppShell>{children}</AppShell>;
}
