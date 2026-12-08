# Gate C.2 — Mobile Startup Forensic Root-Cause Analysis

**Companion Artifacts:** [`01-mobile-startup-reproduction-report.md`](file:///d:/Datronix-27/reviews/awakening/gate-c-2/01-mobile-startup-reproduction-report.md), [`03-before-fix-startup-timeline.png`](file:///d:/Datronix-27/reviews/awakening/gate-c-2/03-before-fix-startup-timeline.png), [`06-mobile-network-waterfall.json`](file:///d:/Datronix-27/reviews/awakening/gate-c-2/06-mobile-network-waterfall.json)

---

## 1. Confirmed Root Causes

### Root Cause #1 (Primary Cause of Frozen Hero -> Delayed Intro): Premature `1500 ms` Pre-Hydration Shield Expiry + External-Stylesheet Shield Dependency (`src/app/layout.tsx`, `src/app/globals.css`)
- In Gate C.1 (`b206d07`), `src/app/layout.tsx` set `data-awakening-pending="true"` with a hardcoded **`setTimeout(..., 1500)`** fail-safe, relying on external `_next/static/css/*.css` (`globals.css`) to hide `[data-awakening-reveal]` / `.awakening-nav-shell` and show `[data-testid="awakening-video-layer"]`.
- **Why Mobile Triggers This:**
  1. Server-rendered HTML (`http://127.0.0.1:3006/`, inspected directly) defaults `CinematicHeroGateway` to `phase: "idle"` (`isCinematicActive = false`), so SSR emits `awakening-video-layer` with `hidden`, renders hero branding/CTAs/nav at default `opacity: 1`, and embeds `<NeuralBrainFallback>` with **`awakening-mobile-final.7538979c.webp`** (the completed final hero brain!) at HTML index `11189`.
  2. Before external `globals.css` downloads/parses, `data-awakening-pending` has no styling effect; and even after CSS loads, whenever React/Next JS download + mobile CPU hydration exceeds **`1.5 seconds`** (measured **`1,959.4 ms -> 3,316.1 ms`** on `2 Mbps / 120 ms` mobile), `layout.tsx`'s timer strips `data-awakening-pending="true"`.
  3. Immediately, `[data-testid="awakening-video-layer"]` reverts to `hidden` and the SSR DOM paints the **frozen completed hero** (`awakening-mobile-final.7538979c.webp` + full branding/countdown/CTAs/nav). Seconds later, when hydration finally completes (`useLayoutEffect -> beginAwakeningSession()`), React covers the screen black and **late-starts the Awakening cinematic**.
- Note: In Gate C (`880a822`), no pre-hydration shield existed at all, exposing the completed hero from FCP until hydration (`58–3,250 ms`) across **every** tested cold run (`chrome`, `webkit`, `8 Mbps`, `2 Mbps`).

### Root Cause #2 (Primary Cause of SSR Critical-Path Image Bloat & Flash Exposure): Unconditional Final-Hero SSR Fallback Poster (`CinematicHeroGateway.tsx`)
- Because `createInitialAwakeningState()` initializes `phase: "idle"` -> `isCinematicActive = false`, `showInitialPoster` evaluates `false` on SSR, forcing every fresh page load to request the **`200,360`-byte `awakening-mobile-final.7538979c.webp`** (`t = 63 ms`!) during initial HTML parse instead of the lightweight `3,776`-byte initial spark (`awakening-mobile-initial.0099c163.webp`) or `#0D0809` spark shield.

### Root Cause #3 (Mobile Playback Delay `+980 ms` & `3.0 MB` HTTP Contention): Mobile Video Blocked Behind Heavy Desktop-Style WebGL Preparation (`CinematicHeroGateway.tsx`)
- Gate C.1 introduced `schedulePlayAfterWarmup` (`up to 950 ms` hold waiting for `sceneReady`).
- On `chrome_mobile_cold`, `awakening-mobile-opt.33ca24db.mp4` reached **`canplaythrough` at `882.0 ms`**, yet `play()` was withheld for **`+980 ms` (until `1,861.8 ms`)** waiting for mobile WebGL `sceneReady`!
- Concurrently, mounting `<NeuralBrainScene>` before the video even presented Frame 1 fired **6 competing downloads totaling `3.01 MB`** (`neural-network-r3.bin` `1.93 MB`, `brain-balanced.glb` `183 KB`, and 4 WebP textures `1.07 MB`) at `t = 889 ms` (unthrottled) / `t = 1,625 ms` (`8 Mbps`), starving the mobile video stream on `8 Mbps` Wi-Fi (`3` stalls during `5.99s–7.87s`).

### Root Cause #4 (`b206d07` `startup` / `useLayoutEffect` Subtle Sequencing): Early `removeAttribute("data-awakening-pending")` & CSS `canplay` Shield Removal Risk
- In `beginAwakeningSession()`, `document.documentElement.removeAttribute("data-awakening-pending")` ran synchronously **before** React's state updates (`ELIGIBLE_SHOW_POSTER`, `BEGIN_LOADING`) and **without** tracking actual **first-presented video frame** (`requestVideoFrameCallback`).
- Also, `<video>` lacked `webkit-playsinline="true"` / `x-webkit-airplay="deny"` hygiene, and `AwakeningControls` remained visible over an unloaded dark canvas/shield only after hydration while first-frame shield removal lacked explicit `rvfc` gating.
- Additionally, notice `timersRef.current.startup` (`2,800 ms`) counts from hydration (`beginAwakeningSession`), whereas on slow mobile networks (`3G`/`congested Wi-Fi`) hydration itself plus `3.0 MB` competing WebGL fetches pushed total wait from navigation past `4.3s`. On timeout/skip/error, `tryDeferredVideoPlayRef` / `playDelayTimer` MUST also be hard-cancelled with listeners detached so zero late autoplay can ever revive an already bypassed hero.

---

## 2. Rejected Hypotheses

| Candidate Hypothesis | Evidence Against |
| :--- | :--- |
| MP4 missing `faststart` (`moov` atom at end) | Direct atom inspect verified `moov` at byte offset `32` (`ftyp`, `free`, `moov`); metadata decoded immediately once bytes arrived. |
| Broken HTTP `206` range or wrong MIME type | `HTTP 206 Partial Content`, `Accept-Ranges: bytes`, `Content-Type: video/mp4`, `Cache-Control: public, max-age=31536000, immutable` verified on `0.0.0.0:3006`. |
| Muted autoplay blocked on mobile Chromium/WebKit | `play()` resolved cleanly in `< 4 ms` on both cold Chrome mobile and Playwright WebKit (`playRejectedReason = null`). |
| Desktop GPU changes broken desktop (`b206d07`) | Gate C.1 desktop `b206d07` stayed stable; regression was specifically mobile/slow-hydration shield expiry + mobile WebGL blocking `video.play()` + bandwidth contention + SSR `final` poster emission. |

---

## 3. Clean Fix Strategy (Sections 9–17 Compliant)

1. **Critical Inline Pre-Paint Shield (`src/app/layout.tsx` + `src/app/globals.css`):**
   - Replace external-CSS-only hiding + `1500 ms` expiry with an **inline critical `<style>`** and pre-hydration `<script>` using obsidian `#0D0809` + restrained subtle crimson radial aura & tiny champagne-gold spark (`no external downloads`), keeping a realistic safety failsafe (`3,500 ms` — strictly > `startupTimeoutMs` or cleared cleanly upon React hydration) AND setting `hidden` / `opacity: 0` cleanly ONLY when `data-awakening-pending="true"`. Wait — if hydration fails (`no-js` or fatal JS error), the failsafe (`3,500 ms`) safely reveals the static hero; meanwhile normal React hydration takes over immediately without an artificial `1.5s` flash gap!
2. **SSR Never Renders Final Hero Brain Poster Before Policy Decision (`CinematicHeroGateway.tsx`):**
   - Add an explicit server/initial-client `phase === "idle"` shield layer: when `phase === "idle"` (SSR & pre-policy-check), `NeuralBrainFallback` renders the lightweight **`initial`** spark poster (`3.78 KB`!) or stays unmounted behind the obsidian `#0D0809` startup shield until either bypassed (`live`/`fallback` renders `final` hero poster cleanly) or ready — eliminating the `200 KB` `awakening-mobile-final.7538979c.webp` SSR fetch on fresh visits!
3. **Lightweight Obsidian Startup Shield With Optional Subtle Delayed Indicator (`CinematicHeroGateway.tsx` / CSS):**
   - Matches `#0D0809` obsidian + subtle Imperial Crimson aura + restrained champagne-gold central spark, plus optional `INITIALIZING INTELLIGENCE` label shown **only** after `>= 350 ms` of waiting (`never` flashing on fast connections), plus immediate **Skip intro** accessibility!
4. **First-Frame Presentation Gating (`requestVideoFrameCallback` + Safe Fallback) & Bypass Lockout (`CinematicHeroGateway.tsx`):**
   - Wait for actual **first presented video frame** (`requestVideoFrameCallback` on Chromium/modern WebKit, or `playing` + `currentTime > 0.01` fallback) before dismissing the startup shield (`setVideoFirstFramePainted(true)`), keeping opaque `#0D0809` + spark visible smoothly until frame 0 is physically presented.
   - Any bypass/timeout/skip immediately increments `sessionIdRef.current`, clears all timers (`startup`, `stall`, `webglHold`, `overall`, `playDelayTimer`), pauses/detaches `src`, removes listeners, and guards every async callback with `sessionId` + `!isTerminalResolvedPhase` so late `canplay` / `playing` / `sceneReady` events can **NEVER** re-activate the intro!
5. **Decouple Mobile Startup from Heavy WebGL Preparation (Preserve Desktop Gate C.1!):**
   - On **mobile (`isMobileLayout` / `< 1024px`)**:
     - Do **NOT** hold `video.play()` waiting `950 ms` for `sceneReady` (`schedulePlayAfterWarmup` yield skips wait on mobile -> **starts video immediately upon `canplay`!**).
     - Defer mounting `<NeuralBrainScene>` on eligible active mobile cinematic sessions (`delayHeavyWebglUntilPlaying`): mount `<NeuralBrainScene>` only **once `<video>` has started playing AND buffered / reached ~`1.2s` (`curT >= 1.2s`)** (or **immediately** if bypassed / skipped / fallback / reload!). That gives `<video>` **100% uncontended mobile bandwidth** for the first `1.2s+` (eliminating `8 Mbps` mid-video stalls!) while still finishing `sceneReady` (`~1.5s–2.0s`) comfortably before the `6.80s` crossfade!
     - Keep desktop (`>= 1024px`) Gate C.1 protections **100% intact** (`950ms` desktop warmup yield, `webglWakeupTimeSec: 7.42`, `isIntegratedDesktopGpu` `860K` pixel budget + `0.42` bloom + blur-free `.burgundy-glass`).
