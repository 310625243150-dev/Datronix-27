# DATRONIX '27 — Animation & 3D Choreography Specification

## 1. Responsibility Separation
- **GSAP + ScrollTrigger:** Cinematic timelines, scroll-pinned or scroll-scrubbed camera/gateway choreography (`The Core` -> `About Datronix`, `The Trifecta` 3D card storytelling).
- **Three.js / React Three Fiber / Drei:** Real-time 3D AI Reactor, particle fields, metallic PBR materials, and the 3D Trifecta Pass card.
- **Framer Motion:** Component-level hover/press states, navigation pills, modal/drawer reveals, tab switches, and score card transitions.
- **Lenis:** Smooth desktop scroll physics synced with GSAP `ScrollTrigger.update` and `gsap.ticker`.

## 2. Section-by-Section Behaviour

### 1. The Awakening (7.5s Hybrid Opening Choreography — Gate B/C)
- **Act I — The Spark (0.0–1.0s):** Macro obsidian darkness, single luminous golden particle, slow dolly approach.
- **Act II — The Convergence (1.0–2.4s):** Thousands of golden particles along curved streams with orbital camera movement.
- **Act III — The Emergence (2.4–3.8s):** Growing neural connections form a 3D data sphere with travelling signals.
- **Act IV — The Awakening (3.8–5.5s):** Morph into the fibre-optic anatomical neural brain with champagne-gold wave & crimson atmospheric lighting.
- **Act V — The Revelation (5.5–7.5s):** Reposition into matched hero composition (`cinematic/scene-manifest.json`), crossfade (`~0.7s`) into live WebGL, reveal wordmark & staggered HTML elements.
- **Rules:** Pre-rendered Blender/Cycles VP9 WebM + H.264 MP4, explicit **Skip Intro** + `Esc`, `sessionStorage` persistence, `Replay Awakening`, autoplay-rejection/data-saver/anchor-link/reduced-motion safety, no audio.

### 2. The Core & Neural Passage (Gate A Complete / Gate C Scroll Journey)
- **Interactive Hero (Gate A1 / A1.2 / A1.1 Final `APPROVED` + Procedural Brain V2):** 6-layer **Hybrid Neural Intelligence** light entity (`25,608` procedural bilateral vertices generated from seed `27022027`, `14,236` primary `RK2` cortical-contour `N × ∇sulc` filaments including gyral trunks, cerebellar folia, & callosal bridges, `6,064` secondary filaments, `3,420` deep interior optical tracts, `4,800` radial-damped volumetric interior data particles, `460` champagne synaptic hubs, `42` braided multi-strand flowing data ribbons with tiered hierarchy and spatial text-zone attenuation, grazing-angle anti-stacking + dark sulcal channel masking, and an inner `0.84`-scaled `colorWrite: false` watertight `51,200`-triangle depth-only occluder). Uses ACES Filmic `0.96` exposure + selective bloom (`0.90 / 0.25 / 0.35`), mobile MSAA + `1.85` DPR inside the `1.15M` budget, adaptive pixel budgets (`5M` High / `2.5M` Balanced / `1.15M` Mobile), post-render full-pass draw-call + P50/P95 telemetry, hysteresis adaptation, `gl.compile` warmup, `--fluid-ui` 4K/ultrawide scaling, `1024x768` non-clipping boundary framing, compact 2-column mobile landscape layout, and static SVG fallback (`posterSrc`-ready for Gate A2).
- **Neural Passage (Gate C, GSAP ScrollTrigger + Lenis):** `0–15%` hero copy recedes -> `15–35%` camera approaches brain -> `35–60%` travels through illuminated filaments & hubs -> `60–80%` transforms into flowing data streams -> `80–95%` particles disperse -> `95–100%` About Datronix emerges seamlessly (reversible, no mechanical rings, no scroll hijacking).
- **Gate R2 & R2.1 Reference-Driven Offline Cycles Look-Dev (`cinematic/build_gate_r2_lookdev.py` -> `cinematic/build_gate_r2_1_lookdev.py`, `AWAITING OWNER APPROVAL`):** Six separated Cycles collections rendered under Blender 5.3.0 OptiX (`AgX - Medium High Contrast`, `Bloom` + 6-way `Streaks`): (1) Obsidian-burgundy `VolumeAbsorption` + satin-glass cortical volume with gyral-crest amber glow, recessed `#0D0809` sulci, and double-tapered brainstem fade; (2) Three-tier optical fiber hierarchy — A* mesh-geodesic primary pathways + curved corpus-callosum interior arcs, smooth `N × ∇CorticalSulc` secondary bifurcating branches with transparent feather tips, and `2,200` tertiary silk microfibers; (3) `47` tiered synoptic hubs (Hero/Mid/Minor) across all lobes with pinhole Royal Ivory cores, exponential amber haloes, and localized fold bounce lights; (4) `20,272` non-uniform volumetric ember sparkles clustered around primary fibers, hub convergence basins, gyral crests, internal tracts, and brainstem dissipation; (5) Folia-contour cerebellar ribbons and anterolateral helical brainstem tracts; (6) Non-uniform orbital data ribbons with decoupled glowing wave packets and a 5.0s (`120` frames @ `24fps`) animated impulse/staggered-hub/camera preview.
- **Planned Gate R3 Real-Time Compatibility & WebGL Budget Plan (`PENDING GATE R2.1 APPROVAL`):** Rather than shipping raw `628k`-polygon geometry (`0.63M` polys) to browsers, decimate Layer 1 into clean bilateral cerebrum + cerebellum + brainstem GLB meshes (`~25k–35k` tris desktop High / `~14k–18k` tris mobile Low) paired with baked `2048px` (Desktop) / `1024px` (Mobile) tangent-space Normal, `CorticalSulc` Curvature, Thickness, and Ambient Occlusion maps driving a custom obsidian-burgundy Fresnel/subsurface shader; bake/export Primary + Secondary + Cerebellar/Brainstem fibers as batched merged tube/ribbon `BufferGeometry` with custom traveling-impulse GLSL vertex/fragment shaders (avoiding thousands of draw calls); render Tertiary cortical weave via baked tangent flow-map textures; instance the `47` Synaptic Hubs via a single `InstancedMesh` billboard quad draw call with exponential shader halos + staggered pulse phases; drive the `~8,000–16,000` (Adaptive High/Balanced/Mobile) clustered ember particles purely in a GPU vertex-shader simplex/flow pass (`Points` single draw call); apply restrained selective bloom (`threshold ~0.88–0.92`, `mipBlur`); and preserve `5M` High / `2.5M` Balanced / `1.15M` Mobile pixel budgets (`P50 < 16.6ms` desktop / `P95 < 24ms` target, hysteresis tier fallback) without modifying `src/` until explicit Gate R2.1 approval.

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
