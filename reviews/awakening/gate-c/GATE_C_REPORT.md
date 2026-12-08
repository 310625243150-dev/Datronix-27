# DATRONIX '27 — Gate C Seamless Cinematic Website Integration Report

**Project:** DATRONIX '27 — Department of AI & Data Science, Easwari Engineering College (February 12, 2027)  
**Experience:** *The Awakening — Genesis of Intelligence* (`7.5s` @ `30 FPS`, `225` frames)  
**Branch:** `feature/awakening-cinematic` (started from approved Gate B2 `092eafa`)  
**Frozen Website Baseline:** `02a1fc8` (`main` & `v0.2.0-hero-stable` preserved untouched)  

---

## 1. Executive Summary

Gate C seamlessly integrates the approved Gate B2 production Awakening cinematic into the live Datronix '27 homepage (`/`), synchronized to real HTML branding reveal (`5.50–7.50s`) and handing off into the persistent interactive WebGL neural brain (`NeuralBrainScene`) via a `0.70s` `B_smoothstep` video-only opacity fade (`6.80–7.50s`) over an opaque WebGL canvas.

- **Single Integration Boundary:** `CinematicHeroGateway` (`src/components/cinematic/CinematicHeroGateway.tsx`) owns the 13-state session-isolated Awakening controller, responsive policy engine, playback-synchronized CSS custom-property timeline, and accessible `AwakeningControls`. Legacy `AwakeningOverlay.tsx` & `ReactorScene.tsx` remain unmounted.
- **Content-Hashed Delivery Package:** `8` Gate B2 delivery files (`8,976,285` B / `8.56 MiB` total) imported verbatim into `public/assets/cinematic/` with immutable caching (`Cache-Control: public, max-age=31536000, immutable`) scoped strictly to content-hashed filenames in `next.config.ts`.
- **Single-Asset Loading:** Desktop loads `awakening-desktop-initial.ac967f3c.webp` (`3.78 KB`) + `awakening-desktop-opt.746d8bc0.mp4` (`4,681,844` B); Mobile loads `awakening-mobile-initial.0099c163.webp` (`3.78 KB`) + `awakening-mobile-opt.33ca24db.mp4` (`3,673,935` B). Optional audio (`106,306` B Opus WebM / `90,812` B AAC M4A) is fetched **only** when the visitor clicks `Enable cinematic sound`.

---

## 2. Imported Runtime Assets (`03-production-asset-import.json`)

| Public Path (`/assets/cinematic/...`) | Type | Dimensions | Size Bytes | SHA-256 (prefix) |
| :--- | :--- | :--- | :--- | :--- |
| `awakening-desktop-opt.746d8bc0.mp4` | H.264 High@4.1 (silent) | `1920×1080` (`30fps`, `7.5s`) | `4,681,844` B | `746d8bc0` |
| `awakening-mobile-opt.33ca24db.mp4` | H.264 High@4.1 (silent) | `900×1600` (`30fps`, `7.5s`) | `3,673,935` B | `33ca24db` |
| `awakening-desktop-initial.ac967f3c.webp` | WebP macro dark poster | `1920×1080` | `3,776` B | `ac967f3c` |
| `awakening-mobile-initial.0099c163.webp` | WebP macro dark poster | `1080×1920` | `3,776` B | `0099c163` |
| `awakening-desktop-final.52864a47.webp` | WebP Revelation fallback | `1920×1080` | `215,776` B | `52864a47` |
| `awakening-mobile-final.7538979c.webp` | WebP Revelation fallback | `1080×1920` | `200,060` B | `7538979c` |
| `awakening-audio-opt.c1e387ec.webm` | Opus `96k` optional audio | — | `106,306` B | `c1e387ec` |
| `awakening-audio-opt.0bc72508.m4a` | AAC `96k` optional audio (Safari) | — | `90,812` B | `0bc72508` |

---

## 3. Website Integration Verification Results (`reviews/awakening/gate-c/`)

- **HTTP & Caching (`browser-playback-validation.json`):** `200` on all 8 hashed assets (`immutable` cache header) + `206` byte-range partial responses on `.mp4` (`65,536` B range verified); `/assets/cinematic/README.md` returned `max-age=0`.
- **Desktop (`1920×1080`, `high`) & Mobile (`390×844` DPR 2, `mobile-high`) End-to-End Handoff:**
  - Desktop composite luminance: `2.40` (Spark `0.56s`) -> `35.53` (Revelation `5.86s`, Brain `65.36`, Bg `15.41`) -> `39.21` (Mid crossfade) -> `36.57` (Live hero, Brain `66.61`, Bg `24.05`, `0` dropped frames, `startup = 484 ms`, `0` errors).
  - Mobile composite luminance: `44.98` (Revelation `5.86s`, Brain `82.07`, Bg `16.88`) -> `49.38` (Mid crossfade) -> `46.85` (Live hero, Brain `84.98`, Bg `21.70`, `0` dropped frames, `startup = 147 ms`, `0` errors).
