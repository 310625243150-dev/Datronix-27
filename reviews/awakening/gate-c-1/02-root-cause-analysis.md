# Gate C.1 — Forensic Root-Cause Analysis (`880a822`)

**Artifact Companion:** [`01-desktop-reproduction-report.md`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/01-desktop-reproduction-report.md), [`05-freeze-event-timeline.png`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/05-freeze-event-timeline.png), [`07-video-webgl-concurrency-analysis.png`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/07-video-webgl-concurrency-analysis.png)

---

## 1. Confirmed Root Causes (Trace- & Ablation-Proven)

### Root Cause #1 (Primary Blocker — `3.09–4.05s` Freeze + `5.9–6.4s` Video Stall): D3D11 GPU Command Queue & `DXGISwapChainImageBacking::Present` Saturation on Concurrent WebGL Wake + `<video>` Composition
Chromium runs default desktop Windows browsers (`chrome.exe`, `msedge.exe`) on the primary Optimus display GPU (**Intel(R) UHD Graphics, ANGLE D3D11**).

- **Why Mobile & Vulkan Masked This:**
  - Physical Android/iOS run at lower pixel counts / unified tile-based GPUs on mobile tiers, with mobile `qualityTier` caps.
  - `--use-angle=vulkan` routes to the discrete **NVIDIA RTX 5050 Laptop GPU** (`6.1 ms` vsync, `< 2 ms` WebGL GPU time, zero freezes after startup).
- **What Actually Happened in Gate C (`880a822`) on Intel UHD D3D11:**
  1. At `sceneReady` (`~1.6s`), `CinematicHeroGateway` sets `pauseWebglForEarlyVideo(true)`, switching `<Canvas>` to `frameloop="demand"`. During `1.6s -> 5.6s`, `<video>` plays alone with **zero stalls**.
  2. At **`video.currentTime = 5.60s`** (`PREWARM_SEC`), `CinematicHeroGateway` flips `webglActive = true` (`frameloop="always"`) while the `1920x1080` `<video>` is still decoding and presenting on the **same Intel UHD D3D11 GPU** (plus full-screen CSS `opacity` crossfade over the live `<Canvas>`).
  3. On Intel UHD D3D11, `high` tier renders (`1905x1080`, `bloomResolutionScale: 1.0` with 11-pass `UnrealBloomPass`, `19,091` particles + `30,486` pathway segments = **`~30.3 ms` per GPU frame**, exceeding both the `165 Hz` (`6.06 ms`) and `60 Hz` (`16.67 ms`) display cadence).
  4. Chromium's DevTools/GPU trace (`devtools.timeline,gpu,viz`) directly captured the cascading stall immediately after WebGL woke up at `5.60s`:
     - Renderer WebGL thread hit `CommandBufferHelper::WaitForAvailableEntries1` / `CommandBufferProxyImpl::WaitForGetOffset` (`30.4–56.7 ms` synchronous command-buffer ring exhaustion).
     - `viz` / GPU thread `SkiaOutputDevice->ScheduleOverlays()` / `DXGISwapChainImageBacking::Present` backed up to **`83.0–133.8 ms`** repeatedly (`t ~ 9s–11s`), starving the video presentation clock so Chrome fired `waiting` (`buffering` at `vTime = 5.91–6.47s` despite `buffered = [0, 7.5]`).
     - Upon `overall-timeout` / `stall-timeout` transitioning `phase -> 'live'` (mounting/revealing UI + flushing the backed-up D3D11 SwapChain queue), **`DXGISwapChainImageBacking::Present` in the GPU process hung for `3,101.2–3,149.7 ms`**, blocking rAF and main-thread commit for **`3,497–4,047 ms`**.
