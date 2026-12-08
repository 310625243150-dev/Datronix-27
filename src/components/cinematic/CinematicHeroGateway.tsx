"use client";

import dynamic from "next/dynamic";
import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useReducer,
  useRef,
  useState,
} from "react";
import { ArrowDown, ArrowRight, Sparkles } from "lucide-react";
import { BrandLogo } from "@/components/branding/BrandLogo";
import { AwakeningControls } from "@/components/cinematic/AwakeningControls";
import { NeuralBrainFallback } from "@/components/cinematic/NeuralBrainFallback";
import type { NeuralBrainTelemetry } from "@/components/cinematic/NeuralBrainScene";
import { SymposiumCountdown } from "@/components/layout/SymposiumCountdown";
import { ImperialButton } from "@/components/ui/ImperialButton";
import {
  AWAKENING_CINEMATIC_MANIFEST,
  AWAKENING_LOADING_BUDGETS,
  AWAKENING_TIMING,
  type AwakeningOrientation,
} from "@/config/cinematic";
import { SITE_CONFIG } from "@/config/site";
import {
  createInitialAwakeningState,
  isActiveCinematicPhase,
  markAwakeningSessionCompleted,
  readAwakeningSessionCompleted,
  transitionAwakeningState,
  type AwakeningPhase,
} from "@/lib/cinematic/awakening-state";
import {
  checkBrowserSupportsH264,
  evaluateAwakeningEligibility,
  getVideoFramingSpec,
  selectCompatibleAudioSource,
  selectHeroLayoutMode,
  type HeroLayoutMode,
} from "@/lib/cinematic/media-policy";
import { computeHtmlRevealState, computeSmoothstepCrossfade } from "@/lib/cinematic/timeline";
import {
  detectInitialQualityTier,
  QUALITY_PROFILES,
  type RenderQualityTier,
} from "@/lib/quality-tiers";
import { getPrefersReducedMotion, isWebGLAvailable } from "@/lib/webgl";

const NeuralBrainScene = dynamic(
  () => import("@/components/cinematic/NeuralBrainScene"),
  {
    ssr: false,
  },
);

export interface AwakeningDebugDiagnostics {
  phase: AwakeningPhase;
  sessionId: number;
  orientation: AwakeningOrientation;
  layoutMode: HeroLayoutMode;
  eligible: boolean;
  reason: string;
  assetUrl: string | null;
  videoReadyState: number;
  videoCurrentTime: number;
  videoDuration: number;
  bufferedEndSec: number;
  sceneReady: boolean;
  qualityTier: RenderQualityTier;
  crossfadeWeight: number;
  videoOpacity: number;
  canvasCount: number;
  videoElementCount: number;
  audioElementCount: number;
  startupMs: number | null;
  stallCount: number;
  droppedFrames: number;
  sessionCompleted: boolean;
  audioEnabled: boolean;
}

declare global {
  interface Window {
    __DATRONIX_AWAKENING__?: AwakeningDebugDiagnostics;
    __DATRONIX_PERF__?: NeuralBrainTelemetry;
  }
}

