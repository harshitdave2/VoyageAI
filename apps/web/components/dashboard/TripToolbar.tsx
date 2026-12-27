export interface TripToolbarProps {
  searchQuery: string;
  onSearchChange: (query: string) => void;
  statusFilter: string | "all";
  onStatusChange: (status: string | "all") => void;
  sortOption: "newest" | "oldest" | "budget_desc" | "budget_asc";
  onSortChange: (sort: "newest" | "oldest" | "budget_desc" | "budget_asc") => void;
}

export function TripToolbar({
  searchQuery,
  onSearchChange,
  statusFilter,
  onStatusChange,
  sortOption,
  onSortChange,
}: TripToolbarProps) {
  return (
    <div className="flex flex-col sm:flex-row gap-4 mb-6">
      {/* Search Input */}
      <div className="flex-1 relative">
        <span className="absolute inset-y-0 left-3 flex items-center text-slate-500" aria-hidden="true">
          🔍
        </span>
        <input
          type="text"
          aria-label="Search trips"
          placeholder="Search by destination, origin, or status..."
          value={searchQuery}
          onChange={(e) => onSearchChange(e.target.value)}
          className="w-full pl-10 pr-4 py-2 bg-surface-900 border border-surface-700 rounded-xl text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500 transition-colors"
        />
      </div>

      {/* Filters & Sort */}
      <div className="flex gap-4">
        {/* Status Filter */}
        <select
          aria-label="Filter by status"
          value={statusFilter}
          onChange={(e) => onStatusChange(e.target.value)}
          className="bg-surface-900 border border-surface-700 rounded-xl px-4 py-2 text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-brand-500 appearance-none cursor-pointer min-w-[140px]"
        >
          <option value="all">All Statuses</option>
          <option value="pending">Draft (Pending)</option>
          <option value="generating">Generating</option>
          <option value="completed">Completed</option>
          <option value="failed">Failed</option>
          <option value="archived">Archived</option>
        </select>

        {/* Sort Select */}
        <select
          aria-label="Sort trips"
          value={sortOption}
          onChange={(e) => onSortChange(e.target.value as any)}
          className="bg-surface-900 border border-surface-700 rounded-xl px-4 py-2 text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-brand-500 appearance-none cursor-pointer min-w-[140px]"
        >
          <option value="newest">Newest First</option>
          <option value="oldest">Oldest First</option>
          <option value="budget_desc">Highest Budget</option>
          <option value="budget_asc">Lowest Budget</option>
        </select>
      </div>
    </div>
  );
}
