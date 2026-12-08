import { AWAKENING_STORAGE_KEY, type AwakeningOrientation } from "../../config/cinematic";

export type AwakeningPhase =
  | "idle"
  | "policy-check"
  | "poster"
  | "loading"
  | "ready"
  | "playing"
  | "buffering"
  | "handoff-pending"
  | "crossfading"
  | "live"
  | "fallback"
  | "skipped"
  | "error";

export type AwakeningBypassOrOutcomeReason =
  | "eligible"
  | "reduced-motion"
  | "save-data"
  | "slow-connection"
  | "codec-unsupported"
  | "session-completed"
  | "deep-link-section"
  | "scrolled-past-hero"
  | "landscape-mobile-layout"
  | "lower-tier-direct-hero"
  | "webgl-fallback"
  | "orientation-mismatch"
  | "completed"
  | "user-skipped"
  | "startup-timeout"
  | "stall-timeout"
  | "overall-timeout"
  | "webgl-timeout"
  | "media-error"
  | "autoplay-rejected"
  | "page-hidden"
  | "explicit-replay";

export interface AwakeningStateContext {
  phase: AwakeningPhase;
  sessionId: number;
  orientation: AwakeningOrientation;
  isReplay: boolean;
  reason: AwakeningBypassOrOutcomeReason;
  sceneReady: boolean;
  endedTriggered: boolean;
  errorCount: number;
}

export type AwakeningEvent =
  | { type: "START_POLICY_CHECK"; sessionId: number; orientation: AwakeningOrientation; isReplay?: boolean }
  | { type: "BYPASS_TO_LIVE"; sessionId: number; reason: AwakeningBypassOrOutcomeReason }
  | { type: "BYPASS_TO_FALLBACK"; sessionId: number; reason: AwakeningBypassOrOutcomeReason }
  | { type: "ELIGIBLE_SHOW_POSTER"; sessionId: number }
  | { type: "BEGIN_LOADING"; sessionId: number }
  | { type: "MEDIA_READY"; sessionId: number }
  | { type: "PLAYBACK_STARTED"; sessionId: number }
  | { type: "PLAYBACK_BUFFERING"; sessionId: number }
  | { type: "PLAYBACK_RESUMED"; sessionId: number }
  | { type: "HANDOFF_WAIT_WEBGL"; sessionId: number }
  | { type: "BEGIN_CROSSFADE"; sessionId: number }
  | { type: "FINISH_TO_LIVE"; sessionId: number }
  | { type: "SCENE_READY_UPDATE"; sessionId: number; ready: boolean }
  | { type: "SKIP"; sessionId: number; hasWebglScene: boolean }
  | { type: "FAILURE"; sessionId: number; reason: AwakeningBypassOrOutcomeReason; preferLiveHero: boolean }
  | { type: "TIMEOUT"; sessionId: number; reason: AwakeningBypassOrOutcomeReason; preferLiveHero: boolean }
  | { type: "REPLAY"; nextSessionId: number; orientation: AwakeningOrientation };

const ALLOWED_TRANSITIONS: Record<AwakeningPhase, readonly AwakeningPhase[]> = {
  idle: ["policy-check"],
  "policy-check": ["poster", "live", "fallback"],
  poster: ["loading", "skipped", "fallback", "live", "error"],
  loading: ["ready", "playing", "skipped", "fallback", "live", "error"],
  ready: ["playing", "skipped", "fallback", "live", "error"],
  playing: ["buffering", "handoff-pending", "crossfading", "live", "skipped", "fallback", "error"],
  buffering: ["playing", "handoff-pending", "crossfading", "skipped", "fallback", "live", "error"],
  "handoff-pending": ["crossfading", "skipped", "fallback", "live", "error"],
  crossfading: ["live", "skipped", "fallback", "error"],
  live: ["poster", "policy-check"],
  fallback: ["policy-check", "poster"],
  skipped: ["policy-check", "poster"],
  error: ["fallback", "policy-check"],
};

let memoryCompletedFallback = false;

export function createInitialAwakeningState(): AwakeningStateContext {
  return {
    phase: "idle",
    sessionId: 0,
    orientation: "desktop",
    isReplay: false,
    reason: "eligible",
    sceneReady: false,
    endedTriggered: false,
    errorCount: 0,
  };
}

export function canTransitionAwakening(from: AwakeningPhase, to: AwakeningPhase): boolean {
  return ALLOWED_TRANSITIONS[from].includes(to);
}

export function isActiveCinematicPhase(phase: AwakeningPhase): boolean {
  return (
    phase === "policy-check" ||
    phase === "poster" ||
    phase === "loading" ||
    phase === "ready" ||
    phase === "playing" ||
    phase === "buffering" ||
    phase === "handoff-pending" ||
    phase === "crossfading"
  );
}

export function isTerminalResolvedPhase(phase: AwakeningPhase): boolean {
  return phase === "live" || phase === "fallback" || phase === "skipped" || phase === "error";
}

