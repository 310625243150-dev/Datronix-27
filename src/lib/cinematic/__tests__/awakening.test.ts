import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { AWAKENING_TIMING } from "../../../config/cinematic";
import {
  createInitialAwakeningState,
  isActiveCinematicPhase,
  isTerminalResolvedPhase,
  isWaitingForFirstVideoFrame,
  transitionAwakeningState,
} from "../awakening-state";
import {
  evaluateAwakeningEligibility,
  getVideoFramingSpec,
  selectHeroLayoutMode,
} from "../media-policy";
import { computeHtmlRevealState, computeSmoothstepCrossfade } from "../timeline";

describe("Awakening State Machine", () => {
  it("runs clean happy-path lifecycle from idle to live", () => {
    let s = createInitialAwakeningState();
    assert.equal(s.phase, "idle");
    s = transitionAwakeningState(s, { type: "START_POLICY_CHECK", sessionId: 1, orientation: "desktop" });
    assert.equal(s.phase, "policy-check");
    s = transitionAwakeningState(s, { type: "ELIGIBLE_SHOW_POSTER", sessionId: 1 });
    assert.equal(s.phase, "poster");
    s = transitionAwakeningState(s, { type: "BEGIN_LOADING", sessionId: 1 });
    assert.equal(s.phase, "loading");
    s = transitionAwakeningState(s, { type: "MEDIA_READY", sessionId: 1 });
    assert.equal(s.phase, "ready");
    s = transitionAwakeningState(s, { type: "PLAYBACK_STARTED", sessionId: 1 });
    assert.equal(s.phase, "playing");
    assert.equal(isActiveCinematicPhase(s.phase), true);
    s = transitionAwakeningState(s, { type: "PLAYBACK_BUFFERING", sessionId: 1 });
    assert.equal(s.phase, "buffering");
    s = transitionAwakeningState(s, { type: "PLAYBACK_RESUMED", sessionId: 1 });
    assert.equal(s.phase, "playing");
    s = transitionAwakeningState(s, { type: "BEGIN_CROSSFADE", sessionId: 1 });
    assert.equal(s.phase, "crossfading");
    s = transitionAwakeningState(s, { type: "FINISH_TO_LIVE", sessionId: 1 });
    assert.equal(s.phase, "live");
    assert.equal(isActiveCinematicPhase(s.phase), false);
  });

  it("rejects stale callbacks from previous sessionIds", () => {
    let s = createInitialAwakeningState();
    s = transitionAwakeningState(s, { type: "START_POLICY_CHECK", sessionId: 2, orientation: "mobile" });
    s = transitionAwakeningState(s, { type: "ELIGIBLE_SHOW_POSTER", sessionId: 2 });
    const afterStale = transitionAwakeningState(s, { type: "MEDIA_READY", sessionId: 1 });
    assert.equal(afterStale.phase, "poster");
  });

  it("rejects invalid transitions cleanly", () => {
    let s = createInitialAwakeningState();
    s = transitionAwakeningState(s, { type: "BEGIN_CROSSFADE", sessionId: 0 });
    assert.equal(s.phase, "idle");
  });

  it("handles skip, replay, timeout, media error, and late WebGL readiness", () => {
    let s = createInitialAwakeningState();
    s = transitionAwakeningState(s, { type: "START_POLICY_CHECK", sessionId: 1, orientation: "desktop" });
    s = transitionAwakeningState(s, { type: "ELIGIBLE_SHOW_POSTER", sessionId: 1 });
    s = transitionAwakeningState(s, { type: "BEGIN_LOADING", sessionId: 1 });
    s = transitionAwakeningState(s, { type: "SKIP", sessionId: 1, hasWebglScene: true });
    assert.equal(s.phase, "skipped");

    // Replay resets session cleanly from terminal skipped state
    s = transitionAwakeningState(s, { type: "REPLAY", nextSessionId: 2, orientation: "desktop" });
    assert.equal(s.phase, "policy-check");
    assert.equal(s.sessionId, 2);
    assert.equal(s.isReplay, true);

    s = transitionAwakeningState(s, { type: "ELIGIBLE_SHOW_POSTER", sessionId: 2 });
    s = transitionAwakeningState(s, { type: "BEGIN_LOADING", sessionId: 2 });
    s = transitionAwakeningState(s, { type: "PLAYBACK_STARTED", sessionId: 2 });
    s = transitionAwakeningState(s, { type: "HANDOFF_WAIT_WEBGL", sessionId: 2 });
    assert.equal(s.phase, "handoff-pending");
    assert.equal(s.endedTriggered, true);

    s = transitionAwakeningState(s, {
      type: "TIMEOUT",
      sessionId: 2,
      reason: "webgl-timeout",
      preferLiveHero: false,
    });
    assert.equal(s.phase, "fallback");

    // Overlapping REPLAY blocked while active
    const sActive = transitionAwakeningState(
      transitionAwakeningState(createInitialAwakeningState(), {
        type: "START_POLICY_CHECK",
        sessionId: 3,
        orientation: "desktop",
      }),
      { type: "REPLAY", nextSessionId: 4, orientation: "desktop" },
    );
    assert.equal(sActive.sessionId, 3);
  });
});

