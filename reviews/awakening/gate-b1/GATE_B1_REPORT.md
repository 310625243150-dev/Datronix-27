# DATRONIX '27 — Gate B1: The Awakening Cinematic Previsualization Report

**Branch:** `feature/awakening-cinematic`  
**Approved Hero Baseline:** `02a1fc8` (`v0.2.0-hero-stable`)  
**Status:** **Gate B1 Previsualization Complete — Awaiting Project Owner Review**  
**Scope Boundary:** Offline Blender previsualization & alignment verification only. Zero changes to `main`, `v0.2.0-hero-stable`, `src/`, or `public/`.

---

## 1. Narrative & 5-Act Temporal Structure (7.50s / 180 Frames @ 24 FPS)
| Act | Window | Frames | Visual Choreography & Intent |
| :--- | :--- | :--- | :--- |
| **Act I — The Spark** | `0.00s – 1.00s` | `F001 – F024` | Macro obsidian darkness (`#0D0809`), single igniting golden seed spark, soft ambient ember field, restrained dolly creep (`54mm -> 50mm`). |
| **Act II — Convergence** | `1.00s – 2.40s` | `F024 – F058` | Golden particles converge inward along curved orbital arcs; deep crimson atmospheric gradient (`#241015` / `#9B1B30`) rises as `LayerWeight(Facing)^6.5` halo forms. |
| **Act III — Formation** | `2.40s – 3.80s` | `F058 – F091` | Radial `AwakeningReveal` illuminates cortical fold contours (`CorticalSulc`), `113` primary optical trunks, `1,231` secondary branches, and `47` synaptic hubs. |
| **Act IV — Awakening** | `3.80s – 5.50s` | `F091 – F132` | Bilateral hemispheres, cerebellum (`616` folia arcs), and helical brainstem dissolve ignite under volumetric deep-burgundy glass & champagne-gold waves. |
| **Act V — Revelation** | `5.50s – 7.50s` | `F132 – F180` | Decelerates (`5.5–6.8s`) into exact `02a1fc8` composition and holds (`6.8–7.5s`) for seamless `~0.7s` Gate C crossfade (`ZERO` baked HTML/UI text in raw MP4s). |

---

## 2. Blender-to-WebGL Camera & Framing Handoff Verification
Both Desktop and Mobile sequences solve their final camera pose mathematically (`VERTICAL` sensor fit `24.0mm`, lens `31.261mm` = `42.0°` vertical FOV) against the live `02a1fc8` Three.js scene via `bl = (three.x, -three.z, three.y)` ([handoff-manifest.json](./handoff-manifest.json)):

- **Desktop (`16:9`, `960×540` preview matching `1920×1080` target):**
  - Final Three.js Brain Pos `[1.84869, 0.22, 0.0]`, Scale `2.04701`, Euler `[-0.045, -1.177, 0.0]` rad -> Blender Cam `[2.5632, -2.0361, -0.1993]`.
  - Measured `centroidDeltaNorm`: `[0.1006, 0.0423]`, `meanAbsDiffRgb`: `21.58` (difference reflects desktop left-viewport curved WebGL streams in `02a1fc8` vs darker Cycles glass interior contrast).
  - Visual 50/50 split check: [11-desktop-blender-vs-webgl-handoff.png](./11-desktop-blender-vs-webgl-handoff.png).
- **Mobile (`9:16`, `540×960` native portrait — never cropped from Desktop):**
  - Final Three.js Brain Pos `[0.05, -0.04, 0.0]`, Scale `1.2519`, Euler `[-0.045, -1.177, 0.0]` rad -> Blender Cam `[5.1113, -2.1662, -0.0656]`.
  - Measured `centroidDeltaNorm`: `[0.0015, 0.0039]`, `meanAbsDiffRgb`: `26.03` (near-zero centroid offset; pixel-accurate cortical outline continuity across split boundary).
  - Visual 50/50 split check: [12-mobile-blender-vs-webgl-handoff.png](./12-mobile-blender-vs-webgl-handoff.png).

---

## 3. Render Telemetry & Deliverable Validation (`render-performance.json`)
- **Engine:** `Blender 5.3.0` Cycles (`OPTIX` on `NVIDIA GeForce RTX 5050 Laptop GPU`, AgX `Medium High Contrast`, exposure `-0.18`).
- **Desktop Sequence (`09-desktop-cinematic-preview.mp4`):**
  - `180 / 180` frames valid, `0` missing, `0` dimension mismatches, `0` unintended white spikes.
  - Mean luma curve: `F001 = 0.08`, peak `31.3` (`F144`), final `F180 = 30.15`.
  - FFprobe verified: `960×540`, `24/1` fps, `180` frames, `7.5s`, `4,707,465` bytes (`4.489 MiB`), peak OptiX VRAM during final resume batch `937 MiB`.
- **Mobile Sequence (`10-mobile-cinematic-preview.mp4`):**
  - `180 / 180` frames valid, `0` missing, `0` dimension mismatches, `0` unintended white spikes.
  - Mean luma curve: `F001 = 0.08`, peak `36.19` (`F100`), final `F180 = 30.43`.
  - FFprobe verified: `540×960`, `24/1` fps, `180` frames, `7.5s`, `4,828,904` bytes (`4.605 MiB`), peak OptiX VRAM during final resume batch `1021 MiB`.
- **Optional Audio & Sound Cue Sheet:**
  - [sound-design-cue-sheet.md](./sound-design-cue-sheet.md) + clean-room synthesized `awakening-preview-audio.wav` (`48 kHz` stereo, `7.5s`, `1,440,044` bytes; excluded from Git tracking alongside `*.mp4` and `cinematic/.renders/`).

---

## 4. Regression & Security Verification
- `git diff --name-only 02a1fc8` confirmed zero changes to `src/`, `public/`, or `package.json`.
- `npm run typecheck`, `npm run lint`, and `npm run build` exited `0` (`11/11` pages built).
- Live Playwright check on `http://localhost:3000` verified HTTP `200` across all 8 routes (`/`, `/events`, `/trifecta`, `/command-centre`, `/dashboard`, `/admin`, `/coordinator`, `/registration`), desktop & mobile hero `<canvas>` rendering, navbar logo, and Office Bearers Pause/Play control with `0` console/page errors.

---

## 5. Next Gate (Deferred Pending Owner Approval)
- **Gate B2:** Production `1920×1080` Desktop & `1080×1920` Mobile (`30 fps` / `225` frames, motion blur shutter `0.3`, adaptive `64–128` OptiX samples, VP9 WebM + H.264 MP4 target budgets).
- **Gate C:** Website HTML5 `<video>` playback controller (`Skip Intro` + `Esc`, `sessionStorage`), `6.8–7.5s` WebGL crossfade, and ScrollTrigger Neural Passage.
