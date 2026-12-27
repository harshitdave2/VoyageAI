/**
 * AIInsights.test.tsx
 *
 * Tests:
 *   - AI Reasoning heading rendered
 *   - ai_explanation text shown
 *   - Empty state when explanation is empty string
 *   - generation_meta section shown when present
 *   - Model name, token count, latency, llm_calls rendered
 *   - cost_usd shown when not null
 *   - cost_usd hidden when null
 *   - metadata section hidden when generationMeta is null
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { AIInsights } from "@/components/itinerary/AIInsights";
import type { GenerationMetadata } from "@/lib/types";

const baseMeta: GenerationMetadata = {
  model: "gpt-4o",
  prompt_version: "v2.1",
  total_tokens: 8500,
  prompt_tokens: 6200,
  completion_tokens: 2300,
  latency_ms: 12400,
  llm_calls: 3,
  cost_usd: 0.0425,
};

describe("AIInsights — explanation", () => {
  it("renders AI Reasoning heading", () => {
    render(<AIInsights aiExplanation="Some explanation" generationMeta={null} />);
    expect(screen.getByRole("region", { name: /ai insights/i })).toBeInTheDocument();
  });

  it("renders explanation text", () => {
    render(<AIInsights aiExplanation="We picked Goa for its beaches." generationMeta={null} />);
    expect(screen.getByText("We picked Goa for its beaches.")).toBeInTheDocument();
  });

  it("shows 'No AI explanation available' when explanation is empty", () => {
    render(<AIInsights aiExplanation="" generationMeta={null} />);
    expect(screen.getByText(/no ai explanation available/i)).toBeInTheDocument();
  });
});

describe("AIInsights — generation metadata", () => {
  it("does not render metadata section when generationMeta is null", () => {
    render(<AIInsights aiExplanation="Text" generationMeta={null} />);
    expect(screen.queryByText(/generation metadata/i)).not.toBeInTheDocument();
  });

  it("renders model name when meta present", () => {
    render(<AIInsights aiExplanation="Text" generationMeta={baseMeta} />);
    expect(screen.getByText("gpt-4o")).toBeInTheDocument();
  });

  it("renders total token count", () => {
    render(<AIInsights aiExplanation="Text" generationMeta={baseMeta} />);
    expect(screen.getByText("8,500")).toBeInTheDocument();
  });

  it("renders formatted latency in seconds", () => {
    render(<AIInsights aiExplanation="Text" generationMeta={baseMeta} />);
    // 12400ms → 12.4s
    expect(screen.getByText("12.4s")).toBeInTheDocument();
  });

  it("renders llm_calls count", () => {
    render(<AIInsights aiExplanation="Text" generationMeta={baseMeta} />);
    expect(screen.getByText("3")).toBeInTheDocument();
  });

  it("renders cost_usd when not null", () => {
    render(<AIInsights aiExplanation="Text" generationMeta={baseMeta} />);
    expect(screen.getByText("$0.0425")).toBeInTheDocument();
  });

  it("hides cost_usd when null", () => {
    render(<AIInsights aiExplanation="Text" generationMeta={{ ...baseMeta, cost_usd: null }} />);
    expect(screen.queryByText(/\$0\./)).not.toBeInTheDocument();
  });

  it("renders prompt_version", () => {
    render(<AIInsights aiExplanation="Text" generationMeta={baseMeta} />);
    expect(screen.getByText("v2.1")).toBeInTheDocument();
  });
});
