# DATRONIX '27 — Imperial Crimson Design System

## 1. Visual Philosophy
A restrained, luxurious fusion of **Obsidian Black**, **Deep Burgundy** brushed metal/glass surfaces, **Imperial Crimson** atmospheric illumination, and **Metallic / Champagne Gold** fibre-optic light intelligence.
- **Do:** Clean-room Procedural Brain V2 manifold (`seed: 27022027`, Voronoi `F2-F1` + serpentine cortical folds, continuous `RK2` `N × ∇sulc` gyral filaments, grazing-edge anti-stacking, dark sulcal separation), rich metallic-gold optical filaments (`[0.84, 0.53, 0.10]` linear base) with deep crimson shadow contrast, selective ivory-white synaptic/impulse peaks, crisp controlled bloom (`threshold: 0.90`, `strength: 0.25`, `radius: 0.35`, exposure `0.96`), radial center-damped volumetric interior particles (inner `0.84`-scaled `colorWrite: false` occluder), tiered 14×3 data ribbons (`--fluid-ui` combined `vw + dvh` scaling to 4K), 1px metallic gold hairlines, and high editorial contrast.
- **Avoid:** Visible dark biological cortical surfaces, blown-out uniform white wireframes, center volumetric hotspot clusters on mobile, tangled background wires behind typography, mechanical reactor rings, and generic cyan/purple gradients.

## 2. Official Colour Palette

### Brand Surfaces & Accents
| Token | Hex | CSS Variable | Usage |
| :--- | :--- | :--- | :--- |
| Obsidian Black | `#0D0809` | `--color-obsidian` | Primary background |
| Deep Burgundy | `#241015` | `--color-burgundy` | Secondary surfaces, cards, nav glass |
| Imperial Crimson | `#9B1B30` | `--color-crimson` | Secondary accent, reactor core, primary action highlights |
| Metallic Gold | `#D4AF37` | `--color-gold` | Primary accent, hairline borders, designations |
| Champagne Gold | `#F5E6B8` | `--color-champagne` | Highlights, metallic sheen, engraved text |
| Royal Ivory | `#FFF5ED` | `--color-ivory` | Primary body and heading text |

### Functional Status Colours
| Status | Hex | CSS Variable | Usage |
| :--- | :--- | :--- | :--- |
| Success | `#22C55E` | `--color-status-success` | Verified payments, qualified status |
| Error | `#EF4444` | `--color-status-error` | Rejected/invalid states, capacity full |
| Pending | `#F59E0B` | `--color-status-pending` | Awaiting payment verification / TBA |
| Ongoing | `#3B82F6` | `--color-status-ongoing` | Live/active rounds & schedule sessions |
| Upcoming | `#94A3B8` | `--color-status-upcoming` | Scheduled future items |

## 3. Typography
Loaded via `next/font/google` with `display: 'swap'` and CSS custom properties:
- **Cinzel** (`--font-cinzel`): Cinematic hero titles, section display headers, Trifecta engravings.
- **Space Grotesk** (`--font-space-grotesk`): Technical headings, navigation, Command Centre labels, UI controls.
- **Inter** (`--font-inter`): Editorial prose, descriptions, rules, forms.
- **JetBrains Mono** (`--font-jetbrains-mono`): Live countdowns, public IDs (`DTX-P-0001`), scores, timestamps, telemetry.

## 4. Official Branding Assets
| Asset Key | Path | Observed Dimensions / Format | Intended Placement |
| :--- | :--- | :--- | :--- |
| `wordmarkDark` | `/assets/branding/datronix-logo.png` | `1774x887` RGB PNG (dark crimson backdrop) | Framed branding banners / OG preview |
| `wordmarkTransparent` | `/assets/branding/datronix-icon.png` | `2172x724` RGBA PNG (transparent wordmark) | Hero section (`The Core`), Trifecta Pass emboss, dashboard headers |
| `emblemPlaceholder` | `/assets/branding/datronix-emblem-placeholder.svg` | Vector placeholder (temporary) | Floating navbar, loading indicator, favicon — pending owner-supplied standalone square D emblem PNG |

> **Asset Integrity Rule:** Never stretch, crop-distort, recolor, or replace approved logos with plain text. `datronix-icon.png` is currently a `3:1` transparent full wordmark; a dedicated `1:1` standalone D emblem file is flagged as missing/pending in `DECISIONS.md`.

## 5. Layout, Elevation & Borders
- **Borders:** `1px solid rgba(212, 175, 55, 0.24)` resting; `rgba(212, 175, 55, 0.65)` on focus/highlight.
- **Glass Surface (Floating Nav & Command Panels):** `rgba(36, 16, 21, 0.72)` with `backdrop-filter: blur(14px)` and subtle inner top highlight.
- **Radii:** Sharp architectural corners (`2px`–`6px` for cards/buttons; `9999px` reserved for floating nav pill and status badges).
- **Mobile Immersive Poster (`< 1024px`, Gate A1.2):** Continuous 3-zone full-viewport composition over the unified WebGL atmosphere: compact 3-slot burgundy glass navbar capsule (`[Emblem] — [DATRONIX '27] — [Menu]`, `~92%` width, `50–56px` height with safe-area insets), upper `~30%` branding stack (`86vw` max `430px` 3:1 transparent wordmark + tagline), central `~40%` neural brain showcase (`89%` portrait width target, symmetrical vertical zone attenuation), and lower `~30%` event info (`12 FEBRUARY 2027`, 4-column tabular countdown, equal-width side-by-side CTAs with `Opens Soon` sub-label, and scroll cue).
- **Focus & Contrast:** Visible `2px` Champagne Gold (`#F5E6B8`) focus ring (`outline-offset: 2px`) for keyboard accessibility.
