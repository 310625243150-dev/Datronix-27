"""
DATRONIX '27 — Gate C.2 Mobile Startup Timeline Profiler & Reproduction Harness
Captures exact SSR/first-paint visual states, stylesheet/hydration timing, video range requests,
WebGL resource waterfall, requestVideoFrameCallback first-frame timing, and throttled LAN matrices.
"""

import argparse
import json
import subprocess
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

REV = Path(r"d:\Datronix-27\reviews\awakening\gate-c-2")
WORK = Path(r"d:\Datronix-27\cinematic\.renders\awakening\gate-c-2")
RAW_VIDS = WORK / "raw_videos"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

STARTUP_PROBE_JS = """
(() => {
  if (window.__c2Probe) return;
  const p = {
    navStartAbs: performance.timeOrigin,
    timeline: [],
    mediaEvents: [],
    visibleSnapshots: [],
    rafCount: 0,
    firstPaintedCompletedHeroMs: null,
    firstShieldMs: null,
    shieldRemovedMs: null,
    firstPresentedVideoFrameMs: null,
    playCalledMs: null,
    playResolvedMs: null,
    playRejectedReason: null,
    errors: [],
  };
  window.__c2Probe = p;

  const mark = (evt, extra) => {
    p.timeline.push({ tMs: Math.round(performance.now() * 10) / 10, evt, ...(extra || {}) });
  };

  // Intercept HTMLMediaElement.prototype.play
  const origPlay = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function() {
    if (p.playCalledMs === null) {
      p.playCalledMs = Math.round(performance.now() * 10) / 10;
      mark("video_play_invoked", { readyState: this.readyState, src: this.currentSrc || this.src });
    }
    const res = origPlay.apply(this, arguments);
    if (res && typeof res.then === "function") {
      res.then(
        () => {
          if (p.playResolvedMs === null) {
            p.playResolvedMs = Math.round(performance.now() * 10) / 10;
            mark("video_play_resolved", { ct: this.currentTime });
          }
        },
        (err) => {
          p.playRejectedReason = String(err);
          mark("video_play_rejected", { err: String(err) });
        }
      );
    }
    return res;
  };

  const inspectVisual = () => {
    const t = Math.round(performance.now() * 10) / 10;
    const html = document.documentElement;
    const pendingAttr = html.getAttribute("data-awakening-pending");
    const syncAttr = html.getAttribute("data-awakening-sync");
    const vidLayer = document.querySelector('[data-testid="awakening-video-layer"]');
    const vid = document.querySelector('video');
    const fb = document.querySelector('[data-testid="neural-brain-fallback"] img');
    const heroWordmark = document.querySelector('[data-awakening-reveal="true"]');
    const navShell = document.querySelector('.awakening-nav-shell');
    const shield = document.querySelector('[data-testid="awakening-startup-shield"]');
    const csLayer = vidLayer ? getComputedStyle(vidLayer) : null;
    const csWord = heroWordmark ? getComputedStyle(heroWordmark) : null;
    const csNav = navShell ? getComputedStyle(navShell) : null;
    const csShield = shield ? getComputedStyle(shield) : null;
    const aw = window.__DATRONIX_AWAKENING__ || null;

    const vidOpaqueCover = Boolean(csLayer && csLayer.display !== "none" && parseFloat(csLayer.opacity || "0") > 0.85);
    const shieldCovering = Boolean(csShield && csShield.display !== "none" && parseFloat(csShield.opacity || "0") > 0.85);
    const fbSrc = fb ? fb.getAttribute("src") : null;
    const wordVisible = Boolean(csWord && parseFloat(csWord.opacity || "0") > 0.1);
    const isFinalHeroExposed =
      !shieldCovering &&
      !vidOpaqueCover &&
      (wordVisible || (fbSrc && (fbSrc.includes("hero-poster") || fbSrc.includes("final"))));

    if (isFinalHeroExposed && p.firstPaintedCompletedHeroMs === null && document.body) {
      p.firstPaintedCompletedHeroMs = t;
    }
    if ((pendingAttr === "true" || shieldCovering || vidOpaqueCover) && p.firstShieldMs === null) {
      p.firstShieldMs = t;
    }
    if (p.firstShieldMs !== null && p.shieldRemovedMs === null && pendingAttr !== "true" && !shieldCovering) {
      p.shieldRemovedMs = t;
    }

    const snap = {
      t,
      pendingAttr,
      syncAttr,
      vidDisplay: csLayer ? csLayer.display : null,
      vidOpacity: csLayer ? csLayer.opacity : null,
      shieldDisplay: csShield ? csShield.display : null,
      fbSrc,
      wordOpacity: csWord ? csWord.opacity : null,
      navOpacity: csNav ? csNav.opacity : null,
      awPhase: aw ? aw.phase : null,
      awReason: aw ? aw.reason : null,
      sceneReady: aw ? aw.sceneReady : null,
      vTime: vid ? Math.round(vid.currentTime * 1000) / 1000 : null,
      vReadyState: vid ? vid.readyState : null,
      isFinalHeroExposed,
    };
    p.visibleSnapshots.push(snap);
  };

  let attachDone = false;
  const attachMediaListeners = () => {
    const vid = document.querySelector('video');
    if (!vid || attachDone) return;
    attachDone = true;
    for (const ev of ["loadstart", "loadedmetadata", "loadeddata", "canplay", "canplaythrough", "playing", "waiting", "stalled", "ended", "error"]) {
      vid.addEventListener(ev, () => {
        mark("media_" + ev, { ct: vid.currentTime, rs: vid.readyState, src: vid.currentSrc || vid.src });
        if (ev === "playing" && typeof vid.requestVideoFrameCallback === "function") {
          vid.requestVideoFrameCallback((_now, meta) => {
            if (p.firstPresentedVideoFrameMs === null) {
              p.firstPresentedVideoFrameMs = Math.round(performance.now() * 10) / 10;
              mark("rvfc_first_frame", { mediaTime: meta?.mediaTime, presentedFrames: meta?.presentedFrames });
            }
          });
        }
      });
    }
  };

  let lastT = performance.now();
  const loop = (now) => {
    p.rafCount++;
    attachMediaListeners();
    if (now - lastT > 120 || p.visibleSnapshots.length < 35) {
      inspectVisual();
      lastT = now;
    }
    const vid = document.querySelector('video');
    if (vid && !vid.paused && vid.currentTime > 0.01 && p.firstPresentedVideoFrameMs === null && typeof vid.requestVideoFrameCallback !== "function") {
      p.firstPresentedVideoFrameMs = Math.round(performance.now() * 10) / 10;
      mark("fallback_first_frame", { ct: vid.currentTime });
    }
    if (now < 14000) requestAnimationFrame(loop);
  };

  // Earliest DOM readiness checks before/during hydration
  if (document.documentElement) {
    inspectVisual();
  }
  document.addEventListener("DOMContentLoaded", () => { mark("dom_content_loaded"); inspectVisual(); });
  window.addEventListener("load", () => { mark("window_load"); inspectVisual(); });
  requestAnimationFrame(loop);

  try {
    new PerformanceObserver((list) => {
      for (const e of list.getEntries()) {
        mark("paint_" + e.name, { startTime: Math.round(e.startTime * 10) / 10 });
      }
    }).observe({ type: "paint", buffered: true });
  } catch {}
})();
"""


