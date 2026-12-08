# DATRONIX '27 — Gate C Authoritative Awakening State Machine

## States
1. `idle` — Initial uninitialized mount state before client policy evaluation.
2. `policy-check` — Evaluates URL overrides, reduced motion, `saveData`, codec support, deep links, session flag, quality tier, and viewport layout.
3. `poster` — Displays orientation-matched macro-darkness initial poster (`3.78 KB`),Skip control visible immediately, prepares WebGL prewarm.
4. `loading` — Single video source assigned; awaiting playable frames within `2.8s` startup budget.
5. `ready` — Buffered initial frames available (`HAVE_CURRENT_DATA` / `canplay`); initiates `video.play()`.
6. `playing` — Synchronizing `<video>` timeline (`0.00s–6.80s`) via `requestVideoFrameCallback` / `rAF`; WebGL wakes by `5.60s`.
7. `buffering` — Playback stalled while waiting for buffered range; current frame held cleanly up to `1.5s` stall budget.
8. `handoff-pending` — Reached `6.80s` (or `ended`), awaiting `sceneReady` confirmation within `1.8s` hold budget before revealing canvas.
9. `crossfading` — Video opacity fades `1 -> 0` via `B_smoothstep` over `6.80s–7.50s` (or `0.70s` post-end recovery clock if WebGL became ready late) over opaque WebGL (`opacity: 1`).
10. `live` — Crossfade complete (or direct bypass to WebGL); `<video>` inactive/paused, optional audio stopped, HTML & WebGL interactive, discreet Replay available.
11. `fallback` — Timeout, codec/network failure, autoplay block, or WebGL unavailable; displays calibrated `final` WebP poster + complete interactive HTML hero.
12. `skipped` — Visitor activated `Skip intro` or `Escape`; immediate abort, session marked completed, full HTML + ready WebGL (or final poster) interactive.
13. `error` — Unrecoverable internal media error transitioning deterministically to `fallback`.

## Transition Guards & Session Isolation
- Every async timeout, `onSceneReady`, `oncanplay`, `onwaiting`, `onended`, and optional audio promise checks `event.sessionId === state.sessionId`. Stale callbacks from skipped, unmounted, or superseded replay sessions are ignored.
- Strict Mode re-mounts reset cleanly via cleanup cancellation without leaving multiple `<video>`, `<audio>`, or animation loops.
- `sessionStorage["datronix:awakening:gate-b2:completed"] = "true"` is written only when resolving into `live`, `skipped`, or `fallback` (never merely when `loading` starts). Missing/restricted storage degrades to an in-memory session flag.
- Hard overall safety cap (`12,000 ms` from eligible start) guarantees bounded exit into `live` (if ready) or `fallback`.