describe("Playback Timeline & Smoothstep Crossfade", () => {
  it("keeps video opacity at 1.0 before 6.80s and hits exact 0 at 7.50s / ended", () => {
    const pre = computeSmoothstepCrossfade({
      currentTimeSec: 6.79,
      videoEnded: false,
      isWebglReady: true,
      wasWaitingForWebgl: false,
      postEndReadyElapsedSec: 0,
    });
    assert.equal(pre.videoOpacity, 1);
    assert.equal(pre.completed, false);

    const mid = computeSmoothstepCrossfade({
      currentTimeSec: AWAKENING_TIMING.handoff.crossfadeStartSec + 0.35,
      videoEnded: false,
      isWebglReady: true,
      wasWaitingForWebgl: false,
      postEndReadyElapsedSec: 0,
    });
    assert.ok(Math.abs(mid.weight - 0.5) < 1e-6);
    assert.equal(mid.videoOpacity, 0.5);

    const endTime = computeSmoothstepCrossfade({
      currentTimeSec: 7.5,
      videoEnded: false,
      isWebglReady: true,
      wasWaitingForWebgl: false,
      postEndReadyElapsedSec: 0,
    });
    assert.equal(endTime.videoOpacity, 0);
    assert.equal(endTime.completed, true);

    // Normal ended after smoothstep does not rewind back to opaque
    const normalEnded = computeSmoothstepCrossfade({
      currentTimeSec: 7.4667,
      videoEnded: true,
      isWebglReady: true,
      wasWaitingForWebgl: false,
      postEndReadyElapsedSec: 0,
    });
    assert.equal(normalEnded.videoOpacity, 0);
    assert.equal(normalEnded.completed, true);

    // Late WebGL recovery: holds at 7.4667s ended while WebGL unready, then smoothly completes after postEndReadyElapsedSec >= 0.7
    const held = computeSmoothstepCrossfade({
      currentTimeSec: 7.4667,
      videoEnded: true,
      isWebglReady: false,
      wasWaitingForWebgl: false,
      postEndReadyElapsedSec: 0,
    });
    assert.equal(held.waitingForWebgl, true);
    assert.equal(held.videoOpacity, 1);

    const lateMid = computeSmoothstepCrossfade({
      currentTimeSec: 7.4667,
      videoEnded: true,
      isWebglReady: true,
      wasWaitingForWebgl: true,
      postEndReadyElapsedSec: 0.35,
    });
    assert.equal(lateMid.videoOpacity, 0.5);
    assert.equal(lateMid.completed, false);

    const lateDone = computeSmoothstepCrossfade({
      currentTimeSec: 7.4667,
      videoEnded: true,
      isWebglReady: true,
      wasWaitingForWebgl: true,
      postEndReadyElapsedSec: 0.7,
    });
    assert.equal(lateDone.videoOpacity, 0);
    assert.equal(lateDone.completed, true);
  });

  it("synchronizes HTML reveal boundaries deterministically", () => {
    const spark = computeHtmlRevealState(1.0, false);
    assert.equal(spark.wordmarkOpacity, 0);
    assert.equal(spark.countdownOpacity, 0);
    assert.equal(spark.ctaOpacity, 0);
    assert.equal(spark.navOpacity, 0);

    const settle = computeHtmlRevealState(6.2, false);
    assert.equal(settle.compositionSettle, 1);
    assert.equal(settle.wordmarkOpacity, 0);

    const wordMid = computeHtmlRevealState(6.5, false);
    assert.equal(wordMid.wordmarkOpacity, 0.5);
    assert.equal(wordMid.metaOpacity, 0);

    const countdownHalf = computeHtmlRevealState(7.05, false);
    assert.equal(countdownHalf.metaOpacity, 1);
    assert.ok(countdownHalf.countdownOpacity > 0.4 && countdownHalf.countdownOpacity < 0.6);

    const full = computeHtmlRevealState(7.5, false);
    assert.equal(full.wordmarkOpacity, 1);
    assert.equal(full.metaOpacity, 1);
    assert.equal(full.countdownOpacity, 1);
    assert.equal(full.ctaOpacity, 1);
    assert.equal(full.navOpacity, 1);

    const skipped = computeHtmlRevealState(0.5, true);
    assert.equal(skipped.ctaOpacity, 1);
    assert.equal(skipped.navOpacity, 1);
  });
});

