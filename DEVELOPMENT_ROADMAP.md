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
- [x] **PEND-010 Clean-Room Procedural Geometry & Procedural Brain V2 Visual Correction (`RESOLVED — AWAITING OWNER APPROVAL TO BEGIN GATE A2`):**
  - [x] Saved Git checkpoints `87b267f` (approved Gate A1.1 baseline) and `1ef7cd3` (`PEND-010` clean-room replacement)
  - [x] Rebuilt deterministic clean-room generator (`scripts/build-brain-assets.mjs`, seed `27022027`) for anatomical Procedural Brain V2 (`25,608` vertices, `51,200` triangles, 3D domain-warped Voronoi `F2-F1` + serpentine sulcal folding, continuous `RK2` `N × ∇sulc` gyral-contour Catmull-Rom splines, `order 4` cerebellar folia, `14,236` primary, `6,064` secondary, `3,420` interior tracts, `4,800` volumetric interior nodes, `460` hubs, `2,352` ribbon particles)
  - [x] Calibrated WebGL grazing-edge anti-stacking (`vFacing`), sulcal valley darkness (`vSulc`), and inner `0.84`-scaled `colorWrite: false` depth occluder (`brainShaders.ts`, `NeuralBrainScene.tsx`)
  - [x] Removed FreeSurfer derivatives (`neural-brain-v3.json`, `neural-brain-shell-v1.json`) from deployable assets and documented pre-push git history squash requirement (`ASSET_LICENSES.md`, `DECISIONS.md`)
  - [x] Verified clean Blender 5.3.0 headless import, RTX 5050 Vulkan (`165 FPS` 1080p & 4K), Intel UHD D3D11 (`39 FPS` 1080p / `113 FPS` emulated mobile / 4K hysteresis `13->33 FPS` `high->balanced`), `typecheck`/`lint`/`build`, 11-viewport & carousel/route regression checks, and complete 14-item visual package in `reviews/hybrid-cinematic/procedural-brain-v2/` (`01`–`14`)
- [x] **Reference-Driven Neural Brain Reconstruction — Gate R1 (`COMPLETE — STOPPED FOR OWNER REVIEW`):**
  - [x] Visually analyzed `cinematic/references/neural-brain-target.png` and documented 12 visual dimensions, root-cause failures of `22aa172`, modeling trade-offs, and licensing audit in `cinematic/REFERENCE_ANALYSIS.md`
  - [x] Built clean-room 5-part Blender 5.3.0 anatomical brain reconstructor (`cinematic/build_anatomical_brain.py`, seed `27022027`, `628,522` verts / `628,512` quads) featuring bilateral cerebral hemispheres (`Murray Activation-Inhibition` gyri + Sylvian fissure), ovoid striated cerebellum lobes, and tapered pons/medulla brainstem
  - [x] Rendered and inspected all 6 Gate R1 clay review images (`reviews/reference-driven-brain/01-r1-frontal-clay.png` .. `06-r1-cerebellum-brainstem-closeup.png`)
- [x] **Gate R2 — Reference Appearance Look-Dev (`APPROVED FOR GATE R2.1 REFINEMENT`):**
  - [x] Applied Gate R2 anatomical refinements (`solve_cortical_turing_labyrinth` zero-bias lateral inhibition, asymmetric cerebellar fissures with warped folia, curved pons/medulla brainstem, `CorticalSulc` point attribute) in `cinematic/build_anatomical_brain.py`
  - [x] Built clean-room 6-layer Cycles RTX 5050 OptiX + AgX look-dev pipeline (`cinematic/build_gate_r2_lookdev.py`), calibrated Variants A/B/C (Variant B selected), and delivered all 12 Gate R2 PNGs (`reviews/reference-driven-brain/gate-r2/01`–`12`)
