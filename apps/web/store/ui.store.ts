/**
 * UI store — Zustand global state for UI-level concerns.
 *
 * Holds transient UI state that:
 *   - Is not tied to server data (use React Query for that)
 *   - Needs to be shared across layout boundaries
 *   - Does not need persistence across page loads
 *
 * Examples: sidebar open/closed, active modal, global toast queue.
 *
 * Phase 9C: Expand with toast notifications.
 * Phase 9D: Expand with trip wizard step tracking.
 *
 * Usage:
 *   import { useUiStore } from "@/store";
 *   const { sidebarOpen, toggleSidebar } = useUiStore();
 */

import { create } from "zustand";

// ---------------------------------------------------------------------------
// State shape
// ---------------------------------------------------------------------------

interface UiState {
  /** Whether the sidebar navigation drawer is open (mobile). */
  sidebarOpen: boolean;
  /** Whether the desktop sidebar is collapsed to icon-only rail (64px). */
  sidebarCollapsed: boolean;
  /**
   * The identifier of the currently active modal, or null if none is open.
   * Use descriptive IDs: "confirm-delete-trip", "share-trip", etc.
   */
  activeModal: string | null;
  /** Data payload passed to the active modal (type-erased; narrow in the modal component). */
  modalPayload: unknown | null;
}

interface UiActions {
  /** Toggle the mobile sidebar open/closed. */
  toggleSidebar: () => void;
  /** Explicitly set sidebar state. */
  setSidebarOpen: (open: boolean) => void;
  /** Toggle the desktop sidebar between expanded (240px) and collapsed rail (64px). */
  toggleSidebarCollapsed: () => void;
  /** Open a modal by ID, optionally passing a payload. */
  openModal: (id: string, payload?: unknown) => void;
  /** Close the active modal and clear its payload. */
  closeModal: () => void;
}

// ---------------------------------------------------------------------------
// Store
// ---------------------------------------------------------------------------

export const useUiStore = create<UiState & UiActions>()((set) => ({
  sidebarOpen: false,
  sidebarCollapsed: false,
  activeModal: null,
  modalPayload: null,

  toggleSidebar: () =>
    set((state) => ({ sidebarOpen: !state.sidebarOpen })),

  setSidebarOpen: (open) =>
    set({ sidebarOpen: open }),

  toggleSidebarCollapsed: () =>
    set((state) => ({ sidebarCollapsed: !state.sidebarCollapsed })),

  openModal: (id, payload = null) =>
    set({ activeModal: id, modalPayload: payload }),

  closeModal: () =>
    set({ activeModal: null, modalPayload: null }),
}));
