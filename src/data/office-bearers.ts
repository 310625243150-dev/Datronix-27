import type { OfficeBearerRecord } from "@/types/domain";

/**
 * Exactly 47 configurable placeholder records for the Office Bearers carousel.
 * Official portraits, names, and designations are pending from the project owner
 * and will eventually be managed through the Super Admin portal.
 */
export const OFFICE_BEARERS_PLACEHOLDERS: readonly OfficeBearerRecord[] =
  Array.from({ length: 47 }, (_, index) => {
    const num = index + 1;
    const padded = String(num).padStart(2, "0");

    return {
      id: `ob-placeholder-${padded}`,
      fullName: `Office Bearer ${padded}`,
      designation: "Official Designation TBA",
      photoUrl: null,
      displayOrder: num,
      isActive: true,
      isPlaceholder: true,
    };
  });
