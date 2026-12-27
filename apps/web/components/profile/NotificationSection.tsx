"use client";

import { useSettingsStore } from "@/store";
import { ProfileCard } from "./ProfileCard";
import { ToggleSetting } from "./ToggleSetting";

export function NotificationSection() {
  const { notifications, setNotification } = useSettingsStore();

  return (
    <ProfileCard
      title="Notification Settings"
      subtitle="Choose how and when VoyageAI communicates with you"
    >
      <div className="space-y-4 divide-y divide-white/5">
        <ToggleSetting
          id="notify-email"
          label="Email Updates & Summaries"
          description="Receive a summary email whenever a new itinerary is generated or updated"
          checked={notifications.emailUpdates}
          onChange={(checked) => setNotification("emailUpdates", checked)}
        />

        <ToggleSetting
          id="notify-reminders"
          label="Trip Reminders"
          description="Get timely notifications and reminders before upcoming travel dates"
          checked={notifications.tripReminders}
          onChange={(checked) => setNotification("tripReminders", checked)}
        />

        <ToggleSetting
          id="notify-ai"
          label="AI Travel Recommendations"
          description="Receive periodic AI-curated destination suggestions based on your preferences"
          checked={notifications.aiRecommendations}
          onChange={(checked) => setNotification("aiRecommendations", checked)}
        />
      </div>
    </ProfileCard>
  );
}
