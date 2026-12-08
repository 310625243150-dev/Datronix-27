# DATRONIX '27 — Gate B1.2 Final Photometric Calibration & Production Quality Validation Report

**Branch:** `feature/awakening-cinematic`  
**Previous Gate B1.1 Commit:** `420d62a` (preserved intact in [`reviews/awakening/gate-b1-1/`](file:///D:/Datronix-27/reviews/awakening/gate-b1-1/))  
**Approved Live Hero Baseline:** `02a1fc8` (`v0.2.0-hero-stable`, unmodified)  
**Status:** **Gate B1.2 Calibration & Validation Complete — Ready for Owner Gate B2 Authorization**

---

## 1. Root-Cause Findings ([`01-photometric-root-cause-analysis.md`](file:///D:/Datronix-27/reviews/awakening/gate-b1-2/01-photometric-root-cause-analysis.md))
- **Why Crossfade Turned Dark (`28.29 -> 11.24` Desktop; `27.45 -> 17.93` Mobile):** Gate B1.1's `capture_stage4_burst.py` accelerated `performance.now()` by `16.0x` and stepped `41.67 ms` (`24 FPS`), causing `NeuralBrainScene.tsx` to read `241.6 ms/frame` (`4 FPS`) and trigger **two consecutive hysteresis tier downgrades (`high -> balanced -> mobile`)**. That switched off `SelectiveBloomRig` (`EffectComposer + UnrealBloomPass + OutputPass`) to `DirectRenderRig` (`enableBloom=false`), dropping genuine live brightness from `35.36 -> 11.24` Desktop and `46.35 -> 17.93` Mobile ([`02-headed-vs-headless-webgl-comparison.png`](file:///D:/Datronix-27/reviews/awakening/gate-b1-2/02-headed-vs-headless-webgl-comparison.png)).
- **True Photometric Gap Before Calibration:** Measured on genuine RTX 5050 Vulkan Chromium (`148–165 FPS`, locked `tier=high` Desktop / `tier=mobile-high` Mobile):
  - Desktop `1920×1080` WebGL sits at `Full mean = 35.05–35.84` (`Brain ROI = 81.4–86.3`, `Bg = 20.1–20.6`) vs Gate B1.1 `F180` (`28.29 / 69.79 / 15.35`).
  - Mobile `1080×1920` WebGL (`mobileParticleExposure = 1.48` / `mobilePathwayExposure = 1.45`) sits at `Full mean = 46.00–47.85` (`Brain ROI = 115.2–119.7`, `Bg = 25.1–26.2`) vs Gate B1.1 `F180` (`27.45 / 72.81 / 13.77`).
- **Compositing & Color Space Rules:** Naive dual-layer CSS opacity crossfading over `#0D0809` dips `-24.8%` at `u=0.50` ([`03-opacity-compositing-diagnostics.png`](file:///D:/Datronix-27/reviews/awakening/gate-b1-2/03-opacity-compositing-diagnostics.png)); Gate C must keep WebGL mounted at `opacity = 1.0` underneath and fade only the top `<video>`. Adding explicit `scale=in_range=full:out_range=tv:out_color_matrix=bt709` and BT.709 tags eliminates Gate B1.1's un-tagged BT.601 crimson shift ([`18-ffmpeg-color-range-validation.png`](file:///D:/Datronix-27/reviews/awakening/gate-b1-2/18-ffmpeg-color-range-validation.png)).

---

## 2. Stage C — Photometric Calibration Results ([`06-photometric-metrics.json`](file:///D:/Datronix-27/reviews/awakening/gate-b1-2/06-photometric-metrics.json))
Implemented in [`build_awakening_gate_b1_2.py`](file:///D:/Datronix-27/cinematic/build_awakening_gate_b1_2.py) (`30 FPS`, `225f`, `t = (f-1)/224 * 7.5`, `96`-sample `CatmullRomCurve3` streams, smooth Act IV->V exposure ramp `-0.18 -> +0.12` Desktop / `+0.40` Mobile, focused `#0D0809` periphery -> crimson radial aura, warm champagne-ivory neural ramps, ruby translucent cortex interior):
- **Desktop `1920×1080` Final Frame (`F225` vs Live `high` WebGL):**
  - `Full mean`: **`36.20` vs `35.05`** | `RMS Contrast`: **`47.20` vs `46.18`** | `P50`: `15.56` vs `16.23` | `P95`: `154.89` vs `141.56`
  - `Brain ROI`: **`88.71` vs `81.43`** (`RMS 64.14` vs `62.84`) | `Background`: **`19.83` vs `20.59`** (`0.0%` highlight clip).
- **Mobile `1080×1920` Final Frame (`F225` vs Live `mobile-high` WebGL):**
  - `Full mean`: **`47.20` vs `47.85`** | `RMS Contrast`: **`52.42` vs `53.46`** | `P50`: `23.39` vs `24.04` | `P95`: `186.20` vs `186.34`
  - `Brain ROI`: **`116.15` vs `119.72`** (`RMS 64.04` vs `61.66`) | `Background`: **`26.41` vs `26.18`**.
- **Visual Proofs:** [`07` Desktop](file:///D:/Datronix-27/reviews/awakening/gate-b1-2/07-desktop-calibrated-revelation-comparison.png), [`08` Mobile](file:///D:/Datronix-27/reviews/awakening/gate-b1-2/08-mobile-calibrated-revelation-comparison.png), [`09` Desktop Crop](file:///D:/Datronix-27/reviews/awakening/gate-b1-2/09-desktop-interior-and-backdrop-comparison.png), [`10` Mobile Crop](file:///D:/Datronix-27/reviews/awakening/gate-b1-2/10-mobile-interior-and-backdrop-comparison.png).

---

## 3. Stages D, E & F — Production Quality, Motion Blur & Compression ([`production-render-settings.json`](file:///D:/Datronix-27/reviews/awakening/gate-b1-2/production-render-settings.json), [`compression-benchmark.json`](file:///D:/Datronix-27/reviews/awakening/gate-b1-2/compression-benchmark.json))
- **Winning Cycles Preset (`11`–`14`):** `64` adaptive samples (`threshold 0.02`), **`OpenImageDenoise`** (`RMSE = 3.388` vs 128s reference — `24%` lower error than `OPTIX` `4.425` with lower VRAM `4,518 MiB`), `Blackman-Harris 1.25` (`10x` sharper Laplacian `8,156.35` than B1.1 upscaled `804.97`).
- **Motion Blur & Temporal Stability (`15`–`16`):** Dynamic `shutter = 0.30` in Acts I–IV tapering smoothly (`smoothstep 5.5->7.1s`) down to **`0.03`** in Revelation; 15 contiguous 30 FPS frames (`F211–F225`) hold mean luminance within **`36.19–36.49`** (`spread 0.30`, `F224->F225 RMSE = 2.763`).
- **Encoding & Chromium Video Parity (`17`–`19`):**
  - **H.264 High@4.1 (`CRF 18`, `slow`, BT.709 TV):** `93.97 VMAF`, `0.8927 SSIM`, Chromium `<video>` `mean=36.35` (`RMSE=7.94` vs PNG).
  - **VP9 (`CRF 22`, BT.709 TV):** `96.16 VMAF`, `0.8910 SSIM`, Chromium `<video>` `mean=36.30` (`RMSE=7.54` vs PNG).

---

## 4. Stages G & H — Final 2-Second Production Validation & Corrected Crossfade ([`render-performance-v3.json`](file:///D:/Datronix-27/reviews/awakening/gate-b1-2/render-performance-v3.json), [`handoff-manifest-v3.json`](file:///D:/Datronix-27/reviews/awakening/gate-b1-2/handoff-manifest-v3.json))
- **Rendered Final 2 Seconds (`f166–f225`, `60/60` @ `30 FPS`, Full HD):**
  - **Desktop (`1920×1080`):** `1,282.69s` (`21.378 s/f`), peak VRAM `4,513 MiB` -> [`20` H.264 (`5.235 MiB`)](file:///D:/Datronix-27/reviews/awakening/gate-b1-2/20-desktop-revelation-2s-calibrated-h264.mp4) & [`21` VP9 (`8.516 MiB`)](file:///D:/Datronix-27/reviews/awakening/gate-b1-2/21-desktop-revelation-2s-calibrated-vp9.webm).
  - **Mobile (`1080×1920`):** `1,293.13s` (`21.552 s/f`), peak VRAM `4,501 MiB` -> [`22` H.264 (`4.778 MiB`)](file:///D:/Datronix-27/reviews/awakening/gate-b1-2/22-mobile-revelation-2s-calibrated-h264.mp4) & [`23` VP9 (`7.798 MiB`)](file:///D:/Datronix-27/reviews/awakening/gate-b1-2/23-mobile-revelation-2s-calibrated-vp9.webm).
- **Corrected 30 FPS Full-HD Crossfade (`04`–`05`, `24`–`25`):**
  - **Desktop ([`24-desktop-crossfade-corrected.mp4`](file:///D:/Datronix-27/reviews/awakening/gate-b1-2/24-desktop-crossfade-corrected.mp4)):** `36.65 -> 38.72 -> 35.05 -> 35.37` (`maxStepLumaDelta = 0.57`), zero dip.
  - **Mobile ([`25-mobile-crossfade-corrected.mp4`](file:///D:/Datronix-27/reviews/awakening/gate-b1-2/25-mobile-crossfade-corrected.mp4)):** `47.90 -> 49.76 -> 47.85 -> 47.35` (`maxStepLumaDelta = 0.311`), zero dip.
- **Estimated Gate B2 Full 225-Frame Render Time (`30 FPS`):** `~80.2 min` Desktop + `~80.8 min` Mobile = **`~2.68 hours`** total RTX 5050 OptiX GPU compute upon explicit Gate B2 authorization.
