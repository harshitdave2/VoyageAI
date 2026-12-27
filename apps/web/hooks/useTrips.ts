"use client";

import { useState } from "react";
import { useTripList } from "./useTrip";

/**
 * useTrips — paginated trip list hook.
 *
 * Wraps useTripList to manage pagination state internally, 
 * keeping pagination logic out of presentation components.
 */
export function useTrips(initialPageSize = 10) {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(initialPageSize);
  
  const query = useTripList({ page, page_size: pageSize });

  return {
    ...query,
    page,
    setPage,
    pageSize,
    setPageSize,
  };
}
