import { describe, it, expect, beforeEach } from "vitest";
import { useSettingsStore } from "@/store/settings.store";

describe("settingsStore", () => {
  beforeEach(() => {
    useSettingsStore.getState().resetSettings();
  });

  it("has default settings", () => {
    const state = useSettingsStore.getState();
    expect(state.theme).toBe("dark");
    expect(state.preferences.preferredCurrency).toBe("INR");
    expect(state.notifications.emailUpdates).toBe(true);
  });

  it("updates preferences correctly", () => {
    useSettingsStore.getState().setPreference("preferredCurrency", "USD");
    expect(useSettingsStore.getState().preferences.preferredCurrency).toBe("USD");
  });

  it("updates theme correctly", () => {
    useSettingsStore.getState().setTheme("light");
    expect(useSettingsStore.getState().theme).toBe("light");
  });

  it("updates notifications correctly", () => {
    useSettingsStore.getState().setNotification("aiRecommendations", true);
    expect(useSettingsStore.getState().notifications.aiRecommendations).toBe(true);
  });
});
