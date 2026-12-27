"use client";

import { useAuth } from "@/hooks/useAuth";
import { ProfileCard } from "./ProfileCard";
import { Button } from "@/components/ui/Button";

export function AccountSection() {
  const { user, logout } = useAuth();

  if (!user) return null;

  const formattedDate = user.created_at
    ? new Intl.DateTimeFormat("en-US", { month: "long", day: "numeric", year: "numeric" }).format(
        new Date(user.created_at)
      )
    : "N/A";

  return (
    <div className="space-y-6">
      <ProfileCard
        title="Account Details"
        subtitle="Your account profile and membership details (read-only)"
      >
        <div className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="text-xs font-medium text-slate-400">Full Name</label>
              <div className="mt-1 p-2.5 rounded-lg bg-surface-900 border border-white/10 text-sm text-slate-200">
                {user.full_name || "Not set"}
              </div>
            </div>
            <div>
              <label className="text-xs font-medium text-slate-400">Email Address</label>
              <div className="mt-1 p-2.5 rounded-lg bg-surface-900 border border-white/10 text-sm text-slate-200 flex justify-between items-center">
                <span>{user.email}</span>
                <span className="text-xs text-slate-500 bg-surface-800 px-2 py-0.5 rounded">Verified</span>
              </div>
            </div>
            <div>
              <label className="text-xs font-medium text-slate-400">Account Role</label>
              <div className="mt-1 p-2.5 rounded-lg bg-surface-900 border border-white/10 text-sm text-slate-200 capitalize">
                {user.role || "user"}
              </div>
            </div>
            <div>
              <label className="text-xs font-medium text-slate-400">Member Since</label>
              <div className="mt-1 p-2.5 rounded-lg bg-surface-900 border border-white/10 text-sm text-slate-200">
                {formattedDate}
              </div>
            </div>
          </div>

          <div className="p-3 rounded-lg bg-surface-900/50 border border-brand-500/20 text-xs text-slate-400">
            💡 Profile modifications are currently managed via authentication provider. Account updating APIs are read-only.
          </div>
        </div>
      </ProfileCard>

      <ProfileCard
        title="Active Session"
        subtitle="Manage your current session and authentication state"
      >
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-4 rounded-lg bg-surface-900 border border-white/5">
          <div>
            <div className="flex items-center gap-2 text-sm font-medium text-slate-200">
              <span className="h-2 w-2 rounded-full bg-success-500" aria-hidden="true" />
              Current Web Session
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Logged in as <span className="text-slate-300 font-mono">{user.email}</span>
            </p>
          </div>
          <Button
            variant="danger"
            size="sm"
            onClick={() => logout()}
            className="shrink-0"
          >
            Log Out
          </Button>
        </div>
      </ProfileCard>
    </div>
  );
}
