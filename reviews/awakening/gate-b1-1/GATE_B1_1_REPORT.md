# DATRONIX '27 — Gate B1.1: Cinematic Refinement & Seamless Handoff Report

**Branch:** `feature/awakening-cinematic`  
**Previous Gate B1 Commit:** `df9b216` (preserved intact in [`reviews/awakening/gate-b1/`](file:///D:/Datronix-27/reviews/awakening/gate-b1/))  
**Approved Hero Baseline:** `02a1fc8` (`v0.2.0-hero-stable`)  
**Status:** **Gate B1.1 Complete — Awaiting Project Owner Review**

---

## 1. Stage 1 — Anatomical Alignment & Centroid Root-Cause Audit ([`01-centroid-method-analysis.md`](file:///D:/Datronix-27/reviews/awakening/gate-b1-1/01-centroid-method-analysis.md))
- **Cause of Gate B1 Desktop `0.1006` Delta:** [`build_gate_b1_deliverables.py`](file:///D:/Datronix-27/cinematic/build_gate_b1_deliverables.py) evaluated `arr.max(axis=2) > 42` over all RGB pixels (`91.29%` of the unmasked Blender frame vs `8.27%` of WebGL due to crimson world luminance differences), pulling the full-frame bright mean toward screen center.
- **Isolated Brain-Only Segmentation Results ([`05-alignment-metrics.json`](file:///D:/Datronix-27/reviews/awakening/gate-b1-1/05-alignment-metrics.json)):**
  - **Desktop (`960×540`):** Brain-only silhouette **IoU = `0.99793`**, Centroid Delta = **`[0.003%, 0.015%]`**, BBox Width/Height Diff = **`0.0% / 0.0%`**, 13-Landmark RMS = **`0.005 px` (`0.0004%` diag)** — [`02-desktop-brain-mask-alignment.png`](file:///D:/Datronix-27/reviews/awakening/gate-b1-1/02-desktop-brain-mask-alignment.png).
  - **Mobile (`540×960`):** Brain-only silhouette **IoU = `0.99712`**, Centroid Delta = **`[0.009%, 0.010%]`**, BBox Width/Height Diff = **`0.0% / 0.0%`**, 13-Landmark RMS = **`0.007 px` (`0.0006%` diag)** — [`03-mobile-brain-mask-alignment.png`](file:///D:/Datronix-27/reviews/awakening/gate-b1-1/03-mobile-brain-mask-alignment.png), [`04-anatomical-landmark-comparison.png`](file:///D:/Datronix-27/reviews/awakening/gate-b1-1/04-anatomical-landmark-comparison.png).
- **Camera Preservation Decision:** Existing F180 camera poses match `02a1fc8` runtime projection within sub-pixel accuracy (`42.0°` vertical FOV, `VERTICAL` `24mm` sensor -> `31.261mm` lens) and are preserved unchanged ([`22-camera-path-comparison.png`](file:///D:/Datronix-27/reviews/awakening/gate-b1-1/22-camera-path-comparison.png)).

---

## 2. Stage 2 — Look-Dev, Cortical Depth, Brainstem Dissolve & Curved Environment
Measured look-dev metrics from `lookdev_metrics.json` & [`06`–`10`](file:///D:/Datronix-27/reviews/awakening/gate-b1-1/09-desktop-revelation-before-after.png):
- **Gold & Highlight Calibration:** Shifted primary/secondary/tertiary/particle/halo ColorRamps into the champagne-gold + royal-ivory palette with controlled AgX `-0.18` exposure (`desktop brainMeanLuma: 53.79 -> 69.74` vs `86.63` WebGL; `mobile brainMeanLuma: 57.22 -> 72.67`; highlight clipping `<= 0.015%`).
- **Cortical & Brainstem Refinement:** Lowered cortical absorption (`0.9 -> 0.40`), lifted ruby-burgundy transmission `(0.54, 0.15, 0.18)` with subtle burgundy internal backscatter, added double-ended `StemTipFadeRamp` (`0.42..0.95`) eliminating the dark brainstem plug & inner flat top lid, and boosted cerebellar/brainstem filigree.
- **Curved Environmental Streams (`08-environment-before-after.png`):** Replaced motion-blurred straight streaks and choppy outer ticks with full 3-segment Three.js `CatmullRomCurve3` streams (`22` Desktop / `12` Mobile) with `min_r` floor matching `brainShaders.ts` `0.0064`, left-text `ui_att` (`0.36`), travelling champagne packets, and deeper obsidian-burgundy radial backdrop (`desktop bgMeanR: 54.88 -> 49.03` vs `47.43` WebGL).

---

## 3. Stage 3 & Stage 4 — Motion Refinement & Crossfade Validation
- **Motion Tests (`640×360 @ 24fps`):**
  - Convergence (`f25–58`, `1.4167s`): [`13-convergence-motion-test.mp4`](file:///D:/Datronix-27/reviews/awakening/gate-b1-1/13-convergence-motion-test.mp4) (`0.156 MiB`)
  - Formation (`f59–91`, `1.3750s`): [`14-formation-motion-test.mp4`](file:///D:/Datronix-27/reviews/awakening/gate-b1-1/14-formation-motion-test.mp4) (`0.501 MiB`)
  - Awakening (`f92–132`, `1.7083s`): [`15-awakening-motion-test.mp4`](file:///D:/Datronix-27/reviews/awakening/gate-b1-1/15-awakening-motion-test.mp4) (`0.861 MiB`)
- **Offline Linear-Light Crossfade Simulations (`6.792–7.500s` + `1.5s` Live `02a1fc8` WebGL Burst):**
  - Desktop [`18-desktop-crossfade-simulation.mp4`](file:///D:/Datronix-27/reviews/awakening/gate-b1-1/18-desktop-crossfade-simulation.mp4) (`84f`, `3.5s`, `2.499 MiB`): `A_linear=3.209`, **`B_smoothstep=1.829`** (Selected), `C_delayed=2.322` max frame luma step.
  - Mobile [`19-mobile-crossfade-simulation.mp4`](file:///D:/Datronix-27/reviews/awakening/gate-b1-1/19-mobile-crossfade-simulation.mp4) (`84f`, `3.5s`, `2.753 MiB`): `A_linear=2.197`, **`B_smoothstep=1.248`** (Selected), `C_delayed=1.612`.
  - Visual midpoint verification (`w=0.50`) confirmed zero double-brain ghosting, scale jump, or camera snap; full-frame mean luma drifts softly across crossfade (`28.8 -> 11.31` Desktop) primarily due to offline simulated capture vs live hardware bloom/background tone curve differences.

---

## 4. Stage 5 — Complete Revised Previews & Performance ([`render-performance-v2.json`](file:///D:/Datronix-27/reviews/awakening/gate-b1-1/render-performance-v2.json))
- **Desktop (`20-desktop-cinematic-preview-v2.mp4`):** `180/180` frames rendered (`0` Gate B1 reuse due to global look-dev/environment hash `0503719fcee774af`), `930.08s` (`5.167s/f`), peak VRAM `4,524 MiB`, `960×540`, `24/1` fps, `7.5s`, `5.369 MiB`, `0` white spikes (`F001=0.08 -> Peak=39.86 @F125 -> F180=32.91`).
- **Mobile (`21-mobile-cinematic-preview-v2.mp4`):** `180/180` frames rendered (`hash 62b3dbb687ca02fe`), `1,169.44s` (`6.497s/f`), peak VRAM `4,392 MiB`, `540×960`, `24/1` fps, `7.5s`, `5.461 MiB`, `0` white spikes (`F001=0.08 -> Peak=43.89 @F111 -> F180=32.28`).
- **Estimated Gate B2 Production Workload (`225f @ 30fps`, `1920×1080` & `1080×1920`, `64–128` adaptive samples + `0.3` motion blur):** Approximately `~6–10×` per sequence (requiring batch scheduling / cloud or overnight local GPU queue upon explicit Gate B2 authorization).
