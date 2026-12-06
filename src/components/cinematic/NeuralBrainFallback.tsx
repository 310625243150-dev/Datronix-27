import { cn } from "@/lib/utils";

interface NeuralBrainFallbackProps {
  className?: string;
  label?: string;
  /** Optional approved offline Cycles still path populated in Gate A2 */
  posterSrc?: string;
}

const HUB_NODES: readonly [number, number, number][] = [
  [162, 118, 3.2],
  [210, 96, 3.8],
  [264, 116, 3.1],
  [118, 162, 3.0],
  [184, 152, 4.1],
  [242, 150, 3.9],
  [306, 160, 3.0],
  [148, 206, 3.2],
  [210, 198, 4.2],
  [272, 208, 3.2],
  [192, 250, 2.9],
  [248, 248, 3.0],
];

const VOLUMETRIC_SPECKS: readonly [number, number, number][] = [
  [140, 134, 1.3],
  [172, 108, 1.5],
  [200, 128, 1.4],
  [234, 106, 1.5],
  [280, 136, 1.3],
  [104, 180, 1.2],
  [136, 178, 1.6],
  [168, 172, 1.4],
  [216, 174, 1.7],
  [258, 178, 1.5],
  [292, 184, 1.3],
  [166, 226, 1.5],
  [226, 224, 1.6],
  [286, 224, 1.2],
  [318, 146, 1.1],
  [92, 148, 1.1],
  [54, 136, 1.2],
  [364, 142, 1.2],
  [68, 232, 1.1],
  [352, 226, 1.1],
];

/**
 * Refined Hybrid Neural Intelligence static artwork for reduced-motion users
 * and environments without WebGL support. Scales cleanly up to 4K and supports
 * seamless replacement with approved Gate A2 Blender Cycles stills via `posterSrc`.
 */
