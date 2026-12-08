# DATRONIX '27 — Animation & 3D Choreography Specification

## 1. Responsibility Separation
- **GSAP + ScrollTrigger:** Cinematic timelines, scroll-pinned or scroll-scrubbed camera/gateway choreography (`The Core` -> `About Datronix`, `The Trifecta` 3D card storytelling).
- **Three.js / React Three Fiber / Drei:** Real-time 3D AI Reactor, particle fields, metallic PBR materials, and the 3D Trifecta Pass card.
- **Framer Motion:** Component-level hover/press states, navigation pills, modal/drawer reveals, tab switches, and score card transitions.
- **Lenis:** Smooth desktop scroll physics synced with GSAP `ScrollTrigger.update` and `gsap.ticker`.

## 2. Section-by-Section Behaviour

### 1. The Awakening (7.5s Hybrid Opening Choreography — Gate C Website Integration Complete)
- **Act I — The Spark (0.0–1.0s):** Macro obsidian darkness, single luminous champagne-gold spark (`Seed 27022027` ambient ember dust), subtle exponential dolly approach (`mean luma 0.08`).
- **Act II — Convergence (1.0–2.4s):** `30` coordinated logarithmic spiral inflow currents & subtle drifting dust motes with rising deep crimson nebula backdrop (replacing straight streaks).
- **Act III — Formation (2.4–3.8s):** Ordered progressive self-construction (`2.40–2.75s` Primary optical trunks -> `2.75–3.05s` Secondary branches + translucent burgundy cortex -> `3.05–3.35s` Tertiary silk microfibers -> `3.35–3.60s` Synaptic hubs & clustered embers -> `3.60–3.85s` Cerebellum + dissolving brainstem filaments).
- **Act IV — Awakening (3.8–5.5s):** Coordinated traveling wave climax (`+42%` emission surge fading smoothly without clipping), radiant champagne-gold pathway pulse, and full-viewport crimson depth.
- **Act V — Revelation & Gate C / C.1 Live Integration (5.5–7.5s):** `CinematicHeroGateway` drives playback-synchronized HTML reveals (`5.50–6.20s` settle, `6.20–6.80s` wordmark + gold sweep, `6.50–7.00s` institution/tagline, `6.80–7.30s` date/countdown, `7.00–7.50s` CTAs/nav) and fades top `<video>` opacity (`1 - w`) via `B_smoothstep` (`6.80–7.50s` or controlled `0.70s` post-end recovery) over the calibrated backdrop, yielding physical alpha-composited optical blend `output = video * (1 - w) + live * w`, with continuous live WebGL resuming at `7.42s` / `ended` to prevent D3D11 GPU/DXVA contention (`reviews/awakening/gate-c/GATE_C_REPORT.md`, `reviews/awakening/gate-c-1/GATE_C_1_REPORT.md`).
- **Gate C / C.1 Runtime Policy, Controls & Pending Gate D Scope:** Loads single content-hashed asset (`awakening-desktop-opt.746d8bc0.mp4` `4.465 MiB` or `awakening-mobile-opt.33ca24db.mp4` `3.504 MiB`, `3.78 KB` initial poster, optional `.webm`/`.m4a` sound fetched only on click), 13-state controller (`src/lib/cinematic/awakening-state.ts`), immediate **Skip intro** (`Esc`), discreet **Replay intro**, `sessionStorage["datronix:awakening:gate-b2:completed"]`, bounded budgets (`2.8s` startup / `1.5s` stall / `1.8s` hold / `12s` cap / `7.42s` WebGL wake), integrated desktop GPU frame-budget scaling (`860K` px / `0.42` bloom scale), zero-flash pre-hydration guard, and reduced-motion/`saveData`/lower-tier/`mobile-landscape`/deep-link bypasses. Gate D ScrollTrigger Neural Passage awaits owner approval.

