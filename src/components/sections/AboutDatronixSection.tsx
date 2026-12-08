"use client";

import { useEffect, useMemo, useRef } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { ArrowDownRight } from "lucide-react";
import { GlassPanel } from "@/components/ui/GlassPanel";
import { GoldHairlineDivider } from "@/components/ui/GoldHairlineDivider";
import { ImperialButton } from "@/components/ui/ImperialButton";
import {
  ABOUT_DATRONIX_CONTENT,
  getVisibleAboutStatistics,
  type AboutDatronixContent,
} from "@/data/about-datronix";
import { getPrefersReducedMotion } from "@/lib/webgl";

const NEURAL_NODES = [
  { cx: 52, cy: 48, r: 4 },
  { cx: 148, cy: 32, r: 3.5 },
  { cx: 238, cy: 76, r: 4.5 },
  { cx: 88, cy: 132, r: 3.5 },
  { cx: 186, cy: 148, r: 4 },
  { cx: 274, cy: 164, r: 3 },
  { cx: 48, cy: 214, r: 3.5 },
  { cx: 144, cy: 230, r: 4.5 },
  { cx: 248, cy: 246, r: 3.5 },
] as const;

const NEURAL_EDGES = [
  [0, 1],
  [1, 2],
  [0, 3],
  [1, 4],
  [2, 4],
  [2, 5],
  [3, 4],
  [4, 5],
  [3, 6],
  [3, 7],
  [4, 7],
  [4, 8],
  [5, 8],
  [6, 7],
  [7, 8],
] as const;

interface AboutDatronixSectionProps {
  content?: AboutDatronixContent;
}