- [x] **Gate R2.1 — Final Reference-Matching Cinematic Refinement (`APPROVED FOR GATE R3`):**
  - [x] Implemented `cinematic/build_gate_r2_1_lookdev.py` over baseline `d8bc760` and delivered all `10` Gate R2.1 stills + `5.0s` OptiX preview animation (`reviews/reference-driven-brain/gate-r2-1/`)
- [x] **Gate R3 — Real-Time Website Integration & Recovery (`APPROVED DIRECTION` — A1.1 restoration & Living Intelligence attempts `ABANDONED`):**
  - [x] Created automated Blender-to-WebGL export pipeline (`cinematic/export_gate_r3_webgl.py`) producing 3 Draco GLB LODs (`brain-high.glb` `28k` tris, `brain-balanced.glb` `21k` tris, `brain-mobile.glb` `15k` tris), shared baked WebP maps (`normal` 2048px, `curvature` / `ao` / `thickness` 1024px), zero-copy `neural-network-r3.bin` (`1,934,560` B), self-hosted `public/draco/` WASM decoder, and responsive `hero-poster-desktop.webp` / `hero-poster-mobile.webp` fallbacks
  - [x] Reconstructed all 6 Gate R2.1 layers in `NeuralBrainScene.tsx`, `brainShaders.ts`, `NeuralBrainFallback.tsx`, `CinematicHeroGateway.tsx`, and `quality-tiers.ts` with obsidian-burgundy cortical shading, billboarded optical ribbons, 47 instanced starburst hubs, clustered GPU ember dust, helical brainstem & cerebellar ribbons, orbital streams, damped pointer parallax, and WebGL context-loss recovery on root `/`
  - [x] Recovered clean Gate R3 baseline (`ff5932c`) after abandoning subsequent `A1.1 restoration` (`db6c57e`) and `Living Intelligence` redesign attempts (preserved on branch `backup/pre-recovery-state`), fixed the Intel UHD D3D11 WebGL black-rectangle flickering defect (`safePow` / `atan(0,0)` / `safeNormalize` NaN guards against `UnrealBloomPass` mip propagation + persistent `EffectComposer` resize sync + `webglcontextrestored` handoff), and verified `125s+` continuous rendering on NVIDIA RTX 5050 & Intel UHD in `reviews/blender-hero-recovery/`
  - [x] Expanded full-viewport desktop/ultrawide environment (batched Catmull-Rom streams, midground GPU intelligence pulses, evolving crimson nebulae, parallax bokeh) and achieved desktop-matching mobile visual/layout parity (`mobile-high` half-res bloom tier, analytical ribbon feathering, unified champagne-gold grading, balanced `320×568`–`430×932` mobile gap) verified in `reviews/hero-environment-mobile-parity/`
- [ ] **Gate A2 — Offline Blender Look-Dev Stills:** Render `01-offline-desktop-hero.png`, `02-offline-mobile-hero.png`, and `06-offline-vs-realtime-comparison.png` via Blender Cycles 5.3.0 RTX 5050 OptiX (queued behind Gate R1/R2 visual approval)
- [x] **Gate B1 — The Awakening Cinematic Previsualization (`COMPLETE`):**
  - [x] Built non-destructive 5-act (`7.5s` / `180` frames @ `24fps`) Blender 5.3.0 OptiX previsualization pipeline (`cinematic/build_awakening_gate_b1.py`, `build_gate_b1_deliverables.py`) from `anatomical_brain_r2_1_lookdev.blend`
  - [x] Rendered full 180-frame Desktop (`960×540` -> `4.489 MiB` H.264 MP4) and native Mobile (`540×960` -> `4.605 MiB` H.264 MP4) sequences, 6 act keyframes, 12-panel storyboards, 3-panel Blender-vs-WebGL handoff comparisons against `02a1fc8`, 3D camera choreography diagram, clean-room sound design cue sheet + optional `48 kHz` WAV preview (`awakening-preview-audio.wav`), and `handoff-manifest.json` + `render-performance.json` in `reviews/awakening/gate-b1/`
