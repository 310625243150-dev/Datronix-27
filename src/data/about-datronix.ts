import { SITE_CONFIG } from "../config/site";

export interface AboutStatisticConfig {
  id: string;
  label: string;
  /** Keep null while unconfirmed; unavailable statistics stay hidden publicly. */
  value: number | null;
  prefix?: string;
  suffix?: string;
  isConfigured: boolean;
}

export interface AboutEditorialPillar {
  id: string;
  eyebrow: string;
  title: string;
  description: string;
}

export interface AboutIdentityFact {
  label: string;
  value: string;
}

export interface AboutDatronixContent {
  eyebrow: string;
  title: string;
  tagline: string;
  primaryIntroduction: string;
  supportingTitle: string;
  supportingIntroduction: string;
  dateStatement: string;
  identityFacts: readonly AboutIdentityFact[];
  pillars: readonly AboutEditorialPillar[];
  statistics: readonly AboutStatisticConfig[];
  ctaLabel: string;
  ctaHref: string;
}

/**
 * Centralized visitor-facing content & configurable statistics for About Datronix.
 * Confirmed institutional details only; update provisional copy or enable real
 * numerical statistics directly here when confirmed by the project owner.
 */
export const ABOUT_DATRONIX_CONTENT: AboutDatronixContent = {
  eyebrow: "03 // About Datronix",
  title: "Where Intelligence Converges",
  tagline: "Where Intelligence Converges",
  primaryIntroduction:
    "Datronix '27 is a symposium presented by the Department of Artificial Intelligence and Data Science at Easwari Engineering College, bringing together curious minds, aspiring innovators and creative problem-solvers.",
  supportingTitle: "The Datronix Experience",
  supportingIntroduction:
    "Explore the possibilities of technology, challenge your abilities and collaborate with fellow students through technical and non-technical competitions. Datronix is a space where ideas meet innovation and intelligence becomes action.",
  dateStatement: `Join us on ${SITE_CONFIG.symposiumDateDisplay}.`,
  identityFacts: [
    {
      label: "Hosted By",
      value: SITE_CONFIG.institution,
    },
    {
      label: "Department",
      value: "Artificial Intelligence & Data Science",
    },
    {
      label: "Date",
      value: SITE_CONFIG.symposiumDateDisplay,
    },
  ],
  pillars: [
    {
      id: "arena",
      eyebrow: "Competitions",
      title: "Explore the Arena",
      description:
        "Technical and non-technical contests designed to test analytical thinking, engineering craft, and teamwork.",
    },
    {
      id: "trifecta",
      eyebrow: "Team Pass",
      title: "The Trifecta Experience",
      description:
        "A dedicated pass that brings student teams together across two distinct events under one cohesive schedule.",
    },
    {
      id: "scoreboard",
      eyebrow: "Live Updates",
      title: "Live Team Scoreboard",
      description:
        "Real-time event progress and verified round standings curated for participating teams on symposium day.",
    },
  ],
  /**
   * Configurable symposium metrics.
   * Keep `value: null` and `isConfigured: false` until confirmed figures are supplied.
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
      label: "Participants",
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
  ctaLabel: "Meet the Minds Behind Datronix",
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
