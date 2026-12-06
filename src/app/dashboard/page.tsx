import { PortalPlaceholderView } from "@/components/layout/PortalPlaceholderView";

export const metadata = {
  title: "Participant Dashboard",
};

export default function DashboardPage() {
  return (
    <PortalPlaceholderView
      eyebrow="Participant Portal // Phase 4"
      title="Account & Team Dashboard"
      description="Manage your unique Participant ID (DTX-P-XXXX), create or join teams, track Trifecta passes, check payment verification status, and view your IST schedule."
      targetPhase="Phase 4"
      plannedCapabilities={[
        "Individual Datronix account & Participant ID",
        "Team creation & Team ID joining workflows",
        "Prefilled Google Forms registration launch",
        "Payment & confirmation status tracking",
      ]}
    />
  );
}