- [x] **Gate B1.1 — Cinematic Refinement & Seamless Blender-to-WebGL Handoff (`COMPLETE ON feature/awakening-cinematic`):**
  - [x] Executed Stage 1 isolated brain-only segmentation & 13-landmark audit (`IoU 0.9979` Desktop / `0.9971` Mobile, `0.005 px` RMS, confirming camera placement exact) in `cinematic/stage1_alignment_diagnostics.py`
  - [x] Refined champagne-gold filaments, translucent ruby-burgundy cortical core, double-ended brainstem dissolve, and `02a1fc8`-matched 3-segment `CatmullRomCurve3` ambient streams + dependency tracking (`cinematic/build_awakening_gate_b1_1.py`)
  - [x] Validated Act II–IV motion tests (`13`–`15`), Variant B smoothstep linear-light crossfade simulations (`18`–`19`), full 180-frame v2 previews (`20`–`21` in `930s` Desktop / `1169s` Mobile), and complete 24-item review package in `reviews/awakening/gate-b1-1/`
- [x] **Gate B1.2 — Final Photometric Calibration & Production Quality Validation (`COMPLETE ON feature/awakening-cinematic`):**
  - [x] Diagnosed Gate B1.1 crossfade darkening (`capture_stage4_burst.py` `16x` clock tripped hysteresis downgrade disabling `SelectiveBloomRig`, dropping `35.05 -> 11.24` Desktop & `47.85 -> 17.93` Mobile, plus Blender Act V exposure/world deficit) & naive dual-layer opacity dip (`-24.8%`) in `01-photometric-root-cause-analysis.md`
  - [x] Calibrated `1920×1080` Desktop (`F225 mean = 36.20` vs `35.05` WebGL, `RMS = 47.20` vs `46.18`) and `1080×1920` Mobile (`F225 mean = 47.20` vs `47.85` WebGL, `RMS = 52.42` vs `53.46`) @ `30 FPS` (`225f`), verified `64 samples / 0.02 / OpenImageDenoise / Blackman-Harris 1.25 / tapered shutter 0.30->0.03` (`11`–`16`), and validated BT.709 TV-range H.264 (`CRF 18`, `93.97 VMAF`) + VP9 (`CRF 22`, `96.16 VMAF`) Chromium `<video>` parity (`17`–`19`)
  - [x] Rendered final 2s (`f166–f225` @ `30 FPS`, `21.38s/f` Desktop / `21.55s/f` Mobile -> `20`–`23`) and verified zero-dip Full-HD crossfade continuity (`24`–`25`, `maxStepDelta = 0.57` Desktop / `0.311` Mobile) in `reviews/awakening/gate-b1-2/`
- [x] **Gate B2 — Final Cinematic Production & Delivery Optimization (`COMPLETE ON feature/awakening-cinematic — APPROVED BY OWNER`):**
  - [x] Reused all `60+60` verified `F166–F225` Gate B1.2 frames (`02-frame-reuse-validation.json`, seamless `F165->F166` boundary) and rendered remaining `165+165` `F001–F165` masters (`39.25m` Desktop `14.27s/f` / `44.38m` Mobile `16.14s/f`, `0` anomalies across `450` frames in `frame-integrity-manifest.json`) via `cinematic/scripts/render_awakening_gate_b2.py`
  - [x] Benchmarked `29` H.264/VP9/AV1 candidates into `8` silent BT.709 delivery videos (`4.465–4.495 MiB` Desktop opt, `3.504–3.692 MiB` Mobile opt, `8.069–10.072 MiB` HQ), `4` WebP posters (`3.69 KiB` initial / `195–211 KiB` final), and `2` optional WAV/Opus audio assets (`production-delivery-manifest.json`, `cinematic/.renders/awakening/gate-b2/delivery/`)
  - [x] Verified Chromium `<video>` playback (`0` drops), simulated `2–25 Mbps` CDP throttling, `9`-viewport responsive framing, and final crossfade parity (`maxFrameLumaStep = 0.53` Desktop / `0.52` Mobile, `handoff-manifest-v4.json`, `GATE_B2_REPORT.md`) in `reviews/awakening/gate-b2/`
