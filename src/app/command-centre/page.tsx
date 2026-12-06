import { PortalPlaceholderView } from "@/components/layout/PortalPlaceholderView";

export const metadata = {
  title: "Command Centre",
};

export default function CommandCentrePage() {
  return (
    <PortalPlaceholderView
      eyebrow="Private Scoreboard // Phase 6"
      title="The Command Centre"
      description="Authorized, team-scoped live scoreboard powered by Supabase Realtime. Draft scores and other teams' rankings are never exposed."
      targetPhase="Phase 6"
      plannedCapabilities={[
        "Authenticated participant & Trifecta Pass scoped access",
        "Rate-limited server-side verification",
        "Atomic round-wise score & qualification publishing",
        "Live Realtime updates & event announcements",
      ]}
    />
  );
}
