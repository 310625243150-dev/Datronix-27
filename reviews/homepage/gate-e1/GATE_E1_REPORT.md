# DATRONIX '27 — Phase 2.3 Gate E1 Report: Identity & Leadership

**Branch:** `feature/awakening-cinematic`  
**Protected Baseline:** `e670f62` (synchronized with `origin/feature/awakening-cinematic`; `main` & `v0.2.0-hero-stable` preserved at `02a1fc8`)  
**Scope:** Homepage Section 3 (**About Datronix**) & Section 4 (**Office Bearers Showcase — "The Minds Behind Datronix"**), natural hero-to-About transition, responsive UX, accessibility, and full regression verification. Gate D remains explicitly skipped; Gate E2+ untouched.

---

## 1. Existing Baseline Audit (`e670f62`)

- Verified `git status` clean at `e670f62` before edits.
- Reused shared primitives without introducing duplicate sections or new dependencies: [`SectionHeading`](file:///d:/Datronix-27/src/components/ui/SectionHeading.tsx), [`GoldHairlineDivider`](file:///d:/Datronix-27/src/components/ui/GoldHairlineDivider.tsx), [`GlassPanel`](file:///d:/Datronix-27/src/components/ui/GlassPanel.tsx), [`ImperialButton`](file:///d:/Datronix-27/src/components/ui/ImperialButton.tsx), and [`StatusBadge`](file:///d:/Datronix-27/src/components/ui/StatusBadge.tsx).
- Identified gaps in `e670f62` before implementation:
  1. `AboutDatronixSection` had hardcoded copy, internal developer placeholder copy (`"Placeholder Editorial"`), `max-w-6xl` narrower proportions, and lacked configurable/hideable symposium statistics.
  2. `OfficeBearersCarousel` started its 47-card GSAP timeline immediately on mount at `t = 0` (running ticks during Awakening playback), used CSS `filter: brightness(...)` per frame on visible cards, lacked `IntersectionObserver` deferral, lacked proximity-scoped lazy portrait mounting, and had `36px` (`h-9`) touch controls.

---

## 2. Implemented Changes

1. **Centralized Typed Data & Config Modules:**
   - [`src/data/about-datronix.ts`](file:///d:/Datronix-27/src/data/about-datronix.ts): Confirmed institutional facts (`Easwari Engineering College`, `Department of Artificial Intelligence and Data Science`, `February 12, 2027 (Asia/Kolkata)`, tagline `"Where Intelligence Converges"`), centralized provisional copy, editorial pillars, and configurable `AboutStatisticConfig[]` gated through `getVisibleAboutStatistics()`. All 5 example stat categories stay hidden (`isConfigured: false`, `value: null`) until confirmed by the project owner.
   - [`src/data/office-bearers.ts`](file:///d:/Datronix-27/src/data/office-bearers.ts) & [`src/types/domain.ts`](file:///d:/Datronix-27/src/types/domain.ts): Added canonical `OfficeBearerInput` / `OfficeBearerRecord` support (`id`, `name`, `designation`, `portrait`, `displayOrder`, plus backwards-compatible `fullName` / `photoUrl`), `OFFICE_BEARERS_CONFIG` with configurable title **`"The Minds Behind Datronix"`**, exactly 47 sequentially ordered placeholder records (`ob-placeholder-01` .. `47`), `normalizeOfficeBearers()`, and `getCircularRelativeOffset()`.

2. **About Datronix Section & Natural Hero Transition ([`src/components/sections/AboutDatronixSection.tsx`](file:///d:/Datronix-27/src/components/sections/AboutDatronixSection.tsx)):**
   - Widened to asymmetric `max-w-7xl` composition with a subtle `#0D0809` -> `rgba(155,27,48,0.16)` top horizon blend for natural hero continuity without scroll hijacking or secondary canvases.
   - Added deep-link-safe ScrollTrigger entrance (`rect.top > innerHeight * 0.88`) + reduced-motion support, hairline institutional identity strip, one-shot DOM-ref animated stat counters (rendered only when stats are configured), and zero fabricated figures.

3. **Office Bearers Showcase Performance & Accessibility ([`src/components/sections/OfficeBearersCarousel.tsx`](file:///d:/Datronix-27/src/components/sections/OfficeBearersCarousel.tsx)):**
   - Retained approved `1.8s` dwell, `1.3s` `power2.inOut` leftward transition, `128%` center scale, `145.7s` full cycle, circular `47 -> 01` wrap, and **no pause on hover**.
   - **Viewport deferral:** `IntersectionObserver` (`rootMargin: "320px 0px"`) delays GSAP timeline creation & ticking until approaching `#office-bearers`, pauses automatically offscreen or when tab is hidden, and preserves manual Pause state without duplicate loops.
   - **Portrait lazy-loading:** Zero `<img>` portraits mount at hero startup (`hasEnteredProximity === false`). Within proximity, only nearby cards (`visibleRadius + 2`) mount `<Image loading="lazy" decoding="async" sizes="(max-width: 640px) 220px, 320px" />` and remain mounted across loop wraps (zero duplicate requests) with neutral fallback on missing/errored images.
   - **Compositor & A11y upgrades:** Replaced per-frame `filter: brightness()` with GPU `opacity` scrim + border/halo layers, expanded height cleanly (`360px` mobile / `416px` desktop) for 2-line wrapping of long names & designations, `min-h-[44px] min-w-[44px]` touch/keyboard controls, `ArrowLeft`/`ArrowRight`/`Space` support, `touch-pan-y` swipe with predictable resume, and reactive `prefers-reduced-motion` directory access.

---

## 3. Visual, Responsive & Carousel Validation

Visual captures inspected in `reviews/homepage/gate-e1/`: [`01-about-desktop.png`](file:///d:/Datronix-27/reviews/homepage/gate-e1/01-about-desktop.png), [`02-about-mobile.png`](file:///d:/Datronix-27/reviews/homepage/gate-e1/02-about-mobile.png), [`03-office-bearers-desktop.png`](file:///d:/Datronix-27/reviews/homepage/gate-e1/03-office-bearers-desktop.png), [`04-office-bearers-center-highlight.png`](file:///d:/Datronix-27/reviews/homepage/gate-e1/04-office-bearers-center-highlight.png), [`05-office-bearers-mobile.png`](file:///d:/Datronix-27/reviews/homepage/gate-e1/05-office-bearers-mobile.png), [`06-full-page-desktop.png`](file:///d:/Datronix-27/reviews/homepage/gate-e1/06-full-page-desktop.png), [`07-full-page-mobile.png`](file:///d:/Datronix-27/reviews/homepage/gate-e1/07-full-page-mobile.png), [`08-carousel-motion.mp4`](file:///d:/Datronix-27/reviews/homepage/gate-e1/08-carousel-motion.mp4), [`09-hero-to-about-transition.mp4`](file:///d:/Datronix-27/reviews/homepage/gate-e1/09-hero-to-about-transition.mp4).

### 10-Viewport & 8-Route Matrix ([`10-responsive-validation.json`](file:///d:/Datronix-27/reviews/homepage/gate-e1/10-responsive-validation.json))
- All 10 required viewports (`1366x768`, `1440x900`, `1920x1080`, `2560x1440`, `3440x1440`, `768x1024`, `390x844`, `430x932`, `320x568`, `844x390`) passed with `overflow: false`, `aboutOverlapsOb: false`, `centerClipped: false`, `centerScale: 1.280`, `44px` control dimensions, dynamic neighbor spread (`7` up to `15` cards at `3440x1440`), and `errors: []`.
- Long name + designation stress test preserved uniform card height (`532.5 px` at center `1.28x`, `cardOverflowX: false`).
- All 9 homepage sections present; all 8 routes (`/`, `/events`, `/trifecta`, `/command-centre`, `/dashboard`, `/admin`, `/registration`, `/coordinator`) returned HTTP `200`, valid CSS, and `0` errors.

### Carousel Behavior Telemetry ([`12-carousel-behavior-validation.json`](file:///d:/Datronix-27/reviews/homepage/gate-e1/12-carousel-behavior-validation.json))
- **Record count & layout stability:** `47` records; `docHeightPx` stayed invariant at `6386 px` across cycling.
- **Viewport deferral & lazy portraits:** Before scrolling down (`hero`), `viewportActive === "false"`, `timelineInitialized === "false"`, `virtualIndex === "0.000"`, `portraitImgsMountedAtHero === 0`. On scroll to `#office-bearers`, `viewportActive === "true"`, `timelineInitialized === "true"`, clean toggle across 3 enter/exit passes.
- **Measured motion & timing:** `maxCenterScaleAttr === 1.28`, `maxCenterVisualRatio === 1.28`, leftward `x` travel (`556.3 px -> 351.6 px`), cycle time card `1 -> 2 = 3.06s` (configured `1.8s` hold + `1.3s` `power2.inOut`), seamless `46 -> 0` loop wrap.
- **Hover, manual controls, touch, keyboard, reduced motion:** Hovering `2.4s` on centered card advanced (`2 -> 3`); manual Pause froze (`3 -> 3`) and stayed paused after scrolling away/back; Play resumed (`3 -> 3.975`); `ArrowRight`/`ArrowLeft` stepped cleanly (`4 -> 5 -> 4`); mobile touch swipe (`0 -> 1`) resumed auto cycling (`2`); `prefers-reduced-motion: reduce` paused cycling and displayed the 47-record directory.

---

## 4. Hero & Performance Regression Against Protected `e670f62`

### Mobile & Desktop Cinematic Startup ([`13-cinematic-startup-regression.json`](file:///d:/Datronix-27/reviews/homepage/gate-e1/13-cinematic-startup-regression.json))
| Scenario (`390x844` Mobile) | `e670f62` Baseline | Gate E1 Result | Outcome |
| :--- | :--- | :--- | :--- |
| Cold Chrome Mobile (Unthrottled) | 1st frame `812.5 ms`, `0` early exposures | 1st frame **`641.7 ms`**, `0` early exposures, `0` portrait requests | `live` (`completed`) |
| Chrome Mobile `10 Mbps / 60 ms` | 1st frame `885.0 ms`, `0` stalls | 1st frame **`1,182.1 ms`**, **`0` stalls**, `0` early exposures, `0` portrait requests | `live` (`completed`) |
| Chrome Mobile `2 Mbps / 120 ms` | 1st frame `2,859.1 ms`, `0` early exposures | 1st frame **`2,882.0 ms`**, `0` early exposures, `0` exposed before 1st frame | `buffering` (`eligible`) |
| Cold WebKit (`390x844`) | 1st frame `1,614 ms`, `0` early exposures | 1st frame **`1,725 ms`**, `0` early exposures, `0` portrait requests | `live` (`completed`) |
| Warm Reload / Replay / Skip | — | Warm reload `session-completed` (`0` portrait imgs), `Replay` -> `playing`, `Skip` -> `skipped` | Pass |

### Desktop GPU Regression ([`11-performance-regression.json`](file:///d:/Datronix-27/reviews/homepage/gate-e1/11-performance-regression.json))
| Backend (`1920x1080`) | `e670f62` Live Median | Gate E1 Live Median | P95 / Max / Long Tasks / Errors |
| :--- | :--- | :--- | :--- |
| Chrome Default (`Intel UHD D3D11`) | `24.4 ms` | **`18.1 ms`** (`54 FPS`) | `p95 24.1 ms`, `max 54.5 ms`, `0` post-2s LT, `0` stalls, `0` errors |
| Edge Default (`Intel UHD D3D11`) | `18.1 ms` | **`18.1 ms`** (`55 FPS`) | `p95 24.5 ms`, `max 36.6 ms`, `0` post-2s LT, `0` stalls, `0` errors |
| Chromium `Intel UHD D3D11` | — | **`18.1 ms`** (`53 FPS`) | `p95 24.3 ms`, `max 60.8 ms`, `0` post-2s LT, `0` stalls, `0` errors |
| Chromium `RTX 5050 Vulkan` | `6.1 ms` | **`6.1 ms`** (`161 FPS`) | `p95 6.2 ms`, `max 24.3 ms`, `0` post-2s LT, `0` stalls, `0` errors |
| `60s` Intel D3D11 (`0–30s` Hero / `30–60s` Carousel) | `18.2 ms` (`180s`) | **`18.2 ms`** Hero / **`6.1 ms`** Carousel (`max 48.4 ms`) | `offscreenCarousel: false/false` -> `visibleCarousel: true/true`, `0` post-2s LT, `0` errors |
| `60s` RTX 5050 Vulkan (`0–30s` Hero / `30–60s` Carousel) | `6.1 ms` (`180s`) | **`6.1 ms`** Hero / **`6.1 ms`** Carousel (`max 12.1 ms`) | `offscreenCarousel: false/false` -> `visibleCarousel: true/true`, `0` post-2s LT, `0` errors |

---

## 5. Automated Checks, Pending Official Content & Limitations

- **`npm run typecheck`:** Passed (`0` errors).
- **`npm run lint`:** Passed (`0` errors, `0` warnings).
- **`npm run build`:** Passed (`11/11` static pages).
- **Unit Tests:** `17/17` passed (`12` Awakening + `5` Gate E1 tests across `6` suites, `0` failed, `0` skipped).
- **Outstanding Official Content (Not Fabricated):**
  - Final 47 office bearer portraits (`/assets/office-bearers/`), real names, and designations (documented in [`14-office-bearer-data-guide.md`](file:///d:/Datronix-27/reviews/homepage/gate-e1/14-office-bearer-data-guide.md)).
  - Confirmed numerical symposium metrics (`ABOUT_DATRONIX_CONTENT.statistics`, currently hidden via `isConfigured: false`) and final department narrative/venue notes (`src/data/about-datronix.ts`).
- **Testing Limitation:** Physical Android and iOS device checks for Gate E1 scrolling and touch interactions were not executed inside this workstation session (desktop Chrome mobile emulation + WebKit `390x844` were verified; physical handset visual & touch verification remains for the project owner ahead of Gate E2).