def run_mobile_case(pw, label: str, browser_kind: str = "chromium", cdp_net: dict | None = None, duration_s: float = 13.0, viewport=(390, 844), record_mp4: Path | None = None, take_early_shots: bool = False, url: str = "http://127.0.0.1:3006/"):
    if browser_kind == "webkit":
        br = pw.webkit.launch(headless=True)
        ctx = br.new_context(viewport={"width": viewport[0], "height": viewport[1]}, device_scale_factor=2, has_touch=True, is_mobile=True)
    elif browser_kind == "chrome":
        br = pw.chromium.launch(headless=False, executable_path=CHROME_EXE)
        ctx = br.new_context(
            viewport={"width": viewport[0], "height": viewport[1]},
            device_scale_factor=2, has_touch=True, is_mobile=True,
            record_video_dir=str(RAW_VIDS) if record_mp4 else None,
            record_video_size={"width": viewport[0], "height": viewport[1]} if record_mp4 else None,
        )
    else:
        br = pw.chromium.launch(headless=True)
        ctx = br.new_context(
            viewport={"width": viewport[0], "height": viewport[1]},
            device_scale_factor=2, has_touch=True, is_mobile=True,
            record_video_dir=str(RAW_VIDS) if record_mp4 else None,
            record_video_size={"width": viewport[0], "height": viewport[1]} if record_mp4 else None,
        )

    ctx.add_init_script(STARTUP_PROBE_JS)
    pg = ctx.new_page()
    errs = []
    req_log = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("request", lambda req: req_log.append({"type": req.resource_type, "url": req.url.replace("http://127.0.0.1:3006", ""), "tMs": round(time.time() * 1000)}))
    res_status = []
    pg.on("response", lambda resp: res_status.append({"status": resp.status, "ct": resp.headers.get("content-type", ""), "url": resp.url.replace("http://127.0.0.1:3006", ""), "len": resp.headers.get("content-length")}))

    if cdp_net and browser_kind != "webkit":
        cdp = ctx.new_cdp_session(pg)
        cdp.send("Network.enable")
        cdp.send("Network.emulateNetworkConditions", {
            "offline": cdp_net.get("offline", False),
            "latency": cdp_net.get("latency", 20),
            "downloadThroughput": cdp_net.get("down_bps", -1),
            "uploadThroughput": cdp_net.get("up_bps", -1),
        })

    nav_t0 = time.time()
    pg.goto(url, wait_until="domcontentloaded", timeout=30000)

    shots = []
    if take_early_shots:
        for ms in [150, 450, 900, 1600, 2500, 4500]:
            wait = max(0, ms - int((time.time() - nav_t0) * 1000))
            if wait > 0:
                pg.wait_for_timeout(wait)
            shot_p = WORK / f"{label}_t{ms}ms.png"
            pg.screenshot(path=str(shot_p))
            shots.append(str(shot_p))

    rem = max(0, int((duration_s - (time.time() - nav_t0)) * 1000))
    if rem > 0:
        pg.wait_for_timeout(rem)

    probe = pg.evaluate("() => window.__c2Probe")
    aw = pg.evaluate("() => window.__DATRONIX_AWAKENING__")
    pf = pg.evaluate("() => window.__DATRONIX_PERF__")
    perf_res = pg.evaluate("""() => performance.getEntriesByType('resource').map(r => ({
      name: r.name.replace(location.origin, ''),
      type: r.initiatorType,
      startMs: Math.round(r.startTime),
      ttfbMs: Math.round(r.responseStart),
      endMs: Math.round(r.responseEnd),
      bytes: r.transferSize
    }))""")
    nav_entry = pg.evaluate("""() => {
      const n = performance.getEntriesByType('navigation')[0];
      return n ? { domInteractive: Math.round(n.domInteractive), domContentLoaded: Math.round(n.domContentLoadedEventEnd), responseEnd: Math.round(n.responseEnd), transferSize: n.transferSize } : null;
    }""")

    vid_p = Path(pg.video.path()) if pg.video else None
    ctx.close(); br.close()

    if record_mp4 and vid_p and vid_p.exists():
        subprocess.run(["ffmpeg", "-y", "-i", str(vid_p), "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "19", "-an", "-movflags", "+faststart", str(record_mp4)], check=True, capture_output=True)

    return {
        "label": label,
        "browser": browser_kind,
        "awFinal": aw,
        "perfFinal": pf,
        "errors": errs,
        "navTiming": nav_entry,
        "probe": probe,
        "keyResources": [r for r in perf_res if any(x in r["name"] for x in (".css", ".mp4", ".webp", ".glb", ".bin"))],
        "httpResponses": [r for r in res_status if any(x in r["url"] for x in (".css", ".mp4", ".webp", ".glb", ".bin")) or r["url"] == "/"],
        "shots": shots,
    }


def main():
    REV.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    RAW_VIDS.mkdir(parents=True, exist_ok=True)

    out = {}
    with sync_playwright() as pw:
        # 1. Chrome mobile unthrottled (cold cache)
        out["chrome_mobile_cold"] = run_mobile_case(pw, "before_chrome_cold", browser_kind="chrome", duration_s=13.0, take_early_shots=True)
        # 2. Chrome mobile realistic LAN/Wi-Fi (8 Mbps, 80ms RTT — simulates phone on Wi-Fi hitting 0.0.0.0:3000!)
        out["chrome_mobile_wifi_8mbps_80ms"] = run_mobile_case(
            pw, "before_chrome_8mbps", browser_kind="chrome",
            cdp_net={"down_bps": 8_000_000 // 8, "up_bps": 4_000_000 // 8, "latency": 80},
            duration_s=14.0, take_early_shots=True, record_mp4=REV / "08-mobile-before-fix.mp4",
        )
        # 3. Chrome mobile slow 3G/4G (2 Mbps, 120ms RTT — simulates slow mobile / heavy congestion!)
        out["chrome_mobile_2mbps_120ms"] = run_mobile_case(
            pw, "before_chrome_2mbps", browser_kind="chrome",
            cdp_net={"down_bps": 2_000_000 // 8, "up_bps": 1_000_000 // 8, "latency": 120},
            duration_s=12.0,
        )
        # 4. Playwright WebKit mobile engine (390x844, cold cache)
        out["webkit_mobile_cold"] = run_mobile_case(pw, "before_webkit_cold", browser_kind="webkit", duration_s=13.0, take_early_shots=True)

    (WORK / "repro_before_fix_c2.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    for k, v in out.items():
        pr = v["probe"]
        exposed = [s for s in pr["visibleSnapshots"] if s["isFinalHeroExposed"] and s["t"] < 5500]
        print(f"=== {k} ===")
        print("  awFinal:", {x: (v["awFinal"] or {}).get(x) for x in ("phase", "reason", "startupMs", "stallCount", "droppedFrames")})
        print("  firstExposedFinalHeroMs:", pr["firstPaintedCompletedHeroMs"], "earlyExposedCount(<5.5s):", len(exposed), "firstShieldMs:", pr["firstShieldMs"], "shieldRemovedMs:", pr["shieldRemovedMs"])
        print("  playCalledMs:", pr["playCalledMs"], "playResolvedMs:", pr["playResolvedMs"], "firstFrameMs:", pr["firstPresentedVideoFrameMs"])
        print("  keyEvents:", [(e["tMs"], e["evt"]) for e in pr["timeline"] if "paint" in e["evt"] or "media" in e["evt"] or "play" in e["evt"] or "frame" in e["evt"]])
        print("  earlySnapshots(t<3.5s):", [(s["t"], "pend="+str(s["pendingAttr"]), "vid="+str(s["vidDisplay"])+"/"+str(s["vidOpacity"]), "fb="+str(s["fbSrc"]).split("/")[-1], "wordOp="+str(s["wordOpacity"]), "aw="+str(s["awPhase"])) for s in pr["visibleSnapshots"] if s["t"] < 3500][:12])


if __name__ == "__main__":
    main()
