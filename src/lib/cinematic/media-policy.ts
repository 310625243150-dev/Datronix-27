import {
  AWAKENING_CINEMATIC_MANIFEST,
  type AwakeningAudioSource,
  type AwakeningOrientation,
  type AwakeningVideoAsset,
} from "../../config/cinematic";
import type { RenderQualityTier } from "../quality-tiers";
import type { AwakeningBypassOrOutcomeReason } from "./awakening-state";

export type HeroLayoutMode = "desktop" | "mobile-portrait" | "mobile-landscape";

export interface EligibilityInput {
  viewportWidth: number;
  viewportHeight: number;
  qualityTier: RenderQualityTier;
  prefersReducedMotion: boolean;
  saveData: boolean;
  effectiveConnectionType?: string;
  supportsH264: boolean;
  sessionCompleted: boolean;
  locationHash: string;
  initialScrollY: number;
  explicitReplay: boolean;
  allowReplayOverReducedMotion?: boolean;
  forceReplayParam?: boolean;
}

export interface EligibilityDecision {
  eligible: boolean;
  layoutMode: HeroLayoutMode;
  orientation: AwakeningOrientation;
  reason: AwakeningBypassOrOutcomeReason;
  videoAsset: AwakeningVideoAsset | null;
  initialPosterUrl: string;
  finalPosterUrl: string;
  preferLiveHeroOnBypass: boolean;
}

export interface VideoFramingSpec {
  mode: "cover" | "height-locked-ultrawide";
  objectPosition: string;
  applySideMask: boolean;
}

const SECTION_DEEP_LINK_HASHES = new Set([
  "#about-datronix",
  "#office-bearers",
  "#the-arena",
  "#the-trifecta",
  "#the-command-centre",
  "#the-timeline",
  "#the-network",
]);

/**
 * Matches the authoritative layout breakpoints in CinematicHeroGateway.tsx & NeuralBrainScene.tsx.
 */
export function selectHeroLayoutMode(width: number, height: number): HeroLayoutMode {
  if (width >= 1024) {
    return "desktop";
  }
  if (width > height) {
    return "mobile-landscape";
  }
  return "mobile-portrait";
}

export function getOrientationForLayout(layoutMode: HeroLayoutMode): AwakeningOrientation {
  return layoutMode === "mobile-portrait" ? "mobile" : "desktop";
}

/**
 * Conservative Gate C playback & asset selection policy.
 * Evaluates all bypass guards BEFORE assigning a video src so zero unnecessary bytes are fetched.
 */
