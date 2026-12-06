import { PortalPlaceholderView } from "@/components/layout/PortalPlaceholderView";

export const metadata = {
  title: "Registration Team Portal",
};

export default function RegistrationPortalPage() {
  return (
    <PortalPlaceholderView
      eyebrow="Administrative Architecture // Phase 7"
      title="Registration Team Portal"
      description="Payment verification queue, restricted signed-URL payment proof inspection, idempotent Google Sheets synchronization logs, and confirmation email status."
      targetPhase="Phase 5 & 7"
      plannedCapabilities={[
        "Payment verification & duplicate UPI ref checks",
        "Google Sheets API / Apps Script sync monitoring",
        "Confirmed regular & Trifecta roster export",
        "Resend email outbox delivery & retry tracking",
      ]}
    />
  );
}
