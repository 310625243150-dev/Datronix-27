# DATRONIX '27 — Gate B2 Final Cinematic Production & Delivery Report

**Project:** DATRONIX '27 — Department of AI & Data Science, Easwari Engineering College (February 12, 2027)  
**Experience:** *The Awakening — Genesis of Intelligence* (`7.5s` @ `30 FPS`, `225` frames per orientation)  
**Branch:** `feature/awakening-cinematic` (baseline `e4b76ed` — Approved Gate B1.2)  
**Approved Website Freeze:** `02a1fc8` (`main` & `v0.2.0-hero-stable` untouched; `src/`, `public/`, `package.json` unmodified)  
**Render Hardware:** NVIDIA GeForce RTX 5050 Laptop GPU (Driver `621.01`, `8151 MiB` VRAM, Cycles `OPTIX`)

---

## 1. Executive Summary

Gate B2 production rendering, lossless sequence verification, delivery compression benchmarking, poster generation, and end-to-end Gate C handoff readiness checks are **complete**.

- **Frame Reuse & Continuity:** All `60` Desktop (`1920×1080`) and `60` Mobile (`1080×1920`) `F166–F225` Gate B1.2 calibrated frames passed SHA-256 & dependency verification (`7cca2f107d046d81` / `b352fb75ff9bcf9f`, `0` rejected) and were reused intact. The frozen Gate B1.2 `.blend` rigs evaluate animation along continuous `scene_t = (f - 1) / 224 * 7.5`, producing a seamless `F165 -> F166` boundary (`10-frame-reuse-boundary-validation.png`, `0` luminance step or denoiser seam).
- **Production GPU Renders (`F001–F165`):** Remaining `165` Desktop + `165` Mobile frames rendered cleanly with `64` samples, `0.02` adaptive threshold, `OpenImageDenoise`, `Blackman-Harris 1.25`, and dynamic shutter (`0.30 -> 0.03`):
  - **Desktop (`225f` `1920×1080`):** `165` new frames in `2354.96 s` (`39.25 min`, `14.27 s/frame` avg, peak VRAM `4518 MiB`); `553,863,765` B total PNG master size; `0` anomalies.
  - **Mobile (`225f` `1080×1920`):** `165` new frames in `2662.97 s` (`44.38 min`, `16.14 s/frame` avg, peak VRAM `4507 MiB`); `576,941,438` B total PNG master size; `0` anomalies.
  - **Combined New GPU Render Time:** `5017.93 s` (`83.63 min` / `~1.39 hours`).
- **Delivery Optimization & Photometric Crossfade:** Selected `8` BT.709 TV-range production videos (`-hq` & `-optimized`, H.264 High@4.1 & VP9, zero audio streams), `4` WebP fallback posters (`initial` `3.78 KB`, `final` `195–211 KB`), and `2` optional clean-room audio files (`48 kHz` WAV + `96k` Opus WebM). Verified browser HTML5 `<video>` decode (`0` dropped frames, `< 0.3` luma delta vs PNG master) and smoothstep linear-light crossfade against live `02a1fc8` WebGL (`maxFrameLumaStep = 0.53` Desktop, `0.52` Mobile).

---

## 2. Production Render & Frame Integrity (`01`–`11`, `frame-integrity-manifest.json`)

| Composition | Resolution | FPS / Frames | Reused / New | New Render Time | Avg s/Frame | Peak VRAM | Master PNG Total | Anomalies |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Desktop (`16:9`) | `1920×1080` RGBA | `30` / `225` | `60` / `165` | `2354.96 s` (`39.25m`) | `14.27 s` | `4518 MiB` | `553,863,765` B (`528.21 MiB`) | `0` |
| Mobile (`9:16`) | `1080×1920` RGBA | `30` / `225` | `60` / `165` | `2662.97 s` (`44.38m`) | `16.14 s` | `4507 MiB` | `576,941,438` B (`550.21 MiB`) | `0` |

- `frame-integrity-manifest.json` logs per-frame SHA-256, file bytes, mean/percentile luma, RMS contrast, clipping (`<= 0.01%` Desktop F225, `<= 0.092%` Mobile F225), and adjacent-frame RMSE across all `450` frames.
- `11-temporal-stability-analysis.png` confirms continuous rise from `F001` macro darkness (`0.08` mean luma) through Convergence, Formation, Awakening Wave, and smooth settling at `F225` (`36.20` Desktop / `47.20` Mobile).

---

## 3. Selected Delivery Assets (`production-delivery-manifest.json`, `compression-benchmark.json`)

