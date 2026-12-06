import { ArrowLeft, Layers } from "lucide-react";
import { GlassPanel } from "@/components/ui/GlassPanel";
import { ImperialButton } from "@/components/ui/ImperialButton";
import { StatusBadge } from "@/components/ui/StatusBadge";
import type { FunctionalStatus } from "@/types/domain";

interface PortalPlaceholderViewProps {
  eyebrow: string;
  title: string;
  description: string;
  targetPhase: string;
  status?: FunctionalStatus;
  plannedCapabilities: readonly string[];
}

export function PortalPlaceholderView({
  eyebrow,
  title,
  description,
  targetPhase,
  status = "upcoming",
  plannedCapabilities,
}: PortalPlaceholderViewProps) {
  return (
    <main className="neural-grid-bg min-h-screen px-5 pt-32 pb-20 sm:px-8">
      <div className="mx-auto max-w-4xl space-y-8">
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-3">
            <StatusBadge status={status} label={`Scheduled: ${targetPhase}`} />
            <span className="font-[family-name:var(--font-mono)] text-xs uppercase tracking-[0.22em] text-[#D4AF37]">
              {eyebrow}
            </span>
          </div>

          <h1 className="font-[family-name:var(--font-cinzel)] text-3xl font-semibold tracking-wide text-[#FFF5ED] sm:text-5xl">
            {title}
          </h1>

          <p className="max-w-2xl font-[family-name:var(--font-inter)] text-sm leading-relaxed text-[#FFF5ED]/75 sm:text-base">
            {description}
          </p>
        </div>

        <GlassPanel className="p-6 sm:p-8" highlighted>
          <div className="mb-4 flex items-center gap-2 text-[#F5E6B8]">
            <Layers className="h-4 w-4 text-[#D4AF37]" aria-hidden="true" />
            <h2 className="font-[family-name:var(--font-space)] text-sm font-semibold uppercase tracking-[0.16em]">
              Phase Scope &amp; Guardrails
            </h2>
          </div>

          <ul className="grid gap-3 sm:grid-cols-2">
            {plannedCapabilities.map((item) => (
              <li
                key={item}
                className="flex items-start gap-2.5 rounded-sm border border-[#D4AF37]/15 bg-[#0D0809]/65 px-3.5 py-2.5 font-[family-name:var(--font-inter)] text-xs text-[#FFF5ED]/80 sm:text-sm"
              >
                <span
                  aria-hidden="true"
                  className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#D4AF37]"
                />
                <span>{item}</span>
              </li>
            ))}
          </ul>

          <div className="mt-6 flex flex-wrap gap-3 border-t border-[#D4AF37]/15 pt-5">
            <ImperialButton href="/" variant="secondary" size="sm">
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Return to Homepage</span>
            </ImperialButton>
          </div>
        </GlassPanel>
      </div>
    </main>
  );
}
