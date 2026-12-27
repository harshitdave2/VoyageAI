"use client";

import { Button } from "@/components/ui";

export interface DuplicateDialogProps {
  isOpen: boolean;
  onConfirm: () => void;
  onClose: () => void;
  isDuplicating: boolean;
  tripName?: string;
}

export function DuplicateDialog({
  isOpen,
  onConfirm,
  onClose,
  isDuplicating,
  tripName,
}: DuplicateDialogProps) {
  if (!isOpen) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="duplicate-dialog-title"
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
              d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"
            />
          </svg>
        </div>

        <h3
          id="duplicate-dialog-title"
          className="text-xl font-semibold text-slate-100 mb-2"
        >
          Duplicate Trip
        </h3>
        <p className="text-slate-400 mb-6">
          This will create a new trip with the same destination, budget, and
          preferences{tripName ? ` as "${tripName}"` : ""}. You can adjust
          dates and other details before finalizing it.
        </p>

        {/* Info callout */}
        <div className="flex items-start gap-2 p-3 mb-6 rounded-lg bg-brand-900/20 border border-brand-700/30">
          <svg
            className="w-4 h-4 text-brand-400 mt-0.5 shrink-0"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
            />
          </svg>
          <p className="text-brand-300 text-xs">
            The new trip will start in <strong>Draft</strong> status. No
            itinerary will be generated automatically.
          </p>
        </div>

        <div className="flex justify-end gap-3">
          <Button
            variant="secondary"
            onClick={onClose}
            disabled={isDuplicating}
            id="duplicate-dialog-cancel"
          >
            Cancel
          </Button>
          <Button
            variant="primary"
            onClick={onConfirm}
            disabled={isDuplicating}
            isLoading={isDuplicating}
            loadingLabel="Duplicating…"
            id="duplicate-dialog-confirm"
          >
            {isDuplicating ? "Duplicating..." : "Duplicate"}
          </Button>
        </div>
      </div>
    </div>
  );
}
