/**
 * Login page — Phase 9B fully wired.
 *
 * Uses useAuth().login() to authenticate. On success, redirects to
 * the `returnUrl` query parameter (or /dashboard if none is set).
 *
 * The LoginForm is wrapped in <Suspense> because useSearchParams() requires
 * a Suspense boundary at the page boundary in Next.js 15 (static export).
 *
 * Error handling:
 *   - 401 → "Invalid email or password."
 *   - 422 → field-level validation errors from the backend
 *   - network_error / timeout → connection message
 *   - All others → err.message passthrough
 */

"use client";

import { Suspense, type FormEvent, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/hooks/useAuth";
import { Input } from "@/components/common";
import { Spinner } from "@/components/common";
import { isApiError } from "@/lib/api";
import { ROUTES } from "@/routes";

// ---------------------------------------------------------------------------
// Error helper
// ---------------------------------------------------------------------------

function resolveErrorMessage(err: unknown): string {
  if (isApiError(err)) {
    switch (err.code) {
      case "unauthorized":
        return "Invalid email or password. Please try again.";
      case "validation":
        return "Please check your input and try again.";
      case "network_error":
        return "Unable to reach the server. Check your connection.";
      case "timeout":
        return "The request timed out. Please try again.";
      default:
        return err.message || "Sign in failed. Please try again.";
    }
  }
  return "An unexpected error occurred.";
}

// ---------------------------------------------------------------------------
// Inner form — wrapped in Suspense (required by useSearchParams)
// ---------------------------------------------------------------------------

function LoginForm() {
  const { login, isLoading: authLoading } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);

  const isDisabled = submitting || authLoading;

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setServerError(null);
    setSubmitting(true);

    try {
      await login({ email: email.trim(), password });
      // On success — redirect to the originally requested URL or dashboard.
      const returnUrl = searchParams.get("returnUrl");
      const destination =
        returnUrl && /^\/(?![\/\\])/.test(returnUrl) ? returnUrl : ROUTES.DASHBOARD;
      router.replace(destination);
    } catch (err) {
      setServerError(resolveErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form
      id="login-form"
      onSubmit={handleSubmit}
      className="space-y-4"
      aria-label="Sign in form"
      noValidate
    >
      {/* Server error banner */}
      {serverError && (
        <div
          role="alert"
          aria-live="polite"
          className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-400"
        >
          {serverError}
        </div>
      )}

      <Input
        id="email"
        name="email"
        type="email"
        label="Email address"
        autoComplete="email"
        placeholder="you@example.com"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        disabled={isDisabled}
        required
      />

      <Input
        id="password"
        name="password"
        type="password"
        label="Password"
        autoComplete="current-password"
        placeholder="••••••••"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        disabled={isDisabled}
        required
      />

      <button
        id="login-submit"
        type="submit"
        disabled={isDisabled}
        className="flex w-full items-center justify-center gap-2 rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/50 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {submitting ? (
          <>
            <Spinner size="sm" className="text-white" />
            Signing in…
          </>
        ) : (
          "Sign in"
        )}
      </button>
    </form>
  );
}

// ---------------------------------------------------------------------------
// Page component
// ---------------------------------------------------------------------------

export default function LoginPage() {
  return (
    <div className="glass rounded-2xl p-8 shadow-xl">
      <div className="mb-6 text-center">
        <h1 className="text-xl font-bold text-slate-100">Welcome back</h1>
        <p className="mt-1 text-sm text-slate-400">
          Sign in to your VoyageAI account
        </p>
      </div>

      {/* Suspense is required for useSearchParams() in Next.js 15 */}
      <Suspense
        fallback={
          <div className="flex justify-center py-8">
            <Spinner label="Loading sign in form…" />
          </div>
        }
      >
        <LoginForm />
      </Suspense>

      <p className="mt-6 text-center text-sm text-slate-500">
        Don&apos;t have an account?{" "}
        <Link
          href={ROUTES.REGISTER}
          className="font-medium text-brand-400 hover:text-brand-300 transition-colors"
        >
          Create one
        </Link>
      </p>
    </div>
  );
}
