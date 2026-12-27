export interface TripErrorProps {
  message?: string;
  onRetry: () => void;
  onBack: () => void;
}

export function TripError({ message = "Failed to load trip details.", onRetry, onBack }: TripErrorProps) {
  return (
    <div className="flex flex-col items-center justify-center py-20 px-4">
      <div className="w-16 h-16 rounded-full bg-rose-500/10 flex items-center justify-center mb-6">
        <span className="text-2xl">⚠️</span>
      </div>
      <h2 className="text-2xl font-semibold text-white mb-3">Something went wrong</h2>
      <p className="text-slate-400 mb-8 max-w-md text-center">
        {message}
      </p>
      <div className="flex gap-4">
        <button
          onClick={onBack}
          className="px-6 py-2 rounded-xl font-medium text-slate-300 bg-surface-800 hover:bg-surface-700 transition-all border border-white/5"
        >
          Go Back
        </button>
        <button
          onClick={onRetry}
          className="px-6 py-2 rounded-xl font-medium text-white bg-rose-600 hover:bg-rose-500 transition-all shadow-elevation-1 shadow-rose-500/20"
        >
          Try Again
        </button>
      </div>
    </div>
  );
}