- [x] **Gate C — Seamless Cinematic Website Integration (`COMPLETE ON feature/awakening-cinematic — AWAITING OWNER GATE D AUTHORIZATION`):**
  - [x] Imported `8` content-hashed Gate B2 assets (`8.56 MiB` total) into `public/assets/cinematic/`, configured immutable hashed caching in `next.config.ts`, and defined `AWAKENING_CINEMATIC_MANIFEST` in `src/config/cinematic.ts`
  - [x] Implemented deterministic 13-state controller (`src/lib/cinematic/awakening-state.ts`), responsive framing/eligibility policy (`media-policy.ts`), `B_smoothstep` crossfade/HTML reveal math (`timeline.ts`), `AwakeningControls.tsx`, WebGL 2-frame readiness & prewarm pause hooks (`NeuralBrainScene.tsx`), `<picture>` fallback (`NeuralBrainFallback.tsx`), and `CinematicHeroGateway.tsx`
  - [x] Verified unit tests (`9/9`), `10` viewports, Firefox & WebKit, `2–25 Mbps` CDP throttling, failure recovery, `120s` RTX 5050 stability (`164.0 FPS`), 47-card carousel & all `8` routes in `reviews/awakening/gate-c/GATE_C_REPORT.md` (physical mobile device checks pending owner test)
- [x] **Gate C.1 — Desktop Runtime Stability & Cinematic Performance Recovery (`COMPLETE ON feature/awakening-cinematic`):**
  - [x] Reproduced desktop `3.09s–4.05s` freeze and `6.1s` decode stall on default Windows Chrome, Edge, and Chromium ANGLE D3D11 (`Intel(R) UHD Graphics`), isolated D3D11 `DXGISwapChainImageBacking::Present` GPU queue contention against baseline `02a1fc8` & causal ablations (`01-desktop-reproduction-report.md`, `02-root-cause-analysis.md`)
  - [x] Deferred continuous WebGL wake to `7.42s` with calibrated `finalPoster` handoff bridge, stabilized per-session video listeners, yielded initial playback cleanly for Act 1 shader warmup, added integrated desktop GPU adaptive pixel/bloom/blur scaling (`~54–55 FPS` Intel UHD / `165 FPS` RTX 5050), eliminated initial pre-hydration flash, and verified `180s` desktop (`Intel` & `RTX 5050`), `120s` mobile (`58 FPS`), 5 fresh reloads, 5 skip/replay cycles, WebGL context recovery, and 8 routes (`reviews/awakening/gate-c-1/GATE_C_1_REPORT.md`)
- [x] **Gate C.2 — Mobile Cinematic Startup Reliability & First-Paint Recovery (`APPROVED — 10/10 OWNER PHYSICAL ACCEPTANCE TESTS PASSED AT e670f62`):**
  - [x] Reproduced `880a822` & `b206d07` frozen static completed-hero startup before delayed cinematic playback over throttled mobile links (`1,959.4 -> 3,316.1 ms` frozen exposure at `2 Mbps`) and isolated SSR `finalPoster` emission, external-CSS-dependent hiding, unconditional `1500 ms` shield expiry, `950 ms` mobile WebGL warmup hold, and `playing`-based dismissal (`01-mobile-startup-reproduction-report.md`, `02-root-cause-analysis.md`)
  - [x] Added critical inline pre-paint startup shield CSS (`4200 ms` unhydrated-only failsafe), removed `finalPoster` from initial SSR HTML, unlocked immediate mobile `<video>` playback while deferring mobile `<NeuralBrainScene>` mount (`>= 1.2s` / buffered / skip), gated shield dismissal on `requestVideoFrameCallback`, hardened terminal-state late-event immunity, expanded unit tests (`12/12`), and verified mobile + desktop regression (`e670f62`, owner physical iOS/Android acceptance tests passed)
