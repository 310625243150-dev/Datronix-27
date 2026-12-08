export type RenderQualityTier = "high" | "balanced" | "mobile-high" | "mobile" | "fallback";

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
  ambientStreamCount: number;
  midgroundPulseCount: number;
  foregroundDustCount: number;
  enableBloom: boolean;
  bloomResolutionScale: number;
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
    tertiaryRatio: 0.78,
    currentParticleRatio: 1.0,
    dustCount: 540,
    ambientStreamCount: 18,
    midgroundPulseCount: 280,
    foregroundDustCount: 64,
    enableBloom: true,
    bloomResolutionScale: 1.0,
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
    interiorParticleCount: 1_050,
    hubRatio: 1.0,
    primaryPathwayRatio: 1.0,
    secondaryPathwayRatio: 0.72,
    cerebStemRatio: 0.78,
    tertiaryRatio: 0.48,
    currentParticleRatio: 0.9,
    dustCount: 380,
    ambientStreamCount: 14,
    midgroundPulseCount: 200,
    foregroundDustCount: 44,
    enableBloom: false,
    bloomResolutionScale: 0.5,
    enableCorticalShell: true,
  },
  "mobile-high": {
    tier: "mobile-high",
    label: "Mobile Enhanced",
    glbUrl: "/assets/brain/brain-balanced.glb",
    dpr: [0.7, 1.85],
    maxDpr: 1.85,
    pixelBudget: 1_350_000,
    particleCount: 10_500,
    interiorParticleCount: 1_150,
    hubRatio: 1.0,
    primaryPathwayRatio: 1.0,
    secondaryPathwayRatio: 0.88,
    cerebStemRatio: 0.92,
    tertiaryRatio: 0.56,
    currentParticleRatio: 1.0,
    dustCount: 280,
    ambientStreamCount: 12,
    midgroundPulseCount: 140,
    foregroundDustCount: 30,
    enableBloom: true,
    bloomResolutionScale: 0.5,
    enableCorticalShell: true,
  },
  mobile: {
    tier: "mobile",
    label: "Mobile Quality",
    glbUrl: "/assets/brain/brain-mobile.glb",
    dpr: [0.65, 1.65],
    maxDpr: 1.65,
    pixelBudget: 1_150_000,
    particleCount: 8_200,
    interiorParticleCount: 950,
    hubRatio: 1.0,
    primaryPathwayRatio: 1.0,
    secondaryPathwayRatio: 0.72,
    cerebStemRatio: 0.82,
    tertiaryRatio: 0.40,
    currentParticleRatio: 0.90,
    dustCount: 220,
    ambientStreamCount: 10,
    midgroundPulseCount: 90,
    foregroundDustCount: 22,
    enableBloom: false,
    bloomResolutionScale: 0.5,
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
    ambientStreamCount: 0,
    midgroundPulseCount: 0,
    foregroundDustCount: 0,
    enableBloom: false,
    bloomResolutionScale: 0.5,
    enableCorticalShell: false,
  },
};

export function isIntegratedDesktopGpu(rendererLabel: string): boolean {
  if (!rendererLabel) return false;
  return /intel\(|uhd graphics|iris\(|hd graphics|llvmpipe|swiftshader|microsoft basic/i.test(
    rendererLabel,
  );
}

export function computeAdaptiveDpr(
  tier: RenderQualityTier,
  viewportWidth: number,
  viewportHeight: number,
  deviceDpr: number,
  isIntegratedGpu = false,
): number {
  const profile = QUALITY_PROFILES[tier];
  const area = Math.max(viewportWidth * viewportHeight, 1);
  // Integrated desktop GPUs (e.g. Intel UHD on default Windows ANGLE D3D11) run full HDR bloom at >30ms at 1080p+;
  // capping the effective fragment budget to ~0.86M pixels keeps high-tier geometry/bloom at <=16.67ms without losing particles or pathways.
  const effectivePixelBudget =
    isIntegratedGpu && tier === "high" ? 860_000 : profile.pixelBudget;
  const budgetDpr = Math.sqrt(effectivePixelBudget / area);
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

  const cores = navigator.hardwareConcurrency ?? 4;
  const nav = navigator as Navigator & {
    deviceMemory?: number;
    connection?: { saveData?: boolean };
  };
  const deviceMemory = nav.deviceMemory ?? 8;
  const saveData = Boolean(nav.connection?.saveData);

  if (window.innerWidth < 768) {
    if (cores <= 4 || deviceMemory <= 4 || saveData) {
      return "mobile";
    }
    return "mobile-high";
  }

  if (cores <= 4 || deviceMemory <= 4 || saveData) {
    return "balanced";
  }

  return "high";
}
