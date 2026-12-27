/**
 * toast.store.ts — Zustand store for global toast notifications.
 *
 * Phase 9C: Used by useToast() hook and consumed by <Toaster>.
 *
 * Usage (via hook):
 *   const { toast } = useToast();
 *   toast.success("Trip saved!");
 *   toast.error("Something went wrong.");
 */

import { create } from "zustand";

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export type ToastVariant = "info" | "success" | "warning" | "error";

export interface ToastItem {
  id: string;
  variant: ToastVariant;
  title?: string;
  message: string;
  /** Auto-dismiss duration in ms. 0 = persist until manually dismissed. */
  duration: number;
  /** True when dismiss animation is playing (before removal). */
  dismissing: boolean;
}

interface ToastState {
  toasts: ToastItem[];
}

interface ToastActions {
  addToast: (toast: Omit<ToastItem, "id" | "dismissing">) => string;
  dismissToast: (id: string) => void;
  removeToast: (id: string) => void;
}

// ---------------------------------------------------------------------------
// Store
// ---------------------------------------------------------------------------

let _nextId = 1;

export const useToastStore = create<ToastState & ToastActions>()((set) => ({
  toasts: [],

  addToast: (toast) => {
    const id = `toast-${_nextId++}`;
    set((state) => ({
      toasts: [...state.toasts, { ...toast, id, dismissing: false }],
    }));
    return id;
  },

  dismissToast: (id) => {
    // Mark as dismissing first (triggers exit animation)
    set((state) => ({
      toasts: state.toasts.map((t) =>
        t.id === id ? { ...t, dismissing: true } : t,
      ),
    }));
  },

  removeToast: (id) => {
    set((state) => ({
      toasts: state.toasts.filter((t) => t.id !== id),
    }));
  },
}));
