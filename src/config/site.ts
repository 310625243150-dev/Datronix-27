export interface NavItem {
  label: string;
  href: string;
  sectionId?: string;
}

export interface HomepageSectionMeta {
  order: number;
  id: string;
  name: string;
  subtitle: string;
  phaseTarget: string;
}

export const SITE_CONFIG = {
  name: "DATRONIX '27",
  institution: "Easwari Engineering College",
  department: "Department of Artificial Intelligence and Data Science",
  symposiumDateDisplay: "February 12, 2027",
  symposiumDateIso:
    process.env.NEXT_PUBLIC_SYMPOSIUM_DATE ?? "2027-02-12T09:00:00+05:30",
  timeZone: process.env.NEXT_PUBLIC_TIMEZONE ?? "Asia/Kolkata",
  featureGates: {
    registrationEnabled:
      process.env.NEXT_PUBLIC_REGISTRATION_ENABLED === "true",
    paymentsEnabled: process.env.NEXT_PUBLIC_PAYMENTS_ENABLED === "true",
  },
} as const;

export const PRIMARY_NAV_ITEMS: readonly NavItem[] = [
  { label: "Home", href: "/#the-core", sectionId: "the-core" },
  { label: "About", href: "/#about-datronix", sectionId: "about-datronix" },
  { label: "Events", href: "/events", sectionId: "the-arena" },
  { label: "Trifecta Pass", href: "/trifecta", sectionId: "the-trifecta" },
  { label: "Schedule", href: "/#the-timeline", sectionId: "the-timeline" },
] as const;

export const HOMEPAGE_SECTIONS: readonly HomepageSectionMeta[] = [
  {
    order: 1,
    id: "the-awakening",
    name: "The Awakening",
    subtitle: "Cinematic Reactor Ignition",
    phaseTarget: "Phase 2",
  },
  {
    order: 2,
    id: "the-core",
    name: "The Core",
    subtitle: "Interactive AI Reactor & Gateway Hero",
    phaseTarget: "Phase 2",
  },
  {
    order: 3,
    id: "about-datronix",
    name: "About Datronix",
    subtitle: "Department of Artificial Intelligence and Data Science",
    phaseTarget: "Phase 2",
  },
  {
    order: 4,
    id: "office-bearers",
    name: "Office Bearers",
    subtitle: "47-Member Department Leadership Showcase",
    phaseTarget: "Phase 2",
  },
  {
    order: 5,
    id: "the-arena",
    name: "The Arena",
    subtitle: "Technical & Non-Technical Event Discovery",
    phaseTarget: "Phase 3",
  },
  {
    order: 6,
    id: "the-trifecta",
    name: "The Trifecta",
    subtitle: "Premium 3 / 4 / 5-Member Team Pass",
    phaseTarget: "Phase 3",
  },
  {
    order: 7,
    id: "the-command-centre",
    name: "The Command Centre",
    subtitle: "Private Authorized Scoreboard",
    phaseTarget: "Phase 6",
  },
  {
    order: 8,
    id: "the-timeline",
    name: "The Timeline",
    subtitle: "Interactive IST Schedule (Asia/Kolkata)",
    phaseTarget: "Phase 2",
  },
  {
    order: 9,
    id: "the-network",
    name: "The Network",
    subtitle: "Sponsors, Contacts, FAQs & Footer",
    phaseTarget: "Phase 2",
  },
] as const;
