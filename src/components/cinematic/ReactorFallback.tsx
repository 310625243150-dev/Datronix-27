import { cn } from "@/lib/utils";

interface ReactorFallbackProps {
  className?: string;
  label?: string;
}

/**
 * Lightweight, zero-WebGL architectural fallback for mobile low-power devices,
 * prefers-reduced-motion users, or environments without WebGL support.
 */
export function ReactorFallback({
  className,
  label = "Static Architectural Reactor Fallback",
}: ReactorFallbackProps) {
  return (
    <div
      aria-label={label}
      className={cn(
        "pointer-events-none absolute inset-0 flex items-center justify-center overflow-hidden",
        className,
      )}
    >
      <div className="relative flex h-[460px] w-[460px] items-center justify-center sm:h-[580px] sm:w-[580px]">
        <div className="absolute inset-0 rounded-full bg-[radial-gradient(circle,rgba(155,27,48,0.28)_0%,rgba(212,175,55,0.08)_38%,transparent_70%)]" />
        <svg
          viewBox="0 0 400 400"
          className="h-full w-full opacity-80"
          fill="none"
          aria-hidden="true"
        >
          <defs>
            <radialGradient id="fallbackCore" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#F5E6B8" stopOpacity="0.85" />
              <stop offset="28%" stopColor="#9B1B30" stopOpacity="0.65" />
              <stop offset="70%" stopColor="#241015" stopOpacity="0.2" />
              <stop offset="100%" stopColor="#0D0809" stopOpacity="0" />
            </radialGradient>
            <linearGradient id="fallbackGold" x1="0" y1="0" x2="400" y2="400">
              <stop offset="0%" stopColor="#F5E6B8" stopOpacity="0.7" />
              <stop offset="50%" stopColor="#D4AF37" stopOpacity="0.45" />
              <stop offset="100%" stopColor="#9B1B30" stopOpacity="0.35" />
            </linearGradient>
          </defs>
          <circle cx="200" cy="200" r="180" stroke="url(#fallbackGold)" strokeWidth="0.8" strokeDasharray="18 8 4 8" />
          <circle cx="200" cy="200" r="146" stroke="#D4AF37" strokeOpacity="0.35" strokeWidth="1.2" />
          <circle cx="200" cy="200" r="112" stroke="#D4AF37" strokeOpacity="0.25" strokeWidth="0.9" strokeDasharray="6 6" />
          <circle cx="200" cy="200" r="76" stroke="#9B1B30" strokeOpacity="0.6" strokeWidth="1.5" />
          <circle cx="200" cy="200" r="64" fill="url(#fallbackCore)" />
        </svg>
      </div>
    </div>
  );
}
