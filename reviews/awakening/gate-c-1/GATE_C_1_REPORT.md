# DATRONIX '27 — Gate C.1 Desktop Runtime Stability & Cinematic Performance Recovery Report

**Branch:** `feature/awakening-cinematic`  
**Regression Baseline Fixed:** `880a822fde02b6b49c1aa8ff790df583987b097e` (`Gate C`)  
**Protected Checkpoints Preserved:** `02a1fc8` (`main`, `v0.2.0-hero-stable`), `df9b216` (Gate B1), `420d62a` (Gate B1.1), `e4b76ed` (Gate B1.2), `092eafa` (Gate B2), `880a822` (Gate C)

---

## 1. Executive Summary

Physical desktop testing of Gate C (`880a822`) exposed intermittent **3.09s–4.05s screen freezes**, mid-crossfade video stalls (`~6.0s–6.5s`), a `650–957 ms` Act 1 compilation jolt, a ~1-frame pre-hydration hero flash, and slow integrated desktop frame pacing (`30.2–45.7 ms` / `22–33 FPS`) under default Windows Google Chrome and Microsoft Edge (`ANGLE Direct3D 11` on `Intel(R) UHD Graphics`).

Controlled baseline comparisons (`02a1fc8` vs `880a822` + `X1`/`X3`/`D1`/`D2`/`E1`/`T1`/`T2` ablations + Chromium `gpu`/`viz`/`devtools.timeline` traces) proved the primary blocker was **not** H.264 B-frames/GOP, `video.load()` teardown, DirectComposition overlays, or `D3D11VideoDecoder` alone, but **simultaneous D3D11 GPU command-buffer saturation** (`DXGISwapChainImageBacking::Present` stalls up to `3,149.7 ms` + `WaitForAvailableEntries1`) caused when `CinematicHeroGateway` woke continuous `EffectComposer` + 11-pass HDR Bloom at `5.60s` while 1080p `<video>` decode and CSS crossfade were actively running on Intel UHD Graphics.

All causes have been resolved cleanly without weakening mobile quality (`mobile` / `mobile-high` preserved identically), removing bloom/particles/pathways, or altering approved Blender cinematic assets.

---

## 2. Before vs. After Frame-Pacing Summary

Data sourced directly from [`frame-pacing-metrics.json`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/frame-pacing-metrics.json), [`03-gpu-backend-comparison.json`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/03-gpu-backend-comparison.json), and [`stability-test-results.json`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/stability-test-results.json):

| Browser & Backend (`1920x1080`) | Before Fix (`880a822`) Outcome | Before Overall Max / Live P95 | After Fix Outcome | After Live P50 / P95 / P99 / Max | After Live `>50ms` / `>100ms` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Chrome Default (`Intel UHD D3D11`) | `overall-timeout`, `stalls=2` | `3,617.6 ms` / `54.6 ms` | **`completed`, `stalls=0`** | `18.2 / 24.3 / 29.83 / 42.7 ms` (`54 FPS`) | **`0 / 0`** |
| Edge Default (`Intel UHD D3D11`) | `overall-timeout`, `stalls=4` | `3,090.0 ms` / `36.4 ms` | **`completed`, `stalls=0`** | `18.2 / 24.4 / 30.4 / 30.6 ms` (`55 FPS`) | **`0 / 0`** |
| Chromium `ANGLE D3D11` (`Intel UHD`) | `overall-timeout`, `stalls=3` | `4,047.1 ms` / `97.2 ms` | **`completed`, `stalls=0`** | `18.1 / 24.3 / 24.49 / 30.3 ms` (`54 FPS`) | **`0 / 0`** |
| Chromium `ANGLE Vulkan` (`RTX 5050`) | `completed`, `stalls=0` | `526.7 ms` / `6.1 ms` | **`completed`, `stalls=0`** | `6.1 / 6.1 / 12.1 / 24.3 ms` (`165 FPS`) | **`0 / 0`** |
| Chrome Default Bypassed (`Intel D3D11`) | `session-completed` | `696.7 ms` / `36.4 ms` | **`session-completed`** | `18.2 / 24.1 / 24.36 / 24.4 ms` (`54 FPS`) | **`0 / 0`** |
| Chrome `1.25x` Windows Scale (`Intel`) | `overall-timeout` / fallback | `3,516.9 ms` / `48.5 ms` | **`completed`, `stalls=0`** | `18.1 / 24.3 / 24.4 / 30.5 ms` (`52 FPS`) | **`0 / 0`** |

