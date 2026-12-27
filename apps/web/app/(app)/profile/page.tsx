/**
 * Profile page — Phase 9K complete implementation.
 *
 * Provides full management of user profile details, travel preferences,
 * application appearance, notifications, and security settings.
 */

"use client";

import { useAuth, useTrips } from "@/hooks";
import { Card } from "@/components/common/Card";
import { StatCard, EmptyState, SectionHeader } from "@/components/ux";
import { Tabs, TabsList, Tab, TabPanel } from "@/components/nav/Tabs";
import {
  ProfileHeader,
  AccountSection,
  PreferenceCard,
  AppearanceSection,
  NotificationSection,
  SecuritySection,
  ProfileSkeleton,
  ProfileError,
} from "@/components/profile";

export default function ProfilePage() {
  const { user, isLoading, isAuthenticated, error } = useAuth();
  const { data: tripData } = useTrips(10);
  
  const totalTrips = tripData?.meta.total || 0;
  const completedTrips = tripData?.items.filter(t => t.status === "completed").length || 0;

  if (isLoading) {
    return <ProfileSkeleton />;
  }

  // Show error only when there is an explicit auth error (e.g. a failed
  // login/register action). On a protected route (middleware ensures cookie
  // presence), isAuthenticated=false without an explicit error means a
  // transient /auth/me failure — show skeleton rather than a false error.
  if (error) {
    return (
      <div className="animate-fade-in space-y-8">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Profile</h1>
          <p className="mt-1 text-sm text-slate-400">
            Manage your account settings and travel preferences.
          </p>
        </div>
        <ProfileError message={error.message || "User profile could not be retrieved."} />
      </div>
    );
  }

  if (!user || !isAuthenticated) {
    // Still loading user data after auth confirmed — show skeleton
    return <ProfileSkeleton />;
  }


  return (
    <div className="animate-fade-in space-y-8">
      {/* ── Page Header ────────────────────────────────────────── */}
      <div>
        <h1 className="text-2xl font-bold text-slate-100">Profile & Settings</h1>
        <p className="mt-1 text-sm text-slate-400">
          Manage your account information, travel preferences, and app options.
        </p>
      </div>

      {/* ── Avatar & Identity Card ──────────────────────────────── */}
      <Card padding="md">
        <ProfileHeader user={user} />
      </Card>

      {/* ── Main Profile Grid ───────────────────────────────────── */}
      <div className="grid grid-cols-1 gap-8 lg:grid-cols-3">
        {/* Left Column: Settings Tabs (Spans 2 columns) */}
        <div className="lg:col-span-2 space-y-6">
          <Tabs defaultTab="account">
            <TabsList>
              <Tab id="account">Account</Tab>
              <Tab id="preferences">Preferences</Tab>
              <Tab id="appearance">Appearance</Tab>
              <Tab id="notifications">Notifications</Tab>
              <Tab id="security">Security</Tab>
            </TabsList>

            <TabPanel id="account" className="pt-6">
              <AccountSection />
            </TabPanel>

            <TabPanel id="preferences" className="pt-6">
              <PreferenceCard />
            </TabPanel>

            <TabPanel id="appearance" className="pt-6">
              <AppearanceSection />
            </TabPanel>

            <TabPanel id="notifications" className="pt-6">
              <NotificationSection />
            </TabPanel>

            <TabPanel id="security" className="pt-6">
              <SecuritySection />
            </TabPanel>
          </Tabs>
        </div>

        {/* Right Column: Stats & Activity */}
        <div className="space-y-8">
          <div className="space-y-4">
            <SectionHeader title="Travel Statistics" />
            <div className="grid grid-cols-2 gap-4">
              <StatCard
                icon="🗺️"
                label="Total Trips"
                value={totalTrips}
                accent="brand"
              />
              <StatCard
                icon="✅"
                label="Completed"
                value={completedTrips}
                accent="success"
              />
            </div>
          </div>

          <div className="space-y-4">
            <SectionHeader title="Recent Activity" />
            <EmptyState
              icon="📜"
              title="No recent activity"
              description="Your account history will appear here once you start planning trips."
              compact
            />
          </div>
        </div>
      </div>
    </div>
  );
}
