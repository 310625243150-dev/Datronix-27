# DATRONIX '27 — Gate B2 Production Preflight & Frame Reuse Plan

**Branch:** `feature/awakening-cinematic` (`e4b76ed` approved Gate B1.2)  
**Stable Baseline:** `02a1fc8` (`main` & `v0.2.0-hero-stable`, frozen)  
**GPU & Driver:** NVIDIA GeForce RTX 5050 Laptop GPU (Driver 621.01, 8151 MiB total, 49.4°C)  
**Storage Free on `D:`:** `107.76 GB` (Estimated Gate B2 footprint `~2.2 GB` -> huge headroom)

## Frozen Gate B1.2 Production Configuration
- **Master Specs:** `1920×1080` Desktop (`16:9`) & `1080×1920` Mobile (`9:16`), `30 FPS`, `225 frames` (`7.5s`), Cycles `OPTIX` GPU, `64` max samples, `0.02` adaptive threshold, **`OpenImageDenoise`**, `Blackman-Harris 1.25`, dynamic `CENTER` motion blur shutter (`0.30` Acts I–IV -> `smoothstep 5.5–7.1s` -> `0.03` Revelation).
- **Timestamp Mapping Verification:** The frozen Gate B1.2 `.blend` rigs evaluate at continuous parameter `scene_t = (f - 1) / 224 * 7.5` (`F165 -> F166` delta `0.03348s`), guaranteeing bit-identical temporal/camera/photometric continuity with reused `F166–F225` frames (max offset vs `(f-1)/30` presentation grid is `24.6 ms` < 1 frame, ending smoothly at the exact `02a1fc8` final camera pose at `F225`).

## Frame Reuse Audit (`02-frame-reuse-validation.json`)
- **Desktop (`7cca2f107d046d81`):** `60/60` verified (`F166–F225`, `0` rejected) -> **`165` frames remaining (`F001–F165`)** -> Est. **`~58.79 min`**.
- **Mobile (`b352fb75ff9bcf9f`):** `60/60` verified (`F166–F225`, `0` rejected) -> **`165` frames remaining (`F001–F165`)** -> Est. **`~59.27 min`**.
- **Combined Remaining GPU Estimate:** **`~118.06 min` (~1.97 hours)** — well inside the `~3 hour` production GPU budget.
