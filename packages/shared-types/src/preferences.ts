/**
 * Traveler preferences TypeScript types — mirrors schemas/preferences.py
 */

import type {
  AccommodationStyle,
  DietaryPreference,
  SeatClass,
  TravelInterest,
  TravelerPace,
  TransportMode,
} from "./enums";

export interface TravelerPreferences {
  transport_modes: TransportMode[];
  preferred_seat_class: SeatClass | null;
  accommodation_style: AccommodationStyle;
  dietary: DietaryPreference[];
  interests: TravelInterest[];
  pace: TravelerPace;
  mobility_notes: string | null;
}