describe("Responsive Media Policy & Bypass Rules", () => {
  const baseInput = {
    viewportWidth: 1920,
    viewportHeight: 1080,
    qualityTier: "high" as const,
    prefersReducedMotion: false,
    saveData: false,
    supportsH264: true,
    sessionCompleted: false,
    locationHash: "",
    initialScrollY: 0,
    explicitReplay: false,
  };

  it("selects single desktop or mobile asset properly", () => {
    const desk = evaluateAwakeningEligibility(baseInput);
    assert.equal(desk.eligible, true);
    assert.equal(desk.videoAsset?.orientation, "desktop");

    const mob = evaluateAwakeningEligibility({
      ...baseInput,
      viewportWidth: 390,
      viewportHeight: 844,
      qualityTier: "mobile-high",
    });
    assert.equal(mob.eligible, true);
    assert.equal(mob.videoAsset?.orientation, "mobile");

    const tab = evaluateAwakeningEligibility({
      ...baseInput,
      viewportWidth: 768,
      viewportHeight: 1024,
      qualityTier: "mobile-high",
    });
    assert.equal(tab.eligible, true);
    assert.equal(tab.videoAsset?.orientation, "mobile");
  });

  it("bypasses reduced motion, save-data, lower-tier, landscape mobile, deep links, and session replay", () => {
    assert.equal(selectHeroLayoutMode(844, 390), "mobile-landscape");
    assert.equal(
      evaluateAwakeningEligibility({ ...baseInput, prefersReducedMotion: true }).reason,
      "reduced-motion",
    );
    assert.equal(
      evaluateAwakeningEligibility({ ...baseInput, saveData: true }).reason,
      "save-data",
    );
    assert.equal(
      evaluateAwakeningEligibility({ ...baseInput, qualityTier: "balanced" }).reason,
      "lower-tier-direct-hero",
    );
    assert.equal(
      evaluateAwakeningEligibility({ ...baseInput, viewportWidth: 844, viewportHeight: 390 }).reason,
      "landscape-mobile-layout",
    );
    assert.equal(
      evaluateAwakeningEligibility({ ...baseInput, locationHash: "#the-arena" }).reason,
      "deep-link-section",
    );
    assert.equal(
      evaluateAwakeningEligibility({ ...baseInput, sessionCompleted: true }).reason,
      "session-completed",
    );
    assert.equal(
      evaluateAwakeningEligibility({ ...baseInput, sessionCompleted: true, explicitReplay: true }).eligible,
      true,
    );
  });

  it("applies height-locked framing on ultrawide and right-biased cover on 16:10 desktops", () => {
    assert.equal(getVideoFramingSpec("desktop", 3440, 1440).mode, "height-locked-ultrawide");
    assert.equal(getVideoFramingSpec("desktop", 1440, 900).objectPosition, "72% center");
    assert.equal(getVideoFramingSpec("mobile", 390, 844).objectPosition, "center");
  });
});

