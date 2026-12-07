import { cn } from "@/lib/utils";

interface NeuralBrainFallbackProps {
  className?: string;
  label?: string;
  /** Optional explicit override poster path */
  posterSrc?: string;
}

/**
 * Approved Gate R2.1 Hybrid Neural Intelligence Fallback & Initial Poster
 * Uses high-efficiency WebP captures derived directly from the approved Gate R2.1
 * desktop (1920x1080) and mobile (1080x1920) Cycles masters so loading,
 * reduced-motion, WebGL-unavailable, and context-loss states never flash
 * obsolete wireframe geometry.
 */
export function NeuralBrainFallback({
  className,
  label = "DATRONIX '27 Hybrid Neural Intelligence",
  posterSrc,
}: NeuralBrainFallbackProps) {
  return (
    <div
      aria-label={label}
      data-testid="neural-brain-fallback"
      className={cn(
        "pointer-events-none absolute inset-0 overflow-hidden bg-[#0D0809]",
        className,
      )}
    >
      {posterSrc ? (
        <>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={posterSrc}
            alt={label}
            className="h-full w-full object-cover object-center"
          />
        </>
      ) : (
        <>
          {/* Desktop & Tablet Landscape Approved Gate R2.1 Composition */}
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/assets/brain/hero-poster-desktop.webp"
            alt={label}
            className="hidden h-full w-full object-cover object-right lg:block"
          />
          {/* Mobile Portrait Immersive Poster Approved Gate R2.1 Composition */}
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/assets/brain/hero-poster-mobile.webp"
            alt={label}
            className="block h-full w-full object-cover object-center lg:hidden"
          />
        </>
      )}
    </div>
  );
}
