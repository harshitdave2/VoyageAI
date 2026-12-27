/**
 * toast.store tests.
 */

import { describe, it, expect, beforeEach } from "vitest";
import { useToastStore } from "@/store/toast.store";

// Reset store state before each test
beforeEach(() => {
  useToastStore.setState({ toasts: [] });
});

describe("toast.store", () => {
  describe("addToast", () => {
    it("adds a toast to the store", () => {
      const { addToast } = useToastStore.getState();
      addToast({ variant: "success", message: "Saved!", duration: 4000 });
      expect(useToastStore.getState().toasts).toHaveLength(1);
    });

    it("returns a unique string id", () => {
      const { addToast } = useToastStore.getState();
      const id1 = addToast({ variant: "info", message: "A", duration: 4000 });
      const id2 = addToast({ variant: "info", message: "B", duration: 4000 });
      expect(typeof id1).toBe("string");
      expect(id1).not.toBe(id2);
    });

    it("stores correct variant and message", () => {
      const { addToast } = useToastStore.getState();
      addToast({ variant: "error", message: "Failed!", duration: 4000 });
      const toast = useToastStore.getState().toasts[0];
      expect(toast.variant).toBe("error");
      expect(toast.message).toBe("Failed!");
    });

    it("starts with dismissing=false", () => {
      const { addToast } = useToastStore.getState();
      addToast({ variant: "warning", message: "Careful!", duration: 4000 });
      expect(useToastStore.getState().toasts[0].dismissing).toBe(false);
    });

    it("stores optional title", () => {
      const { addToast } = useToastStore.getState();
      addToast({ variant: "info", message: "Body", title: "Heading", duration: 4000 });
      expect(useToastStore.getState().toasts[0].title).toBe("Heading");
    });

    it("accumulates multiple toasts", () => {
      const { addToast } = useToastStore.getState();
      addToast({ variant: "info", message: "A", duration: 4000 });
      addToast({ variant: "info", message: "B", duration: 4000 });
      addToast({ variant: "info", message: "C", duration: 4000 });
      expect(useToastStore.getState().toasts).toHaveLength(3);
    });
  });

  describe("dismissToast", () => {
    it("marks the toast as dismissing", () => {
      const { addToast, dismissToast } = useToastStore.getState();
      const id = addToast({ variant: "success", message: "Done", duration: 4000 });
      dismissToast(id);
      const toast = useToastStore.getState().toasts.find((t) => t.id === id);
      expect(toast?.dismissing).toBe(true);
    });

    it("does not remove the toast immediately", () => {
      const { addToast, dismissToast } = useToastStore.getState();
      const id = addToast({ variant: "success", message: "Done", duration: 4000 });
      dismissToast(id);
      expect(useToastStore.getState().toasts).toHaveLength(1);
    });

    it("only marks the targeted toast as dismissing", () => {
      const { addToast, dismissToast } = useToastStore.getState();
      const id1 = addToast({ variant: "info", message: "A", duration: 4000 });
      addToast({ variant: "info", message: "B", duration: 4000 });
      dismissToast(id1);
      const toasts = useToastStore.getState().toasts;
      expect(toasts.find((t) => t.id === id1)?.dismissing).toBe(true);
      expect(toasts.find((t) => t.message === "B")?.dismissing).toBe(false);
    });
  });

  describe("removeToast", () => {
    it("removes the toast from the store", () => {
      const { addToast, removeToast } = useToastStore.getState();
      const id = addToast({ variant: "success", message: "Done", duration: 4000 });
      removeToast(id);
      expect(useToastStore.getState().toasts).toHaveLength(0);
    });

    it("only removes the targeted toast", () => {
      const { addToast, removeToast } = useToastStore.getState();
      const id1 = addToast({ variant: "info", message: "A", duration: 4000 });
      addToast({ variant: "info", message: "B", duration: 4000 });
      removeToast(id1);
      expect(useToastStore.getState().toasts).toHaveLength(1);
      expect(useToastStore.getState().toasts[0].message).toBe("B");
    });
  });
});
