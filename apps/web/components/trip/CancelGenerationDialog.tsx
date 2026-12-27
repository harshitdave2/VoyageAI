"use client";

import { Button } from "@/components/ui";

export interface CancelGenerationDialogProps {
  isOpen: boolean;
  onConfirm: () => void;
  onClose: () => void;
  isCanceling: boolean;
  /** If true, the cancel endpoint is unavailable — disables confirm and shows messaging. */
  disabled?: boolean;
}

export function CancelGenerationDialog({
  isOpen,
  onConfirm,
  onClose,
  isCanceling,
  disabled,
}: CancelGenerationDialogProps) {
  if (!isOpen) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="cancel-generation-dialog-title"
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm animate-fade-in"
    >
      <div className="bg-surface-900 border border-white/10 rounded-2xl p-6 max-w-md w-full shadow-elevation-3">
        {/* Icon */}
        <div className="w-12 h-12 rounded-full bg-danger-600/10 border border-danger-600/20 flex items-center justify-center mb-4">
          <svg
            className="w-6 h-6 text-danger-400"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M18.364 18.364A9 9 0 005.636 5.636m12.728 12.728A9 9 0 015.636 5.636m12.728 12.728L5.636 5.636"
            />
          </svg>
        </div>

        <h3
          id="cancel-generation-dialog-title"
          className="text-xl font-semibold text-slate-100 mb-2"
        >
          Cancel Generation
        </h3>

        {disabled ? (
          <div className="flex items-start gap-3 p-3 rounded-lg bg-surface-800 border border-white/5 mb-6">
            <svg
              className="w-5 h-5 text-slate-400 mt-0.5 shrink-0"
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
            <p className="text-slate-400 text-sm">
              Cancelling generation is not currently supported. The server will
              complete or fail the generation automatically.
            </p>
          </div>
        ) : (
          <p className="text-slate-400 mb-6">
            Are you sure you want to cancel the itinerary generation? This will
            stop the AI process. The trip will revert to{" "}
            <strong className="text-slate-300">Draft</strong> status.
          </p>
        )}

        <div className="flex justify-end gap-3">
          <Button
            variant="secondary"
            onClick={onClose}
            disabled={isCanceling}
            id="cancel-generation-dialog-close"
          >
            {disabled ? "Close" : "Go Back"}
          </Button>
          {!disabled && (
            <Button
              variant="danger"
              onClick={onConfirm}
              disabled={isCanceling}
              isLoading={isCanceling}
              loadingLabel="Canceling…"
              id="cancel-generation-dialog-confirm"
            >
              {isCanceling ? "Canceling..." : "Cancel Generation"}
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}
