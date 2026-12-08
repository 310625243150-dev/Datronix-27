# DATRONIX '27 — Gate B1.2 Photometric Root-Cause Analysis (Stages A & B)

**Branch:** `feature/awakening-cinematic`  
**Baseline Checkpoint:** `420d62a` (Gate B1.1) | **Approved Live Hero:** `02a1fc8` (`v0.2.0-hero-stable`)  
**Scope:** Strictly diagnostic & calibration — zero modifications to `src/`, `public/`, or `package.json`.

---

## Executive Summary

The owner's two observations on Gate B1.1 are fully explained by **four measured root causes** across the WebGL capture harness, compositor/render-rig parity, Blender Act V look-dev/sampling resolution, and FFmpeg color pipeline:

1. **Primary Cause of Severe Crossfade Darkening & Contrast Collapse (`28.29 -> 11.24` Desktop; `27.45 -> 17.93` Mobile):**  
   Gate B1.1's `capture_stage4_burst.py` accelerated `performance.now()` by `16.0x` and stepped frames by `41.67 ms` (`24 FPS`), causing `NeuralBrainScene.tsx` (`avgMs > 38` on Desktop `high` and `avgMs > 34` on Mobile `mobile-high`) to misread real-time GPU performance as `~4 FPS` (`241.6 ms/frame`) and trigger **two consecutive hysteresis tier downgrades (`high -> balanced -> mobile`)**. That switched off `SelectiveBloomRig` (`EffectComposer + UnrealBloomPass + OutputPass`) and fell back to `DirectRenderRig` (`enableBloom = false`), slashing WebGL full-frame mean luminance from **`35.36` (`high`) down to `11.24`** on Desktop and from **`46.35` (`mobile-high`) down to `17.93`** on Mobile (`02-headed-vs-headless-webgl-comparison.png`).
2. **True Headed WebGL vs Gate B1.1 Blender Act V Discontinuity (`-7.07` Desktop / `-18.90` Mobile):**  
   Measured on genuine RTX 5050 Vulkan Chromium **without breaking frame timing** (`148–165 FPS`, locked `tier=high` Desktop / `tier=mobile-high` Mobile):
   - **Desktop (`1920×1080`):** Live `high` WebGL sits at `Full mean = 35.36` (`Brain ROI mean = 83.52`, `Background mean = 20.34`, `Background P50 = 12.91`, `RMS = 46.62`), whereas Gate B1.1 `frame_0180` was noticeably darker (`Full mean = 28.29`, `Brain ROI = 69.79`, `Background = 15.35`, `RMS = 42.08`).
   - **Mobile (`1080×1920`):** Live `mobile-high` WebGL (which uses `mobileParticleExposure = 1.48` / `mobilePathwayExposure = 1.45` in `scene-manifest.json`) sits at `Full mean = 46.35` (`Brain ROI mean = 115.40`, `Background mean = 25.53`, `RMS = 52.04`), whereas Gate B1.1 calibrated against the downgraded `mobile` tier (`17.9`), leaving a **`-18.90`** full-frame luminance drop (`27.45` vs `46.35`).
3. **Why Preview Video Quality Appeared Lower than the Live Website Hero:**  
   Gate B1.1 rendered at quarter/half resolution (`960×540` Desktop / `540×960` Mobile), `24 FPS`, `18` OptiX samples with zero motion blur and un-tagged FFmpeg `yuv420p` (`color_space: null`, `color_range: null`). That produced 18-sample denoiser blotchiness inside the glass cortex/brainstem, `~5°` BT.601 vs BT.709 crimson hue shift (`(58,8,16)` vs `(62,13,16)`), and `24 fps` playback stiffness compared to native `1080p`/`1080×1920` `60–165 FPS` crispness on the website.
4. **Crossfade Alpha Compositing Physics (`03-opacity-compositing-diagnostics.png`):**  
   - Identical-frame linear blend (`(1-w)*A_lin + w*A_lin`) preserves luminance flat (`28.16 -> 28.16`).
   - Naive **dual-layer CSS fading** over `#0D0809` (`video: 1->0` while `canvas: 0->1` concurrently) drops mid-transition luminance by **`~23–25%`** (`28.16 -> 21.19` at `u=0.5`, `-24.8%`!). Gate C must keep the ready WebGL canvas **at `opacity: 1.0` underneath** and fade **only the top `<video>` layer (`opacity: 1 -> 0`)**, while matching Blender F225 photometrically to WebGL so display-sRGB browser compositing and linear-light compositing both stay smooth (`delta ≈ 0`).

---

## Hypothesis Test Matrix (Observed Measurements)

