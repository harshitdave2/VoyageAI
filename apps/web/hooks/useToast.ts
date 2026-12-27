/**
 * useToast — convenience hook for emitting toast notifications.
 *
 * Usage:
 *   const { toast } = useToast();
 *
 *   toast.success("Trip saved!");
 *   toast.error("Failed to save trip.");
 *   toast.info("Your session will expire soon.", { title: "Heads up", duration: 8000 });
 *   toast.warning("Budget limit reached.");
 *
 *   // Persist until dismissed:
 *   toast.error("Critical error.", { duration: 0 });
 */

"use client";

import { useToastStore, type ToastVariant } from "@/store/toast.store";

interface ToastOptions {
  title?: string;
  /** Duration in ms. Default 4000. Pass 0 to persist. */
  duration?: number;
}

function makeEmitter(variant: ToastVariant) {
  return (message: string, options: ToastOptions = {}) => {
    useToastStore.getState().addToast({
      variant,
      message,
      title: options.title,
      duration: options.duration ?? 4000,
    });
  };
}

export function useToast() {
  return {
    toast: {
      info:    makeEmitter("info"),
      success: makeEmitter("success"),
      warning: makeEmitter("warning"),
      error:   makeEmitter("error"),
    },
  };
}
