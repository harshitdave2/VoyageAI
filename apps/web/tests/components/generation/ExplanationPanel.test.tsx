/**
 * ExplanationPanel.test.tsx
 *
 * Tests:
 *   - Empty state shows waiting message
 *   - Single explanation chunk renders text
 *   - Multiple chunks concatenated
 *   - is_final=false shows typing cursor
 *   - is_final=true shows ✓ complete badge
 *   - aria-live on content area
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { ExplanationPanel } from "@/components/generation/ExplanationPanel";
import type { ExplanationChunk } from "@/lib/types";

function makeChunk(text: string, is_final: boolean): ExplanationChunk {
  return { type: "explanation", text, is_final };
}

describe("ExplanationPanel — empty state", () => {
  it("shows waiting message when no chunks", () => {
    render(<ExplanationPanel chunks={[]} />);
    expect(screen.getByText(/waiting for ai reasoning/i)).toBeInTheDocument();
  });

  it("does not show complete badge with no chunks", () => {
    render(<ExplanationPanel chunks={[]} />);
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });
});

describe("ExplanationPanel — streaming", () => {
  it("renders explanation text", () => {
    render(<ExplanationPanel chunks={[makeChunk("This is a great trip!", false)]} />);
    expect(screen.getByText(/this is a great trip/i)).toBeInTheDocument();
  });

  it("concatenates multiple chunks", () => {
    render(
      <ExplanationPanel
        chunks={[
          makeChunk("Hello ", false),
          makeChunk("World", false),
        ]}
      />,
    );
    expect(screen.getByText(/hello world/i)).toBeInTheDocument();
  });

  it("does not show complete badge when is_final=false", () => {
    render(<ExplanationPanel chunks={[makeChunk("Text", false)]} />);
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });
});

describe("ExplanationPanel — completion", () => {
  it("shows Complete badge when last chunk is_final=true", () => {
    render(
      <ExplanationPanel
        chunks={[
          makeChunk("Chunk 1 ", false),
          makeChunk("Final chunk.", true),
        ]}
      />,
    );
    const badge = screen.getByRole("status");
    expect(badge).toHaveTextContent(/complete/i);
  });

  it("shows complete badge even with only one chunk that is_final", () => {
    render(<ExplanationPanel chunks={[makeChunk("Done.", true)]} />);
    expect(screen.getByRole("status")).toBeInTheDocument();
  });
});

describe("ExplanationPanel — accessibility", () => {
  it("has a region with accessible label", () => {
    render(<ExplanationPanel chunks={[]} />);
    expect(screen.getByRole("region", { name: /ai reasoning/i })).toBeInTheDocument();
  });

  it("content area has aria-live='polite'", () => {
    const { container } = render(<ExplanationPanel chunks={[makeChunk("Text", false)]} />);
    const liveRegion = container.querySelector("[aria-live='polite']");
    expect(liveRegion).toBeInTheDocument();
  });
});
