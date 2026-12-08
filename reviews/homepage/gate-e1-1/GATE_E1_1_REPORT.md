# DATRONIX '27 — Phase 2.3 Gate E1.1 Report: Editorial Refinement & Navigation Stacking Stability

**Branch:** `feature/awakening-cinematic`  
**Previous Checkpoints:** `7a5cb9f` (Gate E1), `e670f62` (Gate C.2 / Protected Hero Baseline), `02a1fc8` (`main` / `v0.2.0-hero-stable`)  
**Scope:** Focused editorial, visual, neighbor-contrast, mobile proportion, navigation-stacking, and mobile-capture audit fixes over sections 3 & 4, leaving the cinematic hero frozen at `e670f62` and Gate D skipped.

---

## 1. Confirmed Issues Resolved

### A. Desktop Floating Navigation Overlap Defect
- **Root Cause (`before_diag.json` / `24-navigation-overlap-before.png`):**
  `FloatingNav` (`#floating-site-nav`) had Tailwind `z-50` (`z-index: 50`) rendered *before* `<div id="main-content">` in DOM source order (`src/app/layout.tsx`). Meanwhile, `#office-bearers` (`OfficeBearersCarousel.tsx`) had `z-index: auto` and `isolation: auto` (no stacking context), and painted the enlarged center `<article>` card at `z-index: 50` (and edge vignettes at `z-[60]`). Because `<main>` follows `<header>` in DOM order, the centered card won paint & hit-testing in the root stacking context—completely blocking clicks on **Events** and **Trifecta Pass** (`centerPointHitInsideObCard: true`, `hitInsideNav: false`).
