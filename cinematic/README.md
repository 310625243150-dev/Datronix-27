# DATRONIX '27 — Hybrid Cinematic Pipeline (`cinematic/`)

This directory contains the reproducible offline Blender/Cycles scene specification, build scripts, render runners, FFmpeg media encoder, and licensing audit for **The Genesis of Intelligence** (Phase 2.2).

## Coordinate & Camera Parity (Blender Z-Up <-> Three.js Y-Up)
Both the offline Blender pipeline and the live React Three Fiber scene read from [scene-manifest.json](./scene-manifest.json):
- **Three.js (Y-up, `+Z` toward viewer):** `(x_t, y_t, z_t)`
- **Blender (Z-up, `-Y` toward viewer / `+Y` into screen):**
  - `x_b = x_t`
  - `y_b = -z_t`
  - `z_b = y_t`
- **Camera Focal Length <-> Vertical FOV:**
  - `sensor_height = 20.25 mm` (16:9 36mm-wide full-frame crop)
  - `vertical_fov_deg = 2 * atan(sensor_height / (2 * focal_length_mm))` -> `26.99 mm` lens ≈ `41.1°` / `26.38 mm` ≈ `42.0°` vertical FOV.

## Current Environment Audit Status
- **Blender:** Verified **Blender 5.3.0** (`NVIDIA GeForce RTX 5050 Laptop GPU`, `OPTIX` backend).
- **FFmpeg / FFprobe:** Verified **FFmpeg 9.1** & **FFprobe 9.1**.
- **Approval Gate Status:** **Gate B1.1 Refined Previsualization Complete on `feature/awakening-cinematic`** (awaiting owner review before Gate B2 production renders & Gate C website integration).

## Gate B1.1 Refined Awakening Pipeline (`build_awakening_gate_b1_1.py`)
```bash
# 1. Stage 1 isolated brain-only mask & landmark alignment audit
blender -b --python cinematic/stage1_alignment_diagnostics.py -- --mode blender
python cinematic/stage1_alignment_diagnostics.py -- --mode analyze

# 2. Fast lookdev & keyframes + Stage 3 contiguous 24fps Act II-IV motion tests
blender -b --python cinematic/build_awakening_gate_b1_1.py -- --mode lookdev
blender -b --python cinematic/build_awakening_gate_b1_1.py -- --mode keyframes
blender -b --python cinematic/build_awakening_gate_b1_1.py -- --mode motion-tests

# 3. Render 180-frame v2 sequences + Stage 4 crossfade sims + Stage 5 deliverables
blender -b --python cinematic/build_awakening_gate_b1_1.py -- --mode desktop
blender -b --python cinematic/build_awakening_gate_b1_1.py -- --mode mobile
python cinematic/build_gate_b1_1_diagnostics_and_handoff.py --mode crossfade-sim
python cinematic/build_gate_b1_1_diagnostics_and_handoff.py --mode final-v2
```

## Gate B1 Awakening Previsualization (`build_awakening_gate_b1.py`)
```bash
# 1. Generate desktop & mobile .blend rigs plus calibrated 6 keyframe PNGs
blender -b --python cinematic/build_awakening_gate_b1.py -- --mode keyframes

# 2. Render 180-frame Desktop (960x540 @ 24fps) and Mobile (540x960 @ 24fps) sequences
blender -b --python cinematic/build_awakening_gate_b1.py -- --mode desktop
blender -b --python cinematic/build_awakening_gate_b1.py -- --mode mobile

# 3. Assemble H.264 MP4 previews, storyboards, WebGL handoff checks, diagrams, audio WAV & manifests
python cinematic/build_gate_b1_deliverables.py
```

## Legacy Gate A / B / C Planned Runner Reference
```bash
# 1. Generate low-res Gate A offline stills (desktop + mobile)
blender --background --python cinematic/render-preview.py -- --mode stills

# 2. Generate low-res Gate B 7.5s preview animation
blender --background --python cinematic/render-preview.py -- --mode animation

# 3. Render final 30fps EXR/PNG sequences (Gate C)
blender --background --python cinematic/render-final.py

# 4. Encode WebM, MP4, and WebP posters into public/assets/cinematic/
node cinematic/encode-media.mjs
```
