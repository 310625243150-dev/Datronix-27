"use client";

import Image from "next/image";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import gsap from "gsap";
import { ChevronLeft, ChevronRight, Pause, Play, Users } from "lucide-react";
import { GoldHairlineDivider } from "@/components/ui/GoldHairlineDivider";
import { SectionHeading } from "@/components/ui/SectionHeading";
import { StatusBadge } from "@/components/ui/StatusBadge";
import {
  getCircularRelativeOffset,
  OFFICE_BEARERS_CONFIG,
  OFFICE_BEARERS_PLACEHOLDERS,
} from "@/data/office-bearers";
import { cn } from "@/lib/utils";
import { getPrefersReducedMotion } from "@/lib/webgl";
import type { OfficeBearerRecord } from "@/types/domain";

export interface OfficeBearersTimingConfig {
  /** Dwell duration at exact horizontal center in seconds (default 1.8s) */
  holdSeconds?: number;
  /** Transition duration between consecutive center cards in seconds (default 1.3s) */
  transitionSeconds?: number;
  /** Center card peak scale (default 1.28) */
  centerScale?: number;
}

interface OfficeBearersCarouselProps extends OfficeBearersTimingConfig {
  eyebrow?: string;
  title?: string;
  description?: string;
  records?: readonly OfficeBearerRecord[];
}

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = Math.max(0, Math.min(1, (x - edge0) / (edge1 - edge0)));
  return t * t * (3 - 2 * t);
}

