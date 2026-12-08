# Gate E1.1 — Mobile Full-Page Capture Investigation

## 1. Question Investigated
In Gate E1, `reviews/homepage/gate-e1/07-full-page-mobile.png` (`390×844` @ `2×` DPR) appeared to show the hero section again near the bottom of the capture. Gate E1.1 audited the live DOM, layout coordinates, WebGL canvas count, and Chromium compositor capture behavior on baseline `7a5cb9f` (`before_diag.json`) and Gate E1.1 (`17-responsive-validation.json`, `13-full-page-mobile.png`, `15-mobile-scroll-experience.mp4`).

---

## 2. Empirical DOM & Scroll Measurements (`390×844`)

- **Hero Instance Count (`#the-core`):** `1`
- **WebGL `<canvas>` Count:** `1`
- **Document `scrollHeight`:** `9608 px` (`7a5cb9f`) / updated compact `Gate E1.1` height verified cleanly ending at `footer`
- **Sequential Section Coordinates (`7a5cb9f`):**
  - `#the-awakening`: `sr-only` (`top: -1`, `height: 1`)
  - `#the-core`: `0 -> 845 px` (`height: 845 px`)
  - `#about-datronix`: `846 -> 2996 px`
  - `#office-bearers`: `2997 -> 4010 px`
  - `#the-arena`: `4011 -> 4463 px`
  - `#the-trifecta`: `4464 -> 5238 px`
  - `#the-command-centre`: `5239 -> 5730 px`
  - `#the-timeline`: `5731 -> 7126 px`
  - `#the-network`: `7127 -> 8877 px`
  - `<footer>`: `8877 -> 9609 px` (`height: 732 px`)
- **Scrolled Bottom Verification (`scrollY = 8763.9`):**
  - `footer.getBoundingClientRect()`: `top: 113 px`, `bottom: 845 px` (cleanly visible at bottom of viewport — saved directly as `before_mobile_real_bottom.png`).
  - `#the-core.getBoundingClientRect()`: `top: -8764 px`, `bottom: -7919 px` (completely offscreen above).

---

## 3. Root Cause Determination

**The live homepage contains strictly ONE hero (`#the-core`) and ends strictly with the Datronix footer.**  
No duplicate hero exists in DOM, React rendering, CSS layout, or Lenis scrolling.

The visual repetition in Gate E1's `07-full-page-mobile.png` was caused exclusively by **Playwright / Chromium `screenshot(full_page=True)` bitmap/compositor clamping at `2×` DPR**:
- At `2×` DPR (`390×844` mobile emulation), `9,608 CSS px` equals **`19,216 device px`** vertically, exceeding Chromium Skia's `16,384 px` single-surface maximum (`8,192 CSS px` at `2×` DPR).
- Beyond `8,192 CSS px`, Chromium's `captureBeyondViewport` compositor pass reset/wrapped the backing tile back to scroll offset `0` (`#the-core`) while `window.scrollTo(0, 0)` also positioned the fixed `100dvh` / `FloatingNav` elements in the composited frame.

---

## 4. Verification in Gate E1.1

- [`13-full-page-mobile.png`](file:///d:/Datronix-27/reviews/homepage/gate-e1-1/13-full-page-mobile.png) was captured using deterministic viewport-slice stitching (`stitch_mobile_full_page`, temporarily hiding `#floating-site-nav` after the top slice) across the actual `scrollHeight`, producing an accurate top-to-bottom capture from `#the-core` down through `#about-datronix`, `#office-bearers`, `#the-arena`, `#the-trifecta`, `#the-command-centre`, `#the-timeline`, `#the-network`, and `<footer>` with zero repetition.
- [`15-mobile-scroll-experience.mp4`](file:///d:/Datronix-27/reviews/homepage/gate-e1-1/15-mobile-scroll-experience.mp4) confirms natural vertical scrolling on `390×844` ending cleanly at the footer with zero duplicate hero content.
- Protected hero code was not modified.
