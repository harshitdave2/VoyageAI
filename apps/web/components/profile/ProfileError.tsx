"use client";

import { ErrorState } from "@/components/ui/ErrorState";

export interface ProfileErrorProps {
  message?: string;
  onRetry?: () => void;
}

export function ProfileError({ message = "Unable to load profile information.", onRetry }: ProfileErrorProps) {
  return (
    <ErrorState
      title="Profile Error"
      description={message}
      action={
        onRetry ? (
          <button
            type="button"
            onClick={onRetry}
            className="rounded-lg bg-brand-500 px-4 py-2 text-sm font-medium text-white hover:bg-brand-600 transition-colors"
          >
            Try Again
          </button>
        ) : undefined
      }
    />
  );
}
