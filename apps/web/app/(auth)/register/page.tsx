/**
 * Register page — Phase 9B.
 *
 * Creates a new VoyageAI account. The backend auto-issues tokens on
 * successful registration so the user is immediately authenticated —
 * no second login call is needed.
 *
 * After success, redirects to /dashboard.
 *
 * Error handling:
 *   - 409 → email already registered
 *   - 422 → field-level validation (backend enforces password strength)
 *   - network_error / timeout → connection message
 */

"use client";

import { type FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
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
      case "conflict":
        return "An account with this email already exists. Try signing in instead.";
      case "validation": {
        // Surface the first field error if available.
        const fields = err.getFieldErrors();
        const first = Object.values(fields)[0];
        return first ?? "Please check your input and try again.";
      }
      case "network_error":
        return "Unable to reach the server. Check your connection.";
      case "timeout":
        return "The request timed out. Please try again.";
      default:
        return err.message || "Registration failed. Please try again.";
    }
  }
  return "An unexpected error occurred.";
}

// ---------------------------------------------------------------------------
// Page component
// ---------------------------------------------------------------------------

export default function RegisterPage() {
  const { register, isLoading: authLoading } = useAuth();
  const router = useRouter();

  const [fullName, setFullName] = useState("");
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
      await register({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
      });
      // Backend auto-issues tokens — user is immediately authenticated.
      router.replace(ROUTES.DASHBOARD);
    } catch (err) {
      setServerError(resolveErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="glass rounded-2xl p-8 shadow-xl">
      <div className="mb-6 text-center">
        <h1 className="text-xl font-bold text-slate-100">Create your account</h1>
        <p className="mt-1 text-sm text-slate-400">
          Start planning your perfect trip
        </p>
      </div>

      <form
        id="register-form"
        onSubmit={handleSubmit}
        className="space-y-4"
        aria-label="Create account form"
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
          id="full-name"
          name="full_name"
          type="text"
          label="Full name"
          autoComplete="name"
          placeholder="Jane Smith"
          value={fullName}
          onChange={(e) => setFullName(e.target.value)}
          disabled={isDisabled}
          required
          minLength={1}
          maxLength={255}
        />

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
          autoComplete="new-password"
          placeholder="••••••••"
          helperText="At least 8 characters with uppercase, lowercase, and a number."
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          disabled={isDisabled}
          required
          minLength={8}
          maxLength={128}
        />

        <button
          id="register-submit"
          type="submit"
          disabled={isDisabled}
          className="flex w-full items-center justify-center gap-2 rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/50 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {submitting ? (
            <>
              <Spinner size="sm" className="text-white" />
              Creating account…
            </>
          ) : (
            "Create account"
          )}
        </button>
      </form>

      <p className="mt-6 text-center text-sm text-slate-500">
        Already have an account?{" "}
        <Link
          href={ROUTES.LOGIN}
          className="font-medium text-brand-400 hover:text-brand-300 transition-colors"
        >
          Sign in
        </Link>
      </p>
    </div>
  );
}