| Asset File (`cinematic/.renders/awakening/gate-b2/delivery/`) | Codec / Format | Dimensions | Size Bytes (MiB / KB) | Avg Bitrate | VMAF | SSIM | PSNR | SHA-256 (prefix) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `datronix-awakening-desktop-hq.mp4` | H.264 High@4.1 (CRF 22) | `1920×1080` | `8,460,831` B (`8.069 MiB`) | `9024.9 kbps` | `96.17` | `0.87026` | `33.54 dB` | `22536cb115e6` |
| `datronix-awakening-desktop-hq.webm` | VP9 (CRF 32, 2-pass) | `1920×1080` | `10,499,975` B (`10.014 MiB`) | `11200.0 kbps` | `96.52` | `0.87100` | `34.48 dB` | `e1bae594f012` |
| **`datronix-awakening-desktop-optimized.mp4`** | H.264 High@4.1 (CRF 26) | `1920×1080` | `4,681,844` B (`4.465 MiB`) | `4994.0 kbps` | `92.08` | `0.86248` | `31.88 dB` | `746d8bc01ed4` |
| **`datronix-awakening-desktop-optimized.webm`** | VP9 (CRF 44, 2-pass) | `1920×1080` | `4,713,343` B (`4.495 MiB`) | `5027.6 kbps` | `90.60` | `0.86228` | `32.30 dB` | `7123f43007f3` |
| `datronix-awakening-mobile-hq.mp4` | H.264 High@4.1 (CRF 22) | `1080×1920` | `8,705,402` B (`8.302 MiB`) | `9285.8 kbps` | `95.04` | `0.87359` | `33.03 dB` | `b550c581116f` |
| `datronix-awakening-mobile-hq.webm` | VP9 (CRF 32, 2-pass) | `1080×1920` | `10,561,061` B (`10.072 MiB`) | `11265.1 kbps` | `95.76` | `0.87431` | `33.79 dB` | `edbb3e286937` |
| **`datronix-awakening-mobile-optimized.mp4`** | H.264 High@4.1 (CRF 25) | `900×1600` | `3,673,935` B (`3.504 MiB`) | `3918.9 kbps` | `88.33` | `0.84439` | `29.69 dB` | `33ca24db7230` |
| **`datronix-awakening-mobile-optimized.webm`** | VP9 (CRF 46, 2-pass) | `1080×1920` | `3,871,447` B (`3.692 MiB`) | `4129.5 kbps` | `88.07` | `0.86466` | `31.28 dB` | `8819a1fd3d1c` |
| `datronix-awakening-desktop-initial.webp` | WebP (`q=82`, `F001`) | `1920×1080` | `3,776` B (`3.69 KiB`) | — | — | — | `RMSE 0.286` | `ac967f3c1985` |
| `datronix-awakening-mobile-initial.webp` | WebP (`q=82`, `F001`) | `1080×1920` | `3,776` B (`3.69 KiB`) | — | — | — | `RMSE 0.286` | `0099c1632c06` |
| `datronix-awakening-desktop-final.webp` | WebP (`q=78`, `F225`) | `1920×1080` | `215,776` B (`210.72 KiB`) | — | — | — | `RMSE 5.662` | `52864a47f758` |
| `datronix-awakening-mobile-final.webp` | WebP (`q=78`, `F225`) | `1080×1920` | `200,060` B (`195.37 KiB`) | — | — | — | `RMSE 5.663` | `7538979c494c` |
| `datronix-awakening-audio-original.wav` | 48 kHz 16-bit stereo PCM | — | `1,440,044` B (`1.373 MiB`) | `1536.0 kbps` | — | — | — | `3e01a72c3c1b` |
| `datronix-awakening-audio-optimized.webm` | Opus VBR (`96k`) | — | `106,306` B (`103.81 KiB`) | `113.3 kbps` | — | — | — | `c1e387ec74cc` |

All selected MP4/WebM streams were verified via full FFmpeg null-mux decode (`225/225` decoded frames, `0` errors), `+faststart` atom placement, explicit `bt709` / `tv` / `yuv420p` metadata tags, and `100%` silent video (`audioStreams = 0`). Comparative AV1 (`libsvtav1` CRF 30, preset 6 on Desktop) measured `11.731 MiB` / `VMAF 95.52` and remains documented in `compression-benchmark.json` as non-selected given H.264/VP9 ubiquity.

---

## 4. Browser, Simulated CDP Network & Final Crossfade Validation (`24`–`29`)

- **Browser Decode Parity (`28-browser-playback-validation.json`):** Isolated `<video>` playback in Playwright Chromium Vulkan (`RTX 5050` Windows) recorded `0` dropped frames across `desktop_hq_h264`, `desktop_opt_h264`, `desktop_opt_vp9` (`meanLumaBrowser = 36.40–36.47` vs `36.20` master), and `mobile_opt_h264` (`meanLumaBrowser = 47.30` vs `47.20` master).
- **Simulated CDP Network Benchmarks (`29-network-loading-benchmark.json`):** Measured over localhost HTTP with Chrome DevTools Protocol throughput/latency emulation (simulated only, not real mobile carrier RTT/TLS):
  - `2 Mbps` (`80 ms` RTT): Desktop `4.465 MiB` `firstFrame = 246 ms`, `canPlayThrough = 2334 ms`; Mobile `3.504 MiB` `firstFrame = 253 ms`, `canPlayThrough = 1836 ms`.
  - `5 Mbps` (`50 ms` RTT): Desktop `140 ms` / `168 ms`; Mobile `134 ms` / `136 ms`.
  - `10 Mbps` (`30 ms` RTT): Desktop `92 ms` / `92 ms`; Mobile `90 ms` / `91 ms`.
  - `25 Mbps` (`15 ms` RTT): Desktop `58 ms` / `58 ms`; Mobile `57 ms` / `59 ms`.
