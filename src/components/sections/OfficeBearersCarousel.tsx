"use client";

import Image from "next/image";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import gsap from "gsap";
import { ChevronLeft, ChevronRight, Pause, Play, Users } from "lucide-react";
import { GoldHairlineDivider } from "@/components/ui/GoldHairlineDivider";
import { SectionHeading } from "@/components/ui/SectionHeading";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { OFFICE_BEARERS_PLACEHOLDERS } from "@/data/office-bearers";
import { getPrefersReducedMotion } from "@/lib/webgl";
import { cn } from "@/lib/utils";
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
  records?: readonly OfficeBearerRecord[];
}

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = Math.max(0, Math.min(1, (x - edge0) / (edge1 - edge0)));
  return t * t * (3 - 2 * t);
}

export function OfficeBearersCarousel({
  records = OFFICE_BEARERS_PLACEHOLDERS,
  holdSeconds = 1.8,
  transitionSeconds = 1.3,
  centerScale = 1.28,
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

  const viewportRef = useRef<HTMLDivElement>(null);
  const trackRef = useRef<HTMLDivElement>(null);
  const cardRefs = useRef<(HTMLElement | null)[]>([]);
  const glowRefs = useRef<(HTMLDivElement | null)[]>([]);
  const activeIndexLabelRef = useRef<HTMLSpanElement>(null);
  const timelineRef = useRef<gsap.core.Timeline | null>(null);
  const animStateRef = useRef({ virtualIndex: 0 });
  const metricsRef = useRef({
    viewportWidth: 1200,
    cardWidth: 236,
    slotStride: 276,
  });
  const touchStartXRef = useRef<number | null>(null);

  const [reducedMotion, setReducedMotion] = useState(false);
  const [isPlaying, setIsPlaying] = useState(true);
  const [showDirectory, setShowDirectory] = useState(false);

  const updateCardTransforms = useCallback(() => {
    if (count === 0) {
      return;
    }

    const vIdx = animStateRef.current.virtualIndex;
    const { viewportWidth, cardWidth, slotStride } = metricsRef.current;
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

    for (let i = 0; i < count; i++) {
      const card = cardRefs.current[i];
      if (!card) {
        continue;
      }

      // Circular shortest modular offset for seamless N-to-1 wrap
      let rel = (((i - vIdx) % count) + count) % count;
      if (rel > count / 2) {
        rel -= count;
      }

      const absRel = Math.abs(rel);
      const isVisible = absRel <= 5.2;

      if (!isVisible) {
        card.style.visibility = "hidden";
        card.style.pointerEvents = "none";
        continue;
      }

      card.style.visibility = "visible";
      card.style.pointerEvents = "auto";

      // Smooth focus curve peaking at exact center (rel === 0)
      const focus = 1 - smoothstep(0, 1.15, absRel);
      const scale = 0.88 + (centerScale - 0.88) * focus;
      const opacity = 0.44 + 0.56 * focus;
      const brightness = 0.72 + 0.36 * focus;
      const zIndex = Math.round(50 - absRel * 8);
      const xPx = centerOriginX + rel * slotStride;

      card.style.transform = `translate3d(${xPx.toFixed(2)}px, 0, 0) scale(${scale.toFixed(4)})`;
      card.style.opacity = opacity.toFixed(3);
      card.style.filter = `brightness(${brightness.toFixed(3)})`;
      card.style.zIndex = String(zIndex);
      card.style.borderColor = `rgba(212, 175, 55, ${(0.22 + 0.68 * focus).toFixed(3)})`;
      card.dataset.cardScale = scale.toFixed(3);

      const glow = glowRefs.current[i];
      if (glow) {
        glow.style.opacity = focus.toFixed(3);
      }
    }
  }, [centerScale, count]);

  // Measure viewport & responsive card stride without restarting animation
  useEffect(() => {
    const viewport = viewportRef.current;
    if (!viewport) {
      return;
    }

    const measure = () => {
      const w = viewport.clientWidth;
      const cardW = w < 640 ? 200 : 236;
      const gap = w < 640 ? 28 : 42;
      metricsRef.current = {
        viewportWidth: w,
        cardWidth: cardW,
        slotStride: cardW + gap,
      };
      updateCardTransforms();
    };

    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(viewport);
    return () => ro.disconnect();
  }, [updateCardTransforms]);

  // Build deterministic infinite GSAP timeline: 1.8s hold -> 1.3s ease-in-out step
  useEffect(() => {
    if (count === 0) {
      return;
    }

    const prefersReduced = getPrefersReducedMotion();
    setReducedMotion(prefersReduced);

    const tl = gsap.timeline({
      repeat: -1,
      paused: prefersReduced,
      onUpdate: updateCardTransforms,
    });

    for (let k = 0; k < count; k++) {
      // Equal 1.8s center hold at card k
      tl.to(animStateRef.current, {
        virtualIndex: k,
        duration: holdSeconds,
        ease: "none",
      });

      // Smooth 1.3s right-to-left transition to card k + 1
      tl.to(animStateRef.current, {
        virtualIndex: k + 1,
        duration: transitionSeconds,
        ease: "power2.inOut",
      });
    }

    timelineRef.current = tl;
    updateCardTransforms();

    if (prefersReduced) {
      setIsPlaying(false);
    } else {
      setIsPlaying(true);
    }

    return () => {
      tl.kill();
      timelineRef.current = null;
    };
  }, [count, holdSeconds, transitionSeconds, updateCardTransforms]);

  const togglePlayback = () => {
    const tl = timelineRef.current;
    if (!tl) {
      return;
    }

    if (tl.paused()) {
      tl.play();
      setIsPlaying(true);
    } else {
      tl.pause();
      setIsPlaying(false);
    }
  };

  const stepToOffset = (delta: -1 | 1) => {
    const tl = timelineRef.current;
    if (!tl || count === 0) {
      return;
    }

    const currentRounded = Math.round(animStateRef.current.virtualIndex);
    const nextSlot = (((currentRounded + delta) % count) + count) % count;
    tl.seek(nextSlot * stepDuration, false);
    animStateRef.current.virtualIndex = nextSlot;
    updateCardTransforms();
  };

  const handleTouchStart = (event: React.TouchEvent<HTMLDivElement>) => {
    touchStartXRef.current = event.touches[0]?.clientX ?? null;
  };

  const handleTouchEnd = (event: React.TouchEvent<HTMLDivElement>) => {
    const startX = touchStartXRef.current;
    const endX = event.changedTouches[0]?.clientX ?? null;
    touchStartXRef.current = null;

    if (startX === null || endX === null) {
      return;
    }

    const diff = endX - startX;
    if (Math.abs(diff) > 36) {
      stepToOffset(diff < 0 ? 1 : -1);
    }
  };

  return (
    <section
      id="office-bearers"
      aria-labelledby="office-bearers-heading"
      className="relative overflow-x-clip py-24"
    >
      <div className="mx-auto max-w-6xl px-5 sm:px-8">
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
          <div className="space-y-3">
            <SectionHeading
              eyebrow="04 // Office Bearers"
              title="Department Leadership"
              headingId="office-bearers-heading"
              description="Featuring all 47 department office bearers in an uninterrupted center-spotlight showcase. Hovering never interrupts playback."
            />
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <StatusBadge
              status="upcoming"
              label={`${count} Placeholders • ${totalLoopDuration.toFixed(1)}s Loop`}
            />

            {/* Explicit Accessibility Controls (Pause/Play, Prev/Next, Directory) */}
            <div
              role="group"
              aria-label="Office Bearers Carousel Controls"
              className="flex items-center gap-2"
            >
              <button
                type="button"
                onClick={() => stepToOffset(-1)}
                aria-label="Previous office bearer"
                className="inline-flex h-9 w-9 items-center justify-center rounded-sm border border-[#D4AF37]/35 bg-[#241015]/80 text-[#F5E6B8] transition-colors hover:border-[#F5E6B8] hover:bg-[#9B1B30]/50"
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
                className="inline-flex h-9 items-center gap-2 rounded-sm border border-[#D4AF37]/50 bg-[#241015] px-3.5 font-[family-name:var(--font-space)] text-xs font-medium uppercase tracking-wider text-[#F5E6B8] transition-colors hover:border-[#F5E6B8] hover:bg-[#9B1B30]/60"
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
                className="inline-flex h-9 w-9 items-center justify-center rounded-sm border border-[#D4AF37]/35 bg-[#241015]/80 text-[#F5E6B8] transition-colors hover:border-[#F5E6B8] hover:bg-[#9B1B30]/50"
              >
                <ChevronRight className="h-4 w-4" aria-hidden="true" />
              </button>

              <button
                type="button"
                onClick={() => setShowDirectory((prev) => !prev)}
                aria-expanded={showDirectory}
                className="inline-flex h-9 items-center gap-1.5 rounded-sm border border-[#D4AF37]/30 bg-[#0D0809]/80 px-3 font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-wider text-[#FFF5ED]/80 transition-colors hover:border-[#D4AF37] hover:text-[#F5E6B8]"
              >
                <Users className="h-3.5 w-3.5 text-[#D4AF37]" aria-hidden="true" />
                <span ref={activeIndexLabelRef}>01 / {count}</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Carousel Viewport — Generous vertical clearance prevents clipping of 128% center card */}
      {/* IMPORTANT: Never attach mouseenter/hover pause handlers to this viewport or its cards */}
      <div
        ref={viewportRef}
        role="region"
        aria-roledescription="carousel"
        aria-label="47 Department Office Bearers"
        aria-live="off"
        onTouchStart={handleTouchStart}
        onTouchEnd={handleTouchEnd}
        className="relative mt-6 w-full overflow-x-hidden overflow-y-visible py-16 sm:py-20"
      >
        {/* Edge vignette fades */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-y-0 left-0 z-[60] w-16 bg-gradient-to-r from-[#0D0809] to-transparent sm:w-32"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-y-0 right-0 z-[60] w-16 bg-gradient-to-l from-[#0D0809] to-transparent sm:w-32"
        />

        {/* Fixed-height track holding the 47 cards positioned via GPU translate3d + scale */}
        <div
          ref={trackRef}
          data-hold-seconds={holdSeconds}
          data-transition-seconds={transitionSeconds}
          data-center-scale={centerScale}
          className="relative h-[320px] w-full sm:h-[360px]"
        >
          {activeRecords.map((record, index) => (
            <article
              key={record.id}
              ref={(el) => {
                cardRefs.current[index] = el;
              }}
              data-card-index={index}
              data-ob-id={record.id}
              className={cn(
                "absolute top-0 left-0 flex h-[320px] w-[200px] flex-col overflow-hidden rounded-sm border bg-[#241015] will-change-transform sm:h-[360px] sm:w-[236px]",
              )}
              style={{
                borderColor: "rgba(212, 175, 55, 0.24)",
                transformOrigin: "center center",
              }}
            >
              {/* Restrained center gold spotlight glow */}
              <div
                ref={(el) => {
                  glowRefs.current[index] = el;
                }}
                aria-hidden="true"
                className="pointer-events-none absolute inset-0 opacity-0 shadow-[inset_0_0_28px_rgba(212,175,55,0.22),0_0_42px_rgba(212,175,55,0.24)]"
              />

              {/* Consistent 3:4 Portrait Area */}
              <div className="relative aspect-[3/4] w-full overflow-hidden border-b border-[#D4AF37]/25 bg-[#0D0809]">
                {record.photoUrl ? (
                  <Image
                    src={record.photoUrl}
                    alt={`${record.fullName} — ${record.designation}`}
                    fill
                    sizes="(max-width: 640px) 200px, 236px"
                    className="object-cover"
                  />
                ) : (
                  <div className="flex h-full w-full flex-col items-center justify-center bg-[radial-gradient(circle_at_50%_35%,rgba(155,27,48,0.28),rgba(13,8,9,0.96)_72%)] px-4 text-center">
                    <div className="flex h-16 w-16 items-center justify-center rounded-full border border-[#D4AF37]/40 bg-[#241015]/80 font-[family-name:var(--font-cinzel)] text-lg font-semibold text-[#F5E6B8]">
                      {String(record.displayOrder).padStart(2, "0")}
                    </div>
                    <span className="mt-3 font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.22em] text-[#D4AF37]/75">
                      Portrait Placeholder
                    </span>
                  </div>
                )}

                <span className="absolute top-2.5 right-2.5 rounded-sm border border-[#D4AF37]/35 bg-[#0D0809]/85 px-2 py-0.5 font-[family-name:var(--font-mono)] text-[10px] text-[#F5E6B8]">
                  #{String(record.displayOrder).padStart(2, "0")}
                </span>
              </div>

              {/* Card Text Hierarchy: Royal Ivory Name + Metallic Gold Designation */}
              <div className="relative z-10 flex flex-1 flex-col justify-center px-4 py-3 text-center">
                <h3 className="truncate font-[family-name:var(--font-space)] text-sm font-semibold tracking-wide text-[#FFF5ED] sm:text-base">
                  {record.fullName}
                </h3>
                <p className="mt-1 truncate font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.14em] text-[#D4AF37]">
                  {record.designation}
                </p>
              </div>
            </article>
          ))}
        </div>
      </div>

      {/* Accessible Manual Browsing Grid (also supports reduced-motion inspection) */}
      {showDirectory || reducedMotion ? (
        <div className="mx-auto mt-4 max-w-6xl px-5 sm:px-8">
          <GoldHairlineDivider className="mb-6" />
          <div className="mb-4 flex items-center justify-between">
            <p className="font-[family-name:var(--font-mono)] text-xs uppercase tracking-[0.2em] text-[#D4AF37]">
              Accessible Directory View ({count} Records)
            </p>
            {reducedMotion ? (
              <span className="font-[family-name:var(--font-mono)] text-[11px] text-[#FFF5ED]/60">
                Auto-scroll paused for prefers-reduced-motion
              </span>
            ) : null}
          </div>
          <div className="grid gap-2.5 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
            {activeRecords.map((record, idx) => (
              <button
                key={record.id}
                type="button"
                onClick={() => {
                  if (timelineRef.current) {
                    timelineRef.current.seek(idx * stepDuration, false);
                    animStateRef.current.virtualIndex = idx;
                    updateCardTransforms();
                  }
                }}
                className="flex items-center justify-between rounded-sm border border-[#D4AF37]/20 bg-[#241015]/60 px-3 py-2 text-left transition-colors hover:border-[#D4AF37]/60 hover:bg-[#241015]"
              >
                <div className="min-w-0 pr-2">
                  <p className="truncate font-[family-name:var(--font-space)] text-xs font-medium text-[#FFF5ED]">
                    {record.fullName}
                  </p>
                  <p className="truncate font-[family-name:var(--font-mono)] text-[10px] text-[#D4AF37]">
                    {record.designation}
                  </p>
                </div>
                <span className="font-[family-name:var(--font-mono)] text-[10px] text-[#FFF5ED]/55">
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