- **Skip, Esc, Replay, Session, Deep Links & Audio (`accessibility-validation.json`):**
  - Clicking `Skip intro` (with focus) immediately settled to `skipped`, moved focus cleanly to `#hero-primary-cta` without scroll jump (`scrollY = 0`), marked `datronix:awakening:gate-b2:completed = "true"`.
  - Refreshing `/` and navigating `/events -> /` bypassed intro with `0` `.mp4` or audio downloads.
  - Clicking `Replay intro` started `sessionId = 2` cleanly from warm cache (`startupMs = 90`), `Enable cinematic sound` fetched `awakening-audio-opt.*` on demand, and `Escape` skipped cleanly while active (stopping audio).
  - `/#the-arena` and `prefers-reduced-motion: reduce` bypassed video download completely (`replayAria = "Replay intro (plays motion)"`).
- **Simulated CDP Network Throttling (`network-loading-validation.json`, cold cache):**
  - `2 Mbps` (`80ms` RTT): `startup = 1382 ms` (Desktop), `1181 ms` (Mobile).
  - `5 Mbps` (`50ms` RTT): `474 ms` / `473 ms`.
  - `10 Mbps` (`30ms` RTT): `305 ms` / `276 ms`.
  - `25 Mbps` (`15ms` RTT): `159 ms` / `139 ms`.
- **Failure Recovery (`failure-recovery-validation.json`):** `?awakeningVideo=fail` (`media-error`) resolved immediately to `fallback` with visible CTA; `?fallback=webgl` displayed calibrated `final` poster; mid-playback mobile orientation flip `390×844 -> 844×390` resolved cleanly with `overflowX = 0` and zero second `.mp4` fetch.
- **Cross-Browser & Viewports (`27-responsive-viewport-matrix.png`):** All 10 viewports (`1920×1080`, `1440×900`, `2560×1440`, `3440×1440`, `3840×2160`, `390×844`, `430×932`, `320×568`, `768×1024`, `844×390`) verified `overflowX <= 0`; `?quality=balanced` cleanly bypassed video (`lower-tier-direct-hero`); headless Playwright `firefox-1572` (`startupMs = 137`) & `webkit-2388` (`startupMs = 737`) both played `awakening-desktop-opt.746d8bc0.mp4` with `0` errors and reported `"probably"` on AAC `.m4a`.
- **120s Sustained Stability & Website Regression (`performance-regression.json`):** `120s` RTX 5050 Vulkan live monitoring held steady at `164.0 FPS` (`mean P95 = 6.08 ms`, `canvasCount = 1`, `drawCalls = 29`, `0` errors) across 3 additional Skip/Replay cycles; `node --test` `9/9`, `npm run typecheck`, `npm run lint`, and `npm run build` exited `0`; all 8 routes returned HTTP `200`; all 9 homepage sections and the 47-card Office Bearers carousel (hover did not pause `virtualIndex: 2.000 -> 3.000`, Pause control verified) remained intact.

---

## 4. Physical Mobile Device Testing Guide (Local LAN — Pending Owner Verification)

Physical iOS Safari and Android Chrome hardware checks were **not** executed automatically and remain **pending owner verification** on actual devices on the same Wi-Fi network:

1. Start the production build locally on this workstation:
   ```bash
   npm run start -- -p 3000
   ```
   *(Server reported LAN bind on `http://10.142.245.133:3000`. Do not expose ports publicly.)*
2. Ensure Windows Defender Firewall permits inbound TCP `3000` on **Private networks** only if your phone cannot reach `http://10.142.245.133:3000`.
3. Open `http://10.142.245.133:3000/` in **iOS Safari** and **Android Chrome**:
   - Confirm initial dark poster renders without flash, portrait `.mp4` autoplays inline without fullscreen chrome, **Skip intro** clears top branding, **Enable cinematic sound** plays synchronized AAC/Opus audio, branding reveals smoothly (`5.5–7.5s`), WebGL handoff completes cleanly, scrolling down works without trap, **Replay intro** replays, navigating to `/events` and back skips auto-replay, rotating to landscape bypasses safely, and OS Reduced Motion bypasses cleanly.

---

## 5. Known Limitations & Next Gate
- **Simulated vs Physical Measurements:** Playwright Chromium/Firefox/WebKit desktop runs and localhost CDP throttling do not replace physical iPhone Safari or cellular carrier testing.
- **Lower WebGL Tiers:** Non-bloom `balanced` & `mobile` `DirectRenderRig` tiers bypass the uncalibrated video->low-tier handoff (`lower-tier-direct-hero`) to preserve consistent visual quality.
- **Next Milestone:** Await owner approval before pushing `feature/awakening-cinematic` or starting **Gate D — Neural Passage**.
