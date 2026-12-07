# DATRONIX '27 — Hero Environment Expansion & Mobile Parity Report

- **Date:** 2026-12-07
- **Baseline Checkpoint Preserved:** `3e02aba` (`recover/blender-hero-r3`)
- **Working Branch:** `feature/hero-env-mobile-parity`

## 1. Summary of Changes
- **Desktop & Ultrawide Environment Expansion ([NeuralBrainScene.tsx](file:///d:/Datronix-27/src/components/cinematic/NeuralBrainScene.tsx), [brainShaders.ts](file:///d:/Datronix-27/src/components/cinematic/brainShaders.ts)):**
  - Added batched monotonic Catmull-Rom viewport-spanning golden energy streams (`buildAmbientViewportStreams`) converging smoothly toward and arcing past the brain across upper-left, lower-left, center, and outer ultrawide edges.
  - Added GPU-driven midground curved intelligence pulse trajectories (`createMidgroundPulseMaterial`, `buildMidgroundPulses`), wider background dust extent (`uSpreadX = max(1.0, aspect / 1.15)`) with organic twinkling, stronger foreground parallax bokeh, evolving secondary left crimson/burgundy nebulae (`createDeepAtmosphereMaterial`), and full-viewport damped pointer interaction (`uPointerWorld` & `uPointerNdc`), while localizing readability attenuation behind the left typography/CTA block.
- **Mobile Visual & Layout Parity ([quality-tiers.ts](file:///d:/Datronix-27/src/lib/quality-tiers.ts), [brainShaders.ts](file:///d:/Datronix-27/src/components/cinematic/brainShaders.ts), [NeuralBrainScene.tsx](file:///d:/Datronix-27/src/components/cinematic/NeuralBrainScene.tsx), [CinematicHeroGateway.tsx](file:///d:/Datronix-27/src/components/cinematic/CinematicHeroGateway.tsx)):**
  - Added `mobile-high` (`1.35M` px budget, `brain-balanced.glb`, `bloomResolutionScale: 0.5` lightweight bloom) for capable mobile devices with automatic hysteresis downgrade to lightweight `mobile` (`1.15M` px budget, `brain-mobile.glb`, non-bloom).
  - Eliminated jagged mobile ribbons & harsh yellow-white highlight clipping via analytical subpixel feathering (`smoothstep`), soft sheath rolloff (`softSheath`), identical champagne-gold/amber palette across tiers (`exposure: 1.08` bloom / `1.15` non-bloom), softened starburst exponents, lifted brainstem/cerebellum visibility, and tightened portrait spacing (`~30–35 CSS px` gap between brainstem & event date on `390x844`; full above-fold fit at `320x568`).

## 2. Continuous 125s Dual-GPU Hardware Stability
| Adapter & Backend | Duration | Samples | Median FPS | Median Frame | Max P95 | Tier | Black-Rect Anomalies | Remounts | Errors |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **NVIDIA GeForce RTX 5050 Laptop GPU** (`ANGLE Vulkan 1.4.357`, `1440×900`) | `125.0s` | `141` | `60.0` | `16.67 ms` | `18.9 ms` | `high` (`29` calls) | `0` | `0` | `0` |
| **Intel(R) UHD Graphics** (`ANGLE Direct3D11 vs_5_0 ps_5_0`, `1440×900`) | `125.0s` | `82` | `60.0` | `16.67 ms` | `18.4 ms` | `high` (`29` calls) | `0` | `0` | `0` |

## 3. Responsive Matrix (`NVIDIA RTX 5050 Vulkan`)
- **Hardware Desktop / Ultrawide / 4K:** `1440×900`, `1920×1080`, `2560×1440`, `3440×1440`, `3840×2160` (`DPR 0.78` within `5M` px budget) — all `60 FPS`, `0` horizontal overflow, `0` errors.
- **Emulated Tablet & Mobile Viewports:** `768×1024` (`60 FPS`, `DPR 1.6`), `390×844` (`60 FPS`, `mobile-high`, `DPR 1.85`), `430×932` (`60 FPS`, `mobile-high`, `DPR 1.84`), `320×568` (`60 FPS`, `mobile-high`, `DPR 1.85`, `exploreBot: 553 <= 568`), `844×390-landscape` (`60 FPS`) — `0` horizontal overflow, `0` errors.
- **Tier Transitions, Context Recovery, Carousel & Routes:** Verified `high`, `balanced`, `mobile-high`, `mobile`, `?fallback=reduced-motion`, `WEBGL_lose_context` recovery (`opacity "1" -> "0"`), all 9 sections, 47-card carousel (`noHoverPauseAdvanced: true`, `1.28` peak scale, manual Pause/Play), and all 8 routes (`HTTP 200`, `0` errors). *(Note: Mobile/tablet tests ran via Chromium viewport emulation, not physical mobile hardware.)*

## 4. Review Package Files
- `01-desktop-before-after.png`
- `02-ultrawide-before-after.png`
- `03-mobile-before-after.png`
- `04-desktop-vs-mobile-closeup.png`
- `05-desktop-animation.mp4`
- `06-mobile-animation.mp4`
- `report.json` & `REPORT.md`
