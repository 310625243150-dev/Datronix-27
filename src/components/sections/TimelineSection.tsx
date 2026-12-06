"use client";

import { useState } from "react";
import { Clock, MapPin } from "lucide-react";
import { GlassPanel } from "@/components/ui/GlassPanel";
import { SectionHeading } from "@/components/ui/SectionHeading";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { SITE_CONFIG } from "@/config/site";
import { TIMELINE_PLACEHOLDERS } from "@/data/homepage-placeholders";
import { cn } from "@/lib/utils";
import type { TimelineSessionPlaceholder } from "@/types/domain";

type FilterOption = "all" | TimelineSessionPlaceholder["category"];

const FILTER_OPTIONS: { value: FilterOption; label: string }[] = [
  { value: "all", label: "All Windows" },
  { value: "ceremony", label: "Ceremony" },
  { value: "technical", label: "Technical" },
  { value: "non_technical", label: "Non-Technical" },
];

export function TimelineSection() {
  const [filter, setFilter] = useState<FilterOption>("all");

  const filteredSessions =
    filter === "all"
      ? TIMELINE_PLACEHOLDERS
      : TIMELINE_PLACEHOLDERS.filter((session) => session.category === filter);

  return (
    <section
      id="the-timeline"
      aria-labelledby="timeline-heading"
      className="mx-auto max-w-6xl px-5 py-24 sm:px-8"
    >
      <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
        <SectionHeading
          eyebrow="08 // The Timeline"
          title="Symposium Schedule"
          headingId="timeline-heading"
          description={`All event sessions, rounds, and announcements follow Indian Standard Time (IST) for ${SITE_CONFIG.symposiumDateDisplay}. Final timings and venues are configurable placeholders.`}
        />

        <div
          role="tablist"
          aria-label="Filter symposium schedule"
          className="flex flex-wrap gap-2"
        >
          {FILTER_OPTIONS.map((option) => {
            const active = filter === option.value;
            return (
              <button
                key={option.value}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => setFilter(option.value)}
                className={cn(
                  "rounded-sm border px-3.5 py-1.5 font-[family-name:var(--font-space)] text-xs font-medium uppercase tracking-wider transition-colors",
                  active
                    ? "border-[#D4AF37] bg-[#9B1B30]/45 text-[#F5E6B8]"
                    : "border-[#D4AF37]/25 bg-[#241015]/50 text-[#FFF5ED]/70 hover:border-[#D4AF37]/55 hover:text-[#FFF5ED]",
                )}
              >
                {option.label}
              </button>
            );
          })}
        </div>
      </div>

      <div className="relative mt-10 space-y-4 border-l border-[#D4AF37]/25 pl-6 sm:pl-8">
        {filteredSessions.map((session) => (
          <GlassPanel key={session.id} className="relative p-5 sm:p-6">
            <span
              aria-hidden="true"
              className="absolute top-7 -left-[31px] h-2.5 w-2.5 rounded-full border border-[#F5E6B8] bg-[#9B1B30] sm:-left-[39px]"
            />

            <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
              <div className="space-y-1.5">
                <div className="flex flex-wrap items-center gap-2.5">
                  <StatusBadge status={session.status} label="Placeholder TBA" />
                  <span className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.18em] text-[#D4AF37]">
                    {session.category.replace("_", "-")}
                  </span>
                </div>
                <h3 className="font-[family-name:var(--font-space)] text-lg font-semibold text-[#FFF5ED]">
                  {session.title}
                </h3>
                <p className="text-xs leading-relaxed text-[#FFF5ED]/70 sm:text-sm">
                  {session.notes}
                </p>
              </div>

              <div className="flex shrink-0 flex-col gap-1.5 font-[family-name:var(--font-mono)] text-xs text-[#F5E6B8] md:text-right">
                <span className="inline-flex items-center gap-1.5 md:justify-end">
                  <Clock className="h-3.5 w-3.5 text-[#D4AF37]" aria-hidden="true" />
                  <span>{session.timeRangeIst}</span>
                </span>
                <span className="inline-flex items-center gap-1.5 text-[#FFF5ED]/65 md:justify-end">
                  <MapPin className="h-3.5 w-3.5 text-[#D4AF37]" aria-hidden="true" />
                  <span>{session.venue}</span>
                </span>
              </div>
            </div>
          </GlassPanel>
        ))}
      </div>
    </section>
  );
}
