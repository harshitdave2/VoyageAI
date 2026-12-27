/**
 * ErrorBoundary — React class component for catching render-time errors.
 *
 * Wraps subtrees to prevent an uncaught render error from crashing the
 * entire application. Renders a fallback UI while keeping the rest of
 * the app functional.
 *
 * Next.js App Router provides its own error.tsx convention for route-level
 * error boundaries. Use this component for more granular, component-level
 * boundaries (e.g., wrapping individual widgets on a page).
 *
 * Usage:
 *   <ErrorBoundary fallback={<ErrorFallback />}>
 *     <TripsGrid />
 *   </ErrorBoundary>
 *
 *   // With custom fallback:
 *   <ErrorBoundary
 *     fallback={({ error, resetError }) => (
 *       <Alert variant="error">{error.message}</Alert>
 *     )}
 *   >
 *     <TripDetail />
 *   </ErrorBoundary>
 *
 * Phase 9C: Integrate with toast system to report errors.
 * Phase 9D: Add error reporting service (e.g., Sentry) in componentDidCatch.
 */

"use client";

import { Component, type ReactNode, type ErrorInfo } from "react";
import { ErrorFallback } from "./ErrorFallback";

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface ErrorBoundaryFallbackProps {
  error: Error;
  resetError: () => void;
}

type FallbackType =
  | ReactNode
  | ((props: ErrorBoundaryFallbackProps) => ReactNode);

export interface ErrorBoundaryProps {
  children: ReactNode;
  /**
   * What to render when an error is caught.
   * Accepts either a static ReactNode or a render function.
   * Defaults to <ErrorFallback />.
   */
  fallback?: FallbackType;
  /**
   * Called when an error is caught. Use for logging.
   * Phase 9D: Wire to Sentry.captureException(error, { extra: info }).
   */
  onError?: (error: Error, info: ErrorInfo) => void;
}

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export class ErrorBoundary extends Component<
  ErrorBoundaryProps,
  ErrorBoundaryState
> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, error: null };
    this.resetError = this.resetError.bind(this);
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    // Phase 9D: Sentry.captureException(error, { extra: { componentStack: info.componentStack } });
    console.error("[ErrorBoundary] Caught error:", error, info);
    this.props.onError?.(error, info);
  }

  resetError(): void {
    this.setState({ hasError: false, error: null });
  }

  render(): ReactNode {
    if (!this.state.hasError || !this.state.error) {
      return this.props.children;
    }

    const { fallback = <ErrorFallback error={this.state.error} resetError={this.resetError} /> } = this.props;

    if (typeof fallback === "function") {
      return fallback({
        error: this.state.error,
        resetError: this.resetError,
      });
    }

    return fallback;
  }
}
