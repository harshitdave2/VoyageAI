/**
 * Skeleton component tests.
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { Skeleton, SkeletonText, SkeletonAvatar } from "@/components/ui/Skeleton";

describe("Skeleton", () => {
  it("renders without crashing", () => {
    const { container } = render(<Skeleton className="h-8 w-48" />);
    const el = container.firstChild as HTMLElement;
    expect(el).toBeTruthy();
  });

  it("has aria-hidden to hide from screen readers", () => {
    const { container } = render(<Skeleton />);
    expect((container.firstChild as HTMLElement).getAttribute("aria-hidden")).toBe("true");
  });

  it("applies skeleton shimmer class", () => {
    const { container } = render(<Skeleton />);
    expect((container.firstChild as HTMLElement).className).toContain("skeleton");
  });

  it("applies custom className", () => {
    const { container } = render(<Skeleton className="h-10 w-10" />);
    expect((container.firstChild as HTMLElement).className).toContain("h-10");
  });

  it("applies rounded-full for 'full' rounded prop", () => {
    const { container } = render(<Skeleton rounded="full" />);
    expect((container.firstChild as HTMLElement).className).toContain("rounded-full");
  });
});

describe("SkeletonText", () => {
  it("renders the correct number of lines", () => {
    const { container } = render(<SkeletonText lines={4} />);
    const lines = container.querySelectorAll("[aria-hidden='true'] > div");
    expect(lines).toHaveLength(4);
  });

  it("defaults to 3 lines", () => {
    const { container } = render(<SkeletonText />);
    // The inner wrappers
    const wrapper = container.querySelector("[aria-hidden='true']");
    expect(wrapper?.children.length).toBe(3);
  });
});

describe("SkeletonAvatar", () => {
  it("renders a rounded-full circle", () => {
    const { container } = render(<SkeletonAvatar />);
    expect((container.firstChild as HTMLElement).className).toContain("rounded-full");
  });

  it("applies correct size class for lg", () => {
    const { container } = render(<SkeletonAvatar size="lg" />);
    expect((container.firstChild as HTMLElement).className).toContain("h-12");
  });
});
