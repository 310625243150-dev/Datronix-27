import { PortalPlaceholderView } from "@/components/layout/PortalPlaceholderView";

export const metadata = {
  title: "Super Admin Portal",
};

export default function AdminPage() {
  return (
    <PortalPlaceholderView
      eyebrow="Administrative Architecture // Phase 7"
      title="Super Admin Portal"
      description="Full authorized governance for events, schedules, capacities, Trifecta pricing tiers, 47 office bearers, sponsors, staff roles, financial summaries, and audit logs."
      targetPhase="Phase 7"
      plannedCapabilities={[
        "Events, schedules & registration toggles",
        "Configurable Trifecta 3/4/5-member pricing",
        "Office bearers & sponsors CMS",
        "Audit logs & coordinator role assignments",
      ]}
    />
  );
}