export function CinematicHeroGateway() {
  const heroRef = useRef<HTMLElement>(null);
  const pointerRef = useRef({ x: 0, y: 0, active: false });
  const skipBtnRef = useRef<HTMLButtonElement | null>(null);

  // Authoritative cinematic playback refs (single video, single optional lazy audio, session isolation)
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const videoWrapperRef = useRef<HTMLDivElement | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const wordmarkWrapRef = useRef<HTMLDivElement | null>(null);
  const wordmarkSweepRef = useRef<HTMLSpanElement | null>(null);
  const metaWrapRef = useRef<HTMLParagraphElement | null>(null);
  const mobMetaWrapRef = useRef<HTMLDivElement | null>(null);
  const mobTaglineWrapRef = useRef<HTMLParagraphElement | null>(null);
  const countdownWrapRef = useRef<HTMLDivElement | null>(null);
  const ctaWrapRef = useRef<HTMLDivElement | null>(null);

  const [awakening, dispatch] = useReducer(
    transitionAwakeningState,
    undefined,
    createInitialAwakeningState,
  );
  const sessionIdRef = useRef(0);
  const activeSessionDataRef = useRef<{
    orientation: AwakeningOrientation;
    layoutMode: HeroLayoutMode;
    videoUrl: string | null;
    eligible: boolean;
    startedAtMs: number;
    firstFrameAtMs: number | null;
    stallCount: number;
    wasWaitingForWebgl: boolean;
    postEndReadyAtMs: number | null;
  }>({
    orientation: "desktop",
    layoutMode: "desktop",
    videoUrl: null,
    eligible: false,
    startedAtMs: 0,
    firstFrameAtMs: null,
    stallCount: 0,
    wasWaitingForWebgl: false,
    postEndReadyAtMs: null,
  });

  const [tier, setTier] = useState<RenderQualityTier>("fallback");
  const [sceneReady, setSceneReady] = useState(false);
  const sceneReadyRef = useRef(false);
  const [contextLost, setContextLost] = useState(false);
  const contextLostRef = useRef(false);
  const [isMobileLayout, setIsMobileLayout] = useState(false);
  const isMobileLayoutRef = useRef(false);
  const [isLandscapeMobile, setIsLandscapeMobile] = useState(false);
  const [viewportDims, setViewportDims] = useState({ w: 1440, h: 900 });
  const [prefersReducedMotion, setPrefersReducedMotion] = useState(false);
  const [fallbackLabel, setFallbackLabel] = useState<string | undefined>(undefined);
  const [canvasInView, setCanvasInView] = useState(true);
  const [showDebugTelemetry, setShowDebugTelemetry] = useState(false);
  const [telemetry, setTelemetry] = useState<NeuralBrainTelemetry | null>(null);
  const [videoFirstFramePainted, setVideoFirstFramePainted] = useState(false);
  const [mobileWebglMountReady, setMobileWebglMountReady] = useState(false);
  const mobileWebglMountReadyRef = useRef(false);
  const [pauseWebglForEarlyVideo, setPauseWebglForEarlyVideo] = useState(false);
  const [audioEnabled, setAudioEnabled] = useState(false);
  const [liveStatusAnnouncement, setLiveStatusAnnouncement] = useState("");
  const [interactiveRevealed, setInteractiveRevealed] = useState(true);

  const timersRef = useRef<{
    startup: number | null;
    stall: number | null;
    webglHold: number | null;
    overall: number | null;
  }>({
    startup: null,
    stall: null,
    webglHold: null,
    overall: null,
  });

  const phaseRef = useRef<AwakeningPhase>(awakening.phase);
  phaseRef.current = awakening.phase;
  const isCinematicActive = isActiveCinematicPhase(awakening.phase);
  const reasonRef = useRef(awakening.reason);
  reasonRef.current = awakening.reason;
  const tierRef = useRef<RenderQualityTier>(tier);
  tierRef.current = tier;
  const pauseWebglRef = useRef(pauseWebglForEarlyVideo);
  pauseWebglRef.current = pauseWebglForEarlyVideo;
  const tryDeferredVideoPlayRef = useRef<(() => void) | null>(null);
  const cancelActiveMediaRef = useRef<(() => void) | null>(null);

  const clearAllTimers = useCallback(() => {
    const t = timersRef.current;
    if (t.startup !== null) window.clearTimeout(t.startup);
    if (t.stall !== null) window.clearTimeout(t.stall);
    if (t.webglHold !== null) window.clearTimeout(t.webglHold);
    if (t.overall !== null) window.clearTimeout(t.overall);
    t.startup = null;
    t.stall = null;
    t.webglHold = null;
    t.overall = null;
  }, []);

  const stopAudio = useCallback(() => {
    const aud = audioRef.current;
    if (aud) {
      try {
        aud.pause();
        aud.currentTime = 0;
      } catch {
        // Ignore seek errors on torn-down media
      }
    }
    setAudioEnabled(false);
  }, []);

  const syncDomReveals = useCallback((videoTimeSec: number, immediateFull: boolean) => {
    const r = computeHtmlRevealState(videoTimeSec, immediateFull);
    const applyOpacityAndShift = (el: HTMLElement | null, alpha: number, yPx = 10) => {
      if (!el) return;
      el.style.opacity = String(alpha);
      el.style.transform = alpha >= 0.999 ? "translate3d(0, 0, 0)" : `translate3d(0, ${((1 - alpha) * yPx).toFixed(2)}px, 0)`;
    };

    applyOpacityAndShift(wordmarkWrapRef.current, r.wordmarkOpacity, 8);
    if (wordmarkSweepRef.current) {
      if (immediateFull || r.wordmarkSweep <= 0 || r.wordmarkSweep >= 1) {
        wordmarkSweepRef.current.style.opacity = "0";
      } else {
        const arc = Math.sin(r.wordmarkSweep * Math.PI);
        wordmarkSweepRef.current.style.opacity = String((arc * 0.45).toFixed(3));
        wordmarkSweepRef.current.style.transform = `translate3d(${(-115 + r.wordmarkSweep * 250).toFixed(1)}%, 0, 0) skewX(-20deg)`;
      }
    }
    applyOpacityAndShift(metaWrapRef.current, r.metaOpacity, 8);
    applyOpacityAndShift(mobMetaWrapRef.current, r.metaOpacity, 8);
    applyOpacityAndShift(mobTaglineWrapRef.current, r.metaOpacity, 6);
    applyOpacityAndShift(countdownWrapRef.current, r.countdownOpacity, 10);
    applyOpacityAndShift(ctaWrapRef.current, r.ctaOpacity, 10);

    if (typeof document !== "undefined") {
      const root = document.documentElement;
      root.style.setProperty("--aw-nav", String(r.navOpacity));
      if (immediateFull || r.ctaOpacity >= 0.35) {
        root.removeAttribute("data-awakening-nav-locked");
      } else {
        root.setAttribute("data-awakening-nav-locked", "true");
      }
      if (immediateFull) {
        root.removeAttribute("data-awakening-sync");
      }
    }

    setInteractiveRevealed((prev) => {
      const next = immediateFull || r.ctaOpacity >= 0.25;
      return prev === next ? prev : next;
    });
  }, []);

  const updateDebugSnapshot = useCallback(
    (phase: AwakeningPhase, reason: string, weight: number, videoOpacity: number) => {
      if (typeof window === "undefined") return;
      const vid = videoRef.current;
      const bufEnd =
        vid && vid.buffered && vid.buffered.length > 0
          ? Number(vid.buffered.end(vid.buffered.length - 1).toFixed(3))
          : 0;
      const q = vid && typeof vid.getVideoPlaybackQuality === "function" ? vid.getVideoPlaybackQuality() : null;
      const sData = activeSessionDataRef.current;
      window.__DATRONIX_AWAKENING__ = {
        phase,
        sessionId: sessionIdRef.current,
        orientation: sData.orientation,
        layoutMode: sData.layoutMode,
        eligible: sData.eligible,
        reason,
        assetUrl: sData.videoUrl,
        videoReadyState: vid ? vid.readyState : 0,
        videoCurrentTime: vid ? Number(vid.currentTime.toFixed(3)) : 0,
        videoDuration: vid && Number.isFinite(vid.duration) ? Number(vid.duration.toFixed(3)) : AWAKENING_TIMING.durationSec,
        bufferedEndSec: bufEnd,
        sceneReady: sceneReadyRef.current,
        qualityTier: tierRef.current,
        crossfadeWeight: Number(weight.toFixed(4)),
        videoOpacity,
        canvasCount: document.querySelectorAll("canvas").length,
        videoElementCount: document.querySelectorAll("video").length,
        audioElementCount: audioRef.current ? 1 : 0,
        startupMs:
          sData.firstFrameAtMs !== null
            ? Math.round(sData.firstFrameAtMs - sData.startedAtMs)
            : null,
        stallCount: sData.stallCount,
        droppedFrames: q ? q.droppedVideoFrames : 0,
        sessionCompleted: readAwakeningSessionCompleted(),
        audioEnabled: Boolean(audioRef.current && !audioRef.current.paused),
      };
    },
    [],
  );

  const finalizeCinematicSession = useCallback(
    (
      action:
        | { type: "FINISH"; sid: number }
        | { type: "SKIP"; sid: number }
        | {
            type: "TIMEOUT_OR_FAIL";
            sid: number;
            reason:
              | "startup-timeout"
              | "stall-timeout"
              | "overall-timeout"
              | "webgl-timeout"
              | "media-error"
              | "autoplay-rejected"
              | "orientation-mismatch"
              | "scrolled-past-hero"
              | "page-hidden";
          },
    ) => {
      if (action.sid !== sessionIdRef.current) return;
      // Invalidate session immediately so no queued rVFC, timer, or late media event can reactivate this intro
      sessionIdRef.current += 1;
      clearAllTimers();
      tryDeferredVideoPlayRef.current = null;
      cancelActiveMediaRef.current?.();
      cancelActiveMediaRef.current = null;
      setPauseWebglForEarlyVideo(false);
      mobileWebglMountReadyRef.current = true;
      setMobileWebglMountReady(true);
      stopAudio();

      const skipFocused =
        typeof document !== "undefined" &&
        skipBtnRef.current !== null &&
        document.activeElement === skipBtnRef.current;

      const vid = videoRef.current;
      if (vid) {
        try {
          vid.pause();
          // Detach incomplete or aborted streams on skip/timeout/failure so late media buffers never play
          if (action.type === "TIMEOUT_OR_FAIL" || action.type === "SKIP") {
            vid.removeAttribute("src");
            vid.load();
          }
        } catch {
          // Ignore pause/release errors
        }
      }
      if (videoWrapperRef.current) {
        videoWrapperRef.current.style.opacity = "0";
      }

      syncDomReveals(AWAKENING_TIMING.durationSec, true);
      markAwakeningSessionCompleted();

      const hasUsableWebgl = tierRef.current !== "fallback" && !contextLostRef.current;
      if (action.type === "FINISH") {
        dispatch({ type: "FINISH_TO_LIVE", sessionId: action.sid });
        updateDebugSnapshot("live", "completed", 1, 0);
      } else if (action.type === "SKIP") {
        dispatch({ type: "SKIP", sessionId: action.sid, hasWebglScene: hasUsableWebgl });
        setLiveStatusAnnouncement("Intro skipped. Interactive homepage ready.");
        updateDebugSnapshot("skipped", "user-skipped", 1, 0);
      } else {
        const preferLive = hasUsableWebgl && sceneReadyRef.current;
        dispatch({
          type: "TIMEOUT",
          sessionId: action.sid,
          reason: action.reason,
          preferLiveHero: preferLive,
        });
        updateDebugSnapshot(preferLive ? "live" : "fallback", action.reason, 1, 0);
      }

      if (skipFocused && typeof document !== "undefined") {
        window.requestAnimationFrame(() => {
          document.getElementById("hero-primary-cta")?.focus({ preventScroll: true });
        });
      }
    },
    [clearAllTimers, stopAudio, syncDomReveals, updateDebugSnapshot],
  );

  const computeCapabilitiesAndTier = useCallback(() => {
    const params = new URLSearchParams(window.location.search);
    const forcedFallback = params.get("fallback");
    const forcedTier = params.get("quality");
    const reduced = forcedFallback === "reduced-motion" || getPrefersReducedMotion();
    const webgl =
      forcedFallback === "webgl" || forcedFallback === "context-lost"
        ? false
        : isWebGLAvailable();

    const w = window.innerWidth;
    const h = window.innerHeight;
    const mobile = w < 1024;
    const landscapeMob = w < 1024 && h < 540 && w > h;

    setViewportDims({ w, h });
    isMobileLayoutRef.current = mobile;
    setIsMobileLayout(mobile);
    setIsLandscapeMobile(landscapeMob);
    setPrefersReducedMotion(reduced);

    if (forcedFallback === "context-lost") {
      contextLostRef.current = true;
      setContextLost(true);
      setFallbackLabel("Static Hybrid Neural Intelligence Artwork (WebGL Context Lost)");
    } else if (!webgl) {
      setFallbackLabel("Static Hybrid Neural Intelligence Artwork (WebGL Fallback)");
    } else if (reduced) {
      setFallbackLabel("Static Hybrid Neural Intelligence Artwork (Reduced Motion)");
    } else {
      contextLostRef.current = false;
      setContextLost(false);
      setFallbackLabel(undefined);
    }

    let resolvedTier: RenderQualityTier;
    if (
      webgl &&
      !reduced &&
      (forcedTier === "high" ||
        forcedTier === "balanced" ||
        forcedTier === "mobile-high" ||
        forcedTier === "mobile")
    ) {
      resolvedTier = forcedTier;
    } else {
      resolvedTier = detectInitialQualityTier(webgl, reduced);
    }
    tierRef.current = resolvedTier;
    setTier(resolvedTier);

    const debugEnabled =
      process.env.NEXT_PUBLIC_SHOW_PERF_DEBUG === "true" || params.has("debug");
    setShowDebugTelemetry(debugEnabled);

    return { w, h, mobile, landscapeMob, reduced, webgl, resolvedTier, params };
  }, []);

  const beginAwakeningSession = useCallback(
    (explicitReplay: boolean) => {
      const caps = computeCapabilitiesAndTier();
      const sid = sessionIdRef.current + 1;
      sessionIdRef.current = sid;
      clearAllTimers();
      stopAudio();

      const navConn = (
        navigator as Navigator & {
          connection?: { saveData?: boolean; effectiveType?: string };
        }
      ).connection;

      const decision = evaluateAwakeningEligibility({
        viewportWidth: caps.w,
        viewportHeight: caps.h,
        qualityTier: caps.resolvedTier,
        prefersReducedMotion: caps.reduced,
        saveData: Boolean(navConn?.saveData),
        effectiveConnectionType: navConn?.effectiveType,
        supportsH264: checkBrowserSupportsH264(),
        sessionCompleted: readAwakeningSessionCompleted(),
        locationHash: window.location.hash,
        initialScrollY: window.scrollY,
        explicitReplay,
        allowReplayOverReducedMotion: explicitReplay,
        forceReplayParam: caps.params.get("intro") === "replay" || caps.params.get("intro") === "force",
      });

      const overrideUrl =
        caps.params.get("awakeningVideo") === "fail"
          ? "/assets/cinematic/missing-test-video.mp4"
          : decision.videoAsset?.url ?? null;

      activeSessionDataRef.current = {
        orientation: decision.orientation,
        layoutMode: decision.layoutMode,
        videoUrl: overrideUrl,
        eligible: decision.eligible,
        startedAtMs: performance.now(),
        firstFrameAtMs: null,
        stallCount: 0,
        wasWaitingForWebgl: false,
        postEndReadyAtMs: null,
      };

      dispatch({
        type: explicitReplay ? "REPLAY" : "START_POLICY_CHECK",
        ...(explicitReplay ? { nextSessionId: sid } : { sessionId: sid }),
        orientation: decision.orientation,
      } as Parameters<typeof transitionAwakeningState>[1]);

      if (typeof window !== "undefined") {
        (window as Window & { __DATRONIX_AWAKENING_HYDRATED__?: boolean }).__DATRONIX_AWAKENING_HYDRATED__ =
          true;
      }

      if (!decision.eligible || !overrideUrl) {
        setVideoFirstFramePainted(false);
        setPauseWebglForEarlyVideo(false);
        mobileWebglMountReadyRef.current = true;
        setMobileWebglMountReady(true);
        syncDomReveals(AWAKENING_TIMING.durationSec, true);

        if (decision.preferLiveHeroOnBypass) {
          dispatch({ type: "BYPASS_TO_LIVE", sessionId: sid, reason: decision.reason });
          updateDebugSnapshot("live", decision.reason, 1, 0);
        } else {
          dispatch({ type: "BYPASS_TO_FALLBACK", sessionId: sid, reason: decision.reason });
          updateDebugSnapshot("fallback", decision.reason, 1, 0);
        }
        return;
      }

      // Eligible cinematic session — keep obsidian shield active until first presented video frame
      if (typeof document !== "undefined") {
        document.documentElement.setAttribute("data-awakening-sync", "true");
        document.documentElement.setAttribute("data-awakening-nav-locked", "true");
      }
      setVideoFirstFramePainted(false);
      // Mobile plays intro immediately with zero WebGL HTTP/GPU startup competition; WebGL loads quietly after Act 1 starts
      const deferMobileWebgl = caps.mobile;
      mobileWebglMountReadyRef.current = !deferMobileWebgl;
      setMobileWebglMountReady(!deferMobileWebgl);
      setPauseWebglForEarlyVideo(sceneReadyRef.current);
      syncDomReveals(0, false);

      dispatch({ type: "ELIGIBLE_SHOW_POSTER", sessionId: sid });
      if (videoWrapperRef.current) {
        videoWrapperRef.current.style.opacity = "1";
      }

      // Overall bounded deadline (12s) & startup wait budget (2.8s)
      timersRef.current.overall = window.setTimeout(() => {
        finalizeCinematicSession({ type: "TIMEOUT_OR_FAIL", sid, reason: "overall-timeout" });
      }, AWAKENING_LOADING_BUDGETS.overallDeadlineMs);

      timersRef.current.startup = window.setTimeout(() => {
        finalizeCinematicSession({ type: "TIMEOUT_OR_FAIL", sid, reason: "startup-timeout" });
      }, AWAKENING_LOADING_BUDGETS.startupTimeoutMs);

      const vid = videoRef.current;
      if (vid) {
        vid.muted = true;
        vid.defaultMuted = true;
        vid.playsInline = true;
        const resolvedAbsolute = new URL(overrideUrl, window.location.origin).href;
        if (vid.src !== resolvedAbsolute) {
          vid.src = overrideUrl;
        }
        try {
          vid.currentTime = 0;
        } catch {
          // Ignore seek before metadata on first load
        }
        dispatch({ type: "BEGIN_LOADING", sessionId: sid });
        vid.load();
      }
      updateDebugSnapshot("loading", decision.reason, 0, 1);
    },
    [
      clearAllTimers,
      computeCapabilitiesAndTier,
      finalizeCinematicSession,
      stopAudio,
      syncDomReveals,
      updateDebugSnapshot,
    ],
  );

  // Clear the pre-hydration CSS attribute only AFTER React commits its policy-resolved DOM state
  useEffect(() => {
    if (awakening.phase !== "idle" && typeof document !== "undefined") {
      document.documentElement.removeAttribute("data-awakening-pending");
    }
  }, [awakening.phase]);

  // Run synchronous policy check before initial paint on `/` to prevent bright flash or premature HTML copy
  useLayoutEffect(() => {
    beginAwakeningSession(false);
    const activeSidAtUnmount = sessionIdRef;
    return () => {
      activeSidAtUnmount.current += 1;
      clearAllTimers();
      stopAudio();
      if (typeof document !== "undefined") {
        document.documentElement.removeAttribute("data-awakening-sync");
        document.documentElement.removeAttribute("data-awakening-nav-locked");
        document.documentElement.style.removeProperty("--aw-nav");
      }
    };
  }, [beginAwakeningSession, clearAllTimers, stopAudio]);

  // Keep viewport/tier responsive on resize without interrupting active playback with duplicate downloads
  useEffect(() => {
    const onResize = () => {
      const caps = computeCapabilitiesAndTier();
      const curPhase = phaseRef.current;
      if (!isActiveCinematicPhase(curPhase)) {
        return;
      }
      const nextMode: HeroLayoutMode = selectHeroLayoutMode(caps.w, caps.h);
      const startedMode = activeSessionDataRef.current.layoutMode;
      // Material layout flip (e.g., portrait mobile <-> landscape mobile/desktop) completes safely without redownloading
      if (nextMode !== startedMode) {
        finalizeCinematicSession({
          type: "TIMEOUT_OR_FAIL",
          sid: sessionIdRef.current,
          reason: "orientation-mismatch",
        });
      }
    };
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, [computeCapabilitiesAndTier, finalizeCinematicSession]);

  // Scoped Escape key support ONLY while cinematic is active
  useEffect(() => {
    if (!isActiveCinematicPhase(awakening.phase)) {
      return;
    }
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        finalizeCinematicSession({ type: "SKIP", sid: sessionIdRef.current });
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [awakening.phase, finalizeCinematicSession]);

  // Video media event listeners & frame-synchronized timeline loop
  useEffect(() => {
    const vid = videoRef.current;
    if (!vid || !isCinematicActive) {
      return;
    }

    const sid = awakening.sessionId;
    let cancelled = false;
    let rafHandle: number | null = null;
    let vfcHandle: number | null = null;
    let playDelayTimer: number | null = null;
    const vidWithVfc = vid as HTMLVideoElement & {
      requestVideoFrameCallback?: (cb: () => void) => number;
      cancelVideoFrameCallback?: (id: number) => void;
    };

    const attemptPlayNow = () => {
      if (cancelled || sid !== sessionIdRef.current) return;
      if (playDelayTimer !== null) {
        window.clearTimeout(playDelayTimer);
        playDelayTimer = null;
      }
      if (!vid.paused || vid.ended) return;
      vid.muted = true;
      const playPromise = vid.play();
      if (playPromise && typeof playPromise.catch === "function") {
        playPromise.catch(() => {
          finalizeCinematicSession({
            type: "TIMEOUT_OR_FAIL",
            sid,
            reason: "autoplay-rejected",
          });
        });
      }
    };

    tryDeferredVideoPlayRef.current = () => {
      if (vid.readyState >= 3 && vid.paused && !vid.ended) {
        attemptPlayNow();
      }
    };

    const schedulePlayAfterWarmup = () => {
      if (cancelled || sid !== sessionIdRef.current) return;
      if (!vid.paused || vid.ended) return;
      // Mobile decoupled startup: never block video playback waiting for WebGL compilation
      if (isMobileLayoutRef.current || sceneReadyRef.current) {
        attemptPlayNow();
        return;
      }
      // Desktop Gate C.1 protection: yield briefly (up to 950ms) so initial WebGL shader compilation
      // finishes before Act 1 playback starts, preventing desktop GPU compile jolts.
      const elapsedMs = performance.now() - activeSessionDataRef.current.startedAtMs;
      const remainingBudget = Math.max(0, Math.min(950, 950 - elapsedMs));
      if (remainingBudget <= 25) {
        attemptPlayNow();
        return;
      }
      if (playDelayTimer === null) {
        playDelayTimer = window.setTimeout(() => {
          playDelayTimer = null;
          attemptPlayNow();
        }, remainingBudget);
      }
    };

    let firstFrameScheduled = false;
    let firstFrameVfcId: number | null = null;
    const confirmFirstFramePresented = () => {
      if (cancelled || sid !== sessionIdRef.current) return;
      if (activeSessionDataRef.current.firstFrameAtMs === null) {
        activeSessionDataRef.current.firstFrameAtMs = performance.now();
      }
      setVideoFirstFramePainted(true);
    };

    const scheduleFirstFrameConfirmation = () => {
      if (cancelled || sid !== sessionIdRef.current || firstFrameScheduled) return;
      firstFrameScheduled = true;
      if (typeof vidWithVfc.requestVideoFrameCallback === "function") {
        firstFrameVfcId = vidWithVfc.requestVideoFrameCallback(() => {
          firstFrameVfcId = null;
          confirmFirstFramePresented();
        });
      }
    };

    cancelActiveMediaRef.current = () => {
      cancelled = true;
      if (playDelayTimer !== null) {
        window.clearTimeout(playDelayTimer);
        playDelayTimer = null;
      }
      if (rafHandle !== null) {
        window.cancelAnimationFrame(rafHandle);
        rafHandle = null;
      }
      if (vfcHandle !== null && typeof vidWithVfc.cancelVideoFrameCallback === "function") {
        vidWithVfc.cancelVideoFrameCallback(vfcHandle);
        vfcHandle = null;
      }
      if (firstFrameVfcId !== null && typeof vidWithVfc.cancelVideoFrameCallback === "function") {
        vidWithVfc.cancelVideoFrameCallback(firstFrameVfcId);
        firstFrameVfcId = null;
      }
    };

    const onCanPlay = () => {
      if (cancelled || sid !== sessionIdRef.current) return;
      if (timersRef.current.startup !== null) {
        window.clearTimeout(timersRef.current.startup);
        timersRef.current.startup = null;
      }
      if (phaseRef.current === "loading" || phaseRef.current === "poster") {
        dispatch({ type: "MEDIA_READY", sessionId: sid });
      }
      if (vid.paused && !vid.ended) {
        schedulePlayAfterWarmup();
      }
    };

    const onPlaying = () => {
      if (cancelled || sid !== sessionIdRef.current) return;
      if (timersRef.current.startup !== null) {
        window.clearTimeout(timersRef.current.startup);
        timersRef.current.startup = null;
      }
      if (timersRef.current.stall !== null) {
        window.clearTimeout(timersRef.current.stall);
        timersRef.current.stall = null;
      }
      scheduleFirstFrameConfirmation();
      if (typeof vidWithVfc.requestVideoFrameCallback !== "function" && vid.readyState >= 2 && vid.currentTime > 0.01) {
        confirmFirstFramePresented();
      }
      if (phaseRef.current === "buffering") {
        dispatch({ type: "PLAYBACK_RESUMED", sessionId: sid });
      } else if (
        phaseRef.current === "loading" ||
        phaseRef.current === "ready" ||
        phaseRef.current === "poster"
      ) {
        dispatch({ type: "PLAYBACK_STARTED", sessionId: sid });
      }
      const aud = audioRef.current;
      if (aud && aud.paused && Math.abs(aud.currentTime - vid.currentTime) >= 0) {
        if (Math.abs(aud.currentTime - vid.currentTime) > 0.18) {
          aud.currentTime = vid.currentTime;
        }
        aud.play().catch(() => {});
      }
    };

    const onPause = () => {
      if (cancelled || sid !== sessionIdRef.current) return;
      const aud = audioRef.current;
      if (aud && !aud.paused) {
        aud.pause();
      }
    };

    const onSeeked = () => {
      if (cancelled || sid !== sessionIdRef.current) return;
      const aud = audioRef.current;
      if (aud && !aud.paused && Math.abs(aud.currentTime - vid.currentTime) > 0.12) {
        aud.currentTime = vid.currentTime;
      }
    };

    const onWaiting = () => {
      if (cancelled || sid !== sessionIdRef.current || vid.ended) return;
      activeSessionDataRef.current.stallCount += 1;
      const aud = audioRef.current;
      if (aud && !aud.paused) aud.pause();
      if (phaseRef.current === "playing") {
        dispatch({ type: "PLAYBACK_BUFFERING", sessionId: sid });
      }
      if (timersRef.current.stall === null) {
        timersRef.current.stall = window.setTimeout(() => {
          finalizeCinematicSession({ type: "TIMEOUT_OR_FAIL", sid, reason: "stall-timeout" });
        }, AWAKENING_LOADING_BUDGETS.stallTimeoutMs);
      }
    };

    const onError = () => {
      if (cancelled || sid !== sessionIdRef.current) return;
      finalizeCinematicSession({ type: "TIMEOUT_OR_FAIL", sid, reason: "media-error" });
    };

    const onEnded = () => {
      if (cancelled || sid !== sessionIdRef.current) return;
      const aud = audioRef.current;
      if (aud && !aud.paused) aud.pause();
      if (!sceneReadyRef.current) {
        activeSessionDataRef.current.wasWaitingForWebgl = true;
        dispatch({ type: "HANDOFF_WAIT_WEBGL", sessionId: sid });
        if (timersRef.current.webglHold === null) {
          timersRef.current.webglHold = window.setTimeout(() => {
            finalizeCinematicSession({
              type: "TIMEOUT_OR_FAIL",
              sid,
              reason: "webgl-timeout",
            });
          }, AWAKENING_LOADING_BUDGETS.webglHoldBudgetMs);
        }
      } else if (!activeSessionDataRef.current.wasWaitingForWebgl) {
        finalizeCinematicSession({ type: "FINISH", sid });
      }
    };

    const stepTimeline = () => {
      if (cancelled || sid !== sessionIdRef.current || !isActiveCinematicPhase(phaseRef.current)) {
        return;
      }

      const curT = vid.currentTime;
      const vidEnded = vid.ended;
      const readyNow = sceneReadyRef.current && !contextLostRef.current;
      const bufEnd =
        vid.buffered && vid.buffered.length > 0
          ? vid.buffered.end(vid.buffered.length - 1)
          : 0;

      if (
        !mobileWebglMountReadyRef.current &&
        (curT >= 1.2 || vidEnded || bufEnd >= AWAKENING_TIMING.durationSec - 0.3)
      ) {
        mobileWebglMountReadyRef.current = true;
        setMobileWebglMountReady(true);
      }

      if (!vid.paused && vid.readyState >= 2 && vid.currentTime > 0.01) {
        confirmFirstFramePresented();
      }

      if ((curT >= AWAKENING_LOADING_BUDGETS.webglWakeupTimeSec || vidEnded) && pauseWebglRef.current) {
        pauseWebglRef.current = false;
        setPauseWebglForEarlyVideo(false);
      }

      if (curT > 0.01 && timersRef.current.stall !== null) {
        window.clearTimeout(timersRef.current.stall);
        timersRef.current.stall = null;
      }

      const immediateReveal = phaseRef.current === "skipped" || phaseRef.current === "live";
      syncDomReveals(curT, immediateReveal);

      if (vidEnded && readyNow && activeSessionDataRef.current.wasWaitingForWebgl) {
        if (activeSessionDataRef.current.postEndReadyAtMs === null) {
          activeSessionDataRef.current.postEndReadyAtMs = performance.now();
          if (timersRef.current.webglHold !== null) {
            window.clearTimeout(timersRef.current.webglHold);
            timersRef.current.webglHold = null;
          }
          dispatch({ type: "BEGIN_CROSSFADE", sessionId: sid });
        }
      }

      const postElapsed =
        activeSessionDataRef.current.postEndReadyAtMs !== null
          ? (performance.now() - activeSessionDataRef.current.postEndReadyAtMs) / 1000
          : 0;

      const xfade = computeSmoothstepCrossfade({
        currentTimeSec: curT,
        videoEnded: vidEnded,
        isWebglReady: readyNow,
        wasWaitingForWebgl: activeSessionDataRef.current.wasWaitingForWebgl,
        postEndReadyElapsedSec: postElapsed,
      });

      if (xfade.waitingForWebgl && curT >= AWAKENING_TIMING.handoff.crossfadeStartSec && !vidEnded) {
        activeSessionDataRef.current.wasWaitingForWebgl = true;
        if (phaseRef.current !== "handoff-pending") {
          dispatch({ type: "HANDOFF_WAIT_WEBGL", sessionId: sid });
        }
      }

      if (videoWrapperRef.current) {
        videoWrapperRef.current.style.opacity = String(xfade.videoOpacity);
      }

      if (xfade.weight > 0 && !xfade.completed && phaseRef.current !== "crossfading") {
        dispatch({ type: "BEGIN_CROSSFADE", sessionId: sid });
      }

      updateDebugSnapshot(phaseRef.current, reasonRef.current, xfade.weight, xfade.videoOpacity);

      if (xfade.completed) {
        finalizeCinematicSession({ type: "FINISH", sid });
        return;
      }

      if (typeof vidWithVfc.requestVideoFrameCallback === "function" && !vidEnded) {
        vfcHandle = vidWithVfc.requestVideoFrameCallback(() => stepTimeline());
      } else {
        rafHandle = window.requestAnimationFrame(stepTimeline);
      }
    };

    vid.addEventListener("loadeddata", onCanPlay);
    vid.addEventListener("canplay", onCanPlay);
    vid.addEventListener("playing", onPlaying);
    vid.addEventListener("pause", onPause);
    vid.addEventListener("seeked", onSeeked);
    vid.addEventListener("waiting", onWaiting);
    vid.addEventListener("stalled", onWaiting);
    vid.addEventListener("ended", onEnded);
    vid.addEventListener("error", onError);

    if (vid.readyState >= 3) {
      onCanPlay();
    }
    rafHandle = window.requestAnimationFrame(stepTimeline);

    return () => {
      cancelled = true;
      cancelActiveMediaRef.current = null;
      tryDeferredVideoPlayRef.current = null;
      if (playDelayTimer !== null) window.clearTimeout(playDelayTimer);
      if (rafHandle !== null) window.cancelAnimationFrame(rafHandle);
      if (vfcHandle !== null && typeof vidWithVfc.cancelVideoFrameCallback === "function") {
        vidWithVfc.cancelVideoFrameCallback(vfcHandle);
      }
      if (firstFrameVfcId !== null && typeof vidWithVfc.cancelVideoFrameCallback === "function") {
        vidWithVfc.cancelVideoFrameCallback(firstFrameVfcId);
      }
      vid.removeEventListener("loadeddata", onCanPlay);
      vid.removeEventListener("canplay", onCanPlay);
      vid.removeEventListener("playing", onPlaying);
      vid.removeEventListener("pause", onPause);
      vid.removeEventListener("seeked", onSeeked);
      vid.removeEventListener("waiting", onWaiting);
      vid.removeEventListener("stalled", onWaiting);
      vid.removeEventListener("ended", onEnded);
      vid.removeEventListener("error", onError);
    };
  }, [
    awakening.sessionId,
    isCinematicActive,
    finalizeCinematicSession,
    syncDomReveals,
    updateDebugSnapshot,
  ]);

  // Tab visibility & intentional hero scroll-away cleanup
  useEffect(() => {
    const onVisibility = () => {
      const vid = videoRef.current;
      const aud = audioRef.current;
      if (!isActiveCinematicPhase(phaseRef.current)) return;

      if (document.hidden) {
        vid?.pause();
        aud?.pause();
        if (timersRef.current.stall !== null) {
          window.clearTimeout(timersRef.current.stall);
          timersRef.current.stall = null;
        }
      } else if (vid && !vid.ended) {
        vid.play().catch(() => {
          finalizeCinematicSession({
            type: "TIMEOUT_OR_FAIL",
            sid: sessionIdRef.current,
            reason: "page-hidden",
          });
        });
      }
    };

    const onScroll = () => {
      if (isActiveCinematicPhase(phaseRef.current) && window.scrollY > window.innerHeight * 0.45) {
        finalizeCinematicSession({
          type: "TIMEOUT_OR_FAIL",
          sid: sessionIdRef.current,
          reason: "scrolled-past-hero",
        });
      }
    };

    document.addEventListener("visibilitychange", onVisibility);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      document.removeEventListener("visibilitychange", onVisibility);
      window.removeEventListener("scroll", onScroll);
    };
  }, [finalizeCinematicSession]);

  // Observe whether hero section is visible in viewport
  useEffect(() => {
    const el = heroRef.current;
    if (!el) return;
    const observer = new IntersectionObserver(
      (entries) => {
        const entry = entries[0];
        if (entry) {
          setCanvasInView(entry.isIntersecting);
        }
      },
      { threshold: 0.02 },
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  const handleToggleAudio = useCallback(() => {
    if (!isActiveCinematicPhase(phaseRef.current)) return;
    const vid = videoRef.current;

    if (audioEnabled) {
      stopAudio();
      setLiveStatusAnnouncement("Cinematic sound muted.");
      return;
    }

    if (!audioRef.current) {
      const compatible = selectCompatibleAudioSource();
      const aud = new Audio(compatible.url);
      aud.preload = "auto";
      audioRef.current = aud;
    }

    const aud = audioRef.current;
    if (aud && vid) {
      try {
        aud.currentTime = Math.min(vid.currentTime, AWAKENING_TIMING.durationSec);
      } catch {
        // Ignore seek errors before audio metadata loads
      }
      aud.muted = false;
      aud
        .play()
        .then(() => {
          if (isActiveCinematicPhase(phaseRef.current)) {
            setAudioEnabled(true);
            setLiveStatusAnnouncement("Cinematic sound enabled.");
          } else {
            aud.pause();
          }
        })
        .catch(() => {
          setAudioEnabled(false);
        });
    }
  }, [audioEnabled, stopAudio]);

  const handlePointerMove = useCallback(
    (event: React.PointerEvent<HTMLElement>) => {
      if (tier === "fallback" || isMobileLayout) {
        return;
      }
      const rect = event.currentTarget.getBoundingClientRect();
      const nx = ((event.clientX - rect.left) / rect.width) * 2 - 1;
      const ny = -(((event.clientY - rect.top) / rect.height) * 2 - 1);
      pointerRef.current.x = nx;
      pointerRef.current.y = ny;
      pointerRef.current.active = true;
    },
    [isMobileLayout, tier],
  );

  const handlePointerLeave = useCallback(() => {
    pointerRef.current.x = 0;
    pointerRef.current.y = 0;
    pointerRef.current.active = false;
  }, []);

  const freezePointer =
    isCinematicActive &&
    (awakening.phase === "crossfading" || awakening.phase === "handoff-pending");

  const webglActive =
    canvasInView && !contextLost && (!isCinematicActive || !pauseWebglForEarlyVideo);

  const framingSpec = getVideoFramingSpec(
    awakening.orientation,
    viewportDims.w,
    viewportDims.h,
  );

  const showInitialPoster =
    awakening.phase === "idle" || (isCinematicActive && !videoFirstFramePainted);
  const showStartupShield = isCinematicActive && !videoFirstFramePainted;
  const shouldMountWebglScene =
    tier !== "fallback" && (!isMobileLayout || !isCinematicActive || mobileWebglMountReady);
  const showPausedBridgePoster =
    isCinematicActive && videoFirstFramePainted && pauseWebglForEarlyVideo && sceneReady && !contextLost;
  const fallbackDesktopPoster = showInitialPoster
    ? AWAKENING_CINEMATIC_MANIFEST.posters.desktopInitial.url
    : AWAKENING_CINEMATIC_MANIFEST.posters.desktopFinal.url;
  const fallbackMobilePoster = showInitialPoster
    ? AWAKENING_CINEMATIC_MANIFEST.posters.mobileInitial.url
    : AWAKENING_CINEMATIC_MANIFEST.posters.mobileFinal.url;

  const showFallbackLayer =
    showPausedBridgePoster ||
    tier === "fallback" ||
    contextLost ||
    (!sceneReady && !isCinematicActive && awakening.phase !== "idle");

  const canReplay =
    !isCinematicActive &&
    !isLandscapeMobile &&
    (tier === "high" || tier === "mobile-high" || prefersReducedMotion);

  const revealInteractionClass = interactiveRevealed
    ? "pointer-events-auto"
    : "pointer-events-none";

  return (
    <>
      {/* 1. The Awakening (Semantic section anchor; synchronized 7.5s Production Integration) */}
      <section
        id="the-awakening"
        aria-label="The Awakening — Genesis of Intelligence"
        className="sr-only"
      />

      {/* Polite screen-reader announcements only for major state transitions */}
      <div aria-live="polite" className="sr-only">
        {liveStatusAnnouncement}
      </div>

      {/* 2. The Core — Continuous Full-Viewport 3D Hybrid Neural Intelligence Hero */}
      <section
        id="the-core"
        ref={heroRef}
        onPointerMove={handlePointerMove}
        onPointerLeave={handlePointerLeave}
        aria-label="The Core — Hybrid Neural Intelligence Hero"
        className={
          isLandscapeMobile
            ? "relative flex min-h-[100dvh] w-full flex-row items-center overflow-hidden bg-[#0D0809] pt-[60px] pb-3"
            : "relative flex min-h-[100dvh] w-full flex-col justify-between overflow-hidden bg-[#0D0809] pt-[calc(max(0.25rem,env(safe-area-inset-top))+50px)] pb-[max(0.45rem,env(safe-area-inset-bottom))] sm:pt-[calc(max(0.5rem,env(safe-area-inset-top))+56px)] lg:min-h-screen lg:flex-row lg:items-center lg:pt-0 lg:pb-0"
        }
      >
        {/* Bottom Stack: Persistent Opaque WebGL Scene + Calibrated Static Poster Fallback */}
        <div aria-hidden="true" className="absolute inset-0 bg-[#0D0809]">
          {shouldMountWebglScene ? (
            <NeuralBrainScene
              tier={tier}
              isMobileLayout={isMobileLayout}
              isLandscapeMobile={isLandscapeMobile}
              isActive={webglActive}
              freezePointer={freezePointer}
              pointerRef={pointerRef}
              onTierDowngrade={(nextTier) => {
                tierRef.current = nextTier;
                setTier(nextTier);
              }}
              onTelemetry={setTelemetry}
              onSceneReady={() => {
                sceneReadyRef.current = true;
                setSceneReady(true);
                dispatch({
                  type: "SCENE_READY_UPDATE",
                  sessionId: sessionIdRef.current,
                  ready: true,
                });
                const curVidT = videoRef.current?.currentTime ?? 0;
                if (
                  isActiveCinematicPhase(phaseRef.current) &&
                  curVidT < AWAKENING_LOADING_BUDGETS.webglWakeupTimeSec
                ) {
                  pauseWebglRef.current = true;
                  setPauseWebglForEarlyVideo(true);
                  tryDeferredVideoPlayRef.current?.();
                }
              }}
              onContextLost={() => {
                contextLostRef.current = true;
                sceneReadyRef.current = false;
                setContextLost(true);
                setSceneReady(false);
                dispatch({
                  type: "SCENE_READY_UPDATE",
                  sessionId: sessionIdRef.current,
                  ready: false,
                });
              }}
              onContextRestored={() => {
                contextLostRef.current = false;
                sceneReadyRef.current = true;
                setContextLost(false);
                setSceneReady(true);
                dispatch({
                  type: "SCENE_READY_UPDATE",
                  sessionId: sessionIdRef.current,
                  ready: true,
                });
              }}
            />
          ) : null}

          {showFallbackLayer ? (
            <div className="pointer-events-none absolute inset-0 transition-opacity duration-500">
              <NeuralBrainFallback
                label={fallbackLabel}
                desktopPosterSrc={fallbackDesktopPoster}
                mobilePosterSrc={fallbackMobilePoster}
              />
            </div>
          ) : null}
        </div>

        {/* Middle Layer: Single Authoritative Awakening Video Overlay (Fades ONLY video 1 -> 0 over opaque WebGL) */}
        <div
          ref={videoWrapperRef}
          data-testid="awakening-video-layer"
          aria-hidden="true"
          className={`pointer-events-none absolute inset-0 z-[5] overflow-hidden bg-[#0D0809] ${
            isCinematicActive ? "block" : "hidden"
          }`}
          style={{
            opacity: 1,
          }}
        >
          <video
            ref={videoRef}
            data-testid="awakening-video"
            muted
            playsInline
            preload="auto"
            aria-hidden="true"
            tabIndex={-1}
            {...({ "webkit-playsinline": "true", "x-webkit-airplay": "deny" } as Record<string, string>)}
            className={
              framingSpec.mode === "height-locked-ultrawide"
                ? "absolute top-0 right-0 h-full w-auto max-w-none select-none"
                : "h-full w-full object-cover select-none"
            }
            style={{
              objectPosition: framingSpec.objectPosition,
              maskImage: framingSpec.applySideMask
                ? "linear-gradient(90deg, transparent 0%, black 12%, black 100%)"
                : undefined,
              WebkitMaskImage: framingSpec.applySideMask
                ? "linear-gradient(90deg, transparent 0%, black 12%, black 100%)"
                : undefined,
            }}
          />
        </div>

        {/* Lightweight Pre-Hydration & Pre-First-Frame Obsidian Spark Shield (no fonts/images/timers blocking FCP) */}
        <div
          id="awakening-startup-shield"
          data-testid="awakening-startup-shield"
          aria-hidden="true"
          className={`pointer-events-none absolute inset-0 z-[30] flex-col items-center justify-center bg-[#0D0809] ${
            showStartupShield ? "flex opacity-100" : "hidden opacity-0"
          }`}
          style={{
            background:
              "radial-gradient(circle at 50% 48%, rgba(155, 27, 48, 0.16) 0%, rgba(13, 8, 9, 0.98) 54%, #0D0809 100%)",
          }}
        >
          <span
            className="h-3.5 w-3.5 rounded-full"
            style={{
              background: "radial-gradient(circle, #FFF5ED 0%, #F5E6B8 38%, rgba(212, 175, 55, 0) 75%)",
              boxShadow: "0 0 28px 6px rgba(212, 175, 55, 0.42)",
            }}
          />
          <span
            className="mt-5 font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.26em] text-[#D4AF37]"
            style={{ animation: "c2ShieldHintFade 1s linear both" }}
          >
            Initializing Intelligence
          </span>
        </div>

        {/* Seamless atmospheric legibility fade */}
        <div
          aria-hidden="true"
          className={
            isLandscapeMobile
              ? "pointer-events-none absolute inset-0 z-[6] bg-[linear-gradient(90deg,rgba(13,8,9,0.68)_0%,rgba(13,8,9,0.36)_44%,rgba(13,8,9,0.06)_64%,transparent_80%)]"
              : "pointer-events-none absolute inset-0 z-[6] bg-[linear-gradient(to_bottom,rgba(13,8,9,0.48)_0%,rgba(13,8,9,0.12)_22%,transparent_36%,transparent_66%,rgba(13,8,9,0.16)_78%,rgba(13,8,9,0.58)_100%)] lg:bg-[linear-gradient(90deg,rgba(13,8,9,0.48)_0%,rgba(13,8,9,0.24)_28%,rgba(13,8,9,0.06)_50%,transparent_68%)]"
          }
        />

        {/* Top Layer Controls: Immediate Skip + Sound Toggle, and Discreet Post-Intro Replay */}
        <AwakeningControls
          isActive={isCinematicActive}
          isCrossfading={awakening.phase === "crossfading"}
          canReplay={canReplay}
          prefersReducedMotion={prefersReducedMotion}
          audioEnabled={audioEnabled}
          audioSupported={!isLandscapeMobile}
          showTelemetryDebug={showDebugTelemetry && telemetry !== null}
          skipBtnRef={skipBtnRef}
          onSkip={() =>
            finalizeCinematicSession({ type: "SKIP", sid: sessionIdRef.current })
          }
          onReplay={() => {
            setLiveStatusAnnouncement("Replaying Awakening cinematic intro.");
            beginAwakeningSession(true);
          }}
          onToggleAudio={handleToggleAudio}
        />

        {/* Developer-Only Debug Telemetry (Hidden on normal homepage; visible with ?debug=1) */}
        {showDebugTelemetry && telemetry ? (
          <div
            data-testid="neural-telemetry"
            className="fixed right-3 bottom-3 z-40 flex max-w-[92vw] flex-wrap items-center gap-2 rounded-full border border-[#D4AF37]/30 bg-[#0D0809]/90 px-3.5 py-1.5 font-[family-name:var(--font-mono)] text-[10px] text-[#F5E6B8] backdrop-blur-md"
          >
            <span>{QUALITY_PROFILES[tier].label}</span>
            <span className="text-[#D4AF37]/40">&bull;</span>
            <span>Awakening: {awakening.phase}</span>
            <span className="text-[#D4AF37]/40">&bull;</span>
            <span>
              {telemetry.fps} FPS ({telemetry.avgFrameMs} ms | P50 {telemetry.p50FrameMs} / P95{" "}
              {telemetry.p95FrameMs} ms)
            </span>
            <span className="text-[#D4AF37]/40">&bull;</span>
            <span>
              DPR {telemetry.dpr} ({telemetry.framebufferWidth}x{telemetry.framebufferHeight})
            </span>
            <span className="text-[#D4AF37]/40">&bull;</span>
            <span>{telemetry.drawCalls} calls</span>
            <span className="text-[#D4AF37]/40">&bull;</span>
            <span>{telemetry.renderer}</span>
          </div>
        ) : null}

        {isLandscapeMobile ? (
          /* Dedicated Compact Mobile Landscape 2-Column Composition (667x375, 844x390, 932x430) */
          <div className="relative z-10 mx-auto w-[92%] py-1">
            <div className="flex w-[55%] max-w-[430px] flex-col items-start gap-1.5 text-left">
              <p className="font-[family-name:var(--font-space)] text-[10px] font-medium uppercase tracking-[0.13em] text-[#F5E6B8]/90">
                {SITE_CONFIG.institution} &bull; AI &amp; DS
              </p>

              <div className="mobile-poster-sweep relative -my-1 flex justify-start overflow-hidden drop-shadow-[0_10px_28px_rgba(0,0,0,0.9)]">
                <BrandLogo
                  variant="wordmark-transparent"
                  size="hero"
                  priority
                  className="!h-[clamp(2.85rem,11.5dvh,4.25rem)] !w-auto"
                />
              </div>

              <h1 className="sr-only">
                {SITE_CONFIG.name} — {SITE_CONFIG.department},{" "}
                {SITE_CONFIG.institution}
              </h1>

              <p className="font-[family-name:var(--font-space)] text-xs font-normal tracking-wide text-[#FFF5ED]/95">
                Where Intelligence Converges &bull;{" "}
                <span className="text-[#F5E6B8]">12 February 2027</span>
              </p>

              <SymposiumCountdown compact />

              <div className="mt-0.5 grid w-full max-w-[310px] grid-cols-2 gap-2">
                <ImperialButton
                  id="hero-primary-cta"
                  href="/events"
                  variant="primary"
                  size="sm"
                  className="min-h-[44px] w-full whitespace-nowrap px-2.5 py-2 text-[10px] tracking-[0.11em]"
                >
                  <span>Explore Events</span>
                  <ArrowRight className="h-3 w-3 shrink-0" aria-hidden="true" />
                </ImperialButton>

                {SITE_CONFIG.featureGates.registrationEnabled ? (
                  <ImperialButton
                    href="/dashboard"
                    variant="secondary"
                    size="sm"
                    className="min-h-[44px] w-full whitespace-nowrap px-2.5 py-2 text-[10px] tracking-[0.11em]"
                  >
                    <Sparkles className="h-3 w-3 shrink-0 text-[#D4AF37]" aria-hidden="true" />
                    <span>Register Now</span>
                  </ImperialButton>
                ) : (
                  <ImperialButton
                    href="/trifecta"
                    variant="secondary"
                    size="sm"
                    className="min-h-[44px] w-full flex-col gap-0.5 border-[#D4AF37]/55 bg-[#241015]/85 px-2 py-1"
                  >
                    <span className="inline-flex items-center gap-1 text-[10px] leading-none tracking-[0.12em] text-[#F5E6B8]">
                      <Sparkles className="h-2.5 w-2.5 shrink-0 text-[#D4AF37]" aria-hidden="true" />
                      <span>Register</span>
                    </span>
                    <span className="font-[family-name:var(--font-mono)] text-[8px] leading-none tracking-[0.14em] text-[#D4AF37]/85">
                      Opens Soon
                    </span>
                  </ImperialButton>
                )}
              </div>
            </div>
          </div>
        ) : (
          /* Mobile: 3-Zone Immersive Poster (< 1024px) | Desktop: 90% Asymmetrical Full-Bleed (>= 1024px) */
          <div className="relative z-10 mx-auto flex w-[92%] flex-1 flex-col items-center justify-between py-1 lg:block lg:w-[90%] lg:flex-none lg:pt-[clamp(6rem,calc(8.2*var(--fluid-ui)),13.5rem)] lg:pb-[clamp(2.5rem,calc(4.2*var(--fluid-ui)),7rem)]">
            <div className="mx-auto flex w-full flex-1 flex-col items-center justify-evenly gap-1 text-center lg:mx-0 lg:w-[50%] xl:w-[47%] lg:max-w-[1440px] lg:flex-none lg:items-start lg:justify-start lg:gap-0 lg:text-left">
              {/* ZONE 1: Upper Brand Identity (~30% on Mobile) */}
              <div className="mobile-poster-brand flex w-full flex-col items-center lg:items-start">
                {/* Desktop Institutional Header */}
                <p
                  ref={metaWrapRef}
                  data-awakening-reveal="true"
                  className="hidden font-[family-name:var(--font-space)] text-[clamp(0.70rem,calc(0.92*var(--fluid-ui)),1.72rem)] font-medium uppercase tracking-[0.14em] text-[#F5E6B8]/90 lg:mb-[clamp(0.5rem,calc(0.85*var(--fluid-ui)),1.65rem)] lg:block"
                >
                  {SITE_CONFIG.institution} &bull; {SITE_CONFIG.department}
                </p>

                {/* Mobile Split Institutional Header */}
                <div ref={mobMetaWrapRef} data-awakening-reveal="true" className="flex flex-col items-center gap-0.5 lg:hidden">
                  <p className="font-[family-name:var(--font-space)] text-[clamp(0.68rem,2.45vw,0.88rem)] font-medium uppercase tracking-[0.16em] text-[#FFF5ED]/90">
                    {SITE_CONFIG.institution}
                  </p>
                  <p className="max-w-[34ch] font-[family-name:var(--font-space)] text-[clamp(0.60rem,2.15vw,0.78rem)] font-medium uppercase leading-snug tracking-[0.11em] text-[#F5E6B8]/90">
                    {SITE_CONFIG.department}
                  </p>
                </div>

                {/* Approved Transparent Full Wordmark (3:1 aspect ratio preserved, restrained light sweep) */}
                <div
                  ref={wordmarkWrapRef}
                  data-awakening-reveal="true"
                  className="mobile-poster-sweep relative -my-1 flex w-full justify-center overflow-hidden drop-shadow-[0_14px_42px_rgba(0,0,0,0.92)] lg:my-1.5 lg:w-auto lg:justify-start"
                >
                  <BrandLogo variant="wordmark-transparent" size="hero" priority />
                  <span
                    ref={wordmarkSweepRef}
                    aria-hidden="true"
                    className="pointer-events-none absolute -inset-y-2 left-0 w-[42%] opacity-0"
                    style={{
                      background:
                        "linear-gradient(90deg, transparent 0%, rgba(245, 230, 184, 0.36) 50%, transparent 100%)",
                      filter: "blur(6px)",
                    }}
                  />
                </div>

                <h1 className="sr-only">
                  {SITE_CONFIG.name} — {SITE_CONFIG.department},{" "}
                  {SITE_CONFIG.institution}
                </h1>

                {/* Desktop Inline Tagline + Date */}
                <p
                  ref={mobTaglineWrapRef}
                  data-awakening-reveal="true"
                  className="mt-0.5 font-[family-name:var(--font-space)] text-[clamp(0.82rem,3.1vw,1.08rem)] font-normal tracking-[0.06em] text-[#FFF5ED]/95 drop-shadow-[0_2px_10px_rgba(0,0,0,0.85)] lg:mt-[clamp(0.8rem,calc(1.25*var(--fluid-ui)),2.25rem)] lg:max-w-[60rem] lg:text-[clamp(0.88rem,calc(1.26*var(--fluid-ui)),2.35rem)] lg:tracking-wide lg:text-[#FFF5ED] lg:drop-shadow-none"
                >
                  Where Intelligence Converges
                  <span className="hidden lg:inline">
                    {" "}
                    &bull;{" "}
                    <span className="whitespace-nowrap text-[#F5E6B8]">
                      {SITE_CONFIG.symposiumDateDisplay}
                    </span>
                  </span>
                </p>
              </div>

              {/* ZONE 2: Open Central Spectacle Window for WebGL Neural Brain (~42% on Mobile) */}
              <div
                aria-hidden="true"
                className="min-h-[clamp(96px,29dvh,325px)] w-full shrink-0 lg:hidden"
              />

              {/* ZONE 3: Lower Event Information & Actions (~30% on Mobile) */}
              <div className="flex w-full flex-col items-center lg:items-start">
                {/* Mobile Event Date & Countdown */}
                <div
                  ref={countdownWrapRef}
                  data-awakening-reveal="true"
                  className="mobile-poster-info flex w-full max-w-[440px] flex-col items-center lg:max-w-none lg:items-start"
                >
                  <div className="mb-[clamp(0.45rem,1.2dvh,0.75rem)] flex w-full items-center justify-center gap-3 lg:hidden">
                    <span className="h-px flex-1 max-w-[54px] bg-gradient-to-r from-transparent to-[#D4AF37]/65" />
                    <p className="whitespace-nowrap font-[family-name:var(--font-space)] text-[clamp(0.76rem,2.7vw,0.95rem)] font-medium uppercase tracking-[0.22em] text-[#F5E6B8]">
                      12 February 2027
                    </p>
                    <span className="h-px flex-1 max-w-[54px] bg-gradient-to-l from-transparent to-[#D4AF37]/65" />
                  </div>

                  <div className="flex w-full justify-center lg:mt-[clamp(1.1rem,calc(1.9*var(--fluid-ui)),3.4rem)] lg:justify-start">
                    <SymposiumCountdown />
                  </div>
                </div>

                {/* Action Buttons & Scroll Indicator */}
                <div
                  ref={ctaWrapRef}
                  data-awakening-reveal="true"
                  className={`mobile-poster-actions ${revealInteractionClass} mt-[clamp(0.4rem,1.3dvh,0.95rem)] flex w-full max-w-[440px] flex-col items-center lg:mt-[clamp(1.25rem,calc(2.1*var(--fluid-ui)),3.8rem)] lg:w-auto lg:max-w-none lg:items-start`}
                >
                  <div className="grid w-full grid-cols-2 gap-[10px] sm:gap-3 lg:flex lg:w-auto lg:flex-nowrap lg:items-center lg:justify-start lg:gap-[clamp(0.6rem,calc(1.15*var(--fluid-ui)),2.1rem)]">
                    <ImperialButton
                      id="hero-primary-cta"
                      href="/events"
                      variant="primary"
                      size="lg"
                      className="min-h-[44px] w-full whitespace-nowrap px-2.5 py-2 text-[11px] tracking-[0.12em] sm:min-h-[52px] sm:py-2.5 sm:text-xs lg:min-h-0 lg:w-auto lg:px-[clamp(0.95rem,calc(1.65*var(--fluid-ui)),3.1rem)] lg:py-[clamp(0.68rem,calc(0.95*var(--fluid-ui)),1.75rem)] lg:text-[length:clamp(0.68rem,calc(0.88*var(--fluid-ui)),1.52rem)] lg:tracking-[0.13em]"
                    >
                      <span>Explore Events</span>
                      <ArrowRight
                        className="h-3.5 w-3.5 shrink-0 lg:h-[clamp(0.85rem,calc(1.05*var(--fluid-ui)),1.75rem)] lg:w-[clamp(0.85rem,calc(1.05*var(--fluid-ui)),1.75rem)]"
                        aria-hidden="true"
                      />
                    </ImperialButton>

                    {SITE_CONFIG.featureGates.registrationEnabled ? (
                      <ImperialButton
                        href="/dashboard"
                        variant="secondary"
                        size="lg"
                        className="min-h-[50px] w-full whitespace-nowrap px-2.5 py-2.5 text-[11px] tracking-[0.12em] sm:min-h-[52px] sm:text-xs lg:min-h-0 lg:w-auto lg:px-[clamp(0.95rem,calc(1.65*var(--fluid-ui)),3.1rem)] lg:py-[clamp(0.68rem,calc(0.95*var(--fluid-ui)),1.75rem)] lg:text-[length:clamp(0.68rem,calc(0.88*var(--fluid-ui)),1.52rem)] lg:tracking-[0.13em]"
                      >
                        <Sparkles
                          className="h-3.5 w-3.5 shrink-0 text-[#D4AF37] lg:h-[clamp(0.85rem,calc(1.05*var(--fluid-ui)),1.75rem)] lg:w-[clamp(0.85rem,calc(1.05*var(--fluid-ui)),1.75rem)]"
                          aria-hidden="true"
                        />
                        <span>Register Now</span>
                      </ImperialButton>
                    ) : (
                      <ImperialButton
                        href="/trifecta"
                        variant="secondary"
                        size="lg"
                        className="min-h-[44px] w-full flex-col gap-0.5 border-[#D4AF37]/55 bg-[#241015]/85 px-2.5 py-1 sm:min-h-[52px] sm:py-1.5 lg:min-h-0 lg:w-auto lg:flex-row lg:gap-2 lg:border-[#D4AF37]/40 lg:bg-[#241015]/80 lg:px-[clamp(0.95rem,calc(1.65*var(--fluid-ui)),3.1rem)] lg:py-[clamp(0.68rem,calc(0.95*var(--fluid-ui)),1.75rem)] lg:text-[length:clamp(0.68rem,calc(0.88*var(--fluid-ui)),1.52rem)]"
                      >
                        <span className="inline-flex items-center gap-1.5 text-[11px] leading-none tracking-[0.14em] text-[#F5E6B8] sm:text-xs lg:hidden">
                          <Sparkles className="h-3 w-3 shrink-0 text-[#D4AF37]" aria-hidden="true" />
                          <span>Register</span>
                        </span>
                        <span className="font-[family-name:var(--font-mono)] text-[9px] leading-none tracking-[0.16em] text-[#D4AF37]/85 lg:hidden">
                          Opens Soon
                        </span>
                        <Sparkles
                          className="hidden h-[clamp(0.85rem,calc(1.05*var(--fluid-ui)),1.75rem)] w-[clamp(0.85rem,calc(1.05*var(--fluid-ui)),1.75rem)] text-[#D4AF37] lg:inline"
                          aria-hidden="true"
                        />
                        <span className="hidden whitespace-nowrap lg:inline">
                          Register &mdash; Opens Soon
                        </span>
                      </ImperialButton>
                    )}
                  </div>

                  <a
                    href="#about-datronix"
                    className="mt-[clamp(0.38rem,1.2dvh,0.95rem)] inline-flex items-center gap-2 font-[family-name:var(--font-space)] text-[11px] font-medium uppercase tracking-[0.2em] text-[#D4AF37] transition-colors hover:text-[#F5E6B8] lg:mt-[clamp(1.25rem,calc(2*var(--fluid-ui)),3.5rem)] lg:text-[clamp(0.7rem,calc(0.8*var(--fluid-ui)),1.38rem)] lg:tracking-[0.18em]"
                  >
                    <span>Explore Datronix</span>
                    <ArrowDown
                      className="mobile-scroll-chevron h-3.5 w-3.5 lg:h-[clamp(0.85rem,calc(0.95*var(--fluid-ui)),1.6rem)] lg:w-[clamp(0.85rem,calc(0.95*var(--fluid-ui)),1.6rem)]"
                      aria-hidden="true"
                    />
                  </a>
                </div>
              </div>
            </div>
          </div>
        )}
      </section>
    </>
  );
}
