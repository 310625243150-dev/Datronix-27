# DATRONIX '27 — Gate C Responsive Media & Framing Policy

## 1. Viewport Selection & Layout Alignment
Variant selection matches `CinematicHeroGateway` and `NeuralBrainScene` layout modes rather than user-agent sniffing or touch heuristics:

| Viewport / Layout Mode | Rule | Selected Video | CSS Framing Policy | Crossfade Destination |
| :--- | :--- | :--- | :--- | :--- |
| **Desktop (`w >= 1024px`, `aspect <= 1.95`)** (`1440×900`, `1920×1080`, `2560×1440`, `3840×2160`) | `landscape` | `awakening-desktop-opt.746d8bc0.mp4` (`1920×1080`) | `object-fit: cover`, horizontal focus `72% center` for `aspect < 1.72` (keeps right-side brain unclipped) and `center` near `16:9` | Desktop `high` (`brainTargetX/Scale` matched) |
| **Ultrawide Desktop (`w >= 1024px`, `aspect > 1.95`)** (`3440×1440`, `aspect 2.39`) | `landscape` (height-locked) | `awakening-desktop-opt.746d8bc0.mp4` (`1920×1080`) | Height-locked `h-full w-auto aspect-video right-0` over `#0D0809` with left-edge soft alpha feather mask (`0% -> 100%` over `12%`) so vertical 42° FOV scale matches Three.js `1:1` without 34% vertical crop zoom | Desktop `high` |
| **Mobile Portrait (`w < 1024px`, `w <= h`)** (`320×568`, `390×844`, `430×932`, `768×1024`) | `portrait` | `awakening-mobile-opt.33ca24db.mp4` (`900×1600`) | `object-fit: cover; object-position: center` inside full `100dvh` mobile poster container; on `768×1024` (`aspect 0.75`) matches centered vertical showcase | Mobile `mobile-high` |
| **Compact Mobile Landscape (`w < 1024px`, `w > h` / `h < 540px`)** (`844×390`, `667×375`) | **Bypass** (`landscape-mobile-layout`) | None (zero video download) | Renders live 2-column horizontal layout / calibrated fallback poster immediately (avoids mismatched crop or portrait distortion) | Live landscape hero directly |

## 2. Orientation Lock & Resize Resilience
- Once playback starts for an active `sessionId`, minor viewport resizes and mobile browser address-bar height changes never swap `<video>` sources mid-flight or trigger a second download.
- If a material orientation flip occurs mid-playback (`portrait <-> landscape`) such that the active video no longer aligns with the new layout mode, the controller completes/bypasses the active cinematic safely and exposes the recomputed live hero layout.
- Clicking **Replay intro** starts a fresh `sessionId` and re-evaluates orientation from the current viewport.

## 3. Bypass & Fallback Conditions (Zero Video Fetch)
1. `prefers-reduced-motion: reduce` (unless user clicks explicit opt-in replay).
2. `navigator.connection.saveData === true` or `effectiveType` in `["slow-2g", "2g"]`.
3. Missing H.264 `<video>` playback capability (`!video.canPlayType`).
4. Lower/non-bloom WebGL tiers (`balanced`, `mobile`, `fallback`) where `DirectRenderRig` (`11.9–17.9` luma) would create an uncalibrated step after the `35.4–45.6` video; visitors see the live hero or calibrated `final` WebP poster directly.
5. Session already completed (`sessionStorage["datronix:awakening:gate-b2:completed"] === "true"`).
6. Deep links (`window.location.hash` targeting lower sections `#about-datronix`, `#the-arena`, etc., or initial `scrollY > 120`) and non-hero routes (`/events`, `/trifecta`, `/command-centre`, `/dashboard`, `/admin`, `/registration`, `/coordinator`).
7. Compact mobile landscape layout (`width < 1024 && width > height`).
