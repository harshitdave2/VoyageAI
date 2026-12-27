"use client";

import { useSettingsStore } from "@/store";
import { ProfileCard } from "./ProfileCard";
import { Select } from "@/components/ui/Select";

const CURRENCY_OPTIONS = [
  { value: "INR", label: "₹ INR (Indian Rupee)" },
  { value: "USD", label: "$ USD (US Dollar)" },
  { value: "EUR", label: "€ EUR (Euro)" },
  { value: "GBP", label: "£ GBP (British Pound)" },
];

const TRANSPORT_OPTIONS = [
  { value: "train", label: "Train (Preferred)" },
  { value: "flight", label: "Flight" },
  { value: "bus", label: "Bus" },
  { value: "car", label: "Car / Taxi" },
];

const ACCOMMODATION_OPTIONS = [
  { value: "budget", label: "Budget Hotels / Hostels" },
  { value: "mid_range", label: "Mid-Range Hotels" },
  { value: "boutique", label: "Boutique Stays" },
  { value: "luxury", label: "Luxury Resorts" },
];

const DIETARY_OPTIONS = [
  { value: "vegetarian", label: "Vegetarian" },
  { value: "vegan", label: "Vegan" },
  { value: "non_vegetarian", label: "Non-Vegetarian" },
  { value: "jain", label: "Jain" },
  { value: "halal", label: "Halal" },
];

const PACE_OPTIONS = [
  { value: "relaxed", label: "Relaxed (Slower pace, fewer spots)" },
  { value: "moderate", label: "Moderate (Balanced sightseeing)" },
  { value: "packed", label: "Packed (Action-filled, cover everything)" },
];

export function PreferenceCard() {
  const { preferences, setPreference } = useSettingsStore();

  return (
    <ProfileCard
      title="Travel Preferences"
      subtitle="Configure default parameters to customize your AI-generated itineraries"
    >
      <div className="space-y-4">
        <Select
          id="pref-currency"
          label="Preferred Currency"
          options={CURRENCY_OPTIONS}
          value={preferences.preferredCurrency}
          onChange={(e) => setPreference("preferredCurrency", e.target.value)}
        />

        <Select
          id="pref-transport"
          label="Preferred Transport Mode"
          options={TRANSPORT_OPTIONS}
          value={preferences.preferredTransport}
          onChange={(e) => setPreference("preferredTransport", e.target.value)}
        />

        <Select
          id="pref-accommodation"
          label="Preferred Accommodation Style"
          options={ACCOMMODATION_OPTIONS}
          value={preferences.preferredAccommodation}
          onChange={(e) => setPreference("preferredAccommodation", e.target.value)}
        />

        <Select
          id="pref-dietary"
          label="Preferred Dietary Preference"
          options={DIETARY_OPTIONS}
          value={preferences.preferredDietary}
          onChange={(e) => setPreference("preferredDietary", e.target.value)}
        />

        <Select
          id="pref-pace"
          label="Preferred Travel Pace"
          options={PACE_OPTIONS}
          value={preferences.preferredTravelPace}
          onChange={(e) => setPreference("preferredTravelPace", e.target.value)}
        />
      </div>
    </ProfileCard>
  );
}
