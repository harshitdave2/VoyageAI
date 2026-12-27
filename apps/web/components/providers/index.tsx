"use client";

/**
 * Global provider tree.
 *
 * Wraps the entire application. The composition order matters:
 *   QueryClientProvider  — must be outermost (auth may use queries)
 *   AuthProvider         — session context, needs QueryClient for /auth/me
 *
 * Add new providers here as features are introduced in later phases:
 *   Phase 9C: ThemeProvider (dark / light mode toggle)
 *   Phase 9C: ToastProvider (notification system)
 *
 * Keep this file free of business logic — it is pure composition.
 */

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";
import { buildQueryClientConfig } from "@/config/query";
import { AuthProvider } from "./AuthProvider";

interface ProvidersProps {
  children: ReactNode;
}

export function Providers({ children }: ProvidersProps) {
  // Create the QueryClient inside useState so each server render (and each
  // test) gets its own instance, preventing state leaking between requests.
  // Configuration is centralized in config/query.ts.
  const [queryClient] = useState(() => new QueryClient(buildQueryClientConfig()));

  return (
    <QueryClientProvider client={queryClient}>
      {/* Phase 9A: AuthProvider uses stub service (no-op). Phase 9B: real implementation. */}
      <AuthProvider>
        {children}
        {/* Phase 9C: <Toaster /> goes here */}
      </AuthProvider>
    </QueryClientProvider>
  );
}
