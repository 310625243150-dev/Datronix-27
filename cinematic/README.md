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
- **Approval Gate Status:** **Gate C + Gate C.1 + Gate C.2 Complete on `feature/awakening-cinematic`** (`Gate D` deferred; `Gate E1` / owner physical iOS & Android confirmation pending).

## Gate C.2 Mobile Startup Reliability & First-Paint QA (`scripts/diag_gate_c2.py`, `scripts/verify_gate_c2_after_fix.py`)
```bash
# 1. Reproduce & compare Gate C vs Gate C.1 mobile startup waterfalls
python cinematic/scripts/diag_gate_c2.py

# 2. Verify mobile network matrix (1-25 Mbps, 400ms RTT, WebKit, skip/late-event, 5 viewports, 8 routes) and 180s desktop regression
python cinematic/scripts/verify_gate_c2_after_fix.py --stage all
```

## Gate C.1 Desktop Runtime Stability & Frame-Pacing QA (`scripts/diag_gate_c1.py`, `scripts/verify_gate_c1_after_fix.py`)
```bash
# 1. Reproduce & compare desktop frame pacing across Chrome, Edge, D3D11, Vulkan
python cinematic/scripts/diag_gate_c1.py

# 2. Verify full post-fix matrix, 180s desktop / 120s mobile stability, context loss & 8 routes
python cinematic/scripts/verify_gate_c1_after_fix.py --stage all
```

## Gate C Website Integration & QA (`src/components/cinematic/CinematicHeroGateway.tsx`, `scripts/qa_gate_c_integration.py`)
```bash
# 1. Run TypeScript Awakening unit tests & quality gates
npx tsc src/lib/cinematic/__tests__/awakening.test.ts --rootDir src --outDir /tmp/aw-test --module commonjs --moduleResolution node --target ES2022 --esModuleInterop --strict --skipLibCheck --noUncheckedIndexedAccess
node --test /tmp/aw-test/lib/cinematic/__tests__/awakening.test.js
npm run typecheck
npm run lint
npm run build

# 2. Execute end-to-end Gate C browser, CDP network, crossfade, and 120s stability QA against `npm run start`
python cinematic/scripts/qa_gate_c_integration.py
```

## Gate B2 Production & Delivery Pipeline (`scripts/render_awakening_gate_b2.py`, `scripts/build_gate_b2_delivery_and_qa.py`)
```bash
# 1. Verify B1.2 dependency hashes, reuse F166-F225, and render boundary checks
blender -b --python cinematic/scripts/render_awakening_gate_b2.py -- --mode preflight-and-reuse
blender -b --python cinematic/scripts/render_awakening_gate_b2.py -- --mode render-checks

# 2. Render remaining F001-F165 Full-HD (1920x1080 & 1080x1920 @ 30 FPS) masters atomically
blender -b --python cinematic/scripts/render_awakening_gate_b2.py -- --mode render --comp desktop --start 1 --end 165 --batch-size 20
blender -b --python cinematic/scripts/render_awakening_gate_b2.py -- --mode render --comp mobile --start 1 --end 165 --batch-size 20

# 3. Validate 225+225 PNG masters, benchmark H.264/VP9/AV1, build WebP posters & run browser/CDP/crossfade QA
python cinematic/scripts/build_gate_b2_delivery_and_qa.py --stage validate-masters
python cinematic/scripts/build_gate_b2_delivery_and_qa.py --stage encode-and-benchmark
python cinematic/scripts/build_gate_b2_delivery_and_qa.py --stage browser-network-crossfade
```

## Gate B1.2 Photometric Calibration Reference (`build_awakening_gate_b1_2.py`)
```bash
blender -b --python cinematic/build_awakening_gate_b1_2.py -- --mode setup
blender -b --python cinematic/build_awakening_gate_b1_2.py -- --mode render-f225 --comp both
blender -b --python cinematic/build_awakening_gate_b1_2.py -- --mode render-tail --comp both
python cinematic/build_gate_b1_2_diagnostics_and_handoff.py --stage full-qa
```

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