export function AboutDatronixSection({
  content = ABOUT_DATRONIX_CONTENT,
}: AboutDatronixSectionProps) {
  const sectionRef = useRef<HTMLElement>(null);
  const statValueRefs = useRef<(HTMLSpanElement | null)[]>([]);
  const statsAnimatedRef = useRef(false);

  const visibleStatistics = useMemo(
    () => getVisibleAboutStatistics(content.statistics),
    [content.statistics],
  );

  useEffect(() => {
    const root = sectionRef.current;
    if (!root) {
      return;
    }

    const reducedMotion = getPrefersReducedMotion();
    if (reducedMotion) {
      visibleStatistics.forEach((stat, idx) => {
        const el = statValueRefs.current[idx];
        if (el && stat.value !== null) {
          el.textContent = `${stat.prefix ?? ""}${Math.round(stat.value)}${stat.suffix ?? ""}`;
        }
      });
      return;
    }

    gsap.registerPlugin(ScrollTrigger);

    const animateStatsOnce = () => {
      if (statsAnimatedRef.current || visibleStatistics.length === 0) {
        return;
      }
      statsAnimatedRef.current = true;

      visibleStatistics.forEach((stat, idx) => {
        const el = statValueRefs.current[idx];
        const target = stat.value;
        if (!el || target === null) {
          return;
        }
        const counter = { current: 0 };
        gsap.to(counter, {
          current: target,
          duration: 1.15,
          ease: "power2.out",
          onUpdate: () => {
            el.textContent = `${stat.prefix ?? ""}${Math.round(counter.current)}${stat.suffix ?? ""}`;
          },
          onComplete: () => {
            el.textContent = `${stat.prefix ?? ""}${Math.round(target)}${stat.suffix ?? ""}`;
          },
        });
      });
    };

    const ctx = gsap.context(() => {
      const revealEls = Array.from(
        root.querySelectorAll<HTMLElement>("[data-about-reveal]"),
      );

      // Avoid hiding content on direct /#about-datronix hash navigation
      const rect = root.getBoundingClientRect();
      if (rect.top > window.innerHeight * 0.88 && revealEls.length > 0) {
        gsap.fromTo(
          revealEls,
          { opacity: 0, y: 22 },
          {
            opacity: 1,
            y: 0,
            duration: 0.8,
            stagger: 0.09,
            ease: "power3.out",
            clearProps: "transform,opacity",
            scrollTrigger: {
              trigger: root,
              start: "top 82%",
              once: true,
              onEnter: animateStatsOnce,
            },
          },
        );
      } else {
        animateStatsOnce();
      }
    }, root);

    return () => ctx.revert();
  }, [visibleStatistics]);

  return (
    <section
      id="about-datronix"
      ref={sectionRef}
      aria-labelledby="about-datronix-heading"
      className="relative overflow-x-clip bg-[#0D0809] px-5 py-24 sm:px-8 lg:px-12 lg:py-32"
    >
      {/* Seamless hero-to-about atmospheric continuum */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-x-0 top-0 h-56 bg-[radial-gradient(ellipse_75%_100%_at_50%_0%,rgba(155,27,48,0.16),rgba(36,16,21,0.06)_52%,transparent_80%)]"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -right-32 top-24 h-80 w-80 rounded-full bg-[#9B1B30]/[0.07] blur-3xl"
      />

      <div className="relative mx-auto max-w-7xl">
        <div className="grid gap-12 lg:grid-cols-12 lg:items-start lg:gap-14">
          {/* Left Editorial Spine */}
          <div className="space-y-6 lg:col-span-5">
            <div data-about-reveal className="space-y-4">
              <p className="font-[family-name:var(--font-mono)] text-xs uppercase tracking-[0.28em] text-[#D4AF37]">
                {content.eyebrow}
              </p>

              <h2
                id="about-datronix-heading"
                className="font-[family-name:var(--font-cinzel)] text-[clamp(2rem,3.4vw,3.35rem)] font-semibold leading-[1.12] tracking-wide text-[#FFF5ED]"
              >
                {content.title}
              </h2>
            </div>

            <GoldHairlineDivider className="max-w-xs" />

            <p
              data-about-reveal
              className="max-w-xl font-[family-name:var(--font-inter)] text-sm leading-[1.75] text-[#FFF5ED]/80 sm:text-base"
            >
              {content.lead}
            </p>

            {/* Restrained Architectural Neural Crest */}
            <div
              data-about-reveal
              aria-hidden="true"
              className="burgundy-glass relative overflow-hidden rounded-sm p-4 sm:p-5"
            >
              <div className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-[#D4AF37]/50 to-transparent" />
              <svg viewBox="0 0 320 275" className="h-44 w-full" fill="none">
                <defs>
                  <linearGradient
                    id="aboutNeuralEdge"
                    x1="0"
                    y1="0"
                    x2="320"
                    y2="275"
                  >
                    <stop offset="0%" stopColor="#9B1B30" stopOpacity="0.68" />
                    <stop offset="50%" stopColor="#D4AF37" stopOpacity="0.62" />
                    <stop offset="100%" stopColor="#F5E6B8" stopOpacity="0.45" />
                  </linearGradient>
                </defs>
                {NEURAL_EDGES.map(([fromIdx, toIdx], idx) => {
                  const a = NEURAL_NODES[fromIdx];
                  const b = NEURAL_NODES[toIdx];
                  return (
                    <line
                      key={idx}
                      x1={a.cx}
                      y1={a.cy}
                      x2={b.cx}
                      y2={b.cy}
                      stroke="url(#aboutNeuralEdge)"
                      strokeWidth="1"
                      strokeDasharray="4 4"
                    />
                  );
                })}
                {NEURAL_NODES.map((node, idx) => (
                  <g key={idx}>
                    <circle
                      cx={node.cx}
                      cy={node.cy}
                      r={node.r * 2.25}
                      fill="#9B1B30"
                      fillOpacity="0.2"
                    />
                    <circle
                      cx={node.cx}
                      cy={node.cy}
                      r={node.r}
                      fill="#0D0809"
                      stroke="#D4AF37"
                      strokeWidth="1.4"
                    />
                  </g>
                ))}
              </svg>
              <div className="mt-2 flex flex-wrap items-center justify-between gap-2 border-t border-[#D4AF37]/20 pt-2.5 font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.13em] text-[#D4AF37]/85 sm:tracking-[0.22em]">
                <span>EEC · Dept. of AI &amp; DS</span>
                <span className="whitespace-nowrap">12 · 02 · 2027 · IST</span>
              </div>
            </div>

            <div data-about-reveal className="pt-1">
              <ImperialButton href={content.ctaHref} variant="secondary" size="sm">
                <span>{content.ctaLabel}</span>
                <ArrowDownRight className="h-3.5 w-3.5" aria-hidden="true" />
              </ImperialButton>
            </div>
          </div>

          {/* Right Editorial Narrative, Institutional Strip & Architecture Pillars */}
          <div className="space-y-8 lg:col-span-7">
            <GlassPanel className="relative overflow-hidden p-7 sm:p-10" highlighted>
              <div
                aria-hidden="true"
                className="pointer-events-none absolute inset-x-0 top-0 h-[2px] bg-gradient-to-r from-[#9B1B30]/40 via-[#D4AF37]/80 to-[#9B1B30]/40"
              />
              <div data-about-reveal className="space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#D4AF37]/15 pb-3">
                  <span className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.22em] text-[#D4AF37]">
                    Symposium Mandate
                  </span>
                  <span className="font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.18em] text-[#F5E6B8]/70">
                    {content.tagline}
                  </span>
                </div>

                {content.editorialParagraphs.map((paragraph, idx) => (
                  <p
                    key={idx}
                    className={
                      idx === 0
                        ? "font-[family-name:var(--font-space)] text-lg leading-[1.6] text-[#FFF5ED]/95 sm:text-xl"
                        : "font-[family-name:var(--font-inter)] text-sm leading-[1.75] text-[#FFF5ED]/72 sm:text-[15px]"
                    }
                  >
                    {paragraph}
                  </p>
                ))}
              </div>
            </GlassPanel>

            {/* Confirmed Institutional Identity Band */}
            <div
              data-about-reveal
              className="grid gap-4 border-y border-[#D4AF37]/20 py-6 sm:grid-cols-3 sm:gap-6"
            >
              {content.identityFacts.map((fact) => (
                <div key={fact.label} className="space-y-1.5">
                  <p className="font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.2em] text-[#D4AF37]">
                    {fact.label}
                  </p>
                  <p className="font-[family-name:var(--font-space)] text-sm font-semibold leading-snug text-[#FFF5ED] sm:text-base">
                    {fact.value}
                  </p>
                  <p className="font-[family-name:var(--font-inter)] text-xs leading-relaxed text-[#FFF5ED]/62">
                    {fact.detail}
                  </p>
                </div>
              ))}
            </div>

            {/* Configurable Statistics Band (Hidden completely until owner supplies real figures) */}
            {visibleStatistics.length > 0 ? (
              <div
                data-about-reveal
                data-testid="about-stats-grid"
                className="grid gap-4 rounded-sm border border-[#D4AF37]/25 bg-[#241015]/50 p-5 sm:grid-cols-2 lg:grid-cols-3"
              >
                {visibleStatistics.map((stat, idx) => (
                  <div key={stat.id} className="space-y-1">
                    <span
                      ref={(el) => {
                        statValueRefs.current[idx] = el;
                      }}
                      data-about-stat-value={stat.id}
                      className="block font-[family-name:var(--font-mono)] text-2xl font-semibold tabular-nums text-[#F5E6B8] sm:text-3xl"
                    >
                      {`${stat.prefix ?? ""}${Math.round(stat.value ?? 0)}${stat.suffix ?? ""}`}
                    </span>
                    <span className="block font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.2em] text-[#D4AF37]">
                      {stat.label}
                    </span>
                  </div>
                ))}
              </div>
            ) : null}

            {/* Architectural Pillars (clean hairline structure without heavy stacked glass panels) */}
            <div data-about-reveal className="grid gap-6 sm:grid-cols-3">
              {content.pillars.map((pillar) => (
                <div
                  key={pillar.id}
                  className="border-t border-[#D4AF37]/30 pt-4"
                >
                  <p className="font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.22em] text-[#D4AF37]/85">
                    {pillar.code}
                  </p>
                  <h3 className="mt-2 font-[family-name:var(--font-space)] text-sm font-semibold text-[#FFF5ED] sm:text-[15px]">
                    {pillar.title}
                  </h3>
                  <p className="mt-1.5 font-[family-name:var(--font-inter)] text-xs leading-relaxed text-[#FFF5ED]/68">
                    {pillar.description}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