- **Controlled Ablation Proof ([`07-video-webgl-concurrency-analysis.png`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/07-video-webgl-concurrency-analysis.png)):**
  - `X1` (Plain `<video>` without WebGL `<Canvas>`): `7.5s` finishes cleanly in `7.675s`, **`0` dropped frames, `0` stalls**.
  - `X3` (Click Skip at `2s`, before `5.6s` wake): **`0` freezes** (`max = 48.5 ms` in `live`).
  - `T2` (**Identical Gate C build, ONLY suppressing WebGL `drawArrays`/`drawElements` overlap during `video >= 5.5s` until `ended`**): **`reason = 'completed'`, `stallCount = 0`, live `max = 36.7 ms`, `0` >50ms spikes after `1.6s` compile!!**

### Root Cause #2 (`650–957 ms` Startup Jolt + UI FOUC): Concurrent WebGL Shader Compilation & Unpinned Initial SSR Phase
1. `CinematicHeroGateway` initializes `phase` as `'live'` on SSR/initial client render (`CinematicHeroGateway.tsx`), briefly flashing the homepage hero DOM before `useEffect` resets to `'loading'` (visible in Frame 1 of `before_fix_frames_sheet.png`).
2. `NeuralBrainScene` compiles all shaders (`ShaderMaterial` + `EffectComposer` + `UnrealBloomPass` + `warmup`) synchronously inside Three's first render frame (`FunctionCall eU: 650.3–694.8 ms`, including synchronous `GLES2Implementation::GetProgramiv` GPU wait `93.9–104.9 ms` + `GLES2::GetString` `186.7 ms`). This happens at `t ~ 0.9–1.7s` right while `<video>` is already playing (`vt ~ 0.9s`), freezing `<video>` playback for nearly a second.

### Root Cause #3 (`CinematicHeroGateway.tsx` State & Effect Churn)
The main `<video>` `useEffect` dependency array includes `[awakening.phase, awakening.reason, awakening.sessionId, ...]`, tearing down and re-binding all 9 media event listeners + restarting `requestAnimationFrame(stepTimeline)` on every phase transition (`loading -> ready -> playing -> buffering -> crossfading`). During GPU stalls, repeated `waiting -> playing -> waiting` thrashing re-runs effect cleanup and DOM reveals every few frames.

### Root Cause #4 (`high` Tier Intel UHD Frame Time ~ `30.3 ms` + `backdrop-filter: blur`)
Even in `02a1fc8` baseline and bypassed mode (`chrome_default_bypassed`), default desktop Chrome (`Intel UHD D3D11`) renders `live` at **`30.2–30.3 ms` median (`33 FPS`)** — exceeding the `16.67 ms` (`60 FPS`) and `20 ms` P95 desktop targets — because:
- `high` tier runs `UnrealBloomPass` with `bloomResolutionScale: 1.0` (`11` full-res `1905x1080` Gaussian/mip passes).
- Four countdown cards + `FloatingNav` apply `backdrop-filter: blur(14px)` (`.burgundy-glass`) over the continuously animating WebGL canvas (`gatec_no_backdrop_blur` reduced live `medianMs` from `30.3 ms` to `24.3 ms`).

---

## 2. Hypotheses Explicitly Tested and Rejected

| Candidate Hypothesis | Experimental Test | Result & Rejection Proof |
| :--- | :--- | :--- |
| Desktop MP4 B-frames / 5s GOP caused decoder lockup | `swap_video_to_mobile_mp4` (served `awakening-mobile-opt` via route) + `X1` plain HTML `<video>` | `X1` decoded desktop MP4 at `0` drops; mobile MP4 still froze **`3,469.9 ms`** when WebGL woke at `5.6s`. **Rejected.** |
| `video.removeAttribute('src'); video.load()` teardown lock | `D1`: blocked post-init `.load()` teardown in `chrome_default` | Still hit `overall-timeout`, `stallCount=3`, **`3,401.0 ms`** freeze. **Rejected.** |
| Windows DirectComposition hardware video overlay promotion | `chrome_no_dc_video_overlays` (`--disable-direct-composition-video-overlays`) | Still stalled at `6.24s` and froze **`3,482.6 ms`**. **Rejected.** |
| Hardware `D3D11VideoDecoder` DXVA crash alone | `chrome_no_d3d11_video_decoder` (`--disable-features=D3D11VideoDecoder`, forced CPU SW decode) | Still stalled at `6.19s` (`buffering`) and froze **`3,390.3 ms`**. **Rejected.** |
| `backdrop-filter: blur` alone caused the `3s` freeze | `D2`: CSS-stripped all `backdrop-filter` | Eliminated the `3s` `overall-timeout` cliff (`reason='completed'`) and sped up live by `6 ms/frame`, but **still** hit `1,023.9 ms` + `606 ms` stalls during `5.6s–7.4s` WebGL+video overlap (`stallCount=4`). **Insufficient alone.** |
| Reducing canvas DPR alone (`0.65x` / `0.50x`) prevents video+WebGL freeze | `E1` (`0.65x` -> `55 fps`), `T1` (`0.50x` -> `65 fps`) | Still triggered `buffering` at `vTime=6.4s` and **`1,223.9–1,647.8 ms`** freezes when WebGL bloom overlapped active `<video>` playback at `5.6s`. **Insufficient alone.** |

