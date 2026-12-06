import { ArrowRight, Lock, ShieldCheck } from "lucide-react";
import { CinematicHeroGateway } from "@/components/cinematic/CinematicHeroGateway";
import { AboutDatronixSection } from "@/components/sections/AboutDatronixSection";
import { NetworkSection } from "@/components/sections/NetworkSection";
import { OfficeBearersCarousel } from "@/components/sections/OfficeBearersCarousel";
import { TimelineSection } from "@/components/sections/TimelineSection";
import { GlassPanel } from "@/components/ui/GlassPanel";
import { GoldHairlineDivider } from "@/components/ui/GoldHairlineDivider";
import { ImperialButton } from "@/components/ui/ImperialButton";
import { SectionHeading } from "@/components/ui/SectionHeading";
import { StatusBadge } from "@/components/ui/StatusBadge";

export default function HomePage() {
  return (
    <main className="relative overflow-x-clip bg-[#0D0809] text-[#FFF5ED]">
      {/* 1. The Awakening & 2. The Core (3D AI Reactor Hero + Gateway Transition) */}
      <CinematicHeroGateway />

      <GoldHairlineDivider />

      {/* 3. About Datronix */}
      <AboutDatronixSection />

      <GoldHairlineDivider />

      {/* 4. Office Bearers (47-Card Seamless Center-Focus Carousel) */}
      <OfficeBearersCarousel />

      <GoldHairlineDivider />

      {/* 5. The Arena (Phase 3 Full Discovery Shell) */}
      <section
        id="the-arena"
        aria-labelledby="arena-heading"
        className="mx-auto max-w-6xl px-5 py-24 sm:px-8"
      >
        <div className="flex flex-col justify-between gap-6 md:flex-row md:items-end">
          <SectionHeading
            eyebrow="05 // The Arena"
            title="Technical & Non-Technical Events"
            headingId="arena-heading"
            description="Hybrid event discovery combining a cinematic carousel with a filterable bento-grid directory and dynamic event detail pages. Full event catalog launches in Phase 3."
          />
          <ImperialButton href="/events" variant="secondary" size="sm">
            <span>Open Event Directory</span>
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </ImperialButton>
        </div>
      </section>

      <GoldHairlineDivider />

      {/* 6. The Trifecta (Phase 3 Apple-Style 3D Pass Shell) */}
      <section
        id="the-trifecta"
        aria-labelledby="trifecta-heading"
        className="mx-auto max-w-6xl px-5 py-24 sm:px-8"
      >
        <div className="grid items-center gap-8 lg:grid-cols-12">
          <div className="space-y-4 lg:col-span-7">
            <SectionHeading
              eyebrow="06 // The Trifecta"
              title="The Metallic Team Pass"
              headingId="trifecta-heading"
              description="Exclusively for unified teams of 3, 4, or 5 members across exactly two compatible non-overlapping events (excluding Hack-O-Tank and Webify AI), with food entitlement for every confirmed member."
            />
            <div className="flex flex-wrap items-center gap-3 pt-2">
              <StatusBadge status="pending" label="Pricing To Be Announced" />
              <ImperialButton href="/trifecta" variant="primary" size="sm">
                <span>Explore Trifecta Rules</span>
              </ImperialButton>
            </div>
          </div>

          <GlassPanel className="p-6 lg:col-span-5" highlighted>
            <p className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.2em] text-[#D4AF37]">
              Confirmed Pass Architecture
            </p>
            <ul className="mt-4 space-y-2.5 text-sm text-[#FFF5ED]/80">
              <li>&bull; Team sizes: 3, 4, or 5 members (no individual pass)</li>
              <li>&bull; 1 master Pass ID + 2 event-specific Team IDs</li>
              <li>&bull; Identical team roster across both selected events</li>
              <li>&bull; Team leader pays full team amount</li>
            </ul>
          </GlassPanel>
        </div>
      </section>

      <GoldHairlineDivider />

      {/* 7. The Command Centre (Phase 6 Private Scoreboard Shell) */}
      <section
        id="the-command-centre"
        aria-labelledby="command-centre-heading"
        className="mx-auto max-w-6xl px-5 py-24 sm:px-8"
      >
        <GlassPanel className="p-6 sm:p-10" highlighted>
          <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-center">
            <div className="space-y-3">
              <div className="flex items-center gap-2 font-[family-name:var(--font-mono)] text-xs uppercase tracking-[0.22em] text-[#D4AF37]">
                <Lock className="h-3.5 w-3.5" aria-hidden="true" />
                <span>07 // The Command Centre</span>
              </div>
              <h2
                id="command-centre-heading"
                className="font-[family-name:var(--font-cinzel)] text-2xl font-semibold text-[#FFF5ED] sm:text-3xl"
              >
                Private Authorized Scoreboard
              </h2>
              <p className="max-w-2xl text-sm text-[#FFF5ED]/75">
                Strict team-scoped access for confirmed participants and Trifecta
                passes. Draft scores stay hidden until atomic round publication.
              </p>
            </div>
            <ImperialButton href="/command-centre" variant="primary" size="md">
              <ShieldCheck className="h-4 w-4" aria-hidden="true" />
              <span>Access Command Centre</span>
            </ImperialButton>
          </div>
        </GlassPanel>
      </section>

      <GoldHairlineDivider />

      {/* 8. The Timeline */}
      <TimelineSection />

      <GoldHairlineDivider />

      {/* 9. The Network */}
      <NetworkSection />
    </main>
  );
}