| Hypothesis | Test Executed | Measured Observation | Verdict |
|---|---|---|---|
| **A. Crossfade Blending & Alpha Physics** | Identical F180, `#808080`, `#3A0A12` across `u = 0..1` + `03-opacity-compositing-diagnostics.png` | Linear blend on identical image: `28.16` flat. Naive dual-layer fade over `#0D0809`: dips `-24.8%` (`28.16 -> 21.19` at `u=0.50`). Display-sRGB single-top-fade: dips `~2.1` luma when endpoints differ (`28.34 -> 30.32 -> 34.30` vs linear `32.72`) | **Confirmed (Dual-Layer Must Be Avoided; Endpoints Must Match Before CSS Fade)** |
| **B. Capture Script & Browser Render Fidelity** | Headed RTX 5050 Vulkan (`148–165 FPS`) vs Headless Vulkan real-time (`60 FPS`) vs Stage4 `16x` clock script vs `balanced` (`DirectRenderRig`) | Headed (`34.25`) vs Headless real-time (`34.82`) agree (`high`); Headed Mobile `540×960` (`47.60`) vs Headless (`47.62`) agree (`mobile-high`). Stage4 `16x` clock tripped hysteresis (`high -> mobile`, `4 FPS`) crushing mean luma from **`34.82 -> 11.42`** (`DirectRenderRig`: `11.91`) | **Confirmed Primary Root Cause of Stage 4 Crossfade Darkness** |
| **C. Canvas Background, Scrim & Resolution/DPR** | `1920×1080`, `2560×1440`, `1440×900`, `540×960 @ dpr=2`, `430×932 @ dpr=3`, `390×844 @ dpr=3`; raw canvas vs full overlay | Desktop stays `high` (`34.25–37.12`), Mobile phones stay `mobile-high` (`47.60–48.27`, pixel-budget `1.35M` caps DPR at `1.61–1.85`). Hero left scrim slightly shifts full mean (`34.25 -> 36.88` due to HTML hero text/CTA highlight brightness) | **Confirmed (`width >= 1024` forces Desktop; `540×960 @ dpr=2` -> `1080×1920` matches mobile phones)** |
| **D. Blender vs Live WebGL Photometric Gap** | Region metrics (`Full`, `Brain ROI`, `Background`) on genuine `1080p`/`1080×1920` RTX 5050 bursts vs Gate B1.1 F180 | Desktop F180 (`28.29 / 69.79 / 15.35`) trails WebGL (`35.36 / 83.52 / 20.34`); Mobile F180 (`27.45 / 72.81 / 13.77`) severely trails WebGL (`46.35 / 115.40 / 25.53`) | **Confirmed Secondary Root Cause — Requires Stage C Photometric Calibration** |
| **E. FFmpeg YUV420p Range & BT.709 Matrix** | Encoded `#3A0A12` + `#D4AF37` swatch with B1.1 flags vs explicit `scale=in_range=full:out_range=tv:out_color_matrix=bt709` + BT.709 tags | Un-tagged B1.1 MP4 had `color_space: null, color_range: null` shifting Crimson `(58,8,16)` to `(62,13,16)` under BT.709 decode; explicit BT.709 pipeline agrees `100%` (`(57,8,15)`/`(57,8,15)` & `(211,174,53)`/`(211,174,53)`) | **Confirmed — Must Fix in Stage F** |

---

## Baseline Quantitative Table (Full HD Genuine `tier=high` & `mobile-high` vs Gate B1.1)

| Subject | Resolution | Full Mean / P50 / P95 / RMS | Brain ROI Mean / RMS | Background Mean / P50 |
|---|---|---|---|---|
| **WebGL Desktop (`high`, gl_0001..0060)** | `1920×1080` | `34.87–35.84` / `16.65` / `142.0` / `46.6` | **`80.74–86.30`** / `63.0` | **`20.34`** / `12.91` |
| **Gate B1.1 Blender Desktop (`F180`)** | `960×540` | `28.29` / `11.00` / `135.85` / `42.08` | `69.79` / `61.95` | `15.35` / `10.79` |
| *Broken Stage4 Downgraded (`mobile`)* | `1920×1080` | *11.24 / 3.70 / 45.69 / 30.30* | *29.46 / 52.47* | *5.56 / 3.27* |
| **WebGL Mobile (`mobile-high`, gl_0001..0060)** | `1080×1920` | `46.00–46.69` / `23.69` / `181.68` / `52.04` | **`115.23–115.57`** / `62.2` | **`25.53`** / `19.48` |
| **Gate B1.1 Blender Mobile (`F180`)** | `540×960` | `27.45` / `10.86` / `139.17` / `42.64` | `72.81` / `63.48` | `13.77` / `10.22` |

---

## Corrective Engineering Targets (Stages C–H)

1. **Stage C Calibration:** Tune Revelation (`5.5–7.5s`) exposure curve (`AgX` -> lifted Act V exposure), crimson radial world glow, cortical ruby volume / interior glow, and champagne filaments + Desktop/Mobile parity (brighter Mobile exposure matching `mobileParticleExposure=1.48`/`mobilePathwayExposure=1.45`!) so Desktop F225 targets **`~35±2` full (`~83±5` brain / `~20±2` bg)** and Mobile F225 targets **`~45±3` full (`~112±7` brain / `~25±2` bg)** with zero highlight blowout (`<= 0.05%` >= 253).
2. **Stages D & E Production Quality:** Upgrade timeline to **`30 FPS` (`225f`, `t = (f-1)/224 * 7.5`)** and **`1920×1080` / `1080×1920`**; benchmark adaptive samples, noise thresholds, OPTIX vs OIDN denoiser, pixel filter, and shutter motion blur (tapering cleanly to stillness in Revelation so F225 matches razor-sharp WebGL frames).
3. **Stage F Encoding:** Enforce explicit full-to-limited BT.709 color conversion and container metadata tags across H.264 (`CRF 16–22`) and VP9 (`CRF 18–30`), verified inside live Chromium HTML `<video>` decode.