- [~] **Gate D — Neural Passage Scroll Choreography (`EXPLICITLY SKIPPED BY PROJECT OWNER`):** Reversible scroll-driven camera traversal intentionally omitted in favor of natural scrolling directly into Phase 2.3

## Phase 2.3 — Homepage Expansion (Revised Gates)
- [x] **Gate E1 — Identity & Leadership (`COMPLETE AT 7a5cb9f — REFINED IN GATE E1.1`):**
  - [x] Centralized `ABOUT_DATRONIX_CONTENT` & hide-when-unconfirmed `AboutStatisticConfig` (`src/data/about-datronix.ts`) + refined wide asymmetric editorial layout & natural obsidian-crimson hero transition (`AboutDatronixSection.tsx`) over frozen hero `e670f62`
  - [x] Upgraded `OfficeBearersCarousel.tsx` & `src/data/office-bearers.ts` with configurable title `"The Minds Behind Datronix"`, 47 typed placeholder records (`id`, `name`, `designation`, `portrait`, `displayOrder`), `IntersectionObserver` viewport deferral, proximity-scoped lazy `<Image>` mounting (`0` portrait requests during hero startup), compositor-friendly opacity/transform spotlight (`1.28x`, `1.8s` hold, `1.3s` transition, no hover pause), `>=44px` controls, swipe/keyboard/reduced-motion accessibility, and portrait guide (`14-office-bearer-data-guide.md`)
  - [x] Verified `17/17` unit tests, `typecheck`, `lint`, `build`, 10 viewports, 8 routes, carousel telemetry, mobile startup regression, desktop GPU regression (`Intel` & `RTX 5050 Vulkan`), and full visual/video evidence in `reviews/homepage/gate-e1/GATE_E1_REPORT.md`
- [x] **Gate E1.1 — Editorial Refinement, Neighbor Visibility & Navigation Stacking Recovery (`COMPLETE — AWAITING OWNER VISUAL & PHYSICAL DEVICE SIGN-OFF`):**
  - [x] Diagnosed and fixed the confirmed desktop navigation stacking conflict (`FloatingNav` `z-50 -> z-[100]`, `#office-bearers isolate z-10`, bounded local card `zIndex <= 35`), verified by `elementFromPoint()` hit-testing across all `10` viewports, all carousel states, and open mobile drawer (`27-navigation-stacking-validation.json`, `24`/`25` comparisons, `26-navigation-stacking-validation.mp4`)
  - [x] Replaced sparse node diagram with deterministic `10.7 KB` inline SVG `IntelligenceNexusArtwork`, removed internal/developer terminology in favor of concise visitor-facing prose (`22-public-content-review.md`), refined mobile About top padding (`pt-14 pb-16`, `scroll-mt-20`), replaced `145.7S CYCLE` with `47 STUDENT LEADERS`, switched card designations to Inter, calibrated neighbor opacity hierarchy (`1.00 / 0.72 / 0.44 / 0.20`), and tuned portrait mobile card dimensions (`71.9% x 54.7%` on `390x844`)
  - [x] Proven `07-full-page-mobile.png` repeated hero was a Chromium `16,384 px` `full_page=True` texture clamp artifact (`heroCount === 1`, clean footer at bottom in `21-mobile-capture-investigation.md`), and verified `18/18` unit tests, `typecheck`, `lint`, `build`, 10 viewports, 8 routes, mobile startup parity, and `180s` `Intel D3D11` & `RTX 5050 Vulkan` scroll-lifecycle stability (`reviews/homepage/gate-e1-1/GATE_E1_1_REPORT.md`)
- [ ] **Gate E2 — Events and Trifecta Pass (`PENDING OWNER GATE E1.1 APPROVAL`)**
- [ ] **Gate E3 — Command Centre and Information (`PENDING`)**
- [ ] **Gate E4 — Homepage Finalization (`PENDING`)**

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
