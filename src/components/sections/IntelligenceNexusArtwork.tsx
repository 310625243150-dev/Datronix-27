"use client";

import { useEffect, useRef, useState } from "react";
import { getPrefersReducedMotion } from "@/lib/webgl";

interface NexusNode {
  id: number;
  x: number;
  y: number;
  r: number;
  tier: "core" | "hub" | "node";
}

interface NexusPath {
  id: number;
  d: string;
  tone: "ivory" | "gold" | "crimson";
  width: number;
  opacity: number;
}

const CENTER_X = 280;
const CENTER_Y = 195;

/**
 * Deterministic parametric geometry for "The Intelligence Nexus".
 * Echoes the hero's convergence pathways without duplicating an anatomical brain.
 */
function buildDeterministicNexus(): {
  nodes: readonly NexusNode[];
  paths: readonly NexusPath[];
  orbitalRadii: readonly { rx: number; ry: number; opacity: number }[];
} {
  const nodes: NexusNode[] = [
    { id: 0, x: CENTER_X, y: CENTER_Y, r: 5.2, tier: "core" },
    // Inner harmonic ring (6 synaptic hubs)
    ...[0, 1, 2, 3, 4, 5].map((i) => {
      const a = (i * Math.PI) / 3 - Math.PI / 6;
      const rx = 74 + (i % 2) * 14;
      const ry = 54 + (i % 2) * 10;
      return {
        id: i + 1,
        x: Math.round((CENTER_X + Math.cos(a) * rx) * 10) / 10,
        y: Math.round((CENTER_Y + Math.sin(a) * ry) * 10) / 10,
        r: i % 2 === 0 ? 3.2 : 2.6,
        tier: "hub" as const,
      };
    }),
    // Outer convergence perimeter (10 distributed intelligence nodes)
    ...[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((i) => {
      const a = (i * Math.PI * 2) / 10 + 0.18;
      const rx = 186 + (i % 3) * 26;
      const ry = 122 + ((i + 1) % 3) * 18;
      return {
        id: i + 7,
        x: Math.round((CENTER_X + Math.cos(a) * rx) * 10) / 10,
        y: Math.round((CENTER_Y + Math.sin(a) * ry) * 10) / 10,
        r: i % 3 === 0 ? 2.4 : 1.7,
        tier: "node" as const,
      };
    }),
  ];

  const paths: NexusPath[] = [];
  let pathId = 0;

  // Inner hubs to focal core with gentle S-curve tangents
  for (let i = 1; i <= 6; i++) {
    const hub = nodes[i];
    if (!hub) continue;
    const dx = hub.x - CENTER_X;
    const dy = hub.y - CENTER_Y;
    const cx1 = Math.round((CENTER_X + dx * 0.42 - dy * 0.24) * 10) / 10;
    const cy1 = Math.round((CENTER_Y + dy * 0.42 + dx * 0.24) * 10) / 10;
    const cx2 = Math.round((CENTER_X + dx * 0.72 + dy * 0.14) * 10) / 10;
    const cy2 = Math.round((CENTER_Y + dy * 0.72 - dx * 0.14) * 10) / 10;
    paths.push({
      id: pathId++,
      d: `M ${CENTER_X} ${CENTER_Y} C ${cx1} ${cy1}, ${cx2} ${cy2}, ${hub.x} ${hub.y}`,
      tone: i % 2 === 1 ? "ivory" : "gold",
      width: 1.35,
      opacity: 0.78,
    });

    // Adjacent hub bridge arcs
    const nextHub = nodes[(i % 6) + 1];
    if (nextHub) {
      const mx = Math.round(((hub.x + nextHub.x) * 0.5 + (CENTER_X - (hub.x + nextHub.x) * 0.5) * -0.25) * 10) / 10;
      const my = Math.round(((hub.y + nextHub.y) * 0.5 + (CENTER_Y - (hub.y + nextHub.y) * 0.5) * -0.25) * 10) / 10;
      paths.push({
        id: pathId++,
        d: `M ${hub.x} ${hub.y} Q ${mx} ${my} ${nextHub.x} ${nextHub.y}`,
        tone: "gold",
        width: 0.9,
        opacity: 0.45,
      });
    }
  }

  // Outer perimeter pathways converging organically through hubs
  for (let j = 7; j < nodes.length; j++) {
    const outer = nodes[j];
    const targetHub = nodes[((j - 7) % 6) + 1];
    const siblingOuter = nodes[((j - 7 + 1) % 10) + 7];
    if (!outer || !targetHub) continue;

    const c1x = Math.round((outer.x * 0.65 + CENTER_X * 0.35 + (j % 2 === 0 ? 18 : -18)) * 10) / 10;
    const c1y = Math.round((outer.y * 0.5 + targetHub.y * 0.5) * 10) / 10;
    const c2x = Math.round((targetHub.x * 0.7 + outer.x * 0.3) * 10) / 10;
    const c2y = Math.round((targetHub.y * 0.65 + outer.y * 0.35 + (j % 2 === 0 ? -14 : 14)) * 10) / 10;

    paths.push({
      id: pathId++,
      d: `M ${outer.x} ${outer.y} C ${c1x} ${c1y}, ${c2x} ${c2y}, ${targetHub.x} ${targetHub.y}`,
      tone: j % 3 === 0 ? "gold" : "crimson",
      width: j % 3 === 0 ? 1.05 : 0.85,
      opacity: j % 3 === 0 ? 0.56 : 0.52,
    });

    // Subtle secondary long-sweep peripheral filament
    if (siblingOuter) {
      const qx = Math.round(((outer.x + siblingOuter.x) * 0.52 + (CENTER_X - outer.x) * 0.14) * 10) / 10;
      const qy = Math.round(((outer.y + siblingOuter.y) * 0.52 + (CENTER_Y - outer.y) * 0.14) * 10) / 10;
      paths.push({
        id: pathId++,
        d: `M ${outer.x} ${outer.y} Q ${qx} ${qy} ${siblingOuter.x} ${siblingOuter.y}`,
        tone: "crimson",
        width: 0.7,
        opacity: 0.34,
      });
    }
  }

  return {
    nodes,
    paths,
    orbitalRadii: [
      { rx: 88, ry: 62, opacity: 0.22 },
      { rx: 158, ry: 110, opacity: 0.14 },
      { rx: 228, ry: 154, opacity: 0.08 },
    ],
  };
}

const NEXUS_GEOMETRY = buildDeterministicNexus();

export function IntelligenceNexusArtwork() {
  const containerRef = useRef<HTMLDivElement>(null);
  const [isVisible, setIsVisible] = useState(false);
  const [reducedMotion, setReducedMotion] = useState(false);

  useEffect(() => {
    setReducedMotion(getPrefersReducedMotion());
    const el = containerRef.current;
    if (!el) return;

    const observer = new IntersectionObserver(
      (entries) => {
        const entry = entries[0];
        if (entry) {
          setIsVisible(entry.isIntersecting);
        }
      },
      { rootMargin: "120px 0px", threshold: 0.05 },
    );

    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  const animate = isVisible && !reducedMotion;

  return (
    <div
      ref={containerRef}
      data-testid="intelligence-nexus-artwork"
      data-nexus-active={String(animate)}
      aria-hidden="true"
      className="relative w-full overflow-hidden py-2 select-none"
    >
      {/* Atmospheric soft crimson depth integrated seamlessly into #0D0809 */}
      <div
        className="pointer-events-none absolute inset-0"
        style={{
          background:
            "radial-gradient(ellipse 68% 62% at 50% 50%, rgba(155, 27, 48, 0.22) 0%, rgba(36, 16, 21, 0.12) 48%, rgba(13, 8, 9, 0) 78%)",
        }}
      />

      <svg
        viewBox="0 0 560 390"
        className="relative mx-auto h-auto max-h-[250px] w-full sm:max-h-[300px] lg:max-h-[340px]"
        fill="none"
      >
        <defs>
          <radialGradient id="nexusCoreGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFF5ED" stopOpacity="0.92" />
            <stop offset="32%" stopColor="#F5E6B8" stopOpacity="0.48" />
            <stop offset="68%" stopColor="#9B1B30" stopOpacity="0.16" />
            <stop offset="100%" stopColor="#0D0809" stopOpacity="0" />
          </radialGradient>

          <linearGradient id="nexusIvoryStroke" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#FFF5ED" stopOpacity="0.88" />
            <stop offset="55%" stopColor="#F5E6B8" stopOpacity="0.72" />
            <stop offset="100%" stopColor="#D4AF37" stopOpacity="0.35" />
          </linearGradient>

          <linearGradient id="nexusGoldStroke" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#D4AF37" stopOpacity="0.22" />
            <stop offset="50%" stopColor="#F5E6B8" stopOpacity="0.78" />
            <stop offset="100%" stopColor="#D4AF37" stopOpacity="0.24" />
          </linearGradient>

          <linearGradient id="nexusCrimsonStroke" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#9B1B30" stopOpacity="0.14" />
            <stop offset="50%" stopColor="#D4AF37" stopOpacity="0.54" />
            <stop offset="100%" stopColor="#9B1B30" stopOpacity="0.24" />
          </linearGradient>

          <radialGradient id="nexusEdgeFadeMask" cx="50%" cy="50%" r="52%">
            <stop offset="55%" stopColor="white" stopOpacity="1" />
            <stop offset="88%" stopColor="white" stopOpacity="0.45" />
            <stop offset="100%" stopColor="white" stopOpacity="0" />
          </radialGradient>
          <mask id="nexusSoftBoundary">
            <rect x="0" y="0" width="560" height="390" fill="url(#nexusEdgeFadeMask)" />
          </mask>
        </defs>

        <g mask="url(#nexusSoftBoundary)">
          {/* Central radiant illumination without hard geometry */}
          <circle cx={CENTER_X} cy={CENTER_Y} r="128" fill="url(#nexusCoreGlow)" opacity="0.55" />

          {/* Concentric harmonic guide ellipses */}
          {NEXUS_GEOMETRY.orbitalRadii.map((orb, idx) => (
            <ellipse
              key={idx}
              cx={CENTER_X}
              cy={CENTER_Y}
              rx={orb.rx}
              ry={orb.ry}
              stroke="#D4AF37"
              strokeWidth="0.75"
              strokeDasharray={idx === 1 ? "3 7" : "none"}
              strokeOpacity={orb.opacity}
            />
          ))}

          {/* Converging neural pathways */}
          {NEXUS_GEOMETRY.paths.map((p) => {
            const strokeRef =
              p.tone === "ivory"
                ? "url(#nexusIvoryStroke)"
                : p.tone === "gold"
                  ? "url(#nexusGoldStroke)"
                  : "url(#nexusCrimsonStroke)";
            return (
              <path
                key={p.id}
                d={p.d}
                stroke={strokeRef}
                strokeWidth={p.width}
                strokeLinecap="round"
                opacity={p.opacity}
              />
            );
          })}

          {/* Synaptic nodes across 3 visual tiers */}
          {NEXUS_GEOMETRY.nodes.map((node) => {
            if (node.tier === "core") {
              return (
                <g key={node.id}>
                  <circle
                    cx={node.x}
                    cy={node.y}
                    r={22}
                    fill="#D4AF37"
                    opacity={animate ? undefined : 0.16}
                    style={
                      animate
                        ? { animation: "nexusCorePulse 5.2s ease-in-out infinite" }
                        : undefined
                    }
                  />
                  <circle
                    cx={node.x}
                    cy={node.y}
                    r={10}
                    fill="#F5E6B8"
                    opacity="0.34"
                  />
                  <circle
                    cx={node.x}
                    cy={node.y}
                    r={node.r}
                    fill="#FFF5ED"
                    stroke="#F5E6B8"
                    strokeWidth="1.4"
                  />
                </g>
              );
            }

            if (node.tier === "hub") {
              return (
                <g key={node.id}>
                  <circle
                    cx={node.x}
                    cy={node.y}
                    r={node.r * 3.1}
                    fill="#9B1B30"
                    fillOpacity="0.28"
                  />
                  <circle
                    cx={node.x}
                    cy={node.y}
                    r={node.r}
                    fill="#0D0809"
                    stroke="#F5E6B8"
                    strokeWidth="1.25"
                    style={
                      animate
                        ? {
                            animation: `nexusHubPulse 4.6s ease-in-out ${(node.id * 0.55).toFixed(2)}s infinite`,
                          }
                        : undefined
                    }
                  />
                </g>
              );
            }

            return (
              <g key={node.id}>
                <circle
                  cx={node.x}
                  cy={node.y}
                  r={node.r * 2.3}
                  fill="#D4AF37"
                  fillOpacity="0.14"
                />
                <circle
                  cx={node.x}
                  cy={node.y}
                  r={node.r}
                  fill="#0D0809"
                  stroke="#D4AF37"
                  strokeOpacity="0.72"
                  strokeWidth="1.05"
                />
              </g>
            );
          })}
        </g>
      </svg>
    </div>
  );
}
