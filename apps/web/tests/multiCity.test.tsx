import { describe, expect, it, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { matches, rank } from "@/lib/route";
import { WizardStep1Route } from "@/components/wizard/WizardStep1Route";
import { useWizardStore } from "@/store/wizard.store";

describe("Multi-stop route", () => {
  beforeEach(() => useWizardStore.getState().reset());
  it("finds state, partial and alternative city names", () => {
    expect(matches("mum").map((c) => c.city)).toEqual(
      expect.arrayContaining(["Mumbai", "Mumbra", "Navi Mumbai"]),
    );
    expect(matches("karnat")[0].city).toBe("Bengaluru");
    expect(matches("Bomba")[0].city).toBe("Mumbai");
  });
  it("ranks on the same calendar day, with duration breaking ties", () => {
    const opts = [
      { mode: "flight", name: "A", departure: "23:55", duration: 90 },
      { mode: "flight", name: "B", departure: "01:00", duration: 115 },
      { mode: "flight", name: "C", departure: "01:00", duration: 100 },
    ];
    expect(rank(opts, "00:05")).toEqual({ fastest: opts[0], closest: opts[2] });
    expect(opts[0].name).toBe("A");
  });
  it("allows keyboard selection, reordering and removal", async () => {
    const user = userEvent.setup();
    useWizardStore.getState().setRoute("Jaipur", "Goa");
    render(<WizardStep1Route />);
    await user.click(screen.getByText(/Add destination/));
    await user.type(
      screen.getByLabelText("Destination 2"),
      "mum{ArrowDown}{Enter}",
    );
    expect(useWizardStore.getState().additional_destinations).toEqual([
      "Mumbai",
    ]);
    await user.click(screen.getByLabelText("Move destination 2 up"));
    expect(useWizardStore.getState().destination_city).toBe("Mumbai");
    await user.click(screen.getByLabelText("Remove destination 2"));
    expect(useWizardStore.getState().additional_destinations).toEqual([]);
  });
});
