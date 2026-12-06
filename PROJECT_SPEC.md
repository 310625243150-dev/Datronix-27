# DATRONIX '27 — Project Specification

## 1. Overview
- **Symposium Name:** DATRONIX '27
- **Institution:** Easwari Engineering College
- **Department:** Department of Artificial Intelligence and Data Science
- **Symposium Date:** February 12, 2027
- **Time Zone:** `Asia/Kolkata` (IST, UTC+05:30)
- **Target Audience:** College students, technical enthusiasts, competition participants, faculty, and event organizers.

## 2. Vision & Experience
DATRONIX '27 is a cinematic, Awwwards-caliber digital symposium experience combining scroll-driven storytelling, an interactive Three.js AI reactor, an Apple-style 3D Trifecta team pass showcase, and a real-time private Command Centre scoreboard backed by Supabase and a hybrid Google Forms / Google Sheets registration workflow.

## 3. Technology Stack
- **Framework:** Next.js (App Router) with React & TypeScript (`strict: true`)
- **Styling:** Tailwind CSS (v4) + CSS design tokens
- **3D & WebGL:** Three.js, React Three Fiber (`@react-three/fiber`), Drei (`@react-three/drei`)
- **Animation & Scroll:** GSAP + ScrollTrigger (cinematic sequences & scroll-driven camera/gateway choreography), Framer Motion (component-level interactions & UI transitions), Lenis (smooth scrolling)
- **Backend & Database:** Supabase PostgreSQL, Supabase Auth, Supabase Realtime, Supabase Storage
- **Hybrid Registration & Verification:** Google Forms (2 master forms) + Google Sheets API / Apps Script (server-side sync)
- **Transactional Email:** Resend (via transactional email outbox)
- **Deployment:** Git, GitHub, Vercel-compatible architecture

## 4. Homepage Architecture (Exact Section Order)
1. **The Awakening** — Hybrid pre-rendered 7.5s 5-act *Genesis of Intelligence* opening sequence (Blender/Cycles -> WebM/MP4 in Gate B/C) with matched video-to-WebGL handoff, skip option, reduced-motion/data-saver/mobile fallback, and WebGL safety.
2. **The Core** — Interactive 6-layer light-constructed **Hybrid Neural Intelligence** hero (`neural-brain-procedural-v1.json` v6 clean-room Procedural Brain V2 manifold, inner `0.84`-scaled `colorWrite: false` watertight `51,200`-triangle occluder with `4,800` volumetric interior particles, `14,236` primary cortical-contour + cerebellar + callosal filaments, `6,064` secondary filaments, `3,420` interior optical filaments, `460` champagne hubs, `14` 3-strand data ribbons with spatial text-zone attenuation, grazing-angle anti-stacking & sulcal valley masking, adaptive framebuffer pixel-budget scaling, and post-render draw-call/P50/P95 telemetry) with combined `vw + dvh` large-display scaling (`--fluid-ui`), safe `1024x768` boundary framing, approved transparent `DATRONIX '27` wordmark, live IST countdown, CTAs, and **Neural Passage** readiness (Gate C). Desktop (`>= 1024px`) preserves Gate A1; portrait mobile (`< 1024px`) preserves the Gate A1.2 3-zone Immersive Poster (`~84%` brain width target, height-aware `<620px` clearance); compact mobile landscape (`< 1024px`, `< 540px` height) switches to a dedicated 2-column horizontal layout.
3. **About Datronix** — Editorial introduction to the symposium and the Department of Artificial Intelligence and Data Science (editable placeholders; no fabricated claims).
4. **Office Bearers** — Seamless infinite right-to-left carousel of all 47 department office bearers with 1.8s centre hold at ~128% scale, 1.3s transitions, NO hover pause, and explicit manual pause/play control.
5. **The Arena** — Horizontal homepage event discovery carousel linking to `/events` (bento grid) and `/events/[slug]`.
6. **The Trifecta** — Apple-style scroll-controlled 3D metallic Team Pass experience (3, 4, or 5 members; two compatible non-overlapping events; smart filtering).
7. **The Command Centre** — Private AI Command Centre scoreboard entry and live authorized participant view (NOT a public leaderboard).
8. **The Timeline** — Interactive schedule in `Asia/Kolkata` with filters, multi-round support, and status indicators.
9. **The Network** — Sponsors, department & college info, organizer contacts, social links, FAQs, and footer navigation.

## 5. Multi-Portal & Role Architecture
- **Public & Participant Web App:** `/` (9-section experience), `/events`, `/events/[slug]`, `/trifecta`, `/dashboard`, `/command-centre`, `/auth/*`.
- **Super Admin Portal (`/admin`):** Full control over events, schedules, capacities, Trifecta pricing, participants, teams, passes, office bearers, sponsors, website settings, staff accounts, coordinator assignments, financial summaries, audit logs, and system configuration.
- **Registration Team Portal (`/registration`):** Payment verification queue, proof viewer (restricted signed URLs), Google Sheets sync monitor, error resolution, confirmed rosters, and email outbox status.
- **Event Coordinator Portal (`/coordinator`):** Scoped strictly to assigned events for confirmed rosters, attendance, round management, draft score entry, hybrid qualification approval/override, atomic round publication, announcements, and results export.

## 6. Pending Information (Do Not Fabricate)
All pending items (final Trifecta prices, 47 office bearer profiles/photos, official event catalog, schedules/venues, payment QR/link, Google Forms URLs & entry IDs, Google Sheets & Supabase credentials, Resend sender config, auth/team-joining/mixed-registration policies, sponsors, domain) remain configurable via database settings and environment templates. Real registrations and payments stay disabled until production configuration is verified.
