# Gate C.1 — Desktop Reproduction Report (`880a822`)

**Checkpoint Under Investigation:** `880a822fde02b6b49c1aa8ff790df583987b097e` (`feature/awakening-cinematic`)  
**Controlled Baseline Reference:** `02a1fc8c1f61076ef678dc837a677c6bf0c1b196` (`main` / `v0.2.0-hero-stable`)  
**Reproduction Result:** **Confirmed (100% reproducible on default Windows Google Chrome, Microsoft Edge, and Chromium ANGLE D3D11 across `1920x1080`, `1440x900`, `1280x720`, and `1.25x` DPI scale).**

---

## 1. Workstation Hardware, Display & Browser Environment

Verified directly from Windows WMI/DXGI/NVIDIA-SMI and WebGL `WEBGL_debug_renderer_info`:

| Component | Observed Value |
| :--- | :--- |
| Integrated Display Adapter | `Intel(R) UHD Graphics (0x0000A78B)` — Driver `32.0.101.7088`, active display `1920x1200 @ 165 Hz` |
| Discrete GPU Adapter | `NVIDIA GeForce RTX 5050 Laptop GPU` — Driver `32.0.16.2101` (`621.01`), `8151 MiB` VRAM, reported `1920x1080 @ 60 Hz` |
| Default Windows Browser Path (`chrome.exe`, `msedge.exe`) | Chromium selects **ANGLE Direct3D 11 on Adapter 0 (`Intel(R) UHD Graphics`)**: `Google Inc. (Intel) / ANGLE (Intel, Intel(R) UHD Graphics (0x0000A78B) Direct3D11 vs_5_0 ps_5_0, D3D11)` |
| Vulkan Discrete Backend (`--use-angle=vulkan`) | `Google Inc. (NVIDIA) / ANGLE (NVIDIA, Vulkan 1.4.357 (NVIDIA NVIDIA GeForce RTX 5050 Laptop GPU (0x00002DD8)), NVIDIA)` |
| Browsers Tested | Google Chrome (`C:\Program Files\Google\Chrome\Application\chrome.exe`), Microsoft Edge (`C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`), Playwright Chromium (`D3D11` and `Vulkan`) |

---

## 2. Owner Screen Recording Availability Note

Per Section 4, `.user_uploaded/` in the workspace conversation artifact folder (`C:\Users\Nirubanraaj\.gemini\antigravity\brain\ff7d1619-a7fd-4b7b-aa05-0cb2ae7b9946\.user_uploaded`) was inspected and contains only `media_1796633820401_3921ea63.mp4` (`6,996,063` bytes, timestamp `2026-12-07 14:27:02` from the prior pre-Gate-C session); no Gate C (`880a822`) desktop screen-recording attachment is present locally. All reproduction traces, per-frame telemetry, and [`11-desktop-before-fix.mp4`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/11-desktop-before-fix.mp4) were therefore captured independently under real headed browser runs (`1920x1080`, `1440x900`, `1280x720`, `1.25x` scaling).

---

## 3. Baseline (`02a1fc8`) vs Gate C (`880a822`) Headed Comparison

All tests ran against production builds (`next start`) over clean contexts with monotonic `requestAnimationFrame` delta probing, `PerformanceObserver('longtask')`, and active pointer motion during the post-handoff interval:

| Condition & Backend | Awakening Outcome | Overall P50 / P95 / P99 | Overall Max Gap | `>50ms` / `>100ms` / `>250ms` | Live (`8s+`) P50 / P95 / Max | Live `>100ms` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Baseline `02a1fc8` — Chrome Default (`Intel D3D11`) | No intro | `30.2 / 36.4 / 48.4 ms` | `727.3 ms` *(startup compile)* | `4 / 4 / 2` | `30.2 / 30.5 / 42.3 ms` | **`0`** |
| Baseline `02a1fc8` — Edge Default (`Intel D3D11`) | No intro | `30.1 / 36.48 / 48.6 ms` | `521.0 ms` *(startup compile)* | `5 / 2 / 2` | `30.2 / 39.06 / 48.6 ms` | **`0`** |
| Baseline `02a1fc8` — Chromium (`RTX 5050 Vulkan`) | No intro | `6.1 / 6.1 / 6.2 ms` | `516.1 ms` *(startup compile)* | `3 / 3 / 1` | `6.1 / 6.1 / 6.4 ms` | **`0`** |
| Gate C `880a822` — Chrome Default (`Intel D3D11`, `1920x1080`) | `overall-timeout`, `stallCount=2` | `6.1 / 48.3 / 93.26 ms` | **`3,617.6 ms`** | `34 / 10 / 4` | `18.2 / 54.6 / 3,617.6 ms` | **`7`** |
| Gate C `880a822` — Edge Default (`Intel D3D11`, `1920x1080`) | `overall-timeout`, `stallCount=4` | `6.1 / 30.2 / 62.74 ms` | **`3,090.0 ms`** | `15 / 7 / 4` | `18.2 / 36.4 / 3,090.0 ms` | **`3`** |
| Gate C `880a822` — Chromium `D3D11` (`1920x1080`) | `overall-timeout`, `stallCount=3` | `6.1 / 24.2 / 103.06 ms` | **`4,047.1 ms`** | `30 / 15 / 3` | `12.1 / 97.2 / 4,047.1 ms` | **`12`** |
| Gate C `880a822` — Chromium (`RTX 5050 Vulkan`) | `completed`, `stallCount=0` | `6.1 / 6.1 / 6.4 ms` | `526.7 ms` *(startup compile)* | `3 / 3 / 2` | `6.1 / 6.1 / 12.1 ms` | **`0`** |
| Gate C `880a822` — Chrome Bypassed (`Intel D3D11`) | `session-completed` | `30.3 / 36.5 / 62.59 ms` | `696.7 ms` *(startup compile)* | `7 / 4 / 2` | `30.3 / 36.4 / 42.6 ms` | **`0`** |
| Gate C `880a822` — Chrome (`Intel D3D11`, `1440x900`) | `overall-timeout`, `stallCount=3` | `6.1 / 18.3 / 42.4 ms` | **`3,577.2 ms`** | `12 / 7 / 4` | `6.2 / 26.46 / 3,577.2 ms` | **`4`** |
| Gate C `880a822` — Chrome (`Intel D3D11`, `1280x720`) | `completed`, `stallCount=3` | `6.1 / 18.3 / 45.83 ms` | **`1,629.8 ms`** | `11 / 5 / 3` | `12.1 / 24.3 / 1,629.8 ms` | **`2`** |
| Gate C `880a822` — Chrome (`Intel D3D11`, `1.25x` scale) | `overall-timeout` / fallback | `6.1 / 24.4 / 138.65 ms` | **`3,516.9 ms`** | `21 / 17 / -` | `6.2 / 48.5 / 3,516.9 ms` | **`14`** |

Source data: [`03-gpu-backend-comparison.json`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/03-gpu-backend-comparison.json), [`04-baseline-vs-gate-c-frame-times.png`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/04-baseline-vs-gate-c-frame-times.png).

---

## 4. Exact Observed Visual & Runtime Symptoms

In [`11-desktop-before-fix.mp4`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/11-desktop-before-fix.mp4) and [`05-freeze-event-timeline.png`](file:///d:/Datronix-27/reviews/awakening/gate-c-1/05-freeze-event-timeline.png), four distinct symptoms appear consistently on default Windows desktop browsers:

1. **Pre-Hydration UI Flash (~0.1s):** Before client hydration flips `phase` from `'live'` SSR default to `'loading'`, the full homepage hero chrome (`FloatingNav`, countdown cards, CTA buttons) briefly flashes on initial paint, then is covered black/video.
2. **Startup WebGL Shader Compile Jolt (~0.9s–2.0s):** At ~`t = 0.8s–1.6s` (while `awakening-desktop-opt` video is already playing from `0.0s -> 1.2s`), synchronous Three.js shader/effect-composer compilation (`gl.compile`, `GetProgramiv`) causes a **`650–957 ms` frame freeze** and `676–882 ms` main-thread long task.
3. **Mid-Crossfade Video Freeze (`vTime ~ 5.91s–6.47s`):** Playback runs smoothly through `5.71s`, then within ~`200 ms` of the `5.60s` WebGL wake (`PREWARM_SEC`), Chrome drops `video.readyState` from `4` to `2` (`buffering`) even though `video.buffered = [0, 7.5]` (`100%` in memory). The image visibly freezes on frame ~`6.1s` for `4–6 seconds` until `stall-timeout` or `overall-timeout` aborts the cinematic.
4. **3.09s–4.05s Screen Freeze (`t ~ 12.1s–16.8s`):** Right as the video stalls/finalizes into `live`, `requestAnimationFrame` halts completely for **`3,090 ms` (Edge), `3,617.6 ms` (Chrome), and `4,047.1 ms` (Chromium D3D11)**, followed by a `624–745 ms` aftershock stall before settling at `~22–33 fps` (`Intel UHD` `high` tier).