describe("Gate C.2 Startup Shield, First-Frame Readiness & Late-Event Protection", () => {
  it("tracks startup shield visibility until actual first video frame presentation", () => {
    let s = createInitialAwakeningState();
    assert.equal(isWaitingForFirstVideoFrame(s.phase, false), false);
    s = transitionAwakeningState(s, { type: "START_POLICY_CHECK", sessionId: 1, orientation: "mobile" });
    s = transitionAwakeningState(s, { type: "ELIGIBLE_SHOW_POSTER", sessionId: 1 });
    s = transitionAwakeningState(s, { type: "BEGIN_LOADING", sessionId: 1 });
    assert.equal(isWaitingForFirstVideoFrame(s.phase, false), true);
    s = transitionAwakeningState(s, { type: "MEDIA_READY", sessionId: 1 });
    // Even after canplay/ready, shield holds until first presented frame arrives
    assert.equal(isWaitingForFirstVideoFrame(s.phase, false), true);
    s = transitionAwakeningState(s, { type: "PLAYBACK_STARTED", sessionId: 1 });
    assert.equal(isWaitingForFirstVideoFrame(s.phase, true), false);
  });

  it("never reopens bypassed/skipped/timed-out sessions from late media or scene events", () => {
    for (const bypassEvent of [
      { type: "TIMEOUT" as const, sessionId: 1, reason: "startup-timeout" as const, preferLiveHero: true },
      { type: "SKIP" as const, sessionId: 1, hasWebglScene: true },
      { type: "FAILURE" as const, sessionId: 1, reason: "autoplay-rejected" as const, preferLiveHero: false },
      { type: "FAILURE" as const, sessionId: 1, reason: "media-error" as const, preferLiveHero: true },
    ]) {
      let s = createInitialAwakeningState();
      s = transitionAwakeningState(s, { type: "START_POLICY_CHECK", sessionId: 1, orientation: "mobile" });
      s = transitionAwakeningState(s, { type: "ELIGIBLE_SHOW_POSTER", sessionId: 1 });
      s = transitionAwakeningState(s, { type: "BEGIN_LOADING", sessionId: 1 });
      s = transitionAwakeningState(s, bypassEvent);
      assert.equal(isTerminalResolvedPhase(s.phase), true);
      assert.equal(isActiveCinematicPhase(s.phase), false);
      const terminalPhase = s.phase;
      const terminalReason = s.reason;

      // Late media/readiness/crossfade events for the same or stale session must never reopen intro
      for (const sid of [1, 2]) {
        s = transitionAwakeningState(s, { type: "MEDIA_READY", sessionId: sid });
        s = transitionAwakeningState(s, { type: "PLAYBACK_STARTED", sessionId: sid });
        s = transitionAwakeningState(s, { type: "BEGIN_CROSSFADE", sessionId: sid });
        s = transitionAwakeningState(s, { type: "FINISH_TO_LIVE", sessionId: sid });
        assert.equal(s.phase, terminalPhase);
        assert.equal(s.reason, terminalReason);
      }

      // Late scene readiness may update sceneReady flag without leaving terminal state
      s = transitionAwakeningState(s, { type: "SCENE_READY_UPDATE", sessionId: 1, ready: true });
      assert.equal(s.phase, terminalPhase);
      assert.equal(s.sceneReady, true);
    }
  });

  it("handles skip before playback, orientation mismatch, repeated readiness, and explicit replay after bypass", () => {
    let s = createInitialAwakeningState();
    s = transitionAwakeningState(s, { type: "START_POLICY_CHECK", sessionId: 1, orientation: "mobile" });
    s = transitionAwakeningState(s, { type: "BYPASS_TO_LIVE", sessionId: 1, reason: "reduced-motion" });
    assert.equal(s.phase, "live");

    // Repeated scene ready updates or stale loading events stay in live
    s = transitionAwakeningState(s, { type: "BEGIN_LOADING", sessionId: 1 });
    assert.equal(s.phase, "live");

    // Only explicit REPLAY opens a new session generation
    s = transitionAwakeningState(s, { type: "REPLAY", nextSessionId: 2, orientation: "mobile" });
    assert.equal(s.phase, "policy-check");
    assert.equal(s.sessionId, 2);
    s = transitionAwakeningState(s, { type: "ELIGIBLE_SHOW_POSTER", sessionId: 2 });
    s = transitionAwakeningState(s, { type: "BEGIN_LOADING", sessionId: 2 });
    // Repeated readiness stays stable; orientation-mismatch terminates cleanly
    s = transitionAwakeningState(s, { type: "MEDIA_READY", sessionId: 2 });
    s = transitionAwakeningState(s, { type: "MEDIA_READY", sessionId: 2 });
    assert.equal(s.phase, "ready");
    s = transitionAwakeningState(s, { type: "TIMEOUT", sessionId: 2, reason: "orientation-mismatch", preferLiveHero: true });
    assert.equal(s.phase, "live");
    assert.equal(s.reason, "orientation-mismatch");
  });
});
