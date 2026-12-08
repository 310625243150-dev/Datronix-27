import type { OfficeBearerInput, OfficeBearerRecord } from "../types/domain";

export interface OfficeBearersSectionConfig {
  eyebrow: string;
  /** Working title specified for Gate E1, kept easily configurable */
  title: string;
  description: string;
  holdSeconds: number;
  transitionSeconds: number;
  centerScale: number;
  portraitDirectoryNote: string;
}

export const OFFICE_BEARERS_CONFIG: OfficeBearersSectionConfig = {
  eyebrow: "04 // Office Bearers",
  title: "The Minds Behind Datronix",
  description:
    "Department of Artificial Intelligence and Data Science organizing leadership steering DATRONIX '27. Automatic rotation spotlights each of the 47 members equally; hover never interrupts motion.",
  holdSeconds: 1.8,
  transitionSeconds: 1.3,
  centerScale: 1.28,
  portraitDirectoryNote: "/public/assets/office-bearers/",
};

/**
 * Authoritative 47-record placeholder roster for Gate E1.
 * Replace each entry's `name`, `designation`, `portrait` (e.g. "/assets/office-bearers/ob-01.webp"),
 * and set `isPlaceholder: false` once official department office-bearer details arrive.
 * Detailed instructions: reviews/homepage/gate-e1/14-office-bearer-data-guide.md
 */
export const OFFICE_BEARERS_SOURCE: readonly OfficeBearerInput[] = Array.from(
  { length: 47 },
  (_, index): OfficeBearerInput => {
    const order = index + 1;
    const padded = String(order).padStart(2, "0");

    return {
      id: `ob-placeholder-${padded}`,
      name: `Office Bearer ${padded}`,
      designation: "Department Organizing Committee · Role TBA",
      portrait: null,
      displayOrder: order,
      department: "Artificial Intelligence & Data Science",
      isActive: true,
      isPlaceholder: true,
    };
  },
);

export function normalizeOfficeBearers(
  source: readonly OfficeBearerInput[],
): OfficeBearerRecord[] {
  return source
    .filter((entry) => entry.isActive !== false)
    .slice()
    .sort((a, b) => a.displayOrder - b.displayOrder)
    .map((entry) => ({
      id: entry.id,
      name: entry.name,
      fullName: entry.name,
      designation: entry.designation,
      portrait: entry.portrait,
      photoUrl: entry.portrait,
      displayOrder: entry.displayOrder,
      department: entry.department,
      isActive: entry.isActive !== false,
      isPlaceholder: entry.isPlaceholder ?? entry.portrait === null,
    }));
}

export const OFFICE_BEARERS_PLACEHOLDERS: readonly OfficeBearerRecord[] =
  normalizeOfficeBearers(OFFICE_BEARERS_SOURCE);

/**
 * Shortest signed circular offset in [-total/2, +total/2] for seamless N-to-1 wrap.
 */
export function getCircularRelativeOffset(
  cardIndex: number,
  virtualIndex: number,
  total: number,
): number {
  if (total <= 0) {
    return 0;
  }
  let rel = (((cardIndex - virtualIndex) % total) + total) % total;
  if (rel > total / 2) {
    rel -= total;
  }
  return rel;
}
