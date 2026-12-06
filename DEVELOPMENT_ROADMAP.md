# DATRONIX '27 — Development Roadmap

## Phase 1 — Project Foundation (`COMPLETE`)
- [x] Inspect workspace and approved branding assets
- [x] Create master documentation (`PROJECT_SPEC.md`, `DESIGN_SYSTEM.md`, `DATABASE_SCHEMA.md`, `BUSINESS_RULES.md`, `ANIMATION_SPEC.md`, `AGENTS.md`, `DEVELOPMENT_ROADMAP.md`, `DECISIONS.md`, `README.md`, `.env.example`)
- [x] Initialize Next.js (App Router, strict TypeScript) & Tailwind CSS
- [x] Install compatible core dependencies (Three.js, R3F, Drei, GSAP, Framer Motion, Lenis, Lucide, Supabase SSR)
- [x] Configure Imperial Crimson design system tokens & optimized fonts (Cinzel, Space Grotesk, Inter, JetBrains Mono)
- [x] Configure centralized branding asset loader & placeholder emblem notice
- [x] Build reusable UI primitives & responsive application shell (Floating Nav, Footer, Status Badges, Section Shells)
- [x] Verify typecheck, lint, production build, and live browser preview

## Phase 2 — Cinematic Homepage (`COMPLETE — Superseded visually by Phase 2.2`)
- [x] The Awakening opening sequence + WebGL/reduced-motion fallback + Skip control (Phase 2 initial reactor)
- [x] The Core 3D AI Reactor hero + live IST countdown + GSAP ScrollTrigger gateway transition (Phase 2 initial reactor)
- [x] About Datronix editorial section
- [x] Office Bearers infinite 47-card carousel (1.8s centre hold at 128%, 1.3s transitions, no hover pause, manual pause/play)
- [x] The Timeline & The Network sections on homepage

## Phase 2.2 — Hybrid Cinematic Experience (`GATE A1.1 APPROVED & PEND-010 RESOLVED — READY FOR GATE A2 APPROVAL`)
- [x] **Gate A1 — Full-Bleed Real-Time Desktop Redesign (`APPROVED`):**
  - [x] Local rendering tool audit verified (`Blender 5.3.0`, `FFmpeg 9.1`, `ffprobe`, NVIDIA GeForce RTX 5050 Laptop GPU) & anatomical dataset licensing audit (`cinematic/ASSET_LICENSES.md`)
  - [x] Full-bleed ~90% viewport hero & floating navbar (`clamp()` typography, wordmark, countdown, and CTA buttons) for laptop, desktop, ultrawide, and 4K displays
  - [x] 5-layer screen-wide WebGL neural environment
- [x] **Gate A1.2 — Mobile Immersive Poster Redesign (`BASELINE ACCEPTED`):**
  - [x] Redesigned `< 1024px` portrait hero into a continuous 3-zone cinematic event poster (`30%` upper capsule navbar + split institution/department + `86vw` transparent wordmark + tagline, `40%` central neural stage, `30%` lower date/countdown/CTAs/scroll cue)
  - [x] Overlapping `0–2.0s` mobile reveal choreography with `prefers-reduced-motion` and `100dvh` stability
- [x] **Gate A1.1 Final Visual & Performance Calibration (`APPROVED BY PROJECT OWNER`):**
  - [x] Calibrated desktop lighting (`exposure: 0.96`, `bloom threshold 0.90 / strength 0.25 / radius 0.35`, rich metallic gold filaments, deep crimson shadows, selective ivory-white peaks) & mobile lighting (radial core centroid damping, `1.85` DPR cap inside `1.15M` budget, MSAA `antialias: true`)
  - [x] Refined `14x3` data ribbons, `posterSrc`-ready `NeuralBrainFallback`, `--fluid-ui` 4K/ultrawide scaling, and non-clipping `1024x768` boundary framing
  - [x] Fixed post-render telemetry (`27` desktop / `13` mobile draw calls, triangles/lines/points, `P50`/`P95` ms, and hardware GPU validation on RTX 5050 Vulkan & Intel UHD D3D11 + 4K hysteresis downgrade)
