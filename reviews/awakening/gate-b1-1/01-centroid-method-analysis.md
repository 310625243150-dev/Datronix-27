# Stage 1 — Centroid Method & Brain-Only Alignment Analysis

## 1. Original Gate B1 Metric Inspection
- **Source Function:** `compute_bright_bbox_and_centroid(im, thresh=42)` in [`build_gate_b1_deliverables.py`](file:///D:/Datronix-27/cinematic/build_gate_b1_deliverables.py#L134-L152).
- **Exact Algorithm:** Converted the full `960×540` (Desktop) or `540×960` (Mobile) RGB image to an array and computed `mask = arr.max(axis=2) > 42` across the **entire frame** without any object segmentation, anatomical masking, or background subtraction.
- **Why Desktop Reported `centroidDeltaNorm = [0.1006, 0.0423]`:**
  1. In Gate B1's Blender F180 frame ([`05-revelation-desktop.png`](file:///D:/Datronix-27/reviews/awakening/gate-b1/05-revelation-desktop.png)), the red channel of the crimson world background exceeded threshold `42` across **`91.29%` of all viewport pixels** (`473,234` px, mean RGB `[62.2, 13.42, 14.16]`). Taking the unweighted mean of `91.29%` of the frame pulled Blender's unsegmented centroid to screen center `[0.4788, 0.5045]`.
  2. In the approved live `02a1fc8` WebGL renderer (`DeepAtmosphere`), left-side typography attenuation and darker crimson vignette kept background pixels below `42`, so only `8.27%`–`15%` of pixels (concentrated on the right-framed brain and bright ambient currents) exceeded `42`, placing the WebGL bright centroid near `[0.58–0.63, 0.40–0.46]`.
  3. On Mobile (`540×960`), the brain sits horizontally centered at `x ≈ 0.51`, so Gate B1's `91.46%`-frame background centroid (`[0.4993, 0.4984]`) coincided closely with the centered brain (`0.0015` horizontal delta by symmetry alone).

---

## 2. Isolated Brain-Only Segmentation Results ([`05-alignment-metrics.json`](file:///D:/Datronix-27/reviews/awakening/gate-b1-1/05-alignment-metrics.json))
Both Blender F180 (`awakening_gate_b1_*.blend`, only the 5 anatomical meshes visible with non-anatomy keyframe tracks cleared) and exact exported WebGL GLB LODs (`brain-high.glb` `28k` tris / `brain-mobile.glb` `15k` tris projected via the exact runtime `NeuralBrainScene.tsx` `42°` vertical-FOV matrix at neutral `yaw=-1.177, pitch=-0.045`) were isolated on `#000000`:

| Metric | Desktop `16:9` (`960×540`) | Mobile `9:16` (`540×960`) | Target |
| :--- | :--- | :--- | :--- |
| **Blender Brain Centroid (norm)** | `[0.72049, 0.45470]` | `[0.51588, 0.50863]` | — |
| **WebGL GLB Brain Centroid (norm)** | `[0.72046, 0.45484]` | `[0.51597, 0.50873]` | — |
| **Brain-Only Centroid Delta** | **`[0.003%, 0.015%]`** | **`[0.009%, 0.010%]`** | `< 1.0%` |
| **Brain Bounding Box (`x0,y0,x1,y1`)** | `[0.4719, 0.1222, 0.9427, 0.8833]` (both) | `[0.0685, 0.3271, 0.9167, 0.7510]` (both) | `< 2.0%` diff |
| **BBox Width / Height Diff** | **`0.0% / 0.0%`** | **`0.0% / 0.0%`** | `< 2.0%` |
| **Brain Silhouette IoU** | **`0.99793`** (`123,311` vs `123,219` px) | **`0.99712`** (`120,145` vs `120,076` px) | `>= 0.90` |
| **13-Landmark RMS Displacement** | **`0.005 px` (`0.0004%` diag)** | **`0.007 px` (`0.0006%` diag)** | `< 1.0%` diag |

Visual verification: [`02-desktop-brain-mask-alignment.png`](file:///D:/Datronix-27/reviews/awakening/gate-b1-1/02-desktop-brain-mask-alignment.png), [`03-mobile-brain-mask-alignment.png`](file:///D:/Datronix-27/reviews/awakening/gate-b1-1/03-mobile-brain-mask-alignment.png), and [`04-anatomical-landmark-comparison.png`](file:///D:/Datronix-27/reviews/awakening/gate-b1-1/04-anatomical-landmark-comparison.png).

---

## 3. Secondary Visual Finding (Brainstem Mesh Dissolve)
Although geometric projection (`IoU > 0.997`) is exact, overlaying Blender's full brainstem silhouette onto live `02a1fc8` WebGL ([`02`](file:///D:/Datronix-27/reviews/awakening/gate-b1-1/02-desktop-brain-mask-alignment.png) Panel 2) reveals why Blender's brainstem looked heavier:
- `brainShaders.ts` fades the solid brainstem geometry upward via `smoothstep(0.04, 0.40, stemZ)`, leaving delicate glowing helical brainstem filaments (`Layer6A_BrainstemHelicalTracts`) tapering into empty space.
- Gate B1's `Mat_AnatomicalBrainstem` kept solid volume absorption lower toward the tip (`L9`), making it look thicker and darker. Stage 2 fixes this purely through brainstem shader transparency & strand luminance—no camera shift or mesh alteration is needed.

## 4. Camera Decision
**Preserve `compute_exact_handoff_camera` final F180 camera poses unchanged** for both Desktop and Mobile (`VERTICAL` sensor fit `24mm`, `31.2610mm` lens = `42.0°` vertical FOV). All brain-only alignment targets are already exceeded by >50× margin.
