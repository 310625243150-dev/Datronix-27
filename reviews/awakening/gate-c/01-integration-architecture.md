# DATRONIX '27 — Gate C Integration Architecture Audit (Stage C.0)

## 1. Existing Components Preserved
- **`NeuralBrainScene.tsx` & `brainShaders.ts`:** Approved Gate R3 live WebGL brain geometry, 6-layer shaders, GLSL NaN/atan/pow guards (`safePow`, `safeNormalize`), persistent `SelectiveBloomRig` / `DirectRenderRig`, adaptive pixel-budget quality tiers (`high`, `balanced`, `mobile-high`, `mobile`, `fallback`), context-loss recovery, and telemetry contract (`window.__DATRONIX_PERF__`) are preserved intact.
- **`BrandLogo.tsx`, `SymposiumCountdown.tsx`, `ImperialButton.tsx`, `FloatingNav.tsx`, `LenisProvider.tsx`, `OfficeBearersCarousel.tsx`, and all 9 homepage sections:** Zero visual or business-logic redesigns; existing responsive layout geometry (`1024px` desktop asymmetry, `< 1024px` 3-zone mobile immersive poster, `< 540px` height compact mobile landscape) stays authoritative.

## 2. Existing Components Extended
- **`CinematicHeroGateway.tsx`:** Extended as the single authoritative boundary coordinating Section 1 (`#the-awakening`) and Section 2 (`#the-core`), owning the cinematic state machine, single `<video>` playback layer, HTML reveal timeline, Skip / Replay / Optional Sound controls, and session persistence.
- **`NeuralBrainScene.tsx`:** Minimally extended with:
  1. Post-composer 2-frame readiness verification (invoking `onSceneReady` after `SelectiveBloomRig`/`DirectRenderRig` renders `>= 2` stable frames post `gl.compile`).
  2. Clean telemetry accumulator reset when `isActive` transitions `false -> true` so prewarm/paused intro phases never count as slow render frames in adaptive hysteresis.
  3. Optional `freezePointer` prop during the `0.70s` smoothstep crossfade window (`6.80s–7.50s`) to prevent sudden pointer displacement from breaking camera alignment, followed by smooth `THREE.MathUtils.damp` re-engagement.
- **`NeuralBrainFallback.tsx`:** Extended to accept separate `desktopPosterSrc` / `mobilePosterSrc` overrides so the Gateway displays the lightweight Gate B2 **initial macro-darkness poster** (`3.78 KB`) during initial video load and the calibrated **final Revelation poster** (`195–211 KB`) for WebGL fallback/error states.
- **`FloatingNav.tsx` & `globals.css`:** Coordinated via CSS custom properties (`data-awakening-active` / `--aw-nav-opacity`) defaulting to `1.0` everywhere except during active Awakening playback on `/` (`< 7.00s`), and suppressing premature `.mobile-poster-*` load animations when the `7.5s` cinematic drives the reveal.

## 3. Existing Behavior Replaced / Removed From Runtime
- **`AwakeningOverlay.tsx` (`datronix_awakening_seen` GSAP overlay) & `ReactorScene.tsx`:** Already unused by `/` and left unmounted; superseded completely by Gate B2 integrated `<video>` Awakening inside `CinematicHeroGateway.tsx` so zero competing intro controllers exist.

## 4. New Modular Modules Introduced
- `src/config/cinematic.ts` — Typed Gate B2 runtime asset manifest (content-hashed paths, byte sizes, SHA-256 checksums, timing & loading budgets).
- `src/lib/cinematic/media-policy.ts` — Pure responsive variant selection, viewport CSS framing math, and conservative eligibility checks.
- `src/lib/cinematic/awakening-state.ts` — Deterministic 13-state finite-state machine with explicit transition rules and session-generation isolation.
- `src/lib/cinematic/timeline.ts` — Playback-synchronized `B_smoothstep` crossfade math, late-readiness post-video fade, and deterministic HTML reveal interpolation.
- `src/components/cinematic/AwakeningControls.tsx` — Accessible Skip Intro (`Esc`-scoped), Replay Intro, and explicit Opt-In Sound controls.

## 5. Lifecycle Conflicts & Mitigations
- **React 19 Strict Mode Double Effect Execution:** Every session async timer, media listener, and optional audio instance binds to an incrementing `sessionIdRef` and aborts cleanly in `useEffect` cleanup.
- **Simultaneous GPU Contention During Video Decode:** `NeuralBrainScene` compiles shaders + renders 2 prewarm frames, pauses continuous `frameloop="always"` (`isActive = false`) during early dark/convergence playback (`< 5.6s`), and wakes cleanly before the `6.80s` handoff with hysteresis accumulators reset.
- **Naive Dual-Layer Opacity Dip:** Live WebGL canvas remains mounted at `opacity: 1` behind the top `<video>` overlay; only `<video>` fades (`1 - w`) across `6.80s–7.50s` (`output = video * (1 - w) + live * 1`), guaranteeing zero dark bleed-through over `#0D0809`.
- **Focused Control Removal on Complete/Skip:** If the Skip button holds focus when deactivated, focus moves cleanly to `#hero-primary-cta` via `{ preventScroll: true }`.
- **Balanced / Lower WebGL Tier Mismatch:** Non-bloom `balanced` / `mobile` `DirectRenderRig` tiers (`mean luma 11.9–17.9`) visually mismatch calibrated `35.4–45.6` endpoints and bypass cleanly to the live hero / calibrated final poster per Section 20 & `handoff-manifest-v4.json`.
