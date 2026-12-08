export type UserRole =
  | "super_admin"
  | "registration_team"
  | "event_coordinator"
  | "participant";

export type FunctionalStatus =
  | "success"
  | "error"
  | "pending"
  | "ongoing"
  | "upcoming";

export type EventCategory = "technical" | "non_technical";

export type TrifectaTeamSize = 3 | 4 | 5;

export interface TrifectaPricingTier {
  teamSize: TrifectaTeamSize;
  totalPriceInr: number | null;
  isPriceConfigured: boolean;
}

export interface OfficeBearerInput {
  id: string;
  name: string;
  designation: string;
  portrait: string | null;
  displayOrder: number;
  department?: string;
  isActive?: boolean;
  isPlaceholder?: boolean;
}

export interface OfficeBearerRecord {
  id: string;
  name: string;
  fullName: string;
  designation: string;
  portrait: string | null;
  photoUrl: string | null;
  displayOrder: number;
  department?: string;
  isActive: boolean;
  isPlaceholder: boolean;
}

export interface EventSummaryPlaceholder {
  id: string;
  slug: string;
  title: string;
  category: EventCategory;
  shortDescription: string;
  minTeamSize: number;
  maxTeamSize: number;
  trifectaEligible: boolean;
  isRegistrationOpen: boolean;
  isPlaceholder: true;
}

export interface TimelineSessionPlaceholder {
  id: string;
  title: string;
  category: "keynote" | "technical" | "non_technical" | "ceremony";
  timeRangeIst: string;
  venue: string;
  status: FunctionalStatus;
  notes: string;
  isPlaceholder: true;
}

export interface SponsorPlaceholder {
  id: string;
  name: string;
  tier: string;
  isPlaceholder: true;
}

export interface FaqItem {
  id: string;
  question: string;
  answer: string;
}
