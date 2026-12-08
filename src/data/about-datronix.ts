import { SITE_CONFIG } from "../config/site";

export interface AboutStatisticConfig {
  id: string;
  label: string;
  /** Keep null while unconfirmed; unavailable statistics stay hidden publicly. */
  value: number | null;
  prefix?: string;
  suffix?: string;
  footnote?: string;
  isConfigured: boolean;
}

export interface AboutEditorialPillar {
  id: string;
  code: string;
  title: string;
  description: string;
}

export interface AboutIdentityFact {
  label: string;
  value: string;
  detail: string;
}

export interface AboutDatronixContent {
  eyebrow: string;
  title: string;
  tagline: string;
  lead: string;
  editorialParagraphs: readonly string[];
  identityFacts: readonly AboutIdentityFact[];
  pillars: readonly AboutEditorialPillar[];
  statistics: readonly AboutStatisticConfig[];
  ctaLabel: string;
  ctaHref: string;
}

/**
 * Centralized About Datronix content & configurable statistics.
 * Confirmed facts only (institution, department, February 12, 2027 IST, tagline).
 * Provisional editorial paragraphs may be replaced directly here without touching JSX.
 */
export const ABOUT_DATRONIX_CONTENT: AboutDatronixContent = {
  eyebrow: "03 // About Datronix",
  title: "Where Intelligence Converges",
  tagline: "Where Intelligence Converges",
  lead: `Presented by the ${SITE_CONFIG.department} at ${SITE_CONFIG.institution}, ${SITE_CONFIG.name} convenes student technologists, researchers, and creative problem-solvers on ${SITE_CONFIG.symposiumDateDisplay} (${SITE_CONFIG.timeZone}).`,
  editorialParagraphs: [
    "Conceived as a cohesive digital command environment rather than an ordinary campus brochure, Datronix '27 brings algorithmic engineering, applied AI competitions, and cross-disciplinary arena formats under one disciplined schedule.",
    "Provisional symposium copy displayed here reflects confirmed institutional details only; official track announcements, finalized schedules, and verified numerical milestones will populate automatically as organizers confirm them.",
  ],
  identityFacts: [
    {
      label: "Host Institution",
      value: SITE_CONFIG.institution,
      detail: "Campus venues and auditorium allocations will be published upon confirmation.",
    },
    {
      label: "Organizing Department",
      value: "Artificial Intelligence & Data Science",
      detail: "Led by department faculty advisors and the 47-member student leadership committee.",
    },
    {
      label: "Symposium Date",
      value: SITE_CONFIG.symposiumDateDisplay,
      detail: `Scheduled strictly in Indian Standard Time (${SITE_CONFIG.timeZone}).`,
    },
  ],
  pillars: [
    {
      id: "architecture",
      code: "01 // STRUCTURE",
      title: "Technical & Non-Technical Arena",
      description:
        "Independent event discovery paired with unified roster rules and verified team registrations.",
    },
    {
      id: "trifecta",
      code: "02 // TEAM PASS",
      title: "Synchronized Trifecta Experience",
      description:
        "Coordinated multi-event participation for eligible 3, 4, and 5-member teams without schedule conflicts.",
    },
    {
      id: "telemetry",
      code: "03 // PRECISION",
      title: "Private Command Telemetry",
      description:
        "Confidential team scoreboards governed by coordinator review and atomic round publication.",
    },
  ],
  /**
   * Configurable symposium metrics.
   * Leave `value: null` and `isConfigured: false` until confirmed by the project owner.
   */
  statistics: [
    {
      id: "technical-events",
      label: "Technical Events",
      value: null,
      suffix: "+",
      isConfigured: false,
    },
    {
      id: "non-technical-events",
      label: "Non-Technical Events",
      value: null,
      suffix: "+",
      isConfigured: false,
    },
    {
      id: "participants",
      label: "Expected Participants",
      value: null,
      suffix: "+",
      isConfigured: false,
    },
    {
      id: "prize-pool",
      label: "Prize Pool",
      value: null,
      prefix: "₹",
      isConfigured: false,
    },
    {
      id: "institutions",
      label: "Participating Institutions",
      value: null,
      suffix: "+",
      isConfigured: false,
    },
  ],
  ctaLabel: "Meet Leadership Committee",
  ctaHref: "#office-bearers",
};

export function getVisibleAboutStatistics(
  statistics: readonly AboutStatisticConfig[] = ABOUT_DATRONIX_CONTENT.statistics,
): AboutStatisticConfig[] {
  return statistics.filter(
    (stat) =>
      stat.isConfigured &&
      typeof stat.value === "number" &&
      Number.isFinite(stat.value) &&
      stat.value >= 0,
  );
}
