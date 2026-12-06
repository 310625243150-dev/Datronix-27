"use client";

import { useEffect, useState } from "react";
import { SITE_CONFIG } from "@/config/site";
import { cn, getCountdownToSymposium, type CountdownBreakdown } from "@/lib/utils";

const INITIAL_COUNTDOWN: CountdownBreakdown = {
  days: 0,
  hours: 0,
  minutes: 0,
  seconds: 0,
  isPast: false,
};

interface SymposiumCountdownProps {
  compact?: boolean;
}

export function SymposiumCountdown({ compact = false }: SymposiumCountdownProps) {
  const [mounted, setMounted] = useState(false);
  const [countdown, setCountdown] =
    useState<CountdownBreakdown>(INITIAL_COUNTDOWN);

  useEffect(() => {
    setMounted(true);
    const update = () => {
      setCountdown(getCountdownToSymposium(SITE_CONFIG.symposiumDateIso));
    };

    update();
    const timer = window.setInterval(update, 1000);
    return () => window.clearInterval(timer);
  }, []);

  const segments = [
    { label: "Days", value: countdown.days },
    { label: "Hours", value: countdown.hours },
    { label: "Minutes", value: countdown.minutes },
    { label: "Seconds", value: countdown.seconds },
  ];

  return (
    <div
      aria-label="Countdown to DATRONIX '27 on February 12, 2027 IST"
      className={cn(
        "grid w-full grid-cols-4",
        compact
          ? "max-w-[300px] gap-1.5"
          : "max-w-[440px] gap-[clamp(0.38rem,1.8vw,0.75rem)] lg:inline-grid lg:w-auto lg:max-w-none lg:gap-[clamp(0.5rem,calc(0.95*var(--fluid-ui)),1.65rem)]",
      )}
    >
      {segments.map((segment) => (
        <div
          key={segment.label}
          className={cn(
            "burgundy-glass flex min-w-0 flex-col items-center justify-center rounded-sm border border-[#D4AF37]/35 shadow-[0_10px_28px_rgba(0,0,0,0.45)]",
            compact
              ? "px-1 py-1.5"
              : "px-1.5 py-[clamp(0.48rem,1.2dvh,0.8rem)] lg:min-w-[clamp(4.15rem,calc(6.5*var(--fluid-ui)),11.5rem)] lg:px-[clamp(0.6rem,calc(1.35*var(--fluid-ui)),2.4rem)] lg:py-[clamp(0.55rem,calc(1.12*var(--fluid-ui)),1.95rem)]",
          )}
        >
          <span
            className={cn(
              "font-[family-name:var(--font-mono)] font-semibold leading-none tabular-nums text-[#F5E6B8]",
              compact
                ? "text-sm sm:text-base"
                : "text-[clamp(1.18rem,4.5vw,1.65rem)] lg:text-[clamp(1.32rem,calc(2.55*var(--fluid-ui)),4.25rem)]",
            )}
          >
            {mounted ? String(segment.value).padStart(2, "0") : "--"}
          </span>
          <span
            className={cn(
              "font-[family-name:var(--font-mono)] uppercase text-[#FFF5ED]/65",
              compact
                ? "mt-0.5 text-[8px] tracking-[0.1em]"
                : "mt-[clamp(0.22rem,0.5dvh,0.4rem)] text-[clamp(0.54rem,2.1vw,0.68rem)] tracking-[0.14em] lg:mt-[clamp(0.25rem,calc(0.45*var(--fluid-ui)),0.75rem)] lg:text-[clamp(0.58rem,calc(0.68*var(--fluid-ui)),1.18rem)] lg:tracking-[0.2em]",
            )}
          >
            {segment.label}
          </span>
        </div>
      ))}
    </div>
  );
}
