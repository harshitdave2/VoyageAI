"use client";

import { useEffect, useState } from "react";
import { API_BASE_URL } from "@/config/env";

export function PlannerNotice() {
  const [notice, setNotice] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    fetch(API_BASE_URL + "/api/v1/health", { signal: controller.signal })
      .then((r) => r.json())
      .then(({ planner_mode, status }) => {
        if (status !== "ok") setNotice("Some planning services are unavailable. Try again shortly.");
        else if (planner_mode === "demo") setNotice("Demo mode · Plans use sample places and prices. Check details before travelling.");
        else if (planner_mode === "unconfigured") setNotice("AI planning is unavailable. You can still save a trip draft.");
      })
      .catch(() => {
        if (!controller.signal.aborted) setNotice("Unable to reach the planner. Check your connection.");
      });
    return () => controller.abort();
  }, []);
  return notice ? <p role="status" className="mb-5 rounded-xl border border-amber-300/20 bg-amber-300/10 px-4 py-3 text-sm text-amber-200">{notice}</p> : null;
}
