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
- **Blender:** Not installed on this workstation (offline Cycles rendering is currently blocked until Blender 4.2+ LTS is installed).
- **FFmpeg / FFprobe:** Not installed on this workstation (WebM/MP4 encoding is blocked until FFmpeg is installed).
- **Approval Gate Status:** **Gate A** (Visual Look Development — awaiting owner review).

## Usage (Once Blender & FFmpeg Are Installed)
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