export function OfficeBearersCarousel({
  eyebrow = OFFICE_BEARERS_CONFIG.eyebrow,
  title = OFFICE_BEARERS_CONFIG.title,
  description = OFFICE_BEARERS_CONFIG.description,
  records = OFFICE_BEARERS_PLACEHOLDERS,
  holdSeconds = OFFICE_BEARERS_CONFIG.holdSeconds,
  transitionSeconds = OFFICE_BEARERS_CONFIG.transitionSeconds,
  centerScale = OFFICE_BEARERS_CONFIG.centerScale,
}: OfficeBearersCarouselProps) {
  const activeRecords = useMemo(
    () =>
      records
        .filter((item) => item.isActive)
        .slice()
        .sort((a, b) => a.displayOrder - b.displayOrder),
    [records],
  );

  const count = activeRecords.length;
  const stepDuration = holdSeconds + transitionSeconds;
  const totalLoopDuration = count * stepDuration;

  const sectionRef = useRef<HTMLElement>(null);
  const viewportRef = useRef<HTMLDivElement>(null);
  const trackRef = useRef<HTMLDivElement>(null);
  const cardRefs = useRef<(HTMLElement | null)[]>([]);
  const glowRefs = useRef<(HTMLDivElement | null)[]>([]);
  const highlightBorderRefs = useRef<(HTMLDivElement | null)[]>([]);
  const scrimRefs = useRef<(HTMLDivElement | null)[]>([]);
  const activeIndexLabelRef = useRef<HTMLSpanElement>(null);

  const timelineRef = useRef<gsap.core.Timeline | null>(null);
  const animStateRef = useRef({ virtualIndex: 0 });
  const metricsRef = useRef({
    viewportWidth: 1200,
    cardWidth: 244,
    slotStride: 288,
    visibleRadius: 5.5,
  });
  const isNearViewportRef = useRef(false);
  const userPausedRef = useRef(false);
  const reducedMotionRef = useRef(false);
  const touchStartRef = useRef<{ x: number; y: number } | null>(null);
  const lastPortraitCenterRef = useRef<number>(-1);

  const [reducedMotion, setReducedMotion] = useState(false);
  const [isPlaying, setIsPlaying] = useState(false);
  const [hasEnteredProximity, setHasEnteredProximity] = useState(false);
  const [showDirectory, setShowDirectory] = useState(false);
  const [mountedIndices, setMountedIndices] = useState<Set<number>>(
    () => new Set(),
  );
  const [failedPortraits, setFailedPortraits] = useState<Set<string>>(
    () => new Set(),
  );

  const markWindowPortraits = useCallback(
    (centerIdx: number, force = false) => {
      if (count === 0) {
        return;
      }
      if (!force && lastPortraitCenterRef.current === centerIdx) {
        return;
      }
      lastPortraitCenterRef.current = centerIdx;

      const prefetchRadius = Math.max(
        5,
        Math.ceil(metricsRef.current.visibleRadius) + 2,
      );
      setMountedIndices((prev) => {
        let changed = false;
        const next = new Set(prev);
        for (let offset = -prefetchRadius; offset <= prefetchRadius; offset++) {
          const targetIdx = (((centerIdx + offset) % count) + count) % count;
          const rec = activeRecords[targetIdx];
          if (rec && (rec.photoUrl || rec.portrait) && !next.has(targetIdx)) {
            next.add(targetIdx);
            changed = true;
          }
        }
        return changed ? next : prev;
      });
    },
    [activeRecords, count],
  );

  const updateCardTransforms = useCallback(() => {
    if (count === 0) {
      return;
    }

    const vIdx = animStateRef.current.virtualIndex;
    const { viewportWidth, cardWidth, slotStride, visibleRadius } =
      metricsRef.current;
    const centerOriginX = viewportWidth / 2 - cardWidth / 2;

    const currentCenter = ((Math.round(vIdx) % count) + count) % count;
    if (trackRef.current) {
      trackRef.current.dataset.virtualIndex = vIdx.toFixed(3);
      trackRef.current.dataset.centerIndex = String(currentCenter);
    }
    if (activeIndexLabelRef.current) {
      const displayNum = String(currentCenter + 1).padStart(2, "0");
      activeIndexLabelRef.current.textContent = `${displayNum} / ${count}`;
    }

    if (hasEnteredProximity) {
      markWindowPortraits(currentCenter);
    }

    for (let i = 0; i < count; i++) {
      const card = cardRefs.current[i];
      if (!card) {
        continue;
      }

      const rel = getCircularRelativeOffset(i, vIdx, count);
      const absRel = Math.abs(rel);
      const isVisible = absRel <= visibleRadius;

      if (!isVisible) {
        card.style.visibility = "hidden";
        card.style.pointerEvents = "none";
        continue;
      }

      card.style.visibility = "visible";
      card.style.pointerEvents = "auto";

      // Smooth focus curve peaking at exact horizontal center (rel === 0)
      const focus = 1 - smoothstep(0, 1.15, absRel);
      const scale = 0.88 + (centerScale - 0.88) * focus;
      const opacity = 0.46 + 0.54 * focus;
      const zIndex = Math.round(50 - absRel * 8);
      const xPx = centerOriginX + rel * slotStride;

      card.style.transform = `translate3d(${xPx.toFixed(2)}px, 0, 0) scale(${scale.toFixed(4)})`;
      card.style.opacity = opacity.toFixed(3);
      card.style.zIndex = String(zIndex);
      card.dataset.cardScale = scale.toFixed(3);

      const glow = glowRefs.current[i];
      if (glow) {
        glow.style.opacity = focus.toFixed(3);
      }

      const highlightBorder = highlightBorderRefs.current[i];
      if (highlightBorder) {
        highlightBorder.style.opacity = focus.toFixed(3);
      }

      const scrim = scrimRefs.current[i];
      if (scrim) {
        scrim.style.opacity = ((1 - focus) * 0.36).toFixed(3);
      }
    }
  }, [centerScale, count, hasEnteredProximity, markWindowPortraits]);

  const ensureTimeline = useCallback(() => {
    if (timelineRef.current || count === 0) {
      return timelineRef.current;
    }

    const tl = gsap.timeline({
      repeat: -1,
      paused: true,
      onUpdate: updateCardTransforms,
    });

    for (let k = 0; k < count; k++) {
      // Equal center hold at card k
      tl.to(animStateRef.current, {
        virtualIndex: k,
        duration: holdSeconds,
        ease: "none",
      });

      // Smooth leftward transition to card k + 1
      tl.to(animStateRef.current, {
        virtualIndex: k + 1,
        duration: transitionSeconds,
        ease: "power2.inOut",
      });
    }

    timelineRef.current = tl;
    if (sectionRef.current) {
      sectionRef.current.dataset.timelineInitialized = "true";
    }
    return tl;
  }, [count, holdSeconds, transitionSeconds, updateCardTransforms]);

  const syncPlaybackState = useCallback(() => {
    const shouldRun =
      isNearViewportRef.current &&
      !userPausedRef.current &&
      !reducedMotionRef.current &&
      !document.hidden;

    const tl = timelineRef.current;
    if (shouldRun) {
      const activeTl = tl ?? ensureTimeline();
      if (activeTl && activeTl.paused()) {
        activeTl.play();
      }
      setIsPlaying(true);
    } else {
      if (tl && !tl.paused()) {
        tl.pause();
      }
      setIsPlaying(false);
    }

    if (sectionRef.current) {
      sectionRef.current.dataset.viewportActive = String(
        isNearViewportRef.current,
      );
      sectionRef.current.dataset.userPaused = String(userPausedRef.current);
    }
  }, [ensureTimeline]);

  // Measure container & responsive card geometry without restarting animation
  useEffect(() => {
    const viewport = viewportRef.current;
    if (!viewport) {
      return;
    }

    const measure = () => {
      const w = viewport.clientWidth;
      const cardW = w < 640 ? 204 : 244;
      const gap = w < 640 ? 28 : 44;
      const stride = cardW + gap;
      const radius = Math.max(3.2, w / stride / 2 + 1.5);
      metricsRef.current = {
        viewportWidth: w,
        cardWidth: cardW,
        slotStride: stride,
        visibleRadius: radius,
      };
      updateCardTransforms();
    };

    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(viewport);
    return () => ro.disconnect();
  }, [updateCardTransforms]);

  // Reduced-motion media query listener (does not build timeline on initial hero load)
  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    const applyReduced = () => {
      const prefers = getPrefersReducedMotion();
      reducedMotionRef.current = prefers;
      setReducedMotion(prefers);
      syncPlaybackState();
    };

    applyReduced();
    mq.addEventListener("change", applyReduced);
    return () => {
      mq.removeEventListener("change", applyReduced);
    };
  }, [syncPlaybackState]);

  // Viewport-deferred lifecycle: defer timeline creation/ticking & portrait mounting until near viewport
  useEffect(() => {
    const root = sectionRef.current;
    if (!root || count === 0) {
      return;
    }

    updateCardTransforms();

    const observer = new IntersectionObserver(
      (entries) => {
        const entry = entries[0];
        if (!entry) {
          return;
        }
        const near = entry.isIntersecting;
        isNearViewportRef.current = near;

        if (near) {
          setHasEnteredProximity(true);
          const centerIdx =
            ((Math.round(animStateRef.current.virtualIndex) % count) + count) %
            count;
          markWindowPortraits(centerIdx, true);
        }

        syncPlaybackState();
      },
      {
        rootMargin: "320px 0px",
        threshold: 0.01,
      },
    );

    observer.observe(root);

    const onVisibilityChange = () => {
      syncPlaybackState();
    };
    document.addEventListener("visibilitychange", onVisibilityChange);

    return () => {
      observer.disconnect();
      document.removeEventListener("visibilitychange", onVisibilityChange);
      if (timelineRef.current) {
        timelineRef.current.kill();
        timelineRef.current = null;
      }
      if (root) {
        root.dataset.timelineInitialized = "false";
        root.dataset.viewportActive = "false";
      }
    };
  }, [count, markWindowPortraits, syncPlaybackState, updateCardTransforms]);

  const togglePlayback = () => {
    setHasEnteredProximity(true);
    const tl = ensureTimeline();
    if (!tl) {
      return;
    }

    if (userPausedRef.current || tl.paused()) {
      userPausedRef.current = false;
      // Allow manual Play even if OS reduced motion was enabled only via explicit button action
      if (reducedMotionRef.current) {
        tl.play();
        setIsPlaying(true);
      } else {
        isNearViewportRef.current = true;
        syncPlaybackState();
      }
    } else {
      userPausedRef.current = true;
      tl.pause();
      setIsPlaying(false);
    }

    if (sectionRef.current) {
      sectionRef.current.dataset.userPaused = String(userPausedRef.current);
    }
  };

  const stepToOffset = (delta: -1 | 1) => {
    if (count === 0) {
      return;
    }
    setHasEnteredProximity(true);
    const tl = ensureTimeline();
    const currentRounded = Math.round(animStateRef.current.virtualIndex);
    const nextSlot = (((currentRounded + delta) % count) + count) % count;
    if (tl) {
      tl.seek(nextSlot * stepDuration, false);
    }
    animStateRef.current.virtualIndex = nextSlot;
    updateCardTransforms();
    syncPlaybackState();
  };

  const seekToIndex = (index: number) => {
    if (count === 0) {
      return;
    }
    setHasEnteredProximity(true);
    const clamped = ((index % count) + count) % count;
    const tl = ensureTimeline();
    if (tl) {
      tl.seek(clamped * stepDuration, false);
    }
    animStateRef.current.virtualIndex = clamped;
    updateCardTransforms();
    syncPlaybackState();
  };

  const handleTouchStart = (event: React.TouchEvent<HTMLDivElement>) => {
    const touch = event.touches[0];
    if (!touch) {
      return;
    }
    touchStartRef.current = { x: touch.clientX, y: touch.clientY };
  };

  const handleTouchEnd = (event: React.TouchEvent<HTMLDivElement>) => {
    const start = touchStartRef.current;
    const touch = event.changedTouches[0];
    touchStartRef.current = null;

    if (!start || !touch) {
      return;
    }

    const diffX = touch.clientX - start.x;
    const diffY = touch.clientY - start.y;

    // Require clear horizontal intent so vertical page scrolling is never disrupted
    if (Math.abs(diffX) > 36 && Math.abs(diffX) > Math.abs(diffY) * 1.15) {
      stepToOffset(diffX < 0 ? 1 : -1);
    }
  };

  const handleViewportKeyDown = (
    event: React.KeyboardEvent<HTMLDivElement>,
  ) => {
    if (event.key === "ArrowLeft") {
      event.preventDefault();
      stepToOffset(-1);
    } else if (event.key === "ArrowRight") {
      event.preventDefault();
      stepToOffset(1);
    } else if (event.key === " ") {
      event.preventDefault();
      togglePlayback();
    }
  };

  return (
    <section
      id="office-bearers"
      ref={sectionRef}
      data-viewport-active="false"
      data-user-paused="false"
      data-timeline-initialized="false"
      aria-labelledby="office-bearers-heading"
      className="relative overflow-x-clip bg-[#0D0809] py-24 lg:py-28"
    >
      <div className="mx-auto max-w-7xl px-5 sm:px-8 lg:px-12">
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
          <div className="space-y-3">
            <SectionHeading
              eyebrow={eyebrow}
              title={title}
              headingId="office-bearers-heading"
              description={description}
            />
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <StatusBadge
              status="upcoming"
              label={`${count} Members · ${totalLoopDuration.toFixed(1)}s Cycle`}
            />

            {/* Explicit Accessibility Controls (Min 44px height for touch ergonomics) */}
            <div
              role="group"
              aria-label="Office Bearers Carousel Controls"
              className="flex flex-wrap items-center gap-2"
            >
              <button
                type="button"
                onClick={() => stepToOffset(-1)}
                aria-label="Previous office bearer"
                className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-sm border border-[#D4AF37]/35 bg-[#241015]/85 text-[#F5E6B8] transition-colors hover:border-[#F5E6B8] hover:bg-[#9B1B30]/55"
              >
                <ChevronLeft className="h-4 w-4" aria-hidden="true" />
              </button>

              <button
                type="button"
                onClick={togglePlayback}
                aria-pressed={!isPlaying}
                aria-label={
                  isPlaying
                    ? "Pause office bearers carousel"
                    : "Play office bearers carousel"
                }
                className="inline-flex min-h-[44px] items-center gap-2 rounded-sm border border-[#D4AF37]/55 bg-[#241015] px-4 font-[family-name:var(--font-space)] text-xs font-medium uppercase tracking-wider text-[#F5E6B8] transition-colors hover:border-[#F5E6B8] hover:bg-[#9B1B30]/65"
              >
                {isPlaying ? (
                  <>
                    <Pause className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>Pause</span>
                  </>
                ) : (
                  <>
                    <Play className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>Play</span>
                  </>
                )}
              </button>

              <button
                type="button"
                onClick={() => stepToOffset(1)}
                aria-label="Next office bearer"
                className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-sm border border-[#D4AF37]/35 bg-[#241015]/85 text-[#F5E6B8] transition-colors hover:border-[#F5E6B8] hover:bg-[#9B1B30]/55"
              >
                <ChevronRight className="h-4 w-4" aria-hidden="true" />
              </button>

              <button
                type="button"
                onClick={() => {
                  setHasEnteredProximity(true);
                  setShowDirectory((prev) => !prev);
                }}
                aria-expanded={showDirectory}
                aria-label="Toggle full 47-member directory"
                className="inline-flex min-h-[44px] items-center gap-2 rounded-sm border border-[#D4AF37]/35 bg-[#0D0809]/90 px-3.5 font-[family-name:var(--font-mono)] text-xs uppercase tracking-wider text-[#FFF5ED]/85 transition-colors hover:border-[#D4AF37] hover:text-[#F5E6B8]"
              >
                <Users className="h-3.5 w-3.5 text-[#D4AF37]" aria-hidden="true" />
                <span ref={activeIndexLabelRef}>01 / {count}</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Carousel Viewport — Generous vertical clearance (96px desktop) prevents 128% center card clipping */}
      {/* IMPORTANT: Never attach hover pause/slow handlers to this viewport or its cards */}
      <div
        ref={viewportRef}
        tabIndex={0}
        role="region"
        aria-roledescription="carousel"
        aria-label={`${title} — 47 Department Office Bearers`}
        aria-live="off"
        onKeyDown={handleViewportKeyDown}
        onTouchStart={handleTouchStart}
        onTouchEnd={handleTouchEnd}
        className="relative mt-6 w-full touch-pan-y overflow-x-hidden overflow-y-visible py-16 focus-visible:outline-2 focus-visible:outline-offset-[-4px] focus-visible:outline-[#F5E6B8] sm:py-24"
      >
        {/* Edge vignette fades */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-y-0 left-0 z-[60] w-14 bg-gradient-to-r from-[#0D0809] via-[#0D0809]/75 to-transparent sm:w-32 lg:w-44"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-y-0 right-0 z-[60] w-14 bg-gradient-to-l from-[#0D0809] via-[#0D0809]/75 to-transparent sm:w-32 lg:w-44"
        />

        {/* Track positioned strictly via GPU translate3d + scale */}
        <div
          ref={trackRef}
          data-hold-seconds={holdSeconds}
          data-transition-seconds={transitionSeconds}
          data-center-scale={centerScale}
          className="relative h-[360px] w-full sm:h-[416px]"
        >
          {activeRecords.map((record, index) => {
            const portraitUrl = record.portrait ?? record.photoUrl;
            const showPortraitImage =
              hasEnteredProximity &&
              Boolean(portraitUrl) &&
              mountedIndices.has(index) &&
              !failedPortraits.has(record.id);

            return (
              <article
                key={record.id}
                ref={(el) => {
                  cardRefs.current[index] = el;
                }}
                data-card-index={index}
                data-ob-id={record.id}
                className={cn(
                  "absolute top-0 left-0 flex h-[360px] w-[204px] flex-col overflow-hidden rounded-sm border border-[#D4AF37]/25 bg-[#1B0B10] will-change-transform sm:h-[416px] sm:w-[244px]",
                )}
                style={{
                  transformOrigin: "center center",
                }}
              >
                {/* GPU-composited center gold spotlight halo & border highlight */}
                <div
                  ref={(el) => {
                    glowRefs.current[index] = el;
                  }}
                  aria-hidden="true"
                  className="pointer-events-none absolute inset-0 z-20 opacity-0 shadow-[inset_0_0_28px_rgba(212,175,55,0.22),0_0_46px_rgba(212,175,55,0.28)]"
                />
                <div
                  ref={(el) => {
                    highlightBorderRefs.current[index] = el;
                  }}
                  aria-hidden="true"
                  className="pointer-events-none absolute inset-0 z-20 rounded-sm border border-[#F5E6B8]/75 opacity-0"
                />
                {/* Depth scrim for peripheral cards without expensive CSS filter repaints */}
                <div
                  ref={(el) => {
                    scrimRefs.current[index] = el;
                  }}
                  aria-hidden="true"
                  className="pointer-events-none absolute inset-0 z-10 bg-[#0D0809] opacity-0"
                />

                {/* Consistent 3:4 Portrait Area */}
                <div className="relative aspect-[3/4] w-full shrink-0 overflow-hidden border-b border-[#D4AF37]/25 bg-[#0D0809]">
                  {/* Lightweight base placeholder always present without network cost */}
                  <div className="flex h-full w-full flex-col items-center justify-center bg-[radial-gradient(circle_at_50%_35%,rgba(155,27,48,0.26),rgba(13,8,9,0.96)_72%)] px-4 text-center">
                    <div className="flex h-16 w-16 items-center justify-center rounded-full border border-[#D4AF37]/45 bg-[#241015]/85 font-[family-name:var(--font-cinzel)] text-lg font-semibold text-[#F5E6B8]">
                      {String(record.displayOrder).padStart(2, "0")}
                    </div>
                    <span className="mt-3 font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.22em] text-[#D4AF37]/75">
                      {portraitUrl ? "Loading Portrait" : "Portrait Pending"}
                    </span>
                  </div>

                  {showPortraitImage && portraitUrl ? (
                    <Image
                      src={portraitUrl}
                      alt={`${record.name} — ${record.designation}`}
                      fill
                      loading="lazy"
                      decoding="async"
                      sizes="(max-width: 640px) 220px, 320px"
                      onError={() => {
                        setFailedPortraits((prev) => {
                          if (prev.has(record.id)) {
                            return prev;
                          }
                          const next = new Set(prev);
                          next.add(record.id);
                          return next;
                        });
                      }}
                      className="object-cover object-top"
                    />
                  ) : null}

                  <span className="absolute top-2.5 right-2.5 z-10 rounded-sm border border-[#D4AF37]/35 bg-[#0D0809]/85 px-2 py-0.5 font-[family-name:var(--font-mono)] text-[10px] text-[#F5E6B8]">
                    #{String(record.displayOrder).padStart(2, "0")}
                  </span>
                </div>

                {/* Card Text Hierarchy — supports 2-line wrapping for long names & designations */}
                <div className="relative z-10 flex flex-1 flex-col justify-center bg-gradient-to-b from-[#241015] to-[#160A0D] px-3.5 py-2.5 text-center sm:px-4">
                  <h3 className="line-clamp-2 font-[family-name:var(--font-space)] text-[13px] font-semibold leading-tight tracking-wide text-[#FFF5ED] sm:text-[15px]">
                    {record.name}
                  </h3>
                  <p className="mt-1 line-clamp-2 font-[family-name:var(--font-mono)] text-[10px] leading-snug uppercase tracking-[0.12em] text-[#D4AF37] sm:text-[11px]">
                    {record.designation}
                  </p>
                </div>
              </article>
            );
          })}
        </div>
      </div>

      {/* Accessible Full Roster Directory (supports reduced-motion & direct keyboard inspection) */}
      {showDirectory || reducedMotion ? (
        <div
          id="office-bearers-directory"
          className="mx-auto mt-4 max-w-7xl px-5 sm:px-8 lg:px-12"
        >
          <GoldHairlineDivider className="mb-6" />
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <p className="font-[family-name:var(--font-mono)] text-xs uppercase tracking-[0.2em] text-[#D4AF37]">
              Leadership Directory ({count} Records)
            </p>
            {reducedMotion ? (
              <span className="font-[family-name:var(--font-mono)] text-[11px] text-[#FFF5ED]/65">
                Auto-scroll paused for prefers-reduced-motion
              </span>
            ) : null}
          </div>
          <div className="grid gap-2.5 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
            {activeRecords.map((record, idx) => (
              <button
                key={record.id}
                type="button"
                onClick={() => seekToIndex(idx)}
                className="flex min-h-[48px] items-center justify-between rounded-sm border border-[#D4AF37]/20 bg-[#241015]/60 px-3.5 py-2.5 text-left transition-colors hover:border-[#D4AF37]/65 hover:bg-[#241015]"
              >
                <div className="min-w-0 pr-2">
                  <p className="truncate font-[family-name:var(--font-space)] text-xs font-medium text-[#FFF5ED]">
                    {record.name}
                  </p>
                  <p className="truncate font-[family-name:var(--font-mono)] text-[10px] text-[#D4AF37]">
                    {record.designation}
                  </p>
                </div>
                <span className="shrink-0 font-[family-name:var(--font-mono)] text-[10px] text-[#FFF5ED]/55">
                  #{String(record.displayOrder).padStart(2, "0")}
                </span>
              </button>
            ))}
          </div>
        </div>
      ) : null}
    </section>
  );
}
