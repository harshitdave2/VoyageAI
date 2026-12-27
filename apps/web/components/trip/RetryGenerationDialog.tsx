"use client";

import { Button } from "@/components/ui";

export interface RetryGenerationDialogProps {
  isOpen: boolean;
  onConfirm: () => void;
  onClose: () => void;
  isRetrying: boolean;
}

export function RetryGenerationDialog({
  isOpen,
  onConfirm,
  onClose,
  isRetrying,
}: RetryGenerationDialogProps) {
  if (!isOpen) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="retry-generation-dialog-title"
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm animate-fade-in"
    >
      <div className="bg-surface-900 border border-white/10 rounded-2xl p-6 max-w-md w-full shadow-elevation-3">
        {/* Icon */}
        <div className="w-12 h-12 rounded-full bg-brand-600/10 border border-brand-600/20 flex items-center justify-center mb-4">
          <svg
            className="w-6 h-6 text-brand-400"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
            />
          </svg>
        </div>

        <h3
          id="retry-generation-dialog-title"
          className="text-xl font-semibold text-slate-100 mb-2"
        >
          Retry Generation
        </h3>
        <p className="text-slate-400 mb-6">
          Do you want to retry generating the itinerary for this trip? This
          will restart the AI process from the beginning.
        </p>

        <div className="flex justify-end gap-3">
          <Button
            variant="secondary"
            onClick={onClose}
            disabled={isRetrying}
            id="retry-generation-dialog-cancel"
          >
            Cancel
          </Button>
          <Button
            variant="primary"
            onClick={onConfirm}
            disabled={isRetrying}
            isLoading={isRetrying}
            loadingLabel="Starting…"
            id="retry-generation-dialog-confirm"
          >
            {isRetrying ? "Starting..." : "Retry"}
          </Button>
        </div>
      </div>
    </div>
  );
}
