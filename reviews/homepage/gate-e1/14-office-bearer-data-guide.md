# DATRONIX '27 — Office Bearer Data & Portrait Replacement Guide

## 1. Where to Add Official Portraits
Place confirmed individual office bearer portraits inside:

`d:\Datronix-27\public\assets\office-bearers\`

(Referenced at runtime as public URL paths starting with `/assets/office-bearers/...`.)

## 2. Required Format, Aspect Ratio & Dimensions
- **Preferred Image Format:** `WebP` (`.webp`) or optimized `JPEG`/`PNG` (`WebP` recommended for smallest payload via Next.js `<Image>` AVIF/WebP negotiation).
- **Recommended Aspect Ratio:** **`3:4` portrait** (`width : height = 3 : 4`), matching the card container `aspect-[3/4]` and `object-cover object-top` framing.
- **Recommended Pixel Dimensions:** **`750 × 1000 px`** (minimum **`600 × 800 px`**) — preserves crisp sharpness when the centered spotlight card scales up to `128%` on retina mobile/desktop displays while keeping file weights low (`< 80 KB` per `.webp` at quality `82–85`).
- **Framing Note:** Keep faces/heads cleanly centered in the upper-middle third because cards apply `object-top` cropping (`object-cover object-top`).

## 3. Recommended File Naming
Use zero-padded, slugged lowercase filenames keyed to `displayOrder` and stable IDs so ordering audits stay trivial:

- Pattern: `ob-<01..47>-<slug>.webp`
- Examples:
  - `ob-01-chairperson.webp`
  - `ob-02-secretary.webp`
  - `ob-47-joint-treasurer.webp`

## 4. Where & How to Update Names, Designations, Portraits & Display Order
Edit the centralized data file: [`src/data/office-bearers.ts`](file:///d:/Datronix-27/src/data/office-bearers.ts) (typed against [`OfficeBearerInput` / `OfficeBearerRecord`](file:///d:/Datronix-27/src/types/domain.ts)).

- **Section Heading & Timing Configuration (`OFFICE_BEARERS_CONFIG`):**
  - `title`: Defaults to `"The Minds Behind Datronix"` (update directly if the project owner changes the public heading).
  - `holdSeconds` (`1.8`), `transitionSeconds` (`1.3`), `centerScale` (`1.28`).
- **47 Roster Entries (`OFFICE_BEARERS_SOURCE`):**
  Replace the placeholder generator with explicit entries (or map a static array of 47 verified objects):
  ```ts
  {
    id: "ob-01",
    name: "Confirmed Full Name",
    designation: "Confirmed Official Designation",
    portrait: "/assets/office-bearers/ob-01-confirmed-slug.webp",
    displayOrder: 1,
    department: "Artificial Intelligence & Data Science",
    isActive: true,
    isPlaceholder: false,
  }
  ```
- **How `displayOrder` Works:**
  `normalizeOfficeBearers` filters out records with `isActive: false` and sorts ascending by `displayOrder` (`1..47`) automatically—even if entries appear out of order in the source array.

## 5. Portrait Loading & Fallback Behavior
- Portraits never load during the initial Awakening hero (`hasEnteredProximity` waits until scrolling approaches `#office-bearers`).
- Only cards near the visible window (`visibleRadius + 2`) mount `<Image loading="lazy" decoding="async" sizes="(max-width: 640px) 220px, 320px" />` and remain mounted across loop wraps (`47 -> 1`) to avoid duplicate HTTP requests.
- Missing (`portrait: null`) or errored portrait files (`onError`) automatically fall back to the neutral monogram medallion placeholder with the member's `#01..#47` badge.
