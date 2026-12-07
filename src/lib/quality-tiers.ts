export type RenderQualityTier = "high" | "balanced" | "mobile" | "fallback";

export interface QualityTierProfile {
  tier: RenderQualityTier;
  label: string;
  glbUrl: string;
  dpr: [number, number];
  maxDpr: number;
  pixelBudget: number;
  particleCount: number;
  interiorParticleCount: number;
  hubRatio: number;
  primaryPathwayRatio: number;
  secondaryPathwayRatio: number;
  cerebStemRatio: number;
  tertiaryRatio: number;
  currentParticleRatio: number;
  dustCount: number;
  enableBloom: boolean;
  enableCorticalShell: boolean;
}

export const QUALITY_PROFILES: Record<RenderQualityTier, QualityTierProfile> = {
  high: {
    tier: "high",
    label: "High Quality",
    glbUrl: "/assets/brain/brain-high.glb",
    dpr: [0.55, 1.6],
    maxDpr: 1.6,
    pixelBudget: 5_000_000,
    particleCount: 16_000,
    interiorParticleCount: 1_500,
    hubRatio: 1.0,
    primaryPathwayRatio: 1.0,
    secondaryPathwayRatio: 1.0,
    cerebStemRatio: 1.0,
    tertiaryRatio: 0.75,
    currentParticleRatio: 1.0,
    dustCount: 420,
    enableBloom: true,
    enableCorticalShell: true,
  },
  balanced: {
    tier: "balanced",
    label: "Balanced Quality",
    glbUrl: "/assets/brain/brain-balanced.glb",
    dpr: [0.55, 1.3],
    maxDpr: 1.3,
    pixelBudget: 2_500_000,
    particleCount: 10_500,
    interiorParticleCount: 1_000,
    hubRatio: 1.0,
    primaryPathwayRatio: 1.0,
    secondaryPathwayRatio: 0.65,
    cerebStemRatio: 0.72,
    tertiaryRatio: 0.40,
    currentParticleRatio: 0.85,
    dustCount: 280,
    enableBloom: false,
    enableCorticalShell: true,
  },
  mobile: {
    tier: "mobile",
    label: "Mobile Quality",
    glbUrl: "/assets/brain/brain-mobile.glb",
    dpr: [0.7, 1.85],
    maxDpr: 1.85,
    pixelBudget: 1_150_000,
    particleCount: 6_500,
    interiorParticleCount: 650,
    hubRatio: 1.0,
    primaryPathwayRatio: 1.0,
    secondaryPathwayRatio: 0.50,
    cerebStemRatio: 0.60,
    tertiaryRatio: 0.25,
    currentParticleRatio: 0.80,
    dustCount: 180,
    enableBloom: false,
    enableCorticalShell: true,
  },
  fallback: {
    tier: "fallback",
    label: "Static Architectural Mode",
    glbUrl: "/assets/brain/brain-mobile.glb",
    dpr: [1, 1],
    maxDpr: 1,
    pixelBudget: 1_000_000,
    particleCount: 0,
    interiorParticleCount: 0,
    hubRatio: 0,
    primaryPathwayRatio: 0,
    secondaryPathwayRatio: 0,
    cerebStemRatio: 0,
    tertiaryRatio: 0,
    currentParticleRatio: 0,
    dustCount: 0,
    enableBloom: false,
    enableCorticalShell: false,
  },
};

export function computeAdaptiveDpr(
  tier: RenderQualityTier,
  viewportWidth: number,
  viewportHeight: number,
  deviceDpr: number,
): number {
  const profile = QUALITY_PROFILES[tier];
  const area = Math.max(viewportWidth * viewportHeight, 1);
  const budgetDpr = Math.sqrt(profile.pixelBudget / area);
  const raw = Math.min(deviceDpr, profile.maxDpr, budgetDpr);
  return Number(Math.max(0.55, raw).toFixed(2));
}

export function detectInitialQualityTier(
  webglAvailable: boolean,
  reducedMotion: boolean,
): RenderQualityTier {
  if (!webglAvailable || reducedMotion || typeof window === "undefined") {
    return "fallback";
  }

  if (window.innerWidth < 768) {
    return "mobile";
  }

  const cores = navigator.hardwareConcurrency ?? 4;
  const deviceMemory =
    (navigator as Navigator & { deviceMemory?: number }).deviceMemory ?? 8;

  if (cores <= 4 || deviceMemory <= 4) {
    return "balanced";
  }

  return "high";
}