export function NeuralBrainFallback({
  className,
  label = "Static Architectural Hybrid Neural Intelligence Artwork",
  posterSrc,
}: NeuralBrainFallbackProps) {
  if (posterSrc) {
    return (
      <div
        aria-label={label}
        className={cn(
          "pointer-events-none absolute inset-0 overflow-hidden bg-[#0D0809]",
          className,
        )}
      >
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={posterSrc}
          alt={label}
          className="h-full w-full object-cover object-center"
        />
      </div>
    );
  }

  return (
    <div
      aria-label={label}
      className={cn(
        "pointer-events-none absolute inset-0 flex items-center justify-center overflow-hidden bg-[radial-gradient(ellipse_at_50%_46%,rgba(155,27,48,0.28)_0%,rgba(36,16,21,0.58)_46%,rgba(13,8,9,0.98)_100%)] lg:justify-end lg:bg-[radial-gradient(ellipse_at_70%_50%,rgba(155,27,48,0.28)_0%,rgba(36,16,21,0.52)_42%,rgba(13,8,9,0.98)_86%)] lg:pr-[6%]",
        className,
      )}
    >
      <div className="relative flex h-[clamp(260px,37dvh,390px)] w-[min(86vw,390px)] items-center justify-center lg:h-[clamp(420px,42vw,960px)] lg:w-[clamp(460px,46vw,1060px)]">
        <div className="absolute inset-4 rounded-full bg-[radial-gradient(circle,rgba(155,27,48,0.38)_0%,rgba(212,175,55,0.14)_40%,transparent_72%)] blur-2xl" />
        <svg
          viewBox="0 0 420 360"
          className="h-full w-full"
          fill="none"
          aria-hidden="true"
        >
          <defs>
            <linearGradient id="opticalRibbon" x1="10" y1="90" x2="410" y2="260" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#9B1B30" stopOpacity="0.12" />
              <stop offset="32%" stopColor="#D4AF37" stopOpacity="0.68" />
              <stop offset="55%" stopColor="#F5E6B8" stopOpacity="0.92" />
              <stop offset="80%" stopColor="#D4AF37" stopOpacity="0.56" />
              <stop offset="100%" stopColor="#9B1B30" stopOpacity="0.10" />
            </linearGradient>
            <linearGradient id="opticalFilament" x1="80" y1="60" x2="340" y2="290" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#F5E6B8" stopOpacity="0.95" />
              <stop offset="50%" stopColor="#D4AF37" stopOpacity="0.88" />
              <stop offset="100%" stopColor="#9B1B30" stopOpacity="0.68" />
            </linearGradient>
            <radialGradient id="hubGlow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#FFF5ED" stopOpacity="1" />
              <stop offset="35%" stopColor="#F5E6B8" stopOpacity="0.92" />
              <stop offset="100%" stopColor="#D4AF37" stopOpacity="0" />
            </radialGradient>
          </defs>

          {/* Primary & Secondary Multi-Strand Data Ribbons */}
          <path d="M12 132 C84 98, 126 154, 184 152 C246 150, 294 102, 408 136" stroke="url(#opticalRibbon)" strokeWidth="1.35" />
          <path d="M14 144 C88 110, 128 164, 184 152 C244 140, 292 114, 406 148" stroke="url(#opticalRibbon)" strokeWidth="0.72" strokeOpacity="0.52" />
          <path d="M16 238 C98 258, 148 192, 210 198 C278 204, 326 248, 404 218" stroke="url(#opticalRibbon)" strokeWidth="1.2" />
          <path d="M18 248 C102 266, 152 204, 210 198 C274 192, 322 256, 402 228" stroke="url(#opticalRibbon)" strokeWidth="0.68" strokeOpacity="0.48" />

          {/* Outer Light-Constructed Neural Silhouette Arcs (no solid biological shell) */}
          <path
            d="M208 66 C150 58, 96 86, 80 138 C64 188, 78 232, 114 256 C144 276, 184 274, 208 248 C234 274, 276 276, 308 256 C344 232, 356 188, 340 138 C324 86, 270 58, 212 66"
            stroke="url(#opticalFilament)"
            strokeWidth="1.55"
            strokeDasharray="6 3"
          />

          {/* Cortical & Volumetric Optical Filaments */}
          <path
            d="M118 162 C134 118, 162 104, 184 152 C196 178, 174 202, 148 206 C172 224, 198 228, 210 198 C222 168, 214 128, 210 96 C238 96, 256 112, 264 116 C284 134, 294 152, 306 160 C290 196, 266 218, 248 248 C224 232, 206 232, 192 250"
            stroke="url(#opticalFilament)"
            strokeWidth="1.35"
          />
          <path
            d="M96 142 C136 122, 164 136, 184 152 M118 162 C152 174, 182 170, 210 198 M242 150 C268 134, 294 136, 324 146 M242 150 C266 174, 286 188, 320 196 M162 118 C186 122, 216 122, 242 150 M184 152 C202 142, 224 142, 242 150 M148 206 C174 192, 194 194, 210 198 M210 198 C236 186, 260 192, 272 208"
            stroke="#D4AF37"
            strokeOpacity="0.78"
            strokeWidth="1.0"
          />

          {/* Volumetric Core Data Dots */}
          {VOLUMETRIC_SPECKS.map(([cx, cy, r], idx) => (
            <circle
              key={`v-${idx}`}
              cx={cx}
              cy={cy}
              r={r}
              fill={idx % 4 === 0 ? "#F5E6B8" : "#D4AF37"}
              fillOpacity={0.78}
            />
          ))}

          {/* Champagne-Gold Synaptic Hubs */}
          {HUB_NODES.map(([cx, cy, r], idx) => (
            <g key={`h-${idx}`}>
              <circle cx={cx} cy={cy} r={r * 2.8} fill="url(#hubGlow)" fillOpacity="0.62" />
              <circle cx={cx} cy={cy} r={r * 0.72} fill="#FFF5ED" />
            </g>
          ))}
        </svg>
      </div>
    </div>
  );
}
