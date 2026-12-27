"use client";

import { ProfileCard } from "./ProfileCard";
import { Button } from "@/components/ui/Button";

export function SecuritySection() {
  return (
    <ProfileCard
      title="Security & Authentication"
      subtitle="Manage credentials, passwords, and security protocols"
    >
      <div className="space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-4 rounded-lg bg-surface-900 border border-white/5">
          <div>
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-200">
              Account Password
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Password authentication managed via secure hash standards
            </p>
          </div>
          <div className="flex items-center gap-3">
            <span className="text-xs font-medium text-amber-400 bg-amber-500/10 border border-amber-500/20 px-2.5 py-1 rounded-full">
              Coming soon
            </span>
            <Button
              variant="secondary"
              size="sm"
              disabled
              aria-disabled="true"
              title="Self-service password change will be available in a future update"
            >
              Change Password
            </Button>
          </div>
        </div>
      </div>
    </ProfileCard>
  );
}
