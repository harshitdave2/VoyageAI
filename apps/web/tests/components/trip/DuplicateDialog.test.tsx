import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { DuplicateDialog } from "@/components/trip/DuplicateDialog";

describe("DuplicateDialog", () => {
  it("renders correctly when open", () => {
    render(
      <DuplicateDialog isOpen={true} onConfirm={vi.fn()} onClose={vi.fn()} isDuplicating={false} />
    );
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    expect(screen.getByText(/Duplicate Trip/i)).toBeInTheDocument();
  });

  it("does not render when isOpen is false", () => {
    const { container } = render(
      <DuplicateDialog isOpen={false} onConfirm={vi.fn()} onClose={vi.fn()} isDuplicating={false} />
    );
    expect(container.firstChild).toBeNull();
  });

  it("calls onConfirm when duplicate button is clicked", () => {
    const handleConfirm = vi.fn();
    render(
      <DuplicateDialog
        isOpen={true}
        onConfirm={handleConfirm}
        onClose={vi.fn()}
        isDuplicating={false}
      />
    );
    fireEvent.click(screen.getByRole("button", { name: /^Duplicate$/i }));
    expect(handleConfirm).toHaveBeenCalledOnce();
  });

  it("calls onClose when cancel is clicked", () => {
    const handleClose = vi.fn();
    render(
      <DuplicateDialog
        isOpen={true}
        onConfirm={vi.fn()}
        onClose={handleClose}
        isDuplicating={false}
      />
    );
    fireEvent.click(screen.getByRole("button", { name: /Cancel/i }));
    expect(handleClose).toHaveBeenCalledOnce();
  });

  it("shows loading state when isDuplicating is true", () => {
    render(
      <DuplicateDialog
        isOpen={true}
        onConfirm={vi.fn()}
        onClose={vi.fn()}
        isDuplicating={true}
      />
    );
    expect(screen.getByRole("button", { name: /Duplicating.../i })).toBeDisabled();
    expect(screen.getByRole("button", { name: /Cancel/i })).toBeDisabled();
  });

  it("shows custom tripName in the dialog body when provided", () => {
    render(
      <DuplicateDialog
        isOpen={true}
        onConfirm={vi.fn()}
        onClose={vi.fn()}
        isDuplicating={false}
        tripName="Paris Adventure"
      />
    );
    expect(screen.getByText(/Paris Adventure/i)).toBeInTheDocument();
  });
});
