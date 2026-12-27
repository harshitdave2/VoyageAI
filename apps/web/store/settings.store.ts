/**
 * Settings store — Zustand state for user preferences, appearance, and notifications.
 *
 * Persists settings locally to localStorage so user preferences survive page refreshes.
 */

import { create } from "zustand";
import { persist } from "zustand/middleware";

export type ThemeOption = "light" | "dark" | "system";

export interface TravelPreferences {
  preferredCurrency: string;
  preferredTransport: string;
  preferredAccommodation: string;
  preferredDietary: string;
  preferredTravelPace: string;
}

export interface NotificationSettings {
  emailUpdates: boolean;
  tripReminders: boolean;
  aiRecommendations: boolean;
}

interface SettingsState {
  preferences: TravelPreferences;
  notifications: NotificationSettings;
  theme: ThemeOption;
}

interface SettingsActions {
  setPreference: <K extends keyof TravelPreferences>(key: K, value: TravelPreferences[K]) => void;
  setNotification: <K extends keyof NotificationSettings>(key: K, value: NotificationSettings[K]) => void;
  setTheme: (theme: ThemeOption) => void;
  resetSettings: () => void;
}

const defaultPreferences: TravelPreferences = {
  preferredCurrency: "INR",
  preferredTransport: "train",
  preferredAccommodation: "mid_range",
  preferredDietary: "vegetarian",
  preferredTravelPace: "moderate",
};

const defaultNotifications: NotificationSettings = {
  emailUpdates: true,
  tripReminders: true,
  aiRecommendations: false,
};

export const useSettingsStore = create<SettingsState & SettingsActions>()(
  persist(
    (set) => ({
      preferences: defaultPreferences,
      notifications: defaultNotifications,
      theme: "dark",

      setPreference: (key, value) =>
        set((state) => ({
          preferences: {
            ...state.preferences,
            [key]: value,
          },
        })),

      setNotification: (key, value) =>
        set((state) => ({
          notifications: {
            ...state.notifications,
            [key]: value,
          },
        })),

      setTheme: (theme) => set({ theme }),

      resetSettings: () =>
        set({
          preferences: defaultPreferences,
          notifications: defaultNotifications,
          theme: "dark",
        }),
    }),
    {
      name: "voyageai-settings",
    }
  )
);
