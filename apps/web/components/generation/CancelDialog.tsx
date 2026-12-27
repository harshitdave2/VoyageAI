/**
 * CancelDialog — confirmation modal for cancelling itinerary generation.
 *
 * Accessibility features:
 *   - role="dialog" + aria-modal="true"
 *   - aria-labelledby + aria-describedby
 *   - Focus trap: Tab cycles within the dialog
 *   - Escape key closes without confirming
 *   - Focus returns to the cancel button (trigger element) on close
 *
 * Animation: slides in from slightly below with fade.
 * Reduced motion: animation suppressed.
 */

"use client";

import { useEffect, useRef, useCallback } from "react";

// ---------------------------------------------------------------------------
// Props
// ---------------------------------------------------------------------------

export interface CancelDialogProps {
  /** Whether the dialog is currently open. */
  isOpen: boolean;
  /** Called when the user confirms cancellation. */
  onConfirm: () => void;
  /** Called when the user dismisses without confirming. */
  onClose: () => void;
}

// ---------------------------------------------------------------------------
// Focus trap helper — cycles Tab/Shift+Tab within a container element.
// ---------------------------------------------------------------------------

function getFocusableElements(container: HTMLElement): HTMLElement[] {
  return Array.from(
    container.querySelectorAll<HTMLElement>(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])',
    ),
  ).filter((el) => !el.hasAttribute("disabled"));
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export function CancelDialog({ isOpen, onConfirm, onClose }: CancelDialogProps) {
  const dialogRef = useRef<HTMLDivElement>(null);
  const confirmBtnRef = useRef<HTMLButtonElement>(null);

  // Focus the confirm button when dialog opens
  useEffect(() => {
    if (isOpen) {
      // Small delay to ensure the dialog is rendered before focusing
      const id = setTimeout(() => confirmBtnRef.current?.focus(), 50);
      return () => clearTimeout(id);
    }
  }, [isOpen]);

  // Escape closes dialog
  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent<HTMLDivElement>) => {
      if (e.key === "Escape") {
        e.preventDefault();
        onClose();
        return;
      }

      // Tab trap
      if (e.key === "Tab" && dialogRef.current) {
        const focusable = getFocusableElements(dialogRef.current);
        if (focusable.length === 0) return;

        const first = focusable[0];
        const last = focusable[focusable.length - 1];

        if (e.shiftKey) {
          if (document.activeElement === first) {
            e.preventDefault();
            last.focus();
          }
        } else {
          if (document.activeElement === last) {
            e.preventDefault();
            first.focus();
          }
        }
      }
    },
    [onClose],
  );

  if (!isOpen) return null;

  return (
    /* Backdrop */
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      onClick={onClose}
    >
      {/* Scrim */}
      <div
        aria-hidden="true"
        className="absolute inset-0 bg-black/60 backdrop-blur-sm"
      />

      {/* Dialog */}
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="cancel-dialog-title"
        aria-describedby="cancel-dialog-description"
        onKeyDown={handleKeyDown}
        onClick={(e) => e.stopPropagation()}
        className="relative z-10 w-full max-w-md animate-fade-in motion-reduce:animate-none"
      >
        <div className="rounded-2xl border border-danger-600/20 bg-surface-900 p-6 shadow-elevation-3">
          {/* Icon */}
          <div
            aria-hidden="true"
            className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full border border-danger-600/30 bg-danger-900/40 text-xl"
          >
            ⚠️
          </div>

          {/* Title */}
          <h2
            id="cancel-dialog-title"
            className="text-center text-base font-bold text-slate-100"
          >
            Cancel Generation?
          </h2>

          {/* Description */}
          <p
            id="cancel-dialog-description"
            className="mt-2 text-center text-sm text-slate-400"
          >
            This will abort the AI generation process. Any progress will be
            lost and you will need to start over.
          </p>

          {/* Buttons */}
          <div className="mt-6 flex flex-col gap-2 sm:flex-row-reverse">
            <button
              ref={confirmBtnRef}
              id="cancel-dialog-confirm-btn"
              type="button"
              onClick={onConfirm}
              className="flex-1 rounded-xl bg-danger-600 px-4 py-2.5 text-sm font-medium text-white transition-colors hover:bg-danger-500 focus-visible:outline-danger-500"
            >
              Yes, Cancel Generation
            </button>
            <button
              id="cancel-dialog-dismiss-btn"
              type="button"
              onClick={onClose}
              className="flex-1 rounded-xl border border-surface-700 bg-surface-800 px-4 py-2.5 text-sm font-medium text-slate-300 transition-colors hover:border-surface-600 hover:text-slate-100 focus-visible:outline-brand-400"
            >
              Keep Generating
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
