# Gate C.2 — Mobile Startup Reproduction Report (`880a822` & `b206d07`)

**Baseline Checkpoints Inspected:** `880a822` (Gate C) and `b206d07` (Gate C.1) on branch `feature/awakening-cinematic`  
**Server Target:** Production builds served independently on isolated worktree ports (`npm run start -- -H 0.0.0.0 -p 3006` for `b206d07`, `-p 3007` for `880a822`)

---

## 1. Physical Device Testing Limitation & Diagnostic Procedure

Direct USB-tethered physical iOS Safari and Android Chrome telemetry could not be captured inside this local agent environment because physical handset test devices are not attached to this workstation. Per Section 5 & Section 25, **Chromium desktop mobile emulation and Playwright WebKit (`390x844`, `2x` DPR, touch enabled) are NOT claimed to substitute for physical iPhone/Android hardware**, and an explicit owner diagnostic check (`?debug=1` / Safari Web Inspector / `chrome://inspect`) is included in [`GATE_C_2_REPORT.md`](file:///d:/Datronix-27/reviews/awakening/gate-c-2/GATE_C_2_REPORT.md).

Nevertheless, running the real production Next.js server over simulated mobile Wi-Fi (`8 Mbps / 80 ms RTT`) and constrained mobile (`2 Mbps / 120 ms RTT`) network conditions **directly reproduced the exact symptom reported by the owner**:
1. The page initially paints/reveals a **frozen static completed hero** (`awakening-mobile-final.7538979c.webp` + full branding, countdown, CTAs, and navbar).
2. After a multi-second wait (`~1.3s–3.5s+`), React hydration / media loading overtakes the screen and **late-starts the opening cinematic**.

---

## 2. Measured Before-Fix Reproduction Matrix ([03-before-fix-startup-timeline.png](file:///d:/Datronix-27/reviews/awakening/gate-c-2/03-before-fix-startup-timeline.png))

| Build & Condition (`390x844` Mobile) | Outcome | Completed Hero Exposed Before Intro | Window of Frozen Hero Exposure | `media_canplay` (ms) | `play()` Invoked (ms) | 1st Presented Frame (`rVFC` / fallback) | Video Stalls |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Gate C `880a822` — Cold Chrome Mobile (Unthrottled) | `completed` | **YES** (`4` early samples) | `325.3 ms` → hydration (`~600 ms`) | `~850 ms` | `994.0 ms` | `1,014.1 ms` | `0` |
| Gate C `880a822` — Cold WebKit (`390x844`) | `completed` | **YES** (`5` early samples) | `58.0 ms` → hydration (`~500 ms`) | `~1,240 ms` | `1,254.0 ms` | `1,304.0 ms` | `0` |
| Gate C `880a822` — `8 Mbps / 80 ms` Wi-Fi | `completed` | **YES** (`31` early samples) | `278.1 ms` → `~1,150 ms` | `~1,550 ms` | `1,574.0 ms` | `1,606.9 ms` | `4` |
| Gate C `880a822` — `2 Mbps / 120 ms` Mobile | `buffering` | **YES** (`49` early samples) | `729.3 ms` → `~3,250 ms` | `~4,380 ms` | `4,389.8 ms` | `4,416.8 ms` | `5` |
| Gate C.1 `b206d07` — Cold Chrome Mobile (Unthrottled) | `completed` | Masked `< 1.5s` only | Masked (fast hydration `708.9 ms`) | `882.0 ms` | **`1,861.8 ms`** *(+980ms WebGL hold)* | **`1,894.3 ms`** | `0` |
| Gate C.1 `b206d07` — Cold WebKit (`390x844`) | `completed` | Masked `< 1.5s` only | Masked (fast hydration `1,385 ms`) | `2,387.0 ms` | `2,386.0 ms` | **`2,462.0 ms`** | `0` |
| Gate C.1 `b206d07` — `8 Mbps / 80 ms` Wi-Fi | `completed` | Masked `< 1.5s` only | Masked (hydrated at `1,132.7 ms`) | `1,621.4 ms` | `2,035.1 ms` | `2,071.1 ms` | **`3`** |
| Gate C.1 `b206d07` — `2 Mbps / 120 ms` Mobile | `buffering` | **YES** (`10` early samples) | **`1,959.4 ms -> 3,316.1 ms` (`1,357 ms`!)** | `4,302.5 ms` | `4,302.1 ms` | **`4,305.7 ms`** *(late cinematic starts)* | `4` |

Source telemetry: [`06-mobile-network-waterfall.json`](file:///d:/Datronix-27/reviews/awakening/gate-c-2/06-mobile-network-waterfall.json), [`08-mobile-before-fix.mp4`](file:///d:/Datronix-27/reviews/awakening/gate-c-2/08-mobile-before-fix.mp4).

---

## 3. Server HTTP, Asset & Stylesheet Verification

- **HTTP Byte Ranges (`awakening-mobile-opt.33ca24db.mp4`):** `HTTP 206 Partial Content`, `Accept-Ranges: bytes`, `Content-Range: bytes 0-1/3673935`, `Content-Type: video/mp4`, `Cache-Control: public, max-age=31536000, immutable`.
- **MP4 Container Layout:** `moov` atom starts immediately at offset `32` (`ftyp`, `free`, `moov` -> `faststart` verified).
- **Root Cause of Stale `.next/` Collision Observed Earlier:** Running `next start` against a `.next/` folder shared with an active `next dev` session overwrote webpack server runtime (`Cannot find module './vendor-chunks/motion-dom.js'`), reinforcing that production startup validation must never share `.next/` with `next dev`.
