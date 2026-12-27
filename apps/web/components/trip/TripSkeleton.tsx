import { Card } from "@/components/common/Card";

export function TripSkeleton() {
  return (
    <div className="space-y-6 animate-pulse">
      {/* Header Skeleton */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-surface-800 pb-6">
        <div>
          <div className="h-8 w-64 bg-surface-800 rounded mb-2"></div>
          <div className="h-4 w-48 bg-surface-800 rounded"></div>
        </div>
        <div className="flex gap-2">
          <div className="h-10 w-24 bg-surface-800 rounded-lg"></div>
          <div className="h-10 w-24 bg-surface-800 rounded-lg"></div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Main Content Skeleton */}
        <div className="md:col-span-2 space-y-6">
          <Card>
            <Card.Body className="space-y-4">
              <div className="h-6 w-32 bg-surface-800 rounded"></div>
              <div className="grid grid-cols-2 gap-4">
                <div className="h-16 bg-surface-800 rounded"></div>
                <div className="h-16 bg-surface-800 rounded"></div>
                <div className="h-16 bg-surface-800 rounded"></div>
                <div className="h-16 bg-surface-800 rounded"></div>
              </div>
            </Card.Body>
          </Card>
          <Card>
            <Card.Body className="space-y-4">
              <div className="h-6 w-32 bg-surface-800 rounded"></div>
              <div className="space-y-2">
                <div className="h-4 w-full bg-surface-800 rounded"></div>
                <div className="h-4 w-3/4 bg-surface-800 rounded"></div>
              </div>
            </Card.Body>
          </Card>
        </div>

        {/* Sidebar Skeleton */}
        <div className="space-y-6">
          <Card>
            <Card.Body className="space-y-4">
              <div className="h-6 w-24 bg-surface-800 rounded"></div>
              <div className="space-y-4">
                <div className="h-12 bg-surface-800 rounded"></div>
                <div className="h-12 bg-surface-800 rounded"></div>
                <div className="h-12 bg-surface-800 rounded"></div>
              </div>
            </Card.Body>
          </Card>
        </div>
      </div>
    </div>
  );
}