---

## 3. Section 14 Photometric Crossfade Documentation Discrepancy Confirmed

Earlier Gate C documentation described the CSS fade blend (`video` layer at `opacity: 1 - w` layered over opaque `#0D0809` WebGL canvas at `opacity: 1`) as `video * (1 - w) + live * 1`. Physically, standard `source-over` CSS alpha compositing of an opaque top `<video>` at alpha `(1 - w)` over an opaque bottom canvas yields:
$$\text{output} = \text{video} \cdot (1 - w) + \text{live} \cdot w$$
Notice the runtime itself (`videoOpacity = 1 - w`, canvas underneath) implements standard CSS `source-over` blending cleanly, only the formula text needed correction.

---

## 4. Minimal, Evidence-Driven Fix Design

1. **Decouple WebGL Rendering from Active `<video>` Decoding & Presentation:**
   - Do **not** wake continuous `frameloop="always"` 3D `EffectComposer` rendering (`webglActive`) at `5.60s` while `<video>` is actively decoding on Intel D3D11!
   - Instead: compile/warm WebGL **quietly** (`paused` after 1-frame warm render or staggered before video handoff / pre-loaded poster ready), use the crisp GPU-matched `<img src={finalPoster} />` + WebGL static first frame behind the crossfade (`0.6s -> 7.5s` or cleanly fade `<video>` out -> start continuous live WebGL `requestAnimationFrame` cleanly right when `<video>` reaches final frame / ends or paused!) — wait: verify visually so there is **zero visible pop** AND **zero WebGL+Video D3D11 queue overlap**!
   - Keep refs for `awakening` state & callbacks inside `CinematicHeroGateway` so `<video>` event listeners bind **once per session**, never tearing down on `playing <-> buffering <-> crossfading` transitions.
   - Eliminate SSR initial hero FOUC cleanly on desktop/mobile first-visit sessions while preserving fallback accessibility / SSR semantics (`no-js` / `reduced-motion` safe).
2. **Optimize Live Desktop GPU Frame Pacing (`<= 16–20 ms` on Intel UHD D3D11 Without Degrading Visuals):**
   - Inspect Intel/integrated GPU renderer string or frame-time EMA adaptive control in `NeuralBrainScene`:
     - Lower `bloomResolutionScale` on `UnrealBloomPass` from `1.0` to `0.5` on integrated/D3D11 GPUs (or all GPUs — half-res HDR bloom blur passes look virtually identical while saving **~75% of bloom fragment fill-rate**!)
     - If measured live GPU frame time EMA exceeds `22 ms` (e.g., Intel UHD @ `1920x1080`), smoothly trim DPR cap (`<= 0.85`) or switch `.burgundy-glass` blur / bloom pass intensity cleanly while preserving full `19,091` particles + `30,486` pathways + golden brain aesthetic on RTX/discrete GPUs (`6.1 ms`)!
   - Keep `mobile` profile/visuals untouched (`awakening-mobile-opt.33ca24db.mp4`, mobile quality tiers, mobile visual parity preserved).
