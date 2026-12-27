"use client";

import { Button } from "@/components/ui";

export interface DeleteDialogProps {
  isOpen: boolean;
  onConfirm: () => void;
  onClose: () => void;
  isDeleting: boolean;
  tripName?: string;
}

export function DeleteDialog({
  isOpen,
  onConfirm,
  onClose,
  isDeleting,
  tripName,
}: DeleteDialogProps) {
  if (!isOpen) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="delete-dialog-title"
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
              d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
            />
          </svg>
        </div>

        <h3
          id="delete-dialog-title"
          className="text-xl font-semibold text-slate-100 mb-2"
        >
          Delete Trip
        </h3>
        <p className="text-slate-400 mb-6">
          Are you sure you want to delete{" "}
          {tripName ? (
            <span className="text-slate-200 font-medium">{tripName}</span>
          ) : (
            "this trip"
          )}
          ? This action cannot be undone and all associated itinerary data will
          be permanently lost.
        </p>

        <div className="flex justify-end gap-3">
          <Button
            variant="secondary"
            onClick={onClose}
            disabled={isDeleting}
            id="delete-dialog-cancel"
          >
            Cancel
          </Button>
          <Button
            variant="danger"
            onClick={onConfirm}
            disabled={isDeleting}
            isLoading={isDeleting}
            loadingLabel="Deleting…"
            id="delete-dialog-confirm"
          >
            {isDeleting ? "Deleting..." : "Delete Trip"}
          </Button>
        </div>
      </div>
    </div>
  );
}
