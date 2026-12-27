/**
 * Transport TypeScript types — mirrors schemas/transport.py
 */

import type { AvailabilityIndicator, SeatClass, TransportMode } from "./enums";

export interface SeatClassOption {
  name: SeatClass;
  display_name: string;
  cost_per_person: string; // Decimal as string
  availability: AvailabilityIndicator;
}

export interface TransportOption {
  option_id: string;
  mode: TransportMode;
  provider_name: string;
  provider_code: string;
  provider_type: string;
  origin: string;
  destination: string;
  departure_time: string;  // "HH:MM"
  arrival_time: string;    // "HH:MM"
  duration_minutes: number;
  is_overnight: boolean;
  seat_classes: SeatClassOption[];
  booking_url: string | null;
  notes: string | null;
}

export interface TransportDecision {
  selected_option: TransportOption;
  selected_seat_class: SeatClassOption;
  cost_per_person: string;
  total_cost: string;
  reason: string;
  alternatives: TransportOption[];
}