export function evaluateAwakeningEligibility(input: EligibilityInput): EligibilityDecision {
  const layoutMode = selectHeroLayoutMode(input.viewportWidth, input.viewportHeight);
  const orientation = getOrientationForLayout(layoutMode);
  const initialPosterUrl =
    orientation === "mobile"
      ? AWAKENING_CINEMATIC_MANIFEST.posters.mobileInitial.url
      : AWAKENING_CINEMATIC_MANIFEST.posters.desktopInitial.url;
  const finalPosterUrl =
    orientation === "mobile"
      ? AWAKENING_CINEMATIC_MANIFEST.posters.mobileFinal.url
      : AWAKENING_CINEMATIC_MANIFEST.posters.desktopFinal.url;

  const hasWebglHero = input.qualityTier !== "fallback";
  const hasCalibratedBloomHero =
    input.qualityTier === "high" || input.qualityTier === "mobile-high";

  const bypass = (
    reason: AwakeningBypassOrOutcomeReason,
    preferLiveHeroOnBypass = hasWebglHero,
  ): EligibilityDecision => ({
    eligible: false,
    layoutMode,
    orientation,
    reason,
    videoAsset: null,
    initialPosterUrl,
    finalPosterUrl,
    preferLiveHeroOnBypass,
  });

  if (input.qualityTier === "fallback") {
    return bypass("webgl-fallback", false);
  }

  if (input.prefersReducedMotion && !input.allowReplayOverReducedMotion) {
    return bypass("reduced-motion", false);
  }

  if (!input.explicitReplay) {
    if (input.saveData) {
      return bypass("save-data", hasWebglHero);
    }

    if (
      input.effectiveConnectionType === "slow-2g" ||
      input.effectiveConnectionType === "2g"
    ) {
      return bypass("slow-connection", hasWebglHero);
    }

    if (SECTION_DEEP_LINK_HASHES.has(input.locationHash.toLowerCase())) {
      return bypass("deep-link-section", hasWebglHero);
    }

    if (input.initialScrollY > 120) {
      return bypass("scrolled-past-hero", hasWebglHero);
    }

    if (input.sessionCompleted && !input.forceReplayParam) {
      return bypass("session-completed", hasWebglHero);
    }
  }

  if (layoutMode === "mobile-landscape") {
    return bypass("landscape-mobile-layout", hasWebglHero);
  }

  // Per Gate B2 handoff-manifest-v4 & Section 20: balanced/mobile DirectRenderRig tiers
  // render materially darker (11.9-17.9 luma vs 35.4-45.6 calibrated endpoint), so direct live hero avoids jarring step.
  if (!hasCalibratedBloomHero) {
    return bypass("lower-tier-direct-hero", hasWebglHero);
  }

  if (!input.supportsH264) {
    return bypass("codec-unsupported", hasWebglHero);
  }

  return {
    eligible: true,
    layoutMode,
    orientation,
    reason: input.explicitReplay ? "explicit-replay" : "eligible",
    videoAsset: AWAKENING_CINEMATIC_MANIFEST.videos[orientation],
    initialPosterUrl,
    finalPosterUrl,
    preferLiveHeroOnBypass: hasWebglHero,
  };
}

/**
 * Matches CSS framing to Gate B2 validated alignment and Three.js vertical 42deg FOV camera scaling.
 */
export function getVideoFramingSpec(
  orientation: AwakeningOrientation,
  viewportWidth: number,
  viewportHeight: number,
): VideoFramingSpec {
  const aspect = viewportWidth / Math.max(viewportHeight, 1);

  if (orientation === "mobile") {
    return {
      mode: "cover",
      objectPosition: "center",
      applySideMask: false,
    };
  }

  // Ultrawide screens (> 1.95 aspect, e.g. 3440x1440): height-lock 16:9 canvas so Three.js 42deg vFOV scale matches 1:1
  if (aspect > 1.95) {
    return {
      mode: "height-locked-ultrawide",
      objectPosition: "right center",
      applySideMask: true,
    };
  }

  // Narrower desktops (e.g. 1440x900 16:10 or 1024x768 4:3) bias focus rightward around brainTargetX
  if (aspect < 1.72) {
    return {
      mode: "cover",
      objectPosition: aspect < 1.45 ? "78% center" : "72% center",
      applySideMask: false,
    };
  }

  return {
    mode: "cover",
    objectPosition: "center",
    applySideMask: false,
  };
}

export function checkBrowserSupportsH264(): boolean {
  if (typeof document === "undefined") {
    return false;
  }
  try {
    const v = document.createElement("video");
    if (typeof v.canPlayType !== "function") {
      return false;
    }
    return Boolean(
      v.canPlayType('video/mp4; codecs="avc1.640029"') ||
        v.canPlayType('video/mp4; codecs="avc1.4D401F"') ||
        v.canPlayType("video/mp4"),
    );
  } catch {
    return false;
  }
}

export function selectCompatibleAudioSource(): AwakeningAudioSource {
  if (typeof document !== "undefined") {
    try {
      const a = document.createElement("audio");
      if (typeof a.canPlayType === "function") {
        const opusSupport = a.canPlayType(AWAKENING_CINEMATIC_MANIFEST.optionalAudio.opus.canPlayProbe);
        if (opusSupport === "probably" || opusSupport === "maybe") {
          return AWAKENING_CINEMATIC_MANIFEST.optionalAudio.opus;
        }
      }
    } catch {
      // Fallback to AAC M4A
    }
  }
  return AWAKENING_CINEMATIC_MANIFEST.optionalAudio.aac;
}