### 2. The Core & Neural Passage (Gate A Complete / Gate C Scroll Journey)
- **Interactive Hero (Gate A1 / A1.2 / A1.1 Final `APPROVED` + Procedural Brain V2):** 6-layer **Hybrid Neural Intelligence** light entity (`25,608` procedural bilateral vertices generated from seed `27022027`, `14,236` primary `RK2` cortical-contour `N × ∇sulc` filaments including gyral trunks, cerebellar folia, & callosal bridges, `6,064` secondary filaments, `3,420` deep interior optical tracts, `4,800` radial-damped volumetric interior data particles, `460` champagne synaptic hubs, `42` braided multi-strand flowing data ribbons with tiered hierarchy and spatial text-zone attenuation, grazing-angle anti-stacking + dark sulcal channel masking, and an inner `0.84`-scaled `colorWrite: false` watertight `51,200`-triangle depth-only occluder). Uses ACES Filmic `0.96` exposure + selective bloom (`0.90 / 0.25 / 0.35`), mobile MSAA + `1.85` DPR inside the `1.15M` budget, adaptive pixel budgets (`5M` High / `2.5M` Balanced / `1.15M` Mobile), post-render full-pass draw-call + P50/P95 telemetry, hysteresis adaptation, `gl.compile` warmup, `--fluid-ui` 4K/ultrawide scaling, `1024x768` non-clipping boundary framing, compact 2-column mobile landscape layout, and static SVG fallback (`posterSrc`-ready for Gate A2).
- **Neural Passage (Gate C, GSAP ScrollTrigger + Lenis):** `0–15%` hero copy recedes -> `15–35%` camera approaches brain -> `35–60%` travels through illuminated filaments & hubs -> `60–80%` transforms into flowing data streams -> `80–95%` particles disperse -> `95–100%` About Datronix emerges seamlessly (reversible, no mechanical rings, no scroll hijacking).
- **Gate R3 Live Website Integration (`NeuralBrainScene.tsx` & `brainShaders.ts`, `APPROVED ARTISTIC DIRECTION` — restored after abandoning `A1.1 restoration` & `Living Intelligence` redesigns):** Replaced the procedural wireframe brain on `/` directly with the exported Gate R2.1 clean-room anatomical neural asset: 3 Draco-compressed GLB LODs (`brain-high.glb` `28k` tris, `brain-balanced.glb` `21k` tris, `brain-mobile.glb` `15k` tris) sharing equatorial-seam baked `2048px` Normal and `1024px` Curvature/AO/Thickness WebP textures (`flipY = false`), driving an obsidian-burgundy `ShaderMaterial` with NaN-safe math guards (`safePow`, `safeNormalize`, guarded `atan`), double-tapered brainstem fade, and `renderOrder -12` interior depth layering; view-space extruded billboard optical ribbons (`2,373` primary segments, `11,079` secondary segments, `5,596` cerebellar/brainstem segments, `638` orbital stream segments); `13,200` tertiary silk line segments; `47` instanced 6-spoke starburst synaptic hubs; `20,272` clustered micro-particles sliced adaptively to `16k` High / `10.5k` Balanced / `6.5k` Mobile + interior core embers; persistent `EffectComposer` bloom (`0.24 / 0.34 / 0.90`), animated GPU traveling impulses, staggered hub pulses, orbital streams, damped pointer parallax, `webglcontextlost`/`webglcontextrestored` overlay handoff, and responsive `hero-poster-desktop.webp` / `hero-poster-mobile.webp` fallbacks (`5M` / `2.5M` / `1.15M` pixel budgets, `27` draw calls on High, `13` on Balanced/Mobile).
- **Gate R2 & R2.1 Reference-Driven Offline Cycles Master (`cinematic/build_gate_r2_1_lookdev.py`, `APPROVED FOR R3`):** Six separated Cycles collections rendered under Blender 5.3.0 OptiX (`AgX - Medium High Contrast`, `Bloom` + 6-way `Streaks`) feeding the automated `export_gate_r3_webgl.py` pipeline and `gate-r2-1-preview-5s.mp4`.

*(Note: Preserves Phase 2 reactor/gateway architectural history in `DECISIONS.md` and `DEVELOPMENT_ROADMAP.md`.)*

### 4. Office Bearers Carousel (47 Records)
- **Direction:** Seamless infinite horizontal loop moving **right to left**.
- **Focus Curve:** Approaching cards smoothly scale up to **~128%** (`1.28`), increase opacity/brightness, intensify the metallic gold border, and gain a restrained gold spotlight glow in the foreground.
- **Timing:**
  - Transition between highlighted cards: **~1.3s** (`ease-in-out`).
  - Centre hold duration per card: **~1.8s** at `128%` scale.
  - Every one of the 47 office bearers receives equal centre-focus time.
- **Interaction Rules:**
  - **Hovering over the carousel or any card MUST NEVER pause, delay, or interrupt the automatic animation.**
  - Provide an explicit **Pause / Play** accessibility control button.
  - Support touch drag/swipe, responsive card sizing, `prefers-reduced-motion` static accessible grid/stepped mode, zero clipping of `128%` scaled cards (`overflow-y: visible` / generous vertical padding), and zero jump on loop wrap.

### 6. The Trifecta (3D Metallic Pass)
- Scroll-driven reveal: emerges from darkness -> embossed logo & brushed burgundy/gold surface inspection -> benefits & team sizes -> pricing & eligibility -> CTA.
- Supports interactive pointer tilt and smooth front-to-back 180° flip.

## 3. Performance & Cleanup
- All 3D canvases lazy-loaded via `next/dynamic(..., { ssr: false })` with WebGL capability detection and error boundaries.
- Adaptive pixel-budget DPR (`computeAdaptiveDpr`) capping framebuffer fill rate across 1080p–4K and mobile (`maxDpr` `1.6` High / `1.3` Balanced / `1.85` Mobile within `5M / 2.5M / 1.15M` px budgets), plus reduced particle/pathway ratios and post-render telemetry (`?debug=1`).
- Explicit cleanup of GSAP ScrollTriggers (`gsap.context()`), Lenis RAF loops, and Three.js geometries/materials on unmount.
