import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { DeleteDialog } from "@/components/trip/DeleteDialog";

describe("DeleteDialog", () => {
  it("renders correctly when open", () => {
    render(
      <DeleteDialog isOpen={true} onConfirm={vi.fn()} onClose={vi.fn()} isDeleting={false} />
    );
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    // Use heading role to avoid collision with the 'Delete Trip' button text
    expect(screen.getByRole("heading", { name: /Delete Trip/i })).toBeInTheDocument();
  });

  it("does not render when isOpen is false", () => {
    const { container } = render(
      <DeleteDialog isOpen={false} onConfirm={vi.fn()} onClose={vi.fn()} isDeleting={false} />
    );
    expect(container.firstChild).toBeNull();
  });

  it("calls onClose when cancel is clicked", () => {
    const handleClose = vi.fn();
    render(
      <DeleteDialog isOpen={true} onConfirm={vi.fn()} onClose={handleClose} isDeleting={false} />
    );
    fireEvent.click(screen.getByRole("button", { name: /Cancel/i }));
    expect(handleClose).toHaveBeenCalledOnce();
  });

  it("calls onConfirm when delete is clicked", () => {
    const handleConfirm = vi.fn();
    render(
      <DeleteDialog isOpen={true} onConfirm={handleConfirm} onClose={vi.fn()} isDeleting={false} />
    );
    fireEvent.click(screen.getByRole("button", { name: /Delete Trip/i }));
    expect(handleConfirm).toHaveBeenCalledOnce();
  });

  it("disables buttons when isDeleting is true", () => {
    render(
      <DeleteDialog isOpen={true} onConfirm={vi.fn()} onClose={vi.fn()} isDeleting={true} />
    );
    expect(screen.getByRole("button", { name: /Deleting.../i })).toBeDisabled();
    expect(screen.getByRole("button", { name: /Cancel/i })).toBeDisabled();
  });

  it("shows custom tripName in confirmation text when provided", () => {
    render(
      <DeleteDialog
        isOpen={true}
        onConfirm={vi.fn()}
        onClose={vi.fn()}
        isDeleting={false}
        tripName="Trip to Paris"
      />
    );
    expect(screen.getByText(/Trip to Paris/i)).toBeInTheDocument();
  });
});
