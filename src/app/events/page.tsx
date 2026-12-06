import { PortalPlaceholderView } from "@/components/layout/PortalPlaceholderView";

export const metadata = {
  title: "Events",
};

export default function EventsPage() {
  return (
    <PortalPlaceholderView
      eyebrow="The Arena // Phase 3"
      title="Event Discovery Directory"
      description="Bento-grid event discovery with technical and non-technical filters, live search, schedule metadata, capacity status, and Trifecta eligibility badges."
      targetPhase="Phase 3"
      plannedCapabilities={[
        "Responsive bento-grid layout",
        "Technical & non-technical category filters",
        "Instant search & Trifecta eligibility filter",
        "Dynamic /events/[slug] pages with rules & round structure",
      ]}
    />
  );
}
