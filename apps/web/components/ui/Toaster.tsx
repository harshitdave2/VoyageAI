/**
 * Toast & Toaster — notification display components.
 *
 * <Toast>   — renders a single notification item.
 * <Toaster> — fixed container that reads from useToastStore.
 *             Mount once in app/(app)/layout.tsx.
 *
 * Positioning: bottom-right on desktop, bottom-center on mobile
 * (above the bottom navigation bar).
 * Controlled via .toast-region CSS class in globals.css.
 */

"use client";

import { useEffect, useCallback } from "react";
import { useToastStore, type ToastItem, type ToastVariant } from "@/store/toast.store";
import { cn } from "@/lib/utils/cn";

// ---------------------------------------------------------------------------
// Variant config
// ---------------------------------------------------------------------------

const variantConfig: Record<
  ToastVariant,
  { container: string; icon: string; progressBar: string }
> = {
  info: {
    container: "border-brand-500/30 bg-surface-800",
    icon: "ℹ",
    progressBar: "bg-brand-500",
  },
  success: {
    container: "border-success-500/30 bg-surface-800",
    icon: "✓",
    progressBar: "bg-success-500",
  },
  warning: {
    container: "border-warning-500/30 bg-surface-800",
    icon: "⚠",
    progressBar: "bg-warning-500",
  },
  error: {
    container: "border-danger-500/30 bg-surface-800",
    icon: "✕",
    progressBar: "bg-danger-500",
  },
};

// ---------------------------------------------------------------------------
// Single Toast component
// ---------------------------------------------------------------------------

interface ToastProps {
  toast: ToastItem;
  onDismiss: (id: string) => void;
  onRemove: (id: string) => void;
}

function Toast({ toast, onDismiss, onRemove }: ToastProps) {
  const config = variantConfig[toast.variant];

  useEffect(() => {
    if (toast.duration === 0 || toast.dismissing) return;

    const timer = setTimeout(() => {
      onDismiss(toast.id);
    }, toast.duration);

    return () => clearTimeout(timer);
  }, [toast.id, toast.duration, toast.dismissing, onDismiss]);

  // After dismiss animation completes, remove from store
  useEffect(() => {
    if (!toast.dismissing) return;
    const timer = setTimeout(() => onRemove(toast.id), 200);
    return () => clearTimeout(timer);
  }, [toast.dismissing, toast.id, onRemove]);

  return (
    <div
      role="status"
      aria-live="polite"
      aria-atomic="true"
      className={cn(
        "pointer-events-auto relative flex w-full items-start gap-3 rounded-xl border px-4 py-3",
        "shadow-elevation-2 overflow-hidden",
        config.container,
        toast.dismissing ? "animate-toast-out" : "animate-toast-in",
      )}
    >
      {/* Icon */}
      <span aria-hidden="true" className="mt-0.5 shrink-0 text-sm font-bold">
        {config.icon}
      </span>

      {/* Content */}
      <div className="min-w-0 flex-1">
        {toast.title && (
          <p className="text-sm font-semibold text-slate-100">{toast.title}</p>
        )}
        <p className={cn("text-sm text-slate-300", toast.title && "mt-0.5")}>{toast.message}</p>
      </div>

      {/* Dismiss button */}
      <button
        type="button"
        aria-label="Dismiss notification"
        onClick={() => onDismiss(toast.id)}
        className="shrink-0 rounded p-0.5 text-slate-500 transition-colors hover:text-slate-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500"
      >
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" aria-hidden="true">
          <line x1="18" y1="6" x2="6" y2="18" />
          <line x1="6" y1="6" x2="18" y2="18" />
        </svg>
      </button>

      {/* Auto-dismiss progress bar */}
      {toast.duration > 0 && !toast.dismissing && (
        <div
          className={cn("absolute bottom-0 left-0 h-0.5 rounded-full", config.progressBar)}
          style={{
            width: "100%",
            animation: `toast-progress ${toast.duration}ms linear forwards`,
          }}
        />
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Toaster — mount once in layout
// ---------------------------------------------------------------------------

export function Toaster() {
  const { toasts, dismissToast, removeToast } = useToastStore();

  const handleDismiss = useCallback((id: string) => dismissToast(id), [dismissToast]);
  const handleRemove  = useCallback((id: string) => removeToast(id),  [removeToast]);

  if (toasts.length === 0) return null;

  return (
    <div
      className="toast-region"
      aria-label="Notifications"
      aria-live="polite"
    >
      {toasts.map((t) => (
        <Toast
          key={t.id}
          toast={t}
          onDismiss={handleDismiss}
          onRemove={handleRemove}
        />
      ))}
    </div>
  );
}

export { Toast };
