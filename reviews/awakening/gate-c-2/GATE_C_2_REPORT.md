# DATRONIX '27 — Gate C.2 Report: Mobile Cinematic Startup Reliability & First-Paint Recovery

**Branch:** `feature/awakening-cinematic`  
**Previous Gate Baselines:** `02a1fc8` (`main` / `v0.2.0-hero-stable`), `880a822` (Gate C), `b206d07` (Gate C.1)  
**Server Verified Against:** Production Next.js server (`npm run start -- -H 0.0.0.0 -p 3006`, isolated from `::1:3000` dev instance)

---

## 1. Executive Summary

Physical testing on Android and iOS identified a blocking startup-sequencing regression where opening the homepage initially displayed a **frozen/static completed hero** and only started the Awakening opening cinematic after a multi-second wait.

Gate C.2 isolated four interacting causes across SSR HTML, CSS delivery, hydration timing, and mobile startup scheduling:

1. **Premature Static Completed Hero in SSR (`phase === "idle"`):** SSR rendered `finalPoster` (`awakening-mobile-final.7538979c.webp`, `200,360` B) together with full hero branding, countdown, CTAs, and navbar, and `1500 ms` `data-awakening-pending` timer expiry in [`src/app/layout.tsx`](file:///d:/Datronix-27/src/app/layout.tsx) deleted the shield whenever mobile/LAN hydration took longer than `1.5s` (`1,959.4 ms -> 3,316.1 ms` frozen exposure at `2 Mbps / 120 ms` RTT, before late intro playback started at `4,305.7 ms`).
2. **External-CSS Dependency on Pre-Hydration Hiding:** Startup hiding rules lived only in [`src/app/globals.css`](file:///d:/Datronix-27/src/app/globals.css), so HTML could paint before external CSS finished downloading.
3. **Unnecessary Mobile `950 ms` WebGL Warmup Hold & Competing Asset Downloads:** Gate C.1's `schedulePlayAfterWarmup` delayed mobile `video.play()` (`882 ms -> 1,861.8 ms` even on unthrottled localhost) while `<NeuralBrainScene>` concurrently fetched `3.01 MB` of WebGL geometry/textures over mobile links (`3` video stalls at `8 Mbps`).
4. **Coarse First-Frame Disclosure & Non-Sticky Terminal Protection:** Visual reveal was keyed to HTMLMediaElement `playing` rather than actual presented pixels (`requestVideoFrameCallback`), and late media callbacks needed strict `sessionId` + terminal-state immunity.

**After Gate C.2 fixes:**
- Zero completed hero exposure before the first presented video frame (`earlyExposedBefore5_5sCount = 0`, `exposedBeforeFirstFrameCount = 0`) across `25 Mbps`, `10 Mbps`, `5 Mbps`, `2 Mbps`, `1 Mbps`, and `400 ms` high-latency mobile runs as well as cold Chrome Mobile (`812.5 ms` 1st frame, down from `1,894.3 ms` in `b206d07`) and cold WebKit `390x844` (`1,614 ms` 1st frame, down from `2,462 ms`).
- **Desktop runtime stability from Gate C.1 is fully preserved:** `180s` Intel UHD D3D11 completes with `8,341` live samples (`18.2 ms` median, `0` spikes `> 250 ms`, `0` post-2s long tasks, `0` stalls), and `180s` NVIDIA RTX 5050 Vulkan runs at `165 FPS` (`26,625` samples, `6.1 ms` median, `0` spikes `> 50 ms`, `0` stalls).

---

## 2. Root-Cause Findings & Reproduction Summary

Full reproduction telemetry and causal breakdown are documented in:
- [`01-mobile-startup-reproduction-report.md`](file:///d:/Datronix-27/reviews/awakening/gate-c-2/01-mobile-startup-reproduction-report.md)
- [`02-root-cause-analysis.md`](file:///d:/Datronix-27/reviews/awakening/gate-c-2/02-root-cause-analysis.md)
- [`03-before-fix-startup-timeline.png`](file:///d:/Datronix-27/reviews/awakening/gate-c-2/03-before-fix-startup-timeline.png)
- [`06-mobile-network-waterfall.json`](file:///d:/Datronix-27/reviews/awakening/gate-c-2/06-mobile-network-waterfall.json)
- [`08-mobile-before-fix.mp4`](file:///d:/Datronix-27/reviews/awakening/gate-c-2/08-mobile-before-fix.mp4)

Server delivery checks verified that [`awakening-mobile-opt.33ca24db.mp4`](file:///d:/Datronix-27/public/assets/cinematic/awakening-mobile-opt.33ca24db.mp4) (`3,673,935` bytes) already has `faststart` (`moov` at byte `32`), responds with `206 Partial Content` + `Accept-Ranges: bytes`, and ships with `Cache-Control: public, max-age=31536000, immutable`. The defect was purely frontend startup sequencing and bandwidth contention.

---

## 3. Architectural Fixes Implemented

1. **Critical Pre-Paint Inline Startup Shield ([`src/app/layout.tsx`](file:///d:/Datronix-27/src/app/layout.tsx), [`src/app/globals.css`](file:///d:/Datronix-27/src/app/globals.css)):**
   - Added a critical inline `<style>` in `<head>` paired with `data-awakening-pending="true"` so `[data-awakening-reveal]`, `.awakening-nav-shell`, and `[data-testid="neural-brain-fallback"]` remain hidden before any external stylesheet loads.
   - Added `#awakening-startup-shield` (`#0D0809` background, subtle crimson radial glow, minimal champagne-gold core spark, and delayed `INITIALIZING INTELLIGENCE` label).
   - Replaced the unconditional `1500 ms` shield removal with a `4200 ms` hydration-failure-only failsafe gated on `!window.__DATRONIX_AWAKENING_HYDRATED__`.
   - SSR initial HTML now omits `awakening-mobile-final.7538979c.webp` and renders only the `4,076`-byte `awakening-mobile-initial.0099c163.webp` initial frame (`mobileFinal in SSR: False`, `mobileInitial in SSR: True`).

2. **First-Frame Video Presentation Lock & Terminal State Immunity ([`src/lib/cinematic/awakening-state.ts`](file:///d:/Datronix-27/src/lib/cinematic/awakening-state.ts)):**
   - Included `"error"` in `isTerminalResolvedPhase` and added `isWaitingForFirstVideoFrame(phase, firstFramePresented)`.
   - Guarded reducer transitions so once a session reaches a resolved terminal phase (`"live"`, `"skipped"`, `"fallback"`, `"error"`), late media/timer events (`MEDIA_READY`, `PLAY_STARTED`, `TIME_UPDATE`, `BUFFERING_START`, `TIMEOUT_OR_FAIL`) cannot reopen the cinematic unless `REPLAY` creates a new session.

3. **Decoupled Mobile Playback & Deferred Mobile WebGL Initialization ([`src/components/cinematic/CinematicHeroGateway.tsx`](file:///d:/Datronix-27/src/components/cinematic/CinematicHeroGateway.tsx)):**
   - Held the startup shield through `useEffect` post-commit (`phase !== "idle"`) and dismissed `#awakening-startup-shield` only after `requestVideoFrameCallback` (`confirmFirstFramePresented`) or immediate terminal bypass/skip/fallback.
   - Removed the `950 ms` WebGL warmup hold on mobile (`isMobileLayoutRef.current`) so `<video>` starts immediately upon `canplay`.
   - Deferred mounting `<NeuralBrainScene>` on eligible mobile layouts until `currentTime >= 1.2s`, `ended`, or `bufferedEndSec >= 7.2s` (or immediately upon skip/bypass), eliminating competition with the `3.67 MB` intro stream over mobile bandwidth.
   - Added `sessionIdRef.current++`, `rVFC`/listener/timer cancellation, and media `src` stripping inside `finalizeCinematicSession` on both `SKIP` and `TIMEOUT_OR_FAIL`.
   - Kept Gate C.1 desktop strategy intact: desktop still uses the `<= 950 ms` warmup hold and wakes continuous `EffectComposer` WebGL at `7.42s` over the calibrated `finalPoster` handoff bridge.

---

## 4. Before vs. After Startup Comparison (Mobile `390x844`)

Source JSONs: [`06-mobile-network-waterfall.json`](file:///d:/Datronix-27/reviews/awakening/gate-c-2/06-mobile-network-waterfall.json) (before) and [`07-mobile-startup-performance.json`](file:///d:/Datronix-27/reviews/awakening/gate-c-2/07-mobile-startup-performance.json) (after), plus [`04-after-fix-startup-timeline.png`](file:///d:/Datronix-27/reviews/awakening/gate-c-2/04-after-fix-startup-timeline.png) and [`05-startup-state-machine-diagram.png`](file:///d:/Datronix-27/reviews/awakening/gate-c-2/05-startup-state-machine-diagram.png).

| Mobile Scenario (`390x844`) | Before (`b206d07` / `880a822`) | After Gate C.2 Fix | Outcome |
| :--- | :--- | :--- | :--- |
| Cold Chrome Mobile (Unthrottled) | `canplay 882 ms`, `play 1,861.8 ms`, 1st frame **`1,894.3 ms`** | `canplay 733.1 ms`, `play 732.9 ms`, 1st frame **`812.5 ms`**, `0` stalls, `0` early exposures | `live` (`completed`) |
| Cold WebKit (`390x844`) | `canplay 2,387 ms`, 1st frame **`2,462 ms`** | `canplay 1,282 ms`, 1st frame **`1,614 ms`**, `0` stalls, `0` early exposures | `live` (`completed`) |
| `25 Mbps` Mobile Emulation | — | `canplay 707.3 ms`, 1st frame **`724.2 ms`**, `0` stalls, `0` early exposures | `live` (`completed`) |
| Wi-Fi (`8 Mbps` before / `10 Mbps` after) | `8 Mbps`: `canplay 1,621.4 ms`, 1st frame `2,071.1 ms`, **`3` stalls** | `10 Mbps`: `canplay 868.7 ms`, 1st frame **`885.0 ms`**, **`0` stalls**, `0` early exposures | `live` (`completed`) |
| `5 Mbps` Mobile Emulation | — | `canplay 1,306.6 ms`, 1st frame **`1,310.0 ms`**, `0` early exposures | `playing` (`eligible`) |
| `2 Mbps / 120 ms` Mobile | **`10` early hero exposures** (`1,959.4 -> 3,316.1 ms`), 1st frame `4,305.7 ms`, `4` stalls | **`0` early exposures**, `canplay 2,856.4 ms`, 1st frame **`2,859.1 ms`**, `0` exposed frames before 1st frame | `buffering` (`eligible`) |
| `1 Mbps` Mobile Emulation | — | `canplay 5,261.3 ms`, 1st frame **`5,291.1 ms`**, **`0` early exposures** | `buffering` (`eligible`) |
| `400 ms` High-Latency Link | — | `canplay 2,963.9 ms`, 1st frame **`2,967.4 ms`**, **`0` stalls**, `0` early exposures | `live` (`completed`) |
| `404` Failed Media (`missing-test-video.mp4`) | — | Clean fallback at **`516.5 ms`**, WebGL mounted (`68 FPS`), no broken overlay | `fallback` (`media-error`) |

### Edge-Case & Session Lifecycle Verification ([`16-responsive-validation.json`](file:///d:/Datronix-27/reviews/awakening/gate-c-2/16-responsive-validation.json))
- **Skip during preparation (`12-mobile-skip-during-preparation.mp4`):** Immediate state `"skipped"`, remains `"skipped"` (`"user-skipped"`) after `6s`.
- **Late media-event protection (`13-mobile-late-event-protection.mp4`):** Startup timeout forces `"fallback"` (`"startup-timeout"`), strips video source (`vPaused: true`, `vSrc: null`, `vCt: 0`), and late media callbacks do not reopen playback.
- **Session lifecycle:** Same-tab reload, returning from `/events`, and browser Back navigation all enter `live` (`reason: "session-completed"`). Blocked `sessionStorage` still plays (`live` / `completed`) without throwing.
- **Responsive Viewports:** `320x568` (`110 FPS`), `390x844` (`68 FPS`), `430x932` (`60 FPS`), `768x1024` (`41 FPS`, desktop layout tier), and `844x390` (`92 FPS`, bypassed via `landscape-mobile-layout`) — all zero overflow and zero page/console errors.
- **All 8 App Routes (`/` through `/command-centre`) & CSS:** Every route returned HTTP `200` with `errors: []`, stylesheets returned `200 text/css; charset=UTF-8`, and the Office Bearers carousel pause button (`carouselPauseBtn: 1`) remained intact.

---

## 5. Desktop Regression & 180-Second GPU Stability ([`17-desktop-performance-regression.json`](file:///d:/Datronix-27/reviews/awakening/gate-c-2/17-desktop-performance-regression.json))

| Check (`1920x1080`) | Result | Intro / Handoff / Live Frame Pacing | Status |
| :--- | :--- | :--- | :--- |
| Chrome Default (`Intel UHD D3D11`) | `live/completed`, `startupMs: 1646`, `0` stalls, `0` errors | Overall median `6.1 ms`, `live8sPlus` median `24.4 ms` (`p95 36.4 ms`, `max 78.9 ms`, `36 FPS`) | Pass |
| Edge Default (`Intel UHD D3D11`) | `live/completed`, `startupMs: 1343`, `0` stalls, `0` errors | Overall median `6.1 ms`, `live8sPlus` median `18.1 ms` (`p95 24.3 ms`, `max 36.3 ms`, `58 FPS`) | Pass |
| Chromium (`NVIDIA RTX 5050 Vulkan`) | `live/completed`, `startupMs: 689`, `0` stalls, `0` errors | Overall median `6.1 ms`, `live8sPlus` median `6.1 ms` (`p95 6.2 ms`, `max 36.4 ms`, `165 FPS`) | Pass |
| 5 Fresh Session Reloads | 5/5 `live/completed`, `0` stalls, `0` errors | Live medians `18.0–18.2 ms` (`p95 24.1–24.2 ms`) | Pass |
| 5 Skip & Replay Cycles | 5/5 clean `skipped` (`user-skipped`) | Clean session increments & video cleanup | Pass |
| **180s Stability — Intel UHD D3D11** | `8,341` live samples, `0` stalls, `0` errors, **`0` post-2s long tasks** | Median **`18.2 ms`** (`47 FPS`), `p95 30.4 ms`, `p99 36.6 ms`, `max 181.8 ms`, `gt250ms: 0` | Pass |
| **180s Stability — RTX 5050 Vulkan** | `26,625` live samples, `0` stalls, `0` errors, **`0` post-2s long tasks** | Median **`6.1 ms`** (`165 FPS`), `p95 6.2 ms`, `p99 24.2 ms`, `max 48.5 ms`, `gt50ms: 0` | Pass |

*(Note: Chrome and Edge initial `> 250 ms` frame deltas occurred strictly during pre-playback `phase: "loading"` asset/module hydration at `t <= 2.1s`, with zero stalls once playback started and smooth `handoff5to9s` maxima of `78.9 ms` / `54.5 ms`.)*

---

## 6. Automated Code Checks ([`18-automated-test-results.json`](file:///d:/Datronix-27/reviews/awakening/gate-c-2/18-automated-test-results.json))

- `npm run typecheck`: **Passed** (`0` errors).
- `npm run lint`: **Passed** (`0` errors, `0` warnings).
- `npm run build`: **Passed** (`11/11` static pages).
- `src/lib/cinematic/__tests__/awakening.test.ts` (`node --test`): **Passed (`12/12` tests across `4` suites, `0` failed, `0` skipped)**, including 3 new Gate C.2 startup-shield, terminal-state late-event immunity, and orientation/replay tests.

---

## 7. Honest Physical Mobile Testing Limitation & Owner Verification Guide

Desktop mobile emulation (Chromium DevTools CDP throttling and Playwright WebKit `390x844`) does not test real iOS Safari (`WKWebView` / CoreMedia HTTP byte-range decoder) or physical Android Chrome hardware decoding over LAN/cellular links. While emulator and WebKit telemetry verify that SSR no longer leaks the final poster, CSS hiding applies pre-paint, and first-frame shield dismissal + mobile WebGL deferral behave deterministically, **final hardware confirmation requires opening the production build on physical Android and iOS devices.**

### Owner Physical-Device Check Procedure
1. Ensure **only** the production Next.js server is exposed on the LAN (stop any conflicting `next dev` process on `:3000`, run `npm run build`, then `npm run start -- -H 0.0.0.0 -p 3000`).
2. On iPhone (Safari + private tab) and Android (Chrome + incognito tab), open `http://<LAN-IP>:3000/?debug=1`.
3. Confirm that on initial page paint you see only the dark `#0D0809` awakening shield (subtle crimson glow + champagne spark, never a flash of the finished brain hero or navbar), followed immediately by the opening cinematic from frame 0, then the smooth fade into the interactive WebGL brain at `~6.80–7.50s`.
4. Tap **Skip intro** during the first second and confirm immediate transition with no delayed intro replay.
5. Reload once in the same tab and verify the returning-session bypass loads the interactive hero immediately (`reason: "session-completed"`).

---

## 8. Deliverables Index (`reviews/awakening/gate-c-2/`)

All 19 Gate C.2 deliverables are present under [`reviews/awakening/gate-c-2/`](file:///d:/Datronix-27/reviews/awakening/gate-c-2):
- `01-mobile-startup-reproduction-report.md`
- `02-root-cause-analysis.md`
- `03-before-fix-startup-timeline.png`
- `04-after-fix-startup-timeline.png`
- `05-startup-state-machine-diagram.png`
- `06-mobile-network-waterfall.json`
- `07-mobile-startup-performance.json`
- `08-mobile-before-fix.mp4` *(gitignored binary, local evidence)*
- `09-mobile-after-fix-cold-cache.mp4` *(gitignored)*
- `10-mobile-after-fix-warm-cache.mp4` *(gitignored)*
- `11-mobile-slow-network-bypass.mp4` *(gitignored)*
- `12-mobile-skip-during-preparation.mp4` *(gitignored)*
- `13-mobile-late-event-protection.mp4` *(gitignored)*
- `14-desktop-regression-validation.mp4` *(gitignored)*
- `15-mobile-visual-preservation.png`
- `16-responsive-validation.json`
- `17-desktop-performance-regression.json`
- `18-automated-test-results.json`
- `GATE_C_2_REPORT.md`