- [x] **PEND-010 Clean-Room Procedural Geometry Replacement (`RESOLVED — AWAITING OWNER APPROVAL TO BEGIN GATE A2`):**
  - [x] Saved Git checkpoint `87b267f` of the approved Gate A1.1 baseline
  - [x] Authored deterministic clean-room mathematical brain generator (`scripts/build-brain-assets.mjs`, seed `27022027`) outputting `neural-brain-procedural-v1.json` (`21,768` vertices, `20,610` primary, `10,352` secondary, `3,360` interior tracts, `5,200` volumetric interior nodes, `480` hubs, `2,352` ribbon particles) and `neural-brain-procedural-shell-v1.json` (`43,520` triangles)
  - [x] Removed FreeSurfer derivatives (`neural-brain-v3.json`, `neural-brain-shell-v1.json`) from deployable assets and cinematic inputs; documented provenance and pre-push git history squash requirement (`ASSET_LICENSES.md`, `DECISIONS.md`)
  - [x] Verified clean Blender 5.3.0 Cycles/OptiX/CUDA import (`1,587` objects, `43,520` faces), RTX 5050 (`165 FPS` 1080p / `148 FPS` 4K), Intel UHD (`36 FPS` 1080p / `83 FPS` emulated mobile / 4K hysteresis `high->balanced`), `typecheck`/`lint`/`build`, regression checks, and `reviews/hybrid-cinematic/licensing-resolution/` evidence (`01`–`07`)
- [ ] **Gate A2 — Offline Blender Look-Dev Stills:** Render `01-offline-desktop-hero.png`, `02-offline-mobile-hero.png`, and `06-offline-vs-realtime-comparison.png` via Blender Cycles 5.3.0 RTX 5050 OptiX using clean-room `neural-brain-procedural-v1.json` (awaiting owner approval to proceed)
- [ ] **Gate B — Cinematic Preview:** Low-resolution 7.5s 5-act preview animation & handoff verification (pending Gate A2 approval)
- [ ] **Gate C — Final Cinematic Integration:** Final WebM/MP4 encoding, HTML5 playback controller, seamless video-to-WebGL handoff, and ScrollTrigger Neural Passage (pending Gate B approval)

## Phase 3 — Events & Trifecta (`PENDING`)
- [ ] The Arena homepage horizontal event carousel
- [ ] `/events` responsive bento-grid discovery page with search & category/eligibility filters
- [ ] `/events/[slug]` dynamic event detail pages
- [ ] Apple-style 3D Trifecta Pass scroll storytelling & front/back tilt card
- [ ] Team-size selector (3/4/5), smart non-overlapping eligible event filtering, and TBA pricing states

## Phase 4 — Backend Foundation (`PENDING`)
- [ ] Supabase PostgreSQL migrations (all normalized tables, constraints, indexes, ID sequence functions, RLS policies)
- [ ] Development-only placeholder seed script
- [ ] Authentication flow & participant profile creation (`DTX-P-XXXX`)
- [ ] Regular team & Trifecta Pass creation/joining workflows (`DTX-RR-XXXX`, `DTX-TP-XXXX`)

## Phase 5 — Registration & Payments (`PENDING`)
- [ ] Google Forms prefill URL builder (Regular & Trifecta forms) with configurable entry IDs
- [ ] Server-side Google Sheets API / Apps Script idempotent sync pipeline
- [ ] Payment verification, allocation, duplicate UPI ref detection & private proof storage
- [ ] Resend transactional email outbox & retry worker

## Phase 6 — Command Centre (`PENDING`)
- [ ] Private participant Command Centre dashboard (`/command-centre`) with RLS & rate-limited lookup
- [ ] Trifecta Pass authorized multi-event view
- [ ] Coordinator round management, draft score entry, hybrid qualification recommendations & override audit
- [ ] Atomic round publishing & Supabase Realtime live dashboard updates

## Phase 7 — Administrative Portals (`PENDING`)
- [ ] Super Admin portal (events, schedules, Trifecta pricing, office bearers, sponsors, settings, staff roles, financials, audit logs)
- [ ] Registration Team portal (verification queue, Google Sheets sync diagnostics, confirmed lists, email status)
- [ ] Event Coordinator portal (scoped to assigned events only)

## Phase 8 — Production Readiness (`PENDING`)
- [ ] Security & RLS penetration audit
- [ ] End-to-end integration, accessibility, responsive, and WebGL fallback testing
- [ ] Performance profiling & Lighthouse optimization
- [ ] Final Vercel deployment checklist & owner sign-off
