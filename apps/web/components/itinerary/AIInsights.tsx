/**
 * AIInsights — AI explanation + generation metadata panel.
 *
 * Renders:
 *   - ai_explanation text (the model's rationale for this itinerary)
 *   - generation_meta stats (model, tokens, latency, cost)
 *
 * Pure presentational.
 */

import type { ItineraryDetailResponse } from "@/lib/types";

export interface AIInsightsProps {
  aiExplanation: string;
  generationMeta: ItineraryDetailResponse["generation_meta"];
}

export function AIInsights({ aiExplanation, generationMeta }: AIInsightsProps) {
  return (
    <section
      className="rounded-2xl border border-brand-500/20 bg-brand-600/5 p-5 shadow-elevation-1"
      aria-label="AI insights"
    >
      {/* Header */}
      <div className="flex items-center gap-2">
        <span className="text-xl" role="img" aria-label="AI">🤖</span>
        <h2 className="text-sm font-semibold uppercase tracking-wider text-brand-400">
          AI Reasoning
        </h2>
      </div>

      {/* Explanation */}
      {aiExplanation ? (
        <p className="mt-3 text-sm leading-relaxed text-slate-300">{aiExplanation}</p>
      ) : (
        <p className="mt-3 text-sm text-slate-500 italic">No AI explanation available.</p>
      )}

      {/* Generation metadata */}
      {generationMeta && (
        <div className="mt-4 border-t border-brand-500/10 pt-4">
          <p className="mb-2 text-xs font-medium uppercase tracking-wider text-slate-500">
            Generation metadata
          </p>
          <dl className="grid grid-cols-2 gap-x-4 gap-y-1.5 text-xs sm:grid-cols-3">
            <div>
              <dt className="text-slate-500">Model</dt>
              <dd className="font-mono text-slate-300">{generationMeta.model}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Total tokens</dt>
              <dd className="font-semibold text-slate-300">{generationMeta.total_tokens.toLocaleString()}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Latency</dt>
              <dd className="font-semibold text-slate-300">{(generationMeta.latency_ms / 1000).toFixed(1)}s</dd>
            </div>
            <div>
              <dt className="text-slate-500">LLM calls</dt>
              <dd className="font-semibold text-slate-300">{generationMeta.llm_calls}</dd>
            </div>
            {generationMeta.cost_usd !== null && (
              <div>
                <dt className="text-slate-500">Cost</dt>
                <dd className="font-semibold text-slate-300">${generationMeta.cost_usd.toFixed(4)}</dd>
              </div>
            )}
            <div>
              <dt className="text-slate-500">Prompt version</dt>
              <dd className="font-mono text-slate-400">{generationMeta.prompt_version}</dd>
            </div>
          </dl>
        </div>
      )}
    </section>
  );
}
