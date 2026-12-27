"use client";

import Image from "next/image";
import { useAuth } from "@/hooks/useAuth";
import type { UserResponse } from "@/lib/types";

export interface ProfileHeaderProps {
  user?: UserResponse | null;
}

export function ProfileHeader({ user: propUser }: ProfileHeaderProps) {
  const { user: authUser } = useAuth();
  const user = propUser !== undefined ? propUser : authUser;

  if (!user) return null;

  const displayName = user.full_name || "Traveler";
  const initial = displayName.charAt(0).toUpperCase();

  const formattedDate = user.created_at
    ? new Intl.DateTimeFormat("en-US", { month: "short", year: "numeric" }).format(
        new Date(user.created_at)
      )
    : "Recently";

  return (
    <div className="flex flex-col items-center gap-4 sm:flex-row sm:items-start sm:gap-6">
      <div className="relative">
        {user.avatar_url ? (
          <Image
            src={user.avatar_url}
            alt={displayName}
            width={80}
            height={80}
            className="h-20 w-20 rounded-full object-cover shadow-brand-glow border-2 border-brand-500/30"
          />
        ) : (
          <div
            aria-label={`Avatar for ${displayName}`}
            className="flex h-20 w-20 items-center justify-center rounded-full bg-gradient-to-br from-brand-500 to-brand-700 text-2xl font-bold text-white shadow-brand-glow"
          >
            {initial}
          </div>
        )}
      </div>
      <div className="text-center sm:text-left">
        <h2 className="text-xl font-bold text-slate-100">{displayName}</h2>
        <p className="text-sm text-slate-400">{user.email}</p>
        <div className="mt-2 flex flex-wrap items-center justify-center sm:justify-start gap-2">
          <span className="inline-block rounded-full border border-brand-500/30 bg-brand-600/10 px-2.5 py-0.5 text-xs font-medium text-brand-300 capitalize">
            {user.role || "Standard plan"}
          </span>
          {user.is_verified && (
            <span className="inline-block rounded-full border border-success-500/30 bg-success-600/10 px-2.5 py-0.5 text-xs font-medium text-success-300">
              Verified
            </span>
          )}
          <span className="text-xs text-slate-500">
            Member since {formattedDate}
          </span>
        </div>
      </div>
    </div>
  );
}
