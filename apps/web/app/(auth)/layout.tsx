/**
 * PublicLayout — layout for unauthenticated routes (login, register).
 *
 * Applied to all routes under app/(auth)/.
 * The (auth) route group name is invisible in URLs — /login, /register.
 *
 * Design intent:
 *   - Centered content on a minimal background
 *   - No application chrome (no nav, no sidebar)
 *   - VoyageAI branding without persistent navigation
 *
 * Phase 9B: This layout will redirect to /dashboard if the user already
 * has a valid session (prevent authenticated users from seeing login).
 *
 * Phase 9C: Add theme-consistent background gradient/pattern here.
 */

import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: {
    template: "%s | VoyageAI",
    default: "VoyageAI",
  },
};

export default function PublicLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-surface-950 px-4">
      {/* Brand mark */}
      <div className="mb-8">
        <Link
          href="/"
          className="text-2xl font-bold tracking-tight text-slate-100"
        >
          Voyage<span className="text-gradient">AI</span>
        </Link>
      </div>

      {/* Auth card slot */}
      <div className="w-full max-w-sm">{children}</div>

      {/* Footer */}
      <p className="mt-8 text-xs text-slate-600">
        © {new Date().getFullYear()} VoyageAI. All rights reserved.
      </p>
    </div>
  );
}
