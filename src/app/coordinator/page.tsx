import { PortalPlaceholderView } from "@/components/layout/PortalPlaceholderView";

export const metadata = {
  title: "Event Coordinator Portal",
};

export default function CoordinatorPortalPage() {
  return (
    <PortalPlaceholderView
      eyebrow="Administrative Architecture // Phase 7"
      title="Event Coordinator Portal"
      description="Strictly scoped to coordinator-assigned events via database RLS. Supports attendance, draft score entry, hybrid qualification approval/override, and atomic round publishing."
      targetPhase="Phase 6 & 7"
      plannedCapabilities={[
        "Assigned-event-only confirmed team rosters",
        "Private draft score entry & attendance tracking",
        "Hybrid qualification recommendations & override audit",
        "Atomic round publication & event announcements",
      ]}
    />
  );
}
