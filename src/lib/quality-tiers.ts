export type RenderQualityTier = "high" | "balanced" | "mobile" | "fallback";

export interface QualityTierProfile {
  tier: RenderQualityTier;
  label: string;
  dpr: [number, number];
  maxDpr: number;
  pixelBudget: number;
  particleStride: number;
  interiorParticleRatio: number;
  hubRatio: number;
  primaryPathwayRatio: number;
  secondaryPathwayRatio: number;
  currentParticleRatio: number;
  dustCount: number;
  enableBloom: boolean;
  enableCorticalShell: boolean;
}

export const QUALITY_PROFILES: Record<RenderQualityTier, QualityTierProfile> = {
  high: {
    tier: "high",
    label: "High Quality",
    dpr: [0.55, 1.6],
    maxDpr: 1.6,
    pixelBudget: 5_000_000, // 4M-6M framebuffer pixel budget
    particleStride: 2,
    interiorParticleRatio: 1.0,
    hubRatio: 1,
    primaryPathwayRatio: 1,
    secondaryPathwayRatio: 1,
    currentParticleRatio: 1,
    dustCount: 620,
    enableBloom: true,
    enableCorticalShell: true,
  },
  balanced: {
    tier: "balanced",
    label: "Balanced Quality",
    dpr: [0.55, 1.3],
    maxDpr: 1.3,
    pixelBudget: 2_500_000, // 2M-3M framebuffer pixel budget
    particleStride: 3,
    interiorParticleRatio: 0.75,
    hubRatio: 0.92,
    primaryPathwayRatio: 1,
    secondaryPathwayRatio: 0.55,
    currentParticleRatio: 0.85,
    dustCount: 380,
    enableBloom: false,
    enableCorticalShell: true,
  },
  mobile: {
    tier: "mobile",
    label: "Mobile Quality",
    dpr: [0.7, 1.85],
    maxDpr: 1.85,
    pixelBudget: 1_150_000, // 0.8M-1.5M framebuffer pixel budget (sharp filaments inside 1.15M ceiling)
    particleStride: 3,
    interiorParticleRatio: 0.72,
    hubRatio: 0.92,
    primaryPathwayRatio: 1,
    secondaryPathwayRatio: 0.65,
    currentParticleRatio: 0.85,
    dustCount: 220,
    enableBloom: false,
    enableCorticalShell: true,
  },
  fallback: {
    tier: "fallback",
    label: "Static Architectural Mode",
    dpr: [1, 1],
    maxDpr: 1,
    pixelBudget: 1_000_000,
    particleStride: 4,
    interiorParticleRatio: 0,
    hubRatio: 0,
    primaryPathwayRatio: 0,
    secondaryPathwayRatio: 0,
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
