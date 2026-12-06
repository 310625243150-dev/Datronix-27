"use client";

import { useCallback, useEffect, useRef, useState, type MutableRefObject } from "react";
import gsap from "gsap";
import { FastForward } from "lucide-react";
import { BrandLogo } from "@/components/branding/BrandLogo";
import type { ReactorMotionState } from "@/components/cinematic/ReactorTypes";
import { SITE_CONFIG } from "@/config/site";

export const AWAKENING_STORAGE_KEY = "datronix_awakening_seen";

interface AwakeningOverlayProps {
  motionRef: MutableRefObject<ReactorMotionState>;
  replaySignal: number;
  reducedMotion: boolean;
  onComplete: () => void;
}

const STAGE_LABELS = [
  "STAGE 01 // OBSIDIAN SILENCE",
  "STAGE 02 // NEURAL CONVERGENCE",
  "STAGE 03 // REACTOR ASSEMBLY",
  "STAGE 04 // BRAND REVELATION",
  "STAGE 05 // ENTERING THE CORE",
] as const;

export function AwakeningOverlay({
  motionRef,
  replaySignal,
  reducedMotion,
  onComplete,
}: AwakeningOverlayProps) {
  const [visible, setVisible] = useState(false);
  const [stageIndex, setStageIndex] = useState(0);
  const overlayRef = useRef<HTMLDivElement>(null);
  const brandRevealRef = useRef<HTMLDivElement>(null);
  const timelineRef = useRef<gsap.core.Timeline | null>(null);
  const finishedRef = useRef(false);

  const finishIntro = useCallback(() => {
    if (finishedRef.current) {
      return;
    }
    finishedRef.current = true;

    try {
      window.sessionStorage.setItem(AWAKENING_STORAGE_KEY, "true");
    } catch {
      // Ignore storage failures in private contexts
    }

    motionRef.current.awakeningProgress = 1;
    motionRef.current.particleConvergence = 1;
    motionRef.current.ringAssembly = 1;
    setVisible(false);
    onComplete();
  }, [motionRef, onComplete]);

  const handleSkip = useCallback(() => {
    timelineRef.current?.kill();
    finishIntro();
  }, [finishIntro]);

  useEffect(() => {
    if (reducedMotion) {
      finishIntro();
      return;
    }

    let alreadySeen = false;
    try {
      alreadySeen =
        replaySignal === 0 &&
        window.sessionStorage.getItem(AWAKENING_STORAGE_KEY) === "true";
    } catch {
      alreadySeen = false;
    }

    if (alreadySeen) {
      finishIntro();
      return;
    }

    finishedRef.current = false;
    setStageIndex(0);
    setVisible(true);

    // Reset reactor to pre-awakening darkness
    motionRef.current.awakeningProgress = 0;
    motionRef.current.particleConvergence = 0;
    motionRef.current.ringAssembly = 0;

    const tl = gsap.timeline({
      onComplete: finishIntro,
    });
    timelineRef.current = tl;

    // Stage 1 (0.0 -> 0.8s): Darkness & drifting gold particles
    tl.to(motionRef.current, {
      awakeningProgress: 0.2,
      duration: 0.75,
      ease: "power1.out",
      onStart: () => setStageIndex(0),
    });

    // Stage 2 (0.75 -> 2.0s): Neural convergence
    tl.to(motionRef.current, {
      particleConvergence: 1,
      awakeningProgress: 0.5,
      duration: 1.2,
      ease: "power2.inOut",
      onStart: () => setStageIndex(1),
    });

    // Stage 3 (1.95 -> 3.15s): Reactor assembly
    tl.to(
      motionRef.current,
      {
        ringAssembly: 1,
        awakeningProgress: 0.8,
        duration: 1.15,
        ease: "power3.out",
        onStart: () => setStageIndex(2),
      },
      "-=0.15",
    );

    // Stage 4 (3.0 -> 4.0s): Brand revelation
    tl.add(() => setStageIndex(3));
    if (brandRevealRef.current) {
      tl.fromTo(
        brandRevealRef.current,
        { opacity: 0, scale: 0.94, y: 12 },
        {
          opacity: 1,
          scale: 1,
          y: 0,
          duration: 0.85,
          ease: "power2.out",
        },
      );
    } else {
      tl.to({}, { duration: 0.85 });
    }

    // Stage 5 (4.0 -> 4.65s): Seamless fade into The Core hero
    tl.add(() => setStageIndex(4));
    if (overlayRef.current) {
      tl.to(overlayRef.current, {
        opacity: 0,
        duration: 0.65,
        ease: "power2.inOut",
      });
    }

    // Hard failsafe guarantee so intro never blocks indefinitely
    const failsafeTimer = window.setTimeout(finishIntro, 5600);

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        handleSkip();
      }
    };
    window.addEventListener("keydown", onKeyDown);

    return () => {
      window.clearTimeout(failsafeTimer);
      window.removeEventListener("keydown", onKeyDown);
      tl.kill();
    };
  }, [finishIntro, handleSkip, motionRef, reducedMotion, replaySignal]);

  if (!visible) {
    return null;
  }

  return (
    <div
      ref={overlayRef}
      role="dialog"
      aria-modal="false"
      aria-label="DATRONIX '27 Opening Sequence"
      className="fixed inset-0 z-[45] flex flex-col items-center justify-between bg-[radial-gradient(circle_at_center,rgba(13,8,9,0.12)_0%,rgba(13,8,9,0.68)_100%)] px-6 pt-24 pb-8 sm:pt-28"
    >
      {/* Top telemetry + Skip Intro */}
      <div className="flex w-full max-w-6xl items-center justify-between">
        <p className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.26em] text-[#D4AF37]">
          {STAGE_LABELS[stageIndex]}
        </p>

        <button
          type="button"
          onClick={handleSkip}
          className="inline-flex items-center gap-2 rounded-full border border-[#D4AF37]/50 bg-[#241015]/85 px-4 py-2 font-[family-name:var(--font-space)] text-xs font-medium uppercase tracking-[0.16em] text-[#F5E6B8] transition-colors hover:border-[#F5E6B8] hover:bg-[#9B1B30]/70 hover:text-[#FFF5ED]"
        >
          <span>Skip Intro</span>
          <FastForward className="h-3.5 w-3.5" aria-hidden="true" />
        </button>
      </div>

      {/* Stage 4 Brand Revelation */}
      <div
        ref={brandRevealRef}
        className="flex flex-col items-center text-center opacity-0"
      >
        <BrandLogo variant="emblem" size="lg" priority />
        <div className="mt-5">
          <BrandLogo variant="wordmark-transparent" size="hero" priority />
        </div>
        <p className="mt-4 font-[family-name:var(--font-mono)] text-xs uppercase tracking-[0.28em] text-[#F5E6B8]/85">
          {SITE_CONFIG.institution} &bull; {SITE_CONFIG.department}
        </p>
      </div>

      {/* Bottom progress indicator */}
      <div className="w-full max-w-xs space-y-2 text-center">
        <div className="h-px w-full overflow-hidden bg-[#D4AF37]/20">
          <div
            className="h-full bg-gradient-to-r from-[#9B1B30] via-[#D4AF37] to-[#F5E6B8] transition-all duration-500"
            style={{ width: `${((stageIndex + 1) / STAGE_LABELS.length) * 100}%` }}
          />
        </div>
        <p className="font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.22em] text-[#FFF5ED]/50">
          Press Esc or Skip Intro to enter immediately
        </p>
      </div>
    </div>
  );
}
