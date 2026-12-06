"use client";

import { useEffect, useRef } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { GlassPanel } from "@/components/ui/GlassPanel";
import { GoldHairlineDivider } from "@/components/ui/GoldHairlineDivider";
import { SITE_CONFIG } from "@/config/site";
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

export function AboutDatronixSection() {
  const sectionRef = useRef<HTMLElement>(null);

  useEffect(() => {
    gsap.registerPlugin(ScrollTrigger);

    const root = sectionRef.current;
    if (!root || getPrefersReducedMotion()) {
      return;
    }

    const ctx = gsap.context(() => {
      const revealEls = root.querySelectorAll("[data-about-reveal]");
      gsap.fromTo(
        revealEls,
        { opacity: 0, y: 26 },
        {
          opacity: 1,
          y: 0,
          duration: 0.85,
          stagger: 0.12,
          ease: "power3.out",
          scrollTrigger: {
            trigger: root,
            start: "top 78%",
            once: true,
          },
        },
      );
    }, root);

    return () => ctx.revert();
  }, []);

  return (
    <section
      id="about-datronix"
      ref={sectionRef}
      aria-labelledby="about-datronix-heading"
      className="relative mx-auto max-w-6xl px-5 py-24 sm:px-8 lg:py-28"
    >
      <div className="grid gap-12 lg:grid-cols-12 lg:items-start">
        {/* Left Asymmetrical Editorial Column */}
        <div className="space-y-6 lg:col-span-5">
          <p
            data-about-reveal
            className="font-[family-name:var(--font-mono)] text-xs uppercase tracking-[0.26em] text-[#D4AF37]"
          >
            03 // About Datronix
          </p>

          <h2
            id="about-datronix-heading"
            data-about-reveal
            className="font-[family-name:var(--font-cinzel)] text-3xl font-semibold leading-[1.15] tracking-wide text-[#FFF5ED] sm:text-4xl lg:text-[2.75rem]"
          >
            Where Neural Craft Meets Precision Engineering
          </h2>

          <GoldHairlineDivider className="max-w-xs" />

          <p
            data-about-reveal
            className="font-[family-name:var(--font-inter)] text-sm leading-relaxed text-[#FFF5ED]/75 sm:text-base"
          >
            Presented by the{" "}
            <span className="text-[#F5E6B8]">{SITE_CONFIG.department}</span> at{" "}
            <span className="text-[#FFF5ED]">{SITE_CONFIG.institution}</span>,{" "}
            {SITE_CONFIG.name} convenes student innovators, builders, and
            analysts on{" "}
            <span className="text-[#F5E6B8]">
              {SITE_CONFIG.symposiumDateDisplay}
            </span>
            .
          </p>

          {/* Restrained Animated Neural Lattice Graphic */}
          <div
            data-about-reveal
            aria-hidden="true"
            className="burgundy-glass relative overflow-hidden rounded-sm p-4"
          >
            <svg viewBox="0 0 320 275" className="h-44 w-full" fill="none">
              <defs>
                <linearGradient id="neuralEdge" x1="0" y1="0" x2="320" y2="275">
                  <stop offset="0%" stopColor="#9B1B30" stopOpacity="0.65" />
                  <stop offset="50%" stopColor="#D4AF37" stopOpacity="0.55" />
                  <stop offset="100%" stopColor="#F5E6B8" stopOpacity="0.4" />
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
                    stroke="url(#neuralEdge)"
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
                    r={node.r * 2.2}
                    fill="#9B1B30"
                    fillOpacity="0.18"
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
            <div className="mt-2 flex items-center justify-between border-t border-[#D4AF37]/15 pt-2 font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.2em] text-[#D4AF37]/80">
              <span>Neural Lattice // EEC AI &amp; DS</span>
              <span>IST</span>
            </div>
          </div>
        </div>

        {/* Right Editorial Narrative & Configurable Placeholders */}
        <div className="space-y-6 lg:col-span-7 lg:pl-6">
          <GlassPanel className="p-7 sm:p-9" highlighted>
            <div data-about-reveal className="space-y-4">
              <p className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.22em] text-[#D4AF37]">
                Symposium Mandate // Placeholder Editorial
              </p>
              <p className="font-[family-name:var(--font-space)] text-lg leading-relaxed text-[#FFF5ED]/90 sm:text-xl">
                Designed as an interactive symposium command experience rather than
                a conventional static brochure, {SITE_CONFIG.name} unifies
                technical competitions, non-technical challenges, team pass
                orchestration, and real-time round telemetry.
              </p>
              <p className="font-[family-name:var(--font-inter)] text-sm leading-relaxed text-[#FFF5ED]/70">
                Official department introduction copy, faculty messages, and
                institutional milestones are configurable placeholders awaiting
                verified content from the project owner. No unverified claims,
                rankings, or historical attendance figures are presented.
              </p>
            </div>
          </GlassPanel>

          <div className="grid gap-5 sm:grid-cols-2">
            <GlassPanel className="p-6">
              <div data-about-reveal className="space-y-2">
                <p className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.2em] text-[#D4AF37]">
                  Host Institution
                </p>
                <h3 className="font-[family-name:var(--font-space)] text-base font-semibold text-[#FFF5ED]">
                  {SITE_CONFIG.institution}
                </h3>
                <p className="font-[family-name:var(--font-inter)] text-xs leading-relaxed text-[#FFF5ED]/70">
                  Campus venue coordinates, auditorium allocations, and check-in
                  desks will appear here once finalized.
                </p>
              </div>
            </GlassPanel>

            <GlassPanel className="p-6">
              <div data-about-reveal className="space-y-2">
                <p className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.2em] text-[#D4AF37]">
                  Host Department
                </p>
                <h3 className="font-[family-name:var(--font-space)] text-base font-semibold text-[#FFF5ED]">
                  Artificial Intelligence &amp; Data Science
                </h3>
                <p className="font-[family-name:var(--font-inter)] text-xs leading-relaxed text-[#FFF5ED]/70">
                  Organizing committee, student leadership, and event
                  coordinators — featured in the 47-member showcase directly
                  below.
                </p>
              </div>
            </GlassPanel>
          </div>
        </div>
      </div>
    </section>
  );
}
