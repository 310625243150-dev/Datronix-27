"use client";

import { useEffect, useMemo, useRef } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { ArrowDownRight } from "lucide-react";
import { IntelligenceNexusArtwork } from "@/components/sections/IntelligenceNexusArtwork";
import { GoldHairlineDivider } from "@/components/ui/GoldHairlineDivider";
import { ImperialButton } from "@/components/ui/ImperialButton";
import {
  ABOUT_DATRONIX_CONTENT,
  getVisibleAboutStatistics,
  type AboutDatronixContent,
} from "@/data/about-datronix";
import { getPrefersReducedMotion } from "@/lib/webgl";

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

      // Keep content visible immediately on direct /#about-datronix deep-link jumps
      const rect = root.getBoundingClientRect();
      if (rect.top > window.innerHeight * 0.88 && revealEls.length > 0) {
        gsap.fromTo(
          revealEls,
          { opacity: 0, y: 20 },
          {
            opacity: 1,
            y: 0,
            duration: 0.78,
            stagger: 0.08,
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
      className="relative isolate z-10 scroll-mt-20 overflow-x-clip bg-[#0D0809] px-5 pt-14 pb-16 sm:px-8 sm:pt-20 sm:pb-20 lg:px-12 lg:py-28"
    >
      {/* Seamless hero-to-about atmospheric continuum */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-x-0 top-0 h-56 bg-[radial-gradient(ellipse_75%_100%_at_50%_0%,rgba(155,27,48,0.16),rgba(36,16,21,0.06)_52%,transparent_80%)]"
      />

      <div className="relative mx-auto max-w-7xl">
        <div className="grid gap-8 lg:grid-cols-12 lg:items-start lg:gap-14">
          {/* Left Editorial Spine */}
          <div className="space-y-5 sm:space-y-6 lg:col-span-5 lg:pt-2">
            <div data-about-reveal className="space-y-3.5 sm:space-y-4">
              <p className="font-[family-name:var(--font-mono)] text-xs uppercase tracking-[0.26em] text-[#D4AF37]">
                {content.eyebrow}
              </p>

              <h2
                id="about-datronix-heading"
                className="font-[family-name:var(--font-cinzel)] text-[clamp(1.95rem,3.6vw,3.45rem)] font-semibold leading-[1.1] tracking-wide text-[#FFF5ED]"
              >
                {content.title}
              </h2>
            </div>

            <GoldHairlineDivider className="max-w-xs" />

            <p
              data-about-reveal
              className="max-w-[54ch] font-[family-name:var(--font-inter)] text-[15px] leading-[1.72] text-[#FFF5ED]/88 sm:text-base"
            >
              {content.primaryIntroduction}
            </p>

            <p
              data-about-reveal
              className="font-[family-name:var(--font-space)] text-sm font-medium tracking-wide text-[#F5E6B8] sm:text-[15px]"
            >
              {content.dateStatement}
            </p>

            <div data-about-reveal className="pt-1">
              <ImperialButton href={content.ctaHref} variant="secondary" size="sm">
                <span>{content.ctaLabel}</span>
                <ArrowDownRight className="h-3.5 w-3.5" aria-hidden="true" />
              </ImperialButton>
            </div>

            {/* Confirmed Institutional Metadata Strip */}
            <dl
              data-about-reveal
              className="grid gap-4 border-t border-[#D4AF37]/20 pt-5 sm:grid-cols-3 lg:grid-cols-1 lg:gap-3.5 lg:pt-6 xl:grid-cols-3"
            >
              {content.identityFacts.map((fact) => (
                <div key={fact.label} className="space-y-1">
                  <dt className="font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.18em] text-[#D4AF37]">
                    {fact.label}
                  </dt>
                  <dd className="font-[family-name:var(--font-inter)] text-xs font-medium leading-snug text-[#FFF5ED]/90 sm:text-[13px]">
                    {fact.value}
                  </dd>
                </div>
              ))}
            </dl>
          </div>

          {/* Right Intelligence Nexus Visual & Supporting Narrative */}
          <div className="space-y-7 sm:space-y-8 lg:col-span-7">
            <div data-about-reveal>
              <IntelligenceNexusArtwork />
            </div>

            <div
              data-about-reveal
              className="space-y-3 border-t border-[#D4AF37]/25 pt-5 sm:pt-6"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-[family-name:var(--font-space)] text-lg font-semibold tracking-wide text-[#FFF5ED] sm:text-xl">
                  {content.supportingTitle}
                </h3>
                <span className="font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.2em] text-[#D4AF37]/85">
                  {content.tagline}
                </span>
              </div>
              <p className="max-w-[65ch] font-[family-name:var(--font-inter)] text-sm leading-[1.75] text-[#FFF5ED]/76 sm:text-[15px]">
                {content.supportingIntroduction}
              </p>
            </div>

            {/* Configurable Statistics Band (Hidden completely until real values are supplied) */}
            {visibleStatistics.length > 0 ? (
              <div
                data-about-reveal
                data-testid="about-stats-grid"
                className="grid gap-5 border-y border-[#D4AF37]/25 py-5 sm:grid-cols-2 lg:grid-cols-3"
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
                    <span className="block font-[family-name:var(--font-inter)] text-xs font-medium tracking-wide text-[#D4AF37]">
                      {stat.label}
                    </span>
                  </div>
                ))}
              </div>
            ) : null}

            {/* Clean Architectural Highlights without Repetitive Boxed Panels */}
            <div data-about-reveal className="grid gap-5 sm:grid-cols-3 sm:gap-6">
              {content.pillars.map((pillar) => (
                <div
                  key={pillar.id}
                  className="border-t border-[#D4AF37]/25 pt-4"
                >
                  <p className="font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.18em] text-[#D4AF37]/85">
                    {pillar.eyebrow}
                  </p>
                  <h4 className="mt-1.5 font-[family-name:var(--font-space)] text-sm font-semibold text-[#FFF5ED] sm:text-[15px]">
                    {pillar.title}
                  </h4>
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
