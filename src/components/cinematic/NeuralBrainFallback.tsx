import { cn } from "@/lib/utils";

interface NeuralBrainFallbackProps {
  className?: string;
  label?: string;
  /** Optional explicit single override poster path */
  posterSrc?: string;
  /** Optional desktop poster override (defaults to approved Gate R2.1 hero poster) */
  desktopPosterSrc?: string;
  /** Optional mobile poster override (defaults to approved Gate R2.1 mobile hero poster) */
  mobilePosterSrc?: string;
}

/**
 * Approved Hybrid Neural Intelligence Fallback & Initial Poster
 * Defaults to Gate R2.1 WebP assets and supports Gate B2 initial/final WebP overrides
 * during Awakening cinematic startup and error recovery.
 */
export function NeuralBrainFallback({
  className,
  label = "DATRONIX '27 Hybrid Neural Intelligence",
  posterSrc,
  desktopPosterSrc = "/assets/brain/hero-poster-desktop.webp",
  mobilePosterSrc = "/assets/brain/hero-poster-mobile.webp",
}: NeuralBrainFallbackProps) {
  const deskSrc = posterSrc ?? desktopPosterSrc;
  const mobSrc = posterSrc ?? mobilePosterSrc;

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
        <picture className="block h-full w-full">
          <source media="(min-width: 1024px)" srcSet={deskSrc} />
          <img
            src={mobSrc}
            alt={label}
            className="h-full w-full object-cover object-center lg:object-right"
          />
        </picture>
      )}
    </div>
  );
}
