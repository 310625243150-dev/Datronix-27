import { AWAKENING_TIMING } from "../../config/cinematic";

export interface CrossfadeSample {
  /** Smoothstep blend weight w in [0, 1] */
  weight: number;
  /** Video layer opacity (1 - w), fading ONLY top video over opaque WebGL */
  videoOpacity: number;
  /** True once handoff reaches full live state (video opacity === 0) */
  completed: boolean;
  /** True while holding video at end waiting for delayed WebGL */
  waitingForWebgl: boolean;
}

export interface HtmlRevealState {
  compositionSettle: number;
  wordmarkOpacity: number;
  wordmarkSweep: number;
  metaOpacity: number;
  countdownOpacity: number;
  ctaOpacity: number;
  navOpacity: number;
}

export function clamp01(value: number): number {
  if (!Number.isFinite(value)) return 0;
  return Math.max(0, Math.min(1, value));
}

export function smoothstep01(u: number): number {
  const c = clamp01(u);
  return c * c * (3 - 2 * c);
}

export function rampWindow(timeSec: number, startSec: number, endSec: number): number {
  if (endSec <= startSec) return timeSec >= endSec ? 1 : 0;
  return smoothstep01((timeSec - startSec) / (endSec - startSec));
}

/**
 * Approved Gate B2 / C smoothstep handoff math:
 * - Video opacity = 1 - w, Live WebGL opacity remains 1.0 underneath.
 * - Handles video `ended` explicitly so final 7.4667s frame never leaves residual video opacity.
 * - Handles late WebGL readiness via controlled post-end clock without claiming video advances.
 */
export function computeSmoothstepCrossfade(params: {
  currentTimeSec: number;
  videoEnded: boolean;
  isWebglReady: boolean;
  wasWaitingForWebgl: boolean;
  postEndReadyElapsedSec: number;
}): CrossfadeSample {
  const {
    currentTimeSec,
    videoEnded,
    isWebglReady,
    wasWaitingForWebgl,
    postEndReadyElapsedSec,
  } = params;
  const { crossfadeStartSec, crossfadeDurationSec, postEndRecoveryDurationSec } =
    AWAKENING_TIMING.handoff;

  if (!isWebglReady) {
    return {
      weight: 0,
      videoOpacity: 1,
      completed: false,
      waitingForWebgl: currentTimeSec >= crossfadeStartSec || videoEnded,
    };
  }

  if (videoEnded) {
    // Late WebGL recovery: WebGL only became ready after video ended/held
    if (wasWaitingForWebgl) {
      if (postEndReadyElapsedSec >= postEndRecoveryDurationSec) {
        return {
          weight: 1,
          videoOpacity: 0,
          completed: true,
          waitingForWebgl: false,
        };
      }
      const uRec = clamp01(postEndReadyElapsedSec / postEndRecoveryDurationSec);
      const wRec = smoothstep01(uRec);
      return {
        weight: wRec,
        videoOpacity: Number((1 - wRec).toFixed(4)),
        completed: wRec >= 0.9999,
        waitingForWebgl: false,
      };
    }

    // Normal completion: `ended` fired after 6.80..7.4667s smoothstep already ran -> snap cleanly to 0
    return {
      weight: 1,
      videoOpacity: 0,
      completed: true,
      waitingForWebgl: false,
    };
  }

  if (currentTimeSec <= crossfadeStartSec) {
    return {
      weight: 0,
      videoOpacity: 1,
      completed: false,
      waitingForWebgl: false,
    };
  }

  const u = clamp01((currentTimeSec - crossfadeStartSec) / crossfadeDurationSec);
  const w = smoothstep01(u);
  const videoOpacity = u >= 1 ? 0 : Number((1 - w).toFixed(4));

  return {
    weight: w,
    videoOpacity,
    completed: u >= 1,
    waitingForWebgl: false,
  };
}

/**
 * Deterministic HTML reveal ramps synchronized strictly to video playback time:
 * - 5.50-6.20s: Composition settles
 * - 6.20-6.80s: Wordmark reveal + gold light sweep
 * - 6.50-7.00s: College, department & tagline
 * - 6.80-7.30s: Event date & countdown
 * - 7.00-7.50s: Primary/secondary CTAs & navigation
 */
export function computeHtmlRevealState(
  videoTimeSec: number,
  immediateFullReveal: boolean,
): HtmlRevealState {
  if (immediateFullReveal) {
    return {
      compositionSettle: 1,
      wordmarkOpacity: 1,
      wordmarkSweep: 1,
      metaOpacity: 1,
      countdownOpacity: 1,
      ctaOpacity: 1,
      navOpacity: 1,
    };
  }

  const r = AWAKENING_TIMING.htmlRevealSec;
  const wordmark = rampWindow(videoTimeSec, r.wordmark[0], r.wordmark[1]);
  return {
    compositionSettle: rampWindow(videoTimeSec, r.compositionSettle[0], r.compositionSettle[1]),
    wordmarkOpacity: wordmark,
    wordmarkSweep: clamp01((videoTimeSec - 6.2) / 0.85),
    metaOpacity: rampWindow(videoTimeSec, r.institutionAndTagline[0], r.institutionAndTagline[1]),
    countdownOpacity: rampWindow(videoTimeSec, r.dateAndCountdown[0], r.dateAndCountdown[1]),
    ctaOpacity: rampWindow(videoTimeSec, r.ctas[0], r.ctas[1]),
    navOpacity: rampWindow(videoTimeSec, r.nav[0], r.nav[1]),
  };
}
