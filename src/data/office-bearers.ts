import type { OfficeBearerInput, OfficeBearerRecord } from "../types/domain";

export interface OfficeBearersSectionConfig {
  eyebrow: string;
  /** Working title specified for Gate E1/E1.1, kept easily configurable */
  title: string;
  description: string;
  memberCountBadge: string;
  holdSeconds: number;
  transitionSeconds: number;
  centerScale: number;
  portraitDirectoryNote: string;
}

export const OFFICE_BEARERS_CONFIG: OfficeBearersSectionConfig = {
  eyebrow: "04 // Office Bearers",
  title: "The Minds Behind Datronix",
  description:
    "Behind Datronix '27 is a team of 47 dedicated student leaders, united by a shared passion for technology, creativity and collaboration. Meet the people working together to bring this experience to life.",
  memberCountBadge: "47 STUDENT LEADERS",
  holdSeconds: 1.8,
  transitionSeconds: 1.3,
  centerScale: 1.28,
  portraitDirectoryNote: "/public/assets/office-bearers/",
};

/**
 * Authoritative 47-record placeholder roster for Gate E1 / E1.1.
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
      designation: "Student Organizing Committee · Role Pending",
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

function unitSmoothstep(edge0: number, edge1: number, x: number): number {
  const t = Math.max(0, Math.min(1, (x - edge0) / (edge1 - edge0)));
  return t * t * (3 - 2 * t);
}

/**
 * Gate E1.1 Opacity Hierarchy:
 * - Center card (absRel = 0): 1.00
 * - Immediate neighbors (absRel = 1): 0.72 (target 0.65 - 0.80)
 * - Second neighbors (absRel = 2): 0.44 (target 0.35 - 0.55)
 * - Peripheral cards (absRel >= 3.5): 0.20 (target 0.10 - 0.30)
 */
export function computeCardOpacity(absRel: number): number {
  if (absRel <= 1.0) {
    return 1.0 - 0.28 * unitSmoothstep(0, 1.0, absRel);
  }
  if (absRel <= 2.0) {
    return 0.72 - 0.28 * unitSmoothstep(1.0, 2.0, absRel);
  }
  if (absRel <= 3.5) {
    return 0.44 - 0.24 * unitSmoothstep(2.0, 3.5, absRel);
  }
  return 0.2 - 0.06 * unitSmoothstep(3.5, 6.0, absRel);
}
