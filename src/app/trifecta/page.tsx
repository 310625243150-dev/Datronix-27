import { PortalPlaceholderView } from "@/components/layout/PortalPlaceholderView";

export const metadata = {
  title: "Trifecta Team Pass",
};

export default function TrifectaPage() {
  return (
    <PortalPlaceholderView
      eyebrow="The Trifecta // Phase 3"
      title="Trifecta Metallic Team Pass"
      description="Scroll-driven 3D metallic Team Pass experience supporting 3, 4, or 5-member unified teams across two compatible, non-overlapping events."
      targetPhase="Phase 3"
      status="pending"
      plannedCapabilities={[
        "3D brushed burgundy & gold card with embossed logo",
        "Team sizes: 3, 4, or 5 members (TBA pricing tiers)",
        "Smart compatibility filter (excludes Hack-O-Tank & Webify AI)",
        "1 master Pass ID + 2 event-specific Team IDs",
      ]}
    />
  );
}
