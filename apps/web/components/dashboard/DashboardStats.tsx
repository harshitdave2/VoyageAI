import { StatCard } from "@/components/ux";
import type { TripSummary } from "@/lib/types";

export interface DashboardStatsProps {
  trips: TripSummary[];
}

export function DashboardStats({ trips }: DashboardStatsProps) {
  const totalOnPage = trips.length;
  const completedOnPage = trips.filter((t) => t.status === "completed").length;
  const activeOnPage = trips.filter((t) => t.status === "generating" || t.status === "pending").length;
  const totalBudgetOnPage = trips.reduce((acc, t) => acc + (parseFloat(t.total_budget) || 0), 0);

  // Note: These are scoped to the loaded page to avoid misleading global statistics
  // when the backend returns paginated data without global metadata.
  const stats = [
    { label: "Trips on this page", value: totalOnPage.toString(), icon: "🗺️" },
    { label: "Completed on this page", value: completedOnPage.toString(), icon: "✅" },
    { label: "Active on this page", value: activeOnPage.toString(), icon: "⚡" },
    { label: "Budget on this page", value: totalBudgetOnPage > 0 ? `${totalBudgetOnPage}` : "0", icon: "💰" },
  ];

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {stats.map(({ label, value, icon }) => (
        <StatCard
          key={label}
          icon={icon}
          value={value}
          label={label}
          accent="neutral"
        />
      ))}
    </div>
  );
}
