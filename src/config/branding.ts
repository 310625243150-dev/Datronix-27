export interface BrandAsset {
  src: string;
  alt: string;
  width: number;
  height: number;
  aspectRatio: string;
  assetKind: "full-wordmark-dark" | "full-wordmark-transparent" | "standalone-emblem";
  isPlaceholder: boolean;
  approvedUsage: readonly string[];
  notes: string;
}

/**
 * Authoritative branding asset registry.
 * - /public/assets/branding/datronix-logo.png (1774x887): full wordmark with dark crimson backdrop.
 * - /public/assets/branding/datronix-icon.png (2172x724): transparent full wordmark (NOT a standalone icon).
 * - /public/assets/branding/datronix-emblem-placeholder.svg (128x128): temporary standalone D emblem
 *   until the owner supplies an official standalone 1:1 D emblem PNG.
 */
export const BRAND_ASSETS = {
  fullWordmarkDark: {
    src: "/assets/branding/datronix-logo.png",
    alt: "DATRONIX '27 official metallic gold wordmark on crimson backdrop",
    width: 1774,
    height: 887,
    aspectRatio: "2:1",
    assetKind: "full-wordmark-dark",
    isPlaceholder: false,
    approvedUsage: ["Framed promotional cards", "Social/OG previews"],
    notes: "Original 2:1 RGB PNG. Do not distort, crop, or overwrite.",
  },
  fullWordmarkTransparent: {
    src: "/assets/branding/datronix-icon.png",
    alt: "DATRONIX '27 transparent metallic gold wordmark",
    width: 2172,
    height: 724,
    aspectRatio: "3:1",
    assetKind: "full-wordmark-transparent",
    isPlaceholder: false,
    approvedUsage: [
      "The Awakening brand reveal",
      "The Core hero wordmark",
      "Trifecta Pass embossed wordmark",
      "Footer & dashboard headers",
    ],
    notes:
      "Original 3:1 RGBA PNG transparent full wordmark (not a standalone square icon). Preserve 3:1 aspect ratio.",
  },
  standaloneEmblem: {
    src: "/assets/branding/datronix-emblem-placeholder.svg",
    alt: "DATRONIX '27 temporary standalone D-reactor emblem placeholder",
    width: 128,
    height: 128,
    aspectRatio: "1:1",
    assetKind: "standalone-emblem",
    isPlaceholder: true,
    approvedUsage: ["Floating navigation bar", "Favicon", "Loading / Awakening emblem"],
    notes:
      "TEMPORARY PLACEHOLDER: Replace with official standalone square D emblem PNG when supplied.",
  },
} as const satisfies Record<string, BrandAsset>;