export function isWaitingForFirstVideoFrame(
  phase: AwakeningPhase,
  firstFramePresented: boolean,
): boolean {
  return isActiveCinematicPhase(phase) && !firstFramePresented;
}

export function transitionAwakeningState(
  prev: AwakeningStateContext,
  event: AwakeningEvent,
): AwakeningStateContext {
  if (event.type === "START_POLICY_CHECK") {
    if (!canTransitionAwakening(prev.phase, "policy-check")) {
      return prev;
    }
    return {
      ...prev,
      phase: "policy-check",
      sessionId: event.sessionId,
      orientation: event.orientation,
      isReplay: Boolean(event.isReplay),
      reason: "eligible",
      endedTriggered: false,
    };
  }

  if (event.type === "REPLAY") {
    if (isActiveCinematicPhase(prev.phase) && prev.phase !== "idle") {
      return prev;
    }
    if (!canTransitionAwakening(prev.phase, "policy-check")) {
      return prev;
    }
    return {
      ...prev,
      phase: "policy-check",
      sessionId: event.nextSessionId,
      orientation: event.orientation,
      isReplay: true,
      reason: "explicit-replay",
      endedTriggered: false,
    };
  }

  // Reject stale callbacks from superseded or skipped sessions
  if (event.sessionId !== prev.sessionId) {
    return prev;
  }

  if (event.type === "SCENE_READY_UPDATE") {
    return prev.sceneReady === event.ready ? prev : { ...prev, sceneReady: event.ready };
  }

  // Once terminal/bypassed state is committed for a session, never reopen cinematic playback from late media events
  if (isTerminalResolvedPhase(prev.phase)) {
    return prev;
  }

  switch (event.type) {
    case "BYPASS_TO_LIVE":
      if (!canTransitionAwakening(prev.phase, "live")) return prev;
      return { ...prev, phase: "live", reason: event.reason };

    case "BYPASS_TO_FALLBACK":
      if (!canTransitionAwakening(prev.phase, "fallback")) return prev;
      return { ...prev, phase: "fallback", reason: event.reason };

    case "ELIGIBLE_SHOW_POSTER":
      if (!canTransitionAwakening(prev.phase, "poster")) return prev;
      return { ...prev, phase: "poster", reason: prev.isReplay ? "explicit-replay" : "eligible" };

    case "BEGIN_LOADING":
      if (!canTransitionAwakening(prev.phase, "loading")) return prev;
      return { ...prev, phase: "loading" };

    case "MEDIA_READY":
      if (!canTransitionAwakening(prev.phase, "ready")) return prev;
      return { ...prev, phase: "ready" };

    case "PLAYBACK_STARTED":
      if (!canTransitionAwakening(prev.phase, "playing")) return prev;
      return { ...prev, phase: "playing" };

    case "PLAYBACK_BUFFERING":
      if (!canTransitionAwakening(prev.phase, "buffering")) return prev;
      return { ...prev, phase: "buffering" };

    case "PLAYBACK_RESUMED":
      if (prev.phase !== "buffering" || !canTransitionAwakening(prev.phase, "playing")) return prev;
      return { ...prev, phase: "playing" };

    case "HANDOFF_WAIT_WEBGL":
      if (!canTransitionAwakening(prev.phase, "handoff-pending")) return prev;
      return { ...prev, phase: "handoff-pending", endedTriggered: true };

    case "BEGIN_CROSSFADE":
      if (!canTransitionAwakening(prev.phase, "crossfading")) return prev;
      return { ...prev, phase: "crossfading" };

    case "FINISH_TO_LIVE":
      if (!canTransitionAwakening(prev.phase, "live")) return prev;
      return { ...prev, phase: "live", reason: "completed" };

    case "SKIP":
      if (!canTransitionAwakening(prev.phase, "skipped")) return prev;
      return {
        ...prev,
        phase: "skipped",
        reason: event.hasWebglScene ? "user-skipped" : "webgl-fallback",
      };

    case "TIMEOUT":
    case "FAILURE": {
      const target: AwakeningPhase = event.preferLiveHero ? "live" : "fallback";
      if (!canTransitionAwakening(prev.phase, target)) return prev;
      return {
        ...prev,
        phase: target,
        reason: event.reason,
        errorCount: event.type === "FAILURE" ? prev.errorCount + 1 : prev.errorCount,
      };
    }

    default:
      return prev;
  }
}

export function readAwakeningSessionCompleted(): boolean {
  if (typeof window === "undefined") {
    return memoryCompletedFallback;
  }
  try {
    return window.sessionStorage.getItem(AWAKENING_STORAGE_KEY) === "true" || memoryCompletedFallback;
  } catch {
    return memoryCompletedFallback;
  }
}

export function markAwakeningSessionCompleted(): void {
  memoryCompletedFallback = true;
  if (typeof window === "undefined") {
    return;
  }
  try {
    window.sessionStorage.setItem(AWAKENING_STORAGE_KEY, "true");
  } catch {
    // Private browsing or blocked storage degrades safely to memoryCompletedFallback
  }
}

export function resetAwakeningMemoryFallbackForTest(): void {
  memoryCompletedFallback = false;
}
