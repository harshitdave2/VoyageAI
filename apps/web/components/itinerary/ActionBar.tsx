/**
 * ActionBar — Sticky bottom action bar for the itinerary page.
 *
 * Provides quick access to: Regenerate, Print, Share, Export.
 * Sticks to the bottom of the viewport on scroll.
 *
 * Pure presentational — callbacks received as props.
 */

export interface ActionBarProps {
  onRegenerate: () => void;
  onPrint?: () => void;
  onShare?: () => void;
  onExport?: () => void;
  /** Show a "Back to dashboard" link */
  onBack?: () => void;
}

export function ActionBar({
  onRegenerate, onPrint, onShare, onExport, onBack,
}: ActionBarProps) {
  return (
    <div
      className="sticky bottom-0 z-40 border-t border-white/5 bg-surface-950/90 px-6 py-3 backdrop-blur-md"
      role="navigation"
      aria-label="Itinerary actions"
    >
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-4">
        {/* Left: back */}
        {onBack && (
          <button
            type="button"
            onClick={onBack}
            className="text-sm text-slate-500 transition-colors hover:text-slate-300 focus-visible:outline-brand-400"
          >
            ← Dashboard
          </button>
        )}

        {/* Right: primary actions */}
        <div className="ml-auto flex items-center gap-2">
          {onPrint && (
            <button
              type="button"
              onClick={onPrint}
              id="action-bar-print-btn"
              title="Print itinerary"
              className="flex items-center gap-1.5 rounded-lg border border-white/10 bg-surface-800 px-3 py-2 text-xs font-medium text-slate-300 transition-colors hover:bg-surface-700 hover:text-white focus-visible:outline-brand-400"
            >
              <svg className="h-3.5 w-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 17h2a2 2 0 002-2v-4a2 2 0 00-2-2H5a2 2 0 00-2 2v4a2 2 0 002 2h2m2 4h6a2 2 0 002-2v-4a2 2 0 00-2-2H9a2 2 0 00-2 2v4a2 2 0 002 2zm8-12V5a2 2 0 00-2-2H9a2 2 0 00-2 2v4h10z" />
              </svg>
              Print
            </button>
          )}

          {onShare && (
            <button
              type="button"
              onClick={onShare}
              id="action-bar-share-btn"
              title="Share itinerary"
              className="flex items-center gap-1.5 rounded-lg border border-white/10 bg-surface-800 px-3 py-2 text-xs font-medium text-slate-300 transition-colors hover:bg-surface-700 hover:text-white focus-visible:outline-brand-400"
            >
              <svg className="h-3.5 w-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.684 13.342C8.886 12.938 9 12.482 9 12c0-.482-.114-.938-.316-1.342m0 2.684a3 3 0 110-2.684m0 2.684l6.632 3.316m-6.632-6l6.632-3.316m0 0a3 3 0 105.367-2.684 3 3 0 00-5.367 2.684zm0 9.316a3 3 0 105.368 2.684 3 3 0 00-5.368-2.684z" />
              </svg>
              Share
            </button>
          )}

          {onExport && (
            <button
              type="button"
              onClick={onExport}
              id="action-bar-export-btn"
              title="Export as PDF"
              className="flex items-center gap-1.5 rounded-lg border border-white/10 bg-surface-800 px-3 py-2 text-xs font-medium text-slate-300 transition-colors hover:bg-surface-700 hover:text-white focus-visible:outline-brand-400"
            >
              <svg className="h-3.5 w-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              Export PDF
            </button>
          )}

          <button
            type="button"
            onClick={onRegenerate}
            id="action-bar-regenerate-btn"
            className="flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white shadow-elevation-1 transition-all hover:bg-brand-500 hover:shadow-brand-glow focus-visible:outline-brand-400"
          >
            <svg className="h-3.5 w-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            Regenerate
          </button>
        </div>
      </div>
    </div>
  );
}