- **Responsive Framing (`27-responsive-framing-validation.png`):** Verified across `1920×1080`, `1440×900` (`72% center`), `2560×1440`, `3440×1440` (`right center`), `390×844`, `430×932`, `320×568`, `768×1024`, and `844×390` (`75% center`).
- **Final Optimized Crossfades (`24`, `25`, `26`, `handoff-manifest-v4.json`, `render-performance-v4.json`):**
  - **Desktop (`24-desktop-final-crossfade.mp4`):** Opt Delivery F225 `mean = 35.39` (`Brain = 87.63`, `Bg = 19.10`, `RMS = 46.72`) -> WebGL `high` `mean = 35.05` (`Brain = 81.43`, `Bg = 20.59`, `RMS = 46.18`); crossfade `35.62 -> 38.25 -> 35.05 -> 35.37` (`maxFrameLumaStep = 0.53`).
  - **Mobile (`25-mobile-final-crossfade.mp4`):** Opt Delivery F225 `mean = 45.57` (`Brain = 114.06`, `Bg = 24.93`, `RMS = 51.57`) -> WebGL `mobile-high` `mean = 47.85` (`Brain = 119.72`, `Bg = 26.18`, `RMS = 53.46`); crossfade `46.00 -> 48.77 -> 47.85 -> 47.35` (`maxFrameLumaStep = 0.52`).

---

## 5. Local-Only Backup & Storage Inventory (Excluded From Git)

All large binary production assets reside strictly inside gitignored `cinematic/.renders/awakening/gate-b2/` (`2,272.1 MB` total on local drive `D:`):

| Local Folder | Contents | Size | Git Status |
| :--- | :--- | :--- | :--- |
| `cinematic/.renders/awakening/gate-b2/scenes/` | Frozen production `.blend` scenes | `18.79 MB` | Ignored |
| `cinematic/.renders/awakening/gate-b2/desktop/frames/` | `225` lossless `1920×1080` PNG masters | `528.21 MB` | Ignored |
| `cinematic/.renders/awakening/gate-b2/mobile/frames/` | `225` lossless `1080×1920` PNG masters | `550.21 MB` | Ignored |
| `cinematic/.renders/awakening/gate-b2/delivery/` | Final `8` MP4/WebM + `4` WebP + `2` audio files | `54.49 MB` | Ignored |
| `cinematic/.renders/awakening/gate-b2/posters/` | Staged poster copies | `0.40 MB` | Ignored |
| `cinematic/.renders/awakening/gate-b2/encoding-tests/` | `29` H.264/VP9/AV1 CRF/resolution benchmark runs | `269.08 MB` | Ignored |
| `reviews/awakening/gate-b2/*.mp4` | Review & crossfade verification MP4/WebM copies | `58.95 MiB` (across `20`–`25`) | Ignored |

---

## 6. Known Limitations & Gate C Readiness

1. **Simulated Network & Isolated `<video>` Scope:** Playwright checks validated isolated HTML5 `<video>` decode and localhost CDP throttling only; actual mobile cellular TLS handshakes and production Next.js controller mounting occur in Gate C.
2. **`balanced` / Low-Tier WebGL Limitation:** When `NeuralBrainScene.tsx` runs in `DirectRenderRig` (`balanced` or downgraded `mobile`, without `SelectiveBloomRig`), WebGL mean luminance drops to `11.9–17.9` vs `35.1–47.9` calibrated endpoints. Gate C should either bypass the intro video or transition directly to the calibrated fallback poster (`datronix-awakening-*-final.webp`) on `balanced`/low tiers, `prefers-reduced-motion`, or `saveData`.
3. **Crossfade Architecture Rule:** Mount `NeuralBrainScene` cleanly behind the intro at `opacity: 1.0` once `sceneReady === true`, fading **only** the top `<video>` layer from `1 -> 0` over `6.80s–7.50s` using `B_smoothstep`. Never fade both layers simultaneously over `#0D0809`.
4. **Gate C Deployment Copy:** Gate C must copy the selected `delivery/` files into content-hashed paths under `public/assets/cinematic/` and wire `CinematicHeroGateway` + `ScrollTrigger` Neural Passage cleanly without touching approved Gate B1/B1.1/B1.2/B2 archives.
