# DATRONIX '27 — Blender Hero Recovery & Verification Report

- **Date:** 2026-12-07
- **Recovered Baseline:** `ff5932c` (Gate R3 Real-Time Website Integration), referencing `8965cd9` (Gate R2.1 Cycles Look-Dev)
- **Backup Branch Preserved:** `backup/pre-recovery-state` (`554cac8` — preserves abandoned `A1.1 restoration` `db6c57e` and `Living Intelligence` working tree)
- **Approved Artistic Direction:** Blender-developed Gate R3 Neural Brain (`High` / `Balanced` / `Mobile` Draco GLBs + baked WebP maps + `neural-network-r3.bin`)

## 1. Flickering Root Cause & Fix
- **Reproduced Defect:** Prior to fixing, running `tier: "high"` (bloom enabled) on **Intel(R) UHD Graphics (Direct3D11 vs_5_0 ps_5_0)** produced intermittent large pure-black `#000000` rectangular regions (`13 / 28` sampled frames over 25s, up to `68.7%` center coverage, sharp axis-aligned edges at `x=782`, `y=780`). Disabling `UnrealBloomPass` (`?quality=balanced`) yielded `0 / 17` anomalies.
- **Root Cause:** In HLSL/D3D11 (`HalfFloatType` FBOs), fragment `NaN`s from `atan(0.0, 0.0)` at exact synaptic hub centers (`createInstancedSynapticHubMaterial`), `pow(<= 0.0, exp)` in pulse/contour waves (`sin(...)`, `smoothstep(...)`), and unguarded tangent `normalize(0)` in `createAnatomicalVolumeMaterial` entered `UnrealBloomPass`'s 5-level separable Gaussian blur pyramid (`mip4` 45×28, `radius=11` -> ±10.5 texels = 672px square blocks), turning entire rectangular regions into `NaN` that `OutputPass` ACES Filmic tone-mapped to `#000000`. Additionally, `SelectiveBloomRig` recreated `EffectComposer` on resize, passed unscaled CSS pixels to `bloomPass.setSize`, `CinematicHeroGateway` unmounted `<Canvas>` on `webglcontextlost`, and `NeuralBrainScene` included >250ms tab-resume frame deltas in hysteresis sampling.
- **Fix Applied:** Added `safePow`/`safeNormalize` + `atan(p.y, p.x)` center guard in `src/components/cinematic/brainShaders.ts`; kept `EffectComposer` persistent across resizes synced with `viewport.dpr` and ignored `> 0.25s` resume deltas in `src/components/cinematic/NeuralBrainScene.tsx`; kept `<NeuralBrainScene>` mounted across transient context loss with `setSceneReady(true)` restoration in `src/components/cinematic/CinematicHeroGateway.tsx`.

## 2. Continuous 125s GPU Hardware Stability Results
| GPU Adapter & Backend | Duration | Samples | Median FPS | Median Frame | Max P95 | Tier / Bloom | Black-Rect Anomalies | Canvas Remounts | Errors |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **NVIDIA GeForce RTX 5050 Laptop GPU** (`ANGLE Vulkan 1.4.357`, `1440×900`, `DPR 1`) | `125.0s` | `155` | `60.0` | `16.67 ms` | `18.5 ms` | `high` / On (`27` calls) | **`0`** | `0` | `0` |
| **Intel(R) UHD Graphics** (`ANGLE Direct3D11 vs_5_0 ps_5_0`, `1440×900`, `DPR 1`) | `125.0s` | `95` | `60.0` | `16.67 ms` | `18.4 ms` | `high` / On (`27` calls) | **`0`** | `0` | `0` |
| **60s Video Stability Capture Audit** (`06-hero-stability-60s.mp4`, `240` frames @ `4fps`) | `60.0s` | `240` | — | — | — | `high` / On | **`0`** | `0` | `0` |

## 3. Responsive Matrix (`NVIDIA RTX 5050 Vulkan`)
- Hardware Desktop & Ultrawide & 4K (`1280×800`, `1440×900`, `1920×1080`, `2560×1440`, `3440×1440`, `3840×2160`): all `60 FPS` (`16.64–16.69 ms`), `0` horizontal overflow, `0` console errors; 4K capped cleanly at `DPR 0.78` (`2995×1685`, within 5M px budget).
- Emulated Tablet (`768×1024`, `DPR 1.6`) & Emulated Mobile (`390×844`, `DPR 1.85`, `mobile` tier / `13` calls / `722×1561`): both `60 FPS`, `0` overflow, `0` console errors.

## 4. Functionality, Fallback, Carousel & Routes
- Pointer parallax (`deltaMean 30.82`), live countdown tick (`true`), resize (`0` remounts), tab switch (`0` remounts, remains `high`), scroll away/return (`0` remounts), `?quality=balanced` (`balanced`), `?fallback=reduced-motion`, `?fallback=webgl`, and `WEBGL_lose_context` lose -> restore (`parentOpacity: "1" -> "0"`, `51 FPS`): all verified.
- All 9 homepage sections present; Office Bearers carousel (`47` cards, advances on hover `Δ+0.49`, peak center scale `1.280`, manual Pause/Play verified).
- All 8 routes (`/`, `/events`, `/trifecta`, `/command-centre`, `/dashboard`, `/admin`, `/coordinator`, `/registration`): HTTP `200`, `0` console errors.

## 5. Deliverables (`reviews/blender-hero-recovery/`)
- `01-restored-desktop-1440x900.png`
- `02-restored-ultrawide-3440x1440.png`
- `03-restored-mobile-390x844.png`
- `04-brain-closeup.png`
- `05-gate-r3-vs-restored-comparison.png`
- `06-hero-stability-60s.mp4`
- `verification_report.json` & `VERIFICATION_REPORT.md`
