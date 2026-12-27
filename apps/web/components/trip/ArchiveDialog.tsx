"use client";

import { Button } from "@/components/ui";

export interface ArchiveDialogProps {
  isOpen: boolean;
  onConfirm: () => void;
  onClose: () => void;
  isArchiving: boolean;
  disabled?: boolean;
}

export function ArchiveDialog({
  isOpen,
  onConfirm,
  onClose,
  isArchiving,
  disabled,
}: ArchiveDialogProps) {
  if (!isOpen) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="archive-dialog-title"
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm animate-fade-in"
    >
      <div className="bg-surface-900 border border-white/10 rounded-2xl p-6 max-w-md w-full shadow-elevation-3">
        {/* Icon */}
        <div className="w-12 h-12 rounded-full bg-warning-600/10 border border-warning-600/20 flex items-center justify-center mb-4">
          <svg
            className="w-6 h-6 text-warning-400"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M5 8h14M5 8a2 2 0 110-4h14a2 2 0 110 4M5 8v10a2 2 0 002 2h10a2 2 0 002-2V8m-9 4h4"
            />
          </svg>
        </div>

        <h3
          id="archive-dialog-title"
          className="text-xl font-semibold text-slate-100 mb-2"
        >
          Archive Trip
        </h3>

        {disabled ? (
          <div className="flex items-start gap-3 p-3 rounded-lg bg-warning-900/20 border border-warning-700/30 mb-6">
            <svg
              className="w-5 h-5 text-warning-400 mt-0.5 shrink-0"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={2}
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
              />
            </svg>
            <p className="text-warning-300 text-sm">
              Archiving trips is not yet supported by the server. This feature
              will be available in a future update.
            </p>
          </div>
        ) : (
          <p className="text-slate-400 mb-6">
            Are you sure you want to archive this trip? It will be hidden from
            your active trips but can be restored later.
          </p>
        )}

        <div className="flex justify-end gap-3">
          <Button
            variant="secondary"
            onClick={onClose}
            id="archive-dialog-close"
          >
            {disabled ? "Close" : "Cancel"}
          </Button>
          {!disabled && (
            <Button
              variant="primary"
              onClick={onConfirm}
              disabled={isArchiving}
              isLoading={isArchiving}
              loadingLabel="Archiving…"
              id="archive-dialog-confirm"
            >
              {isArchiving ? "Archiving..." : "Archive Trip"}
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}