- **Fix ([`FloatingNav.tsx`](file:///d:/Datronix-27/src/components/layout/FloatingNav.tsx), [`OfficeBearersCarousel.tsx`](file:///d:/Datronix-27/src/components/sections/OfficeBearersCarousel.tsx)):**
  - Promoted `#floating-site-nav` to `z-[100]` (`#mobile-nav-drawer` at `z-[110]`; remains `pointer-events-none` / hidden during Awakening intro so `Skip intro` is unobstructed).
  - Isolated `#office-bearers` (`isolate z-10 scroll-mt-20`) and the carousel viewport (`isolate z-0`), bounding card z-index to local `<= 35` and edge vignettes to local `z-[40]`.
- **Hit-Test Verification ([`27-navigation-stacking-validation.json`](file:///d:/Datronix-27/reviews/homepage/gate-e1-1/27-navigation-stacking-validation.json), [`25-navigation-overlap-after.png`](file:///d:/Datronix-27/reviews/homepage/gate-e1-1/25-navigation-overlap-after.png)):**
  `10/10` responsive viewports (`1366x768` through `320x568`) and all tested carousel states (`holding`, `transitioning`, `paused`, `resuming`, `wrap_boundary`) plus mobile drawer open state (`7` drawer links) passed `document.elementFromPoint()` checks (`allNavControlsClickable: true`, `hitInsideObCard: false`).

### B. Apparent Repeated Mobile Hero Investigation ([`21-mobile-capture-investigation.md`](file:///d:/Datronix-27/reviews/homepage/gate-e1-1/21-mobile-capture-investigation.md))
- Live DOM audit at `390x844` confirmed **`heroCount === 1`**, **`canvasCount === 1`**, sequential non-overlapping sections (`0 -> 9609 px`), and real scrolled bottom showing the official footer cleanly (`#the-core` at `-8764 px`).
- The Gate E1 artifact (`07-full-page-mobile.png`) was strictly a **Chromium Skia `16,384 px` (`8,192 CSS px @ 2x DPR`) `full_page=True` compositor clamp artifact**—zero hero bug exists. Clean slice-stitched mobile capture [`13-full-page-mobile.png`](file:///d:/Datronix-27/reviews/homepage/gate-e1-1/13-full-page-mobile.png) and [`15-mobile-scroll-experience.mp4`](file:///d:/Datronix-27/reviews/homepage/gate-e1-1/15-mobile-scroll-experience.mp4) confirm normal single-hero scroll ending cleanly at the footer.

### C. About Datronix Content, Artwork & Mobile Spacing
- Replaced all internal/software wording with clear visitor-facing prose ([`22-public-content-review.md`](file:///d:/Datronix-27/reviews/homepage/gate-e1-1/22-public-content-review.md), [`src/data/about-datronix.ts`](file:///d:/Datronix-27/src/data/about-datronix.ts)) while removing repeated institutional text blocks and keeping unconfirmed statistics hidden.
- Replaced the sparse node diagram with deterministic lightweight inline SVG **The Intelligence Nexus** ([`IntelligenceNexusArtwork.tsx`](file:///d:/Datronix-27/src/components/sections/IntelligenceNexusArtwork.tsx)): `10,992` rendered HTML bytes (~`10.7 KB`), `32` curved SVG paths, `36` tiered radial nodes, soft radial edge feathering into `#0D0809`, `0` Three.js/canvas/SVG blur filters, IntersectionObserver-gated opacity-only hub pulse, `prefers-reduced-motion` static mode, adding only `+2 kB` to `/` First Load JS (`236 kB -> 238 kB`).
- Reduced mobile top/bottom spacing (`pt-14 pb-16`, `scroll-mt-20`, tighter `space-y-5` rhythm), confirmed in [`02-about-mobile-before-after.png`](file:///d:/Datronix-27/reviews/homepage/gate-e1-1/02-about-mobile-before-after.png).

### D. Office Bearers Neighbor Visibility, Public Labels & Mobile Card Sizing
- Updated introduction to celebrate the 47 student leaders, changed visible badge from `47 MEMBERS · 145.7S CYCLE` to **`47 STUDENT LEADERS`**, switched designations from monospaced to legible Inter sans-serif (`Student Organizing Committee · Role Pending`), and retained `145.7s` loop internals.
- Calibrated `computeCardOpacity(absRel)` ([`office-bearers.ts`](file:///d:/Datronix-27/src/data/office-bearers.ts)) and softened edge vignettes (`z-[40]`) & scrim (`0.14` max vs `0.36`): measured runtime opacity in [`18-carousel-behavior-validation.json`](file:///d:/Datronix-27/reviews/homepage/gate-e1-1/18-carousel-behavior-validation.json) is **Center `1.000`**, **Immediate Neighbors `0.720`** (target `0.65–0.80`), **Second Neighbors `0.440`** (`0.35–0.55`), **Peripheral `0.262`** (`0.10–0.30`).
- Tuned portrait mobile card proportions dynamically while preserving `1.280x` center scale ([`17-responsive-validation.json`](file:///d:/Datronix-27/reviews/homepage/gate-e1-1/17-responsive-validation.json)):
  - `390x844`: centered card **`280.3 × 462.1 px` (`71.9%` width, `54.7%` height)**
  - `430x932`: centered card **`309.7 × 506.9 px` (`72.0%` width, `54.4%` height)**
  - `320x568`: centered card **`250.9 × 413.4 px` (`78.4%` width, `0` overflow, `0` clipping)**

---

## 2. Carousel, Startup & Desktop Stability Verification

- **Carousel Behavior ([`18-carousel-behavior-validation.json`](file:///d:/Datronix-27/reviews/homepage/gate-e1-1/18-carousel-behavior-validation.json)):** `47` records, `viewportActive: "false"` & `0` portrait `<img>` mounts while hero is on screen, leftward `x` travel (`556.3 -> 339 px`), `3.18s` measured `1 -> 2` cycle (`1.8s` hold + `1.3s` transition), clean `46 -> 0` wrap, zero hover pause (`2 -> 3` while hovered), Pause persistence across scroll away/re-enter, `ArrowRight`/`ArrowLeft` keyboard nav, mobile touch swipe auto-resume, and `prefers-reduced-motion` accessible directory.
- **Mobile Startup Regression vs. `e670f62` & `7a5cb9f` ([`19-cinematic-startup-regression.json`](file:///d:/Datronix-27/reviews/homepage/gate-e1-1/19-cinematic-startup-regression.json)):**
  - Cold Chrome Mobile: 1st frame `807.1 ms` (`0` early exposures, `0` portrait requests).
  - `10 Mbps`: `1,042.2 ms` (`0` stalls, `0` early exposures, `0` portrait requests).
  - `2 Mbps`: `2,929.5 ms` (`0` early exposures, `0` exposed before 1st frame, `0` portrait requests).
  - WebKit `390x844`: `2,234 ms` (`0` early exposures, `0` portrait requests, `live/completed`).
  - Warm reload `session-completed` (`0` portraits), `Replay -> playing`, `Skip -> skipped`.
- **Desktop GPU & 180s Scroll-Lifecycle Stability ([`20-performance-regression.json`](file:///d:/Datronix-27/reviews/homepage/gate-e1-1/20-performance-regression.json)):**
  - Chrome Default `18.15 ms` (`44 FPS`), Edge Default `18.2 ms` (`43 FPS`), Chromium Intel D3D11 `18.1 ms` (`40 FPS`), Chromium RTX 5050 Vulkan `6.1 ms` (`156 FPS`) — `0` post-2s long tasks, `0` stalls, `0` errors.
  - `180s` Intel D3D11: `heroActive_8to59s` median **`24.1 ms`** (`p95 30.5 ms`, `gt250ms: 0`), `aboutAndCarouselActive_62to140s` median **`6.1 ms`** (`p95 18.1 ms`, `gt250ms: 0`), `0` post-2s long tasks, `0` errors.
  - `180s` RTX 5050 Vulkan: `heroActive_8to59s` median **`6.1 ms`** (`p95 6.2 ms`, `gt50ms: 0`), `aboutAndCarouselActive_62to140s` median **`6.1 ms`** (`p95 12.1 ms`, `gt100ms: 0`), `reenterAndLate_142to180s` **`6.1 ms`** (`max 12.1 ms`), `0` post-2s long tasks, `0` errors.
- **Automated Validation:** `npm run typecheck` (`0` errors), `npm run lint` (`0` errors, `0` warnings), `npm run build` (`11/11` static pages), `18/18` unit tests (`12` Awakening + `6` Gate E1/E1.1), and all `8` routes HTTP `200` with CSS `200`.

---

## 3. Deliverables Index (`reviews/homepage/gate-e1-1/`)

All 27 deliverables generated:
- Comparisons & Finals: `01-about-desktop-before-after.png`, `02-about-mobile-before-after.png`, `03-neural-identity-artwork.png`, `04-about-desktop-final.png`, `05-about-mobile-final.png`, `06-office-bearers-desktop-before-after.png`, `07-neighboring-card-visibility.png`, `08-office-bearers-mobile-before-after.png`, `09-office-bearers-desktop-final.png`, `10-office-bearers-mobile-final.png`, `11-center-card-composition.png`, `12-full-page-desktop.png`, `13-full-page-mobile.png`, `24-navigation-overlap-before.png`, `25-navigation-overlap-after.png`.
- Recordings *(gitignored)*: `14-carousel-motion.mp4`, `15-mobile-scroll-experience.mp4`, `16-hero-to-about-transition.mp4`, `26-navigation-stacking-validation.mp4`.
- Validation Data & Reports: `17-responsive-validation.json`, `18-carousel-behavior-validation.json`, `19-cinematic-startup-regression.json`, `20-performance-regression.json`, `21-mobile-capture-investigation.md`, `22-public-content-review.md`, `GATE_E1_1_REPORT.md`, `27-navigation-stacking-validation.json`.

---

## 4. Pending Owner Review & Physical Checks

- Provisional visitor copy in [`about-datronix.ts`](file:///d:/Datronix-27/src/data/about-datronix.ts) & [`office-bearers.ts`](file:///d:/Datronix-27/src/data/office-bearers.ts) awaits owner confirmation, along with the real 47 names, designations, portraits, and confirmed symposium metrics.
- Physical desktop, Android, and iPhone verification of scrolling over `#office-bearers` / navigation stacking, mobile card sizing, and touch interactions remains for the project owner before authorizing Gate E2.