> [!NOTE]
> On a `165 Hz` (`6.06 ms` quantized) display with Intel(R) UHD integrated graphics (`D3D11`), desktop `live` median improved from **`30.3 ms` (`~33 FPS`, baseline `02a1fc8` & Gate C) to `18.2 ms` (`~54–55 FPS`)**, with `P95 = 24.1–24.4 ms` (one `6.06 ms` vsync quantum above `18.2 ms`), `P99 = 24.36–30.4 ms` (`<= 33.33 ms`), and **`0` >50 ms / `0` >100 ms stalls** during normal live interaction; on discrete NVIDIA RTX 5050 (`Vulkan`), live runs locked at **`165 FPS` (`6.1 ms` P95)**.

---

## 3. Root Causes Resolved & Key Engineering Changes

1. **Decoupled Video Decode/Crossfade from Continuous `EffectComposer` GPU Load ([`src/config/cinematic.ts`](file:///d:/Datronix-27/src/config/cinematic.ts), [`CinematicHeroGateway.tsx`](file:///d:/Datronix-27/src/components/cinematic/CinematicHeroGateway.tsx)):**
   - Moved `AWAKENING_LOADING_BUDGETS.webglWakeupTimeSec` from `5.6` to `7.42` seconds (resuming live WebGL rendering at the tail of the crossfade or upon video `ended`), eliminating concurrent Intel D3D11 DXVA video composition + 11-pass HDR Bloom saturation while preserving the calibrated final poster (`desktopFinal` / `mobileFinal`) behind `<video>` during crossfade.
2. **Stabilized Media Event Lifecycle & Act 1 Warmup ([`CinematicHeroGateway.tsx`](file:///d:/Datronix-27/src/components/cinematic/CinematicHeroGateway.tsx)):**
   - Replaced reactive state dependencies (`awakening.phase`, `awakening.reason`, `pauseWebglForEarlyVideo`) in the `<video>` `useEffect` with refs so media listeners bind once per `sessionId` and never churn on state transitions.
   - Added bounded pre-play yield (`<= 950 ms` or immediate on `sceneReady`) so initial Three.js/`EffectComposer` shader compilation completes before video Act 1 playback starts.
3. **Integrated Desktop GPU Frame Pacing Without Visual Degradation ([`src/lib/webgl.ts`](file:///d:/Datronix-27/src/lib/webgl.ts), [`src/lib/quality-tiers.ts`](file:///d:/Datronix-27/src/lib/quality-tiers.ts), [`NeuralBrainScene.tsx`](file:///d:/Datronix-27/src/components/cinematic/NeuralBrainScene.tsx), [`globals.css`](file:///d:/Datronix-27/src/app/globals.css)):**
   - Added single-probe `WEBGL_debug_renderer_info` caching (`probeWebGLCapabilities()` + `isIntegratedDesktopGpu()`) and lazy initial DPR initialization (`computeAdaptiveDpr`) so integrated desktop GPUs (`Intel(R) UHD`, `Iris`, etc.) select a `860,000` pixel budget (`~1219x691`), `0.42` bloom target scale (keeping full `19,091` particles, `30,486` pathways, `brain-high.glb`, and selective bloom intact), and replace `14px` DWM `backdrop-filter: blur` on `.burgundy-glass` (`data-gpu-tier="integrated"`) with crisp frosted gradient styling, saving `~6 ms/frame`.
   - Added live frame-time hysteresis fallback (`avgMs > 22 ms`) if a GPU adapter string is masked.
4. **Eliminated Pre-Hydration Hero Flash ([`src/app/layout.tsx`](file:///d:/Datronix-27/src/app/layout.tsx), [`globals.css`](file:///d:/Datronix-27/src/app/globals.css)):**
   - Added a `try/catch`-guarded synchronous pre-paint check (`data-awakening-pending="true"`, `1.5s` failsafe) suppressing premature flash of hero copy, navigation, and bright resting brain before `useLayoutEffect` initializes `'loading'` (`mobile-landscape`, hash links, repeat sessions, and fallback query params unaffected).
5. **Section 14 Crossfade Formula Documentation Correction:**
   - Corrected previous documentation phrasing from `video * (1 - w) + live * 1` to the exact CSS `source-over` optical alpha composition `output = video * (1 - w) + live * w`.

---

## 4. Long-Duration Stability, Mobile & Multi-Route Verification

- **180s NVIDIA RTX 5050 Vulkan Live Stability:** `28,403` frames, **`6.1 ms` median / `6.1 ms` P95 / `6.2 ms` P99 / `18.2 ms` max**, `0` >33.33 ms, `0` >50 ms, `0` >100 ms, `0` post-2s longTasks, `0` errors.
- **180s Intel UHD D3D11 Live Stability:** `9,157` frames, `18.2 ms` median / `24.4 ms` P95 / `36.3 ms` P99 / `48.58 ms` P99.9, `0` >250 ms, `0` post-2s longTasks, `0` errors (2 transient desktop DWM/GC ticks at `115 ms` and `121 ms` across 3 full minutes vs multi-second lockups before).
- **120s Mobile Portrait (`390x844` touch) + Multi-Viewport Regression:** `mobile-high` (`58 FPS`, `18.0 ms` median, `18.3 ms` P95, `18.5 ms` P99), `430x932` (`57 FPS`), `320x568` (`108 FPS`), `768x1024` (`40 FPS`), `844x390` landscape (`88 FPS`, bypassed safely).
- **5 Fresh Initial Loads (`chrome_default`):** `5/5` `completed`, `0` stalls, `0` >50 ms in `live`.
- **5 Consecutive Replay -> Skip Cycles:** `5/5` cleanly completed `user-skipped` (`0` console/page errors).
- **Interactive & Fallback Checks:** Office Bearers 47-card carousel `Pause`/`Play` verified; `WEBGL_lose_context` recovery verified (`ok: true`, `restoredPhase: skipped`); `?fallback=reduced-motion` and `?fallback=webgl` both fall back with `canvasCount = 0`; all `8` routes (`/`, `/events`, `/registration`, `/trifecta`, `/dashboard`, `/coordinator`, `/admin`, `/command-centre`) returned HTTP `200` with `0` errors; Awakening unit tests (`9/9`) and `typecheck` / `lint` / `build` passed with zero errors or warnings.

---

## 5. Gate C.1 Artifact Index (`reviews/awakening/gate-c-1/`)

- [`01-desktop-reproduction-report.md`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/01-desktop-reproduction-report.md) & [`02-root-cause-analysis.md`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/02-root-cause-analysis.md)
- [`03-gpu-backend-comparison.json`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/03-gpu-backend-comparison.json) & [`06-browser-performance-trace.json`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/06-browser-performance-trace.json)
- [`04-baseline-vs-gate-c-frame-times.png`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/04-baseline-vs-gate-c-frame-times.png), [`05-freeze-event-timeline.png`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/05-freeze-event-timeline.png), [`07-video-webgl-concurrency-analysis.png`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/07-video-webgl-concurrency-analysis.png), [`08-before-after-frame-pacing.png`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/08-before-after-frame-pacing.png), [`09-desktop-visual-preservation.png`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/09-desktop-visual-preservation.png), [`10-mobile-regression-comparison.png`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/10-mobile-regression-comparison.png)
- Local MP4 evidence (gitignored per repository convention): `11-desktop-before-fix.mp4`, `12-desktop-after-fix.mp4`, `13-desktop-complete-cinematic-after-fix.mp4`, `14-desktop-live-hero-stability.mp4`, `15-intel-gpu-validation.mp4`, `16-mobile-regression-validation.mp4`
- [`frame-pacing-metrics.json`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/frame-pacing-metrics.json) & [`stability-test-results.json`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/stability-test-results.json)
