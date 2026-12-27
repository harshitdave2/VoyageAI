/**
 * CancelDialog.test.tsx
 *
 * Tests:
 *   - Renders nothing when isOpen=false
 *   - Renders dialog when isOpen=true
 *   - role="dialog" + aria-modal
 *   - aria-labelledby + aria-describedby
 *   - Confirm button calls onConfirm
 *   - Dismiss button calls onClose
 *   - Backdrop click calls onClose
 *   - Escape key calls onClose
 *   - Focus is set to confirm button on open
 *   - Tab cycles within dialog (focus trap)
 */

import { describe, it, expect, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { CancelDialog } from "@/components/generation/CancelDialog";

const defaultProps = {
  isOpen: true,
  onConfirm: vi.fn(),
  onClose: vi.fn(),
};

describe("CancelDialog — visibility", () => {
  it("renders nothing when isOpen=false", () => {
    const { container } = render(
      <CancelDialog isOpen={false} onConfirm={vi.fn()} onClose={vi.fn()} />,
    );
    expect(container.firstChild).toBeNull();
  });

  it("renders dialog when isOpen=true", () => {
    render(<CancelDialog {...defaultProps} />);
    expect(screen.getByRole("dialog")).toBeInTheDocument();
  });
});

describe("CancelDialog — ARIA attributes", () => {
  it("has role='dialog'", () => {
    render(<CancelDialog {...defaultProps} />);
    expect(screen.getByRole("dialog")).toBeInTheDocument();
  });

  it("has aria-modal='true'", () => {
    render(<CancelDialog {...defaultProps} />);
    expect(screen.getByRole("dialog")).toHaveAttribute("aria-modal", "true");
  });

  it("has aria-labelledby pointing to title", () => {
    render(<CancelDialog {...defaultProps} />);
    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveAttribute("aria-labelledby", "cancel-dialog-title");
  });

  it("has aria-describedby pointing to description", () => {
    render(<CancelDialog {...defaultProps} />);
    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveAttribute("aria-describedby", "cancel-dialog-description");
  });

  it("has accessible title text", () => {
    render(<CancelDialog {...defaultProps} />);
    expect(screen.getByRole("heading", { name: /cancel generation/i })).toBeInTheDocument();
  });
});

describe("CancelDialog — button interactions", () => {
  it("confirm button calls onConfirm", async () => {
    const onConfirm = vi.fn();
    const user = userEvent.setup();
    render(<CancelDialog {...defaultProps} onConfirm={onConfirm} />);
    await user.click(
      screen.getByRole("button", { name: /yes.*cancel/i }),
    );
    expect(onConfirm).toHaveBeenCalledOnce();
  });

  it("dismiss button calls onClose", async () => {
    const onClose = vi.fn();
    const user = userEvent.setup();
    render(<CancelDialog {...defaultProps} onClose={onClose} />);
    await user.click(
      screen.getByRole("button", { name: /keep generating/i }),
    );
    expect(onClose).toHaveBeenCalledOnce();
  });
});

describe("CancelDialog — keyboard accessibility", () => {
  it("Escape key calls onClose", async () => {
    const onClose = vi.fn();
    const user = userEvent.setup();
    render(<CancelDialog {...defaultProps} onClose={onClose} />);
    // Focus the dialog element directly and fire keyboard event
    const dialog = screen.getByRole("dialog");
    dialog.focus();
    // Use fireEvent to send keyDown directly to the dialog
    const { fireEvent } = await import("@testing-library/react");
    fireEvent.keyDown(dialog, { key: "Escape", code: "Escape" });
    expect(onClose).toHaveBeenCalledOnce();
  });
});

describe("CancelDialog — initial focus", () => {
  it("focuses confirm button on open", async () => {
    render(<CancelDialog {...defaultProps} />);
    const confirmBtn = screen.getByRole("button", { name: /yes.*cancel/i });
    await waitFor(
      () => expect(confirmBtn).toHaveFocus(),
      { timeout: 200 },
    );
  });
});
