"use client";

import dynamic from "next/dynamic";
import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowDown, ArrowRight, Sparkles } from "lucide-react";
import { BrandLogo } from "@/components/branding/BrandLogo";
import { NeuralBrainFallback } from "@/components/cinematic/NeuralBrainFallback";
import type { NeuralBrainTelemetry } from "@/components/cinematic/NeuralBrainScene";
import { SymposiumCountdown } from "@/components/layout/SymposiumCountdown";
import { ImperialButton } from "@/components/ui/ImperialButton";
import { SITE_CONFIG } from "@/config/site";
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

export function CinematicHeroGateway() {
  const heroRef = useRef<HTMLElement>(null);
  const pointerRef = useRef({ x: 0, y: 0, active: false });

  const [tier, setTier] = useState<RenderQualityTier>("fallback");
  const [sceneReady, setSceneReady] = useState(false);
  const [contextLost, setContextLost] = useState(false);
  const [isMobileLayout, setIsMobileLayout] = useState(false);
  const [isLandscapeMobile, setIsLandscapeMobile] = useState(false);
  const [fallbackLabel, setFallbackLabel] = useState<string | undefined>(undefined);
  const [canvasInView, setCanvasInView] = useState(true);
  const [showDebugTelemetry, setShowDebugTelemetry] = useState(false);
  const [telemetry, setTelemetry] = useState<NeuralBrainTelemetry | null>(null);

  useEffect(() => {
    const syncCapabilities = () => {
      const params = new URLSearchParams(window.location.search);
      const forcedFallback = params.get("fallback");
      const forcedTier = params.get("quality");
      const reduced =
        forcedFallback === "reduced-motion" || getPrefersReducedMotion();
      const webgl =
        forcedFallback === "webgl" || forcedFallback === "context-lost"
          ? false
          : isWebGLAvailable();

      const w = window.innerWidth;
      const h = window.innerHeight;
      setIsMobileLayout(w < 1024);
      setIsLandscapeMobile(w < 1024 && h < 540 && w > h);

      if (forcedFallback === "context-lost") {
        setContextLost(true);
        setFallbackLabel("Static Hybrid Neural Intelligence Artwork (WebGL Context Lost)");
      } else if (!webgl) {
        setFallbackLabel("Static Hybrid Neural Intelligence Artwork (WebGL Fallback)");
      } else if (reduced) {
        setFallbackLabel("Static Hybrid Neural Intelligence Artwork (Reduced Motion)");
      } else {
        setContextLost(false);
        setFallbackLabel(undefined);
      }

      if (
        webgl &&
        !reduced &&
        (forcedTier === "high" ||
          forcedTier === "balanced" ||
          forcedTier === "mobile-high" ||
          forcedTier === "mobile")
      ) {
        setTier(forcedTier);
      } else {
        setTier(detectInitialQualityTier(webgl, reduced));
      }
    };

    const debugEnabled =
      process.env.NEXT_PUBLIC_SHOW_PERF_DEBUG === "true" ||
      new URLSearchParams(window.location.search).has("debug");
    setShowDebugTelemetry(debugEnabled);

    syncCapabilities();
    window.addEventListener("resize", syncCapabilities);
    return () => window.removeEventListener("resize", syncCapabilities);
  }, []);

  useEffect(() => {
    const el = heroRef.current;
    if (!el) {
      return;
    }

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

  return (
    <>
      {/* 1. The Awakening (Semantic section anchor; full 7.5s opening choreography follows visual approval) */}
      <section
        id="the-awakening"
        aria-label="The Awakening"
        className="sr-only"
      />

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
        {/* Continuous Full-Viewport 3D Neural Environment (Desktop, Landscape, & Mobile unified) */}
        <div aria-hidden="true" className="absolute inset-0">
          {tier !== "fallback" ? (
            <NeuralBrainScene
              tier={tier}
              isMobileLayout={isMobileLayout}
              isLandscapeMobile={isLandscapeMobile}
              isActive={canvasInView && !contextLost}
              pointerRef={pointerRef}
              onTierDowngrade={setTier}
              onTelemetry={setTelemetry}
              onSceneReady={() => setSceneReady(true)}
              onContextLost={() => {
                setContextLost(true);
                setSceneReady(false);
              }}
              onContextRestored={() => {
                setContextLost(false);
                setSceneReady(true);
              }}
            />
          ) : null}

          <div
            className={`pointer-events-none absolute inset-0 transition-opacity duration-500 ${
              tier !== "fallback" && !contextLost && sceneReady
                ? "opacity-0"
                : "opacity-100"
            }`}
          >
            <NeuralBrainFallback label={fallbackLabel} />
          </div>
        </div>

        {/* Seamless atmospheric legibility fade */}
        <div
          aria-hidden="true"
          className={
            isLandscapeMobile
              ? "pointer-events-none absolute inset-0 bg-[linear-gradient(90deg,rgba(13,8,9,0.68)_0%,rgba(13,8,9,0.36)_44%,rgba(13,8,9,0.06)_64%,transparent_80%)]"
              : "pointer-events-none absolute inset-0 bg-[linear-gradient(to_bottom,rgba(13,8,9,0.48)_0%,rgba(13,8,9,0.12)_22%,transparent_36%,transparent_66%,rgba(13,8,9,0.16)_78%,rgba(13,8,9,0.58)_100%)] lg:bg-[linear-gradient(90deg,rgba(13,8,9,0.48)_0%,rgba(13,8,9,0.24)_28%,rgba(13,8,9,0.06)_50%,transparent_68%)]"
          }
        />

        {/* Developer-Only Debug Telemetry (Hidden on normal homepage; visible with ?debug=1) */}
        {showDebugTelemetry && telemetry ? (
          <div
            data-testid="neural-telemetry"
            className="fixed right-3 bottom-3 z-40 flex max-w-[92vw] flex-wrap items-center gap-2 rounded-full border border-[#D4AF37]/30 bg-[#0D0809]/90 px-3.5 py-1.5 font-[family-name:var(--font-mono)] text-[10px] text-[#F5E6B8] backdrop-blur-md"
          >
            <span>{QUALITY_PROFILES[tier].label}</span>
            <span className="text-[#D4AF37]/40">&bull;</span>
            <span>{telemetry.fps} FPS ({telemetry.avgFrameMs} ms | P50 {telemetry.p50FrameMs} / P95 {telemetry.p95FrameMs} ms)</span>
            <span className="text-[#D4AF37]/40">&bull;</span>
            <span>DPR {telemetry.dpr} ({telemetry.framebufferWidth}x{telemetry.framebufferHeight})</span>
            <span className="text-[#D4AF37]/40">&bull;</span>
            <span>{telemetry.particleCount.toLocaleString()} nodes</span>
            <span className="text-[#D4AF37]/40">&bull;</span>
            <span>{telemetry.pathwayCount.toLocaleString()} paths</span>
            <span className="text-[#D4AF37]/40">&bull;</span>
            <span>{telemetry.drawCalls} calls ({telemetry.triangles.toLocaleString()} tris)</span>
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
                <p className="hidden font-[family-name:var(--font-space)] text-[clamp(0.70rem,calc(0.92*var(--fluid-ui)),1.72rem)] font-medium uppercase tracking-[0.14em] text-[#F5E6B8]/90 lg:mb-[clamp(0.5rem,calc(0.85*var(--fluid-ui)),1.65rem)] lg:block">
                  {SITE_CONFIG.institution} &bull; {SITE_CONFIG.department}
                </p>

                {/* Mobile Split Institutional Header */}
                <div className="flex flex-col items-center gap-0.5 lg:hidden">
                  <p className="font-[family-name:var(--font-space)] text-[clamp(0.68rem,2.45vw,0.88rem)] font-medium uppercase tracking-[0.16em] text-[#FFF5ED]/90">
                    {SITE_CONFIG.institution}
                  </p>
                  <p className="max-w-[34ch] font-[family-name:var(--font-space)] text-[clamp(0.60rem,2.15vw,0.78rem)] font-medium uppercase leading-snug tracking-[0.11em] text-[#F5E6B8]/90">
                    {SITE_CONFIG.department}
                  </p>
                </div>

                {/* Approved Transparent Full Wordmark (3:1 aspect ratio preserved, light sweep on mobile) */}
                <div className="mobile-poster-sweep relative -my-1 flex w-full justify-center overflow-hidden drop-shadow-[0_14px_42px_rgba(0,0,0,0.92)] lg:my-1.5 lg:w-auto lg:justify-start lg:overflow-visible">
                  <BrandLogo variant="wordmark-transparent" size="hero" priority />
                </div>

                <h1 className="sr-only">
                  {SITE_CONFIG.name} — {SITE_CONFIG.department},{" "}
                  {SITE_CONFIG.institution}
                </h1>

                {/* Desktop Inline Tagline + Date (non-breaking date so 2027 never wraps alone) */}
                <p className="hidden max-w-[60rem] font-[family-name:var(--font-space)] text-[clamp(0.88rem,calc(1.26*var(--fluid-ui)),2.35rem)] font-normal tracking-wide text-[#FFF5ED] lg:mt-[clamp(0.8rem,calc(1.25*var(--fluid-ui)),2.25rem)] lg:block">
                  Where Intelligence Converges &bull;{" "}
                  <span className="whitespace-nowrap text-[#F5E6B8]">
                    {SITE_CONFIG.symposiumDateDisplay}
                  </span>
                </p>

                {/* Mobile Tagline Only Directly Beneath Wordmark */}
                <p className="mt-0.5 font-[family-name:var(--font-space)] text-[clamp(0.82rem,3.1vw,1.08rem)] font-normal tracking-[0.06em] text-[#FFF5ED]/95 drop-shadow-[0_2px_10px_rgba(0,0,0,0.85)] lg:hidden">
                  Where Intelligence Converges
                </p>
              </div>

              {/* ZONE 2: Open Central Spectacle Window for WebGL Neural Brain (~42% on Mobile) */}
              <div
                aria-hidden="true"
                className="min-h-[clamp(96px,29dvh,325px)] w-full shrink-0 lg:hidden"
              />

              {/* ZONE 3: Lower Event Information & Actions (~30% on Mobile) */}
              <div className="flex w-full flex-col items-center lg:items-start">
                {/* Mobile Event Date Beneath Neural Visual */}
                <div className="mobile-poster-info flex w-full max-w-[440px] flex-col items-center lg:max-w-none lg:items-start">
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
                <div className="mobile-poster-actions mt-[clamp(0.4rem,1.3dvh,0.95rem)] flex w-full max-w-[440px] flex-col items-center lg:mt-[clamp(1.25rem,calc(2.1*var(--fluid-ui)),3.8rem)] lg:w-auto lg:max-w-none lg:items-start">
                  <div className="grid w-full grid-cols-2 gap-[10px] sm:gap-3 lg:flex lg:w-auto lg:flex-nowrap lg:items-center lg:justify-start lg:gap-[clamp(0.6rem,calc(1.15*var(--fluid-ui)),2.1rem)]">
                    <ImperialButton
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
