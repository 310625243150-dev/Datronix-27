import type {
  FaqItem,
  SponsorPlaceholder,
  TimelineSessionPlaceholder,
} from "@/types/domain";

export const TIMELINE_PLACEHOLDERS: readonly TimelineSessionPlaceholder[] = [
  {
    id: "slot-01",
    title: "Inauguration & AI Keynote Slot",
    category: "ceremony",
    timeRangeIst: "09:00 – 10:00 IST (TBA)",
    venue: "Main Auditorium (TBA)",
    status: "upcoming",
    notes: "Opening ceremony placeholder; official speakers and venue pending.",
    isPlaceholder: true,
  },
  {
    id: "slot-02",
    title: "Technical Rounds — Morning Window",
    category: "technical",
    timeRangeIst: "10:15 – 12:45 IST (TBA)",
    venue: "AI & DS Labs / Seminar Halls (TBA)",
    status: "upcoming",
    notes: "Exact round timings and non-overlapping Trifecta slots pending confirmation.",
    isPlaceholder: true,
  },
  {
    id: "slot-03",
    title: "Non-Technical & Arena Sessions",
    category: "non_technical",
    timeRangeIst: "13:30 – 15:30 IST (TBA)",
    venue: "Campus Arena Blocks (TBA)",
    status: "upcoming",
    notes: "Configured via Super Admin schedule manager before registration opens.",
    isPlaceholder: true,
  },
  {
    id: "slot-04",
    title: "Finalist Presentations & Valedictory",
    category: "ceremony",
    timeRangeIst: "15:45 – 17:00 IST (TBA)",
    venue: "Main Auditorium (TBA)",
    status: "upcoming",
    notes: "Atomic round results published to authorized Command Centre dashboards.",
    isPlaceholder: true,
  },
];

export const SPONSOR_PLACEHOLDERS: readonly SponsorPlaceholder[] = [
  { id: "sp-1", name: "Title Partner — Slot Open", tier: "Title Tier", isPlaceholder: true },
  { id: "sp-2", name: "Gold Partner — Slot Open", tier: "Gold Tier", isPlaceholder: true },
  { id: "sp-3", name: "Community Partner — Slot Open", tier: "Associate Tier", isPlaceholder: true },
  { id: "sp-4", name: "Industry Collaborator — Slot Open", tier: "Partner Tier", isPlaceholder: true },
];

export const NETWORK_FAQS: readonly FaqItem[] = [
  {
    id: "faq-1",
    question: "When and where is DATRONIX '27 hosted?",
    answer:
      "DATRONIX '27 is scheduled for February 12, 2027 (IST), hosted by the Department of Artificial Intelligence and Data Science at Easwari Engineering College.",
  },
  {
    id: "faq-2",
    question: "How does the Trifecta Team Pass work?",
    answer:
      "Trifecta is exclusively a team pass for 3, 4, or 5 members. The full team participates together across exactly two compatible, non-overlapping eligible events (excluding Hack-O-Tank and Webify AI), with food entitlement for every confirmed member. Pricing is To Be Announced.",
  },
  {
    id: "faq-3",
    question: "Why is registration currently marked as gated?",
    answer:
      "Live registrations and payment submissions remain disabled until official event details, Trifecta pricing tiers, payment QR codes, and Google Forms configuration are finalized by the organizers.",
  },
  {
    id: "faq-4",
    question: "Who can access the Command Centre scoreboard?",
    answer:
      "The Command Centre is a private scoreboard accessible only to authorized participants and Trifecta pass holders for their own confirmed teams after atomic round publication.",
  },
];
