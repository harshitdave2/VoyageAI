/**
 * Tabs component tests.
 */

import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Tabs, TabsList, Tab, TabPanel } from "@/components/nav/Tabs";

function TestTabs({ defaultTab = "one", onTabChange }: { defaultTab?: string; onTabChange?: (id: string) => void }) {
  return (
    <Tabs defaultTab={defaultTab} onTabChange={onTabChange}>
      <TabsList>
        <Tab id="one">Tab One</Tab>
        <Tab id="two">Tab Two</Tab>
        <Tab id="three">Tab Three</Tab>
      </TabsList>
      <TabPanel id="one">Panel One content</TabPanel>
      <TabPanel id="two">Panel Two content</TabPanel>
      <TabPanel id="three">Panel Three content</TabPanel>
    </Tabs>
  );
}

describe("Tabs", () => {
  it("renders all tabs", () => {
    render(<TestTabs />);
    expect(screen.getByRole("tab", { name: "Tab One" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Tab Two" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Tab Three" })).toBeInTheDocument();
  });

  it("renders tablist role", () => {
    render(<TestTabs />);
    expect(screen.getByRole("tablist")).toBeInTheDocument();
  });

  it("shows the default tab panel content", () => {
    render(<TestTabs defaultTab="one" />);
    expect(screen.getByText("Panel One content")).toBeInTheDocument();
  });

  it("hides non-active panels", () => {
    render(<TestTabs defaultTab="one" />);
    expect(screen.queryByText("Panel Two content")).not.toBeInTheDocument();
  });

  it("switches panel on tab click", async () => {
    const user = userEvent.setup();
    render(<TestTabs defaultTab="one" />);
    await user.click(screen.getByRole("tab", { name: "Tab Two" }));
    expect(screen.getByText("Panel Two content")).toBeInTheDocument();
    expect(screen.queryByText("Panel One content")).not.toBeInTheDocument();
  });

  it("marks active tab as selected", async () => {
    const user = userEvent.setup();
    render(<TestTabs defaultTab="one" />);
    const tab1 = screen.getByRole("tab", { name: "Tab One" });
    expect(tab1).toHaveAttribute("aria-selected", "true");
    await user.click(screen.getByRole("tab", { name: "Tab Two" }));
    expect(screen.getByRole("tab", { name: "Tab Two" })).toHaveAttribute("aria-selected", "true");
    expect(tab1).toHaveAttribute("aria-selected", "false");
  });

  it("calls onTabChange when a tab is clicked", async () => {
    const user = userEvent.setup();
    const onTabChange = vi.fn();
    render(<TestTabs onTabChange={onTabChange} />);
    await user.click(screen.getByRole("tab", { name: "Tab Two" }));
    expect(onTabChange).toHaveBeenCalledWith("two");
  });

  it("tab controls correct panel via aria-controls", () => {
    render(<TestTabs defaultTab="one" />);
    const tab = screen.getByRole("tab", { name: "Tab One" });
    expect(tab).toHaveAttribute("aria-controls", "panel-one");
  });
});
