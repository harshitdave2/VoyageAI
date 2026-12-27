import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { TripToolbar } from "@/components/dashboard/TripToolbar";

describe("TripToolbar", () => {
  it("renders search input with the current query value", () => {
    const onSearchChange = vi.fn();
    const onStatusChange = vi.fn();
    const onSortChange = vi.fn();

    render(
      <TripToolbar
        searchQuery="Paris"
        onSearchChange={onSearchChange}
        statusFilter="all"
        onStatusChange={onStatusChange}
        sortOption="newest"
        onSortChange={onSortChange}
      />
    );

    const searchInput = screen.getByPlaceholderText(/Search by destination/i);
    expect(searchInput).toHaveValue("Paris");
  });

  it("calls onSearchChange when typing", () => {
    const onSearchChange = vi.fn();

    render(
      <TripToolbar
        searchQuery=""
        onSearchChange={onSearchChange}
        statusFilter="all"
        onStatusChange={vi.fn()}
        sortOption="newest"
        onSortChange={vi.fn()}
      />
    );

    const searchInput = screen.getByPlaceholderText(/Search by destination/i);
    fireEvent.change(searchInput, { target: { value: "London" } });
    expect(onSearchChange).toHaveBeenCalledWith("London");
  });

  it("renders both status and sort selects", () => {
    render(
      <TripToolbar
        searchQuery=""
        onSearchChange={vi.fn()}
        statusFilter="all"
        onStatusChange={vi.fn()}
        sortOption="newest"
        onSortChange={vi.fn()}
      />
    );

    const selects = screen.getAllByRole("combobox");
    expect(selects).toHaveLength(2);
    // First select is status filter
    expect(selects[0]).toHaveDisplayValue("All Statuses");
    // Second select is sort
    expect(selects[1]).toHaveDisplayValue("Newest First");
  });
});
