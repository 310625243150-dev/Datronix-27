"""
DATRONIX '27 — Gate C.1 Desktop Freeze Reproduction & Frame-Pacing Profiler

Captures per-rAF monotonic deltas, PerformanceObserver('longtask'), video frame drops,
WebGL renderer info, Chrome DevTools Performance trace (06-browser-performance-trace.json),
and desktop video recording across:
  - Normal headed Google Chrome (default ANGLE/Windows GPU)
  - Normal headed Microsoft Edge (default ANGLE/Windows GPU)
  - Playwright Chromium (ANGLE D3D11)
  - Playwright Chromium (ANGLE Vulkan)
"""

import argparse
import json
import subprocess
import time
from pathlib import Path

import numpy as np
from playwright.sync_api import sync_playwright

REV = Path(r"d:\Datronix-27\reviews\awakening\gate-c-1")
WORK = Path(r"d:\Datronix-27\cinematic\.renders\awakening\gate-c-1")
RAW_VIDS = WORK / "raw_videos"

INIT_JS = """
(() => {
  if (window.__c1Probe) return;
  const p = {
    t0: performance.now(),
    rafs: [],
    longTasks: [],
    events: [],
    lastRaf: performance.now(),
  };
  window.__c1Probe = p;

  try {
    const obs = new PerformanceObserver((list) => {
      for (const e of list.getEntries()) {
        p.longTasks.push({
          tMs: Math.round(e.startTime - p.t0),
          durMs: Math.round(e.duration),
          name: e.name,
        });
      }
    });
    obs.observe({ type: 'longtask', buffered: true });
  } catch {}

  const tick = (now) => {
    const dt = now - p.lastRaf;
    p.lastRaf = now;
    const aw = window.__DATRONIX_AWAKENING__ || null;
    const pf = window.__DATRONIX_PERF__ || null;
    p.rafs.push({
      tMs: Math.round(now - p.t0),
      dt: Number(dt.toFixed(2)),
      phase: aw ? aw.phase : null,
      vTime: aw ? aw.videoCurrentTime : null,
      sceneReady: aw ? aw.sceneReady : null,
      tier: pf ? pf.tier : (aw ? aw.qualityTier : null),
      drawCalls: pf ? pf.drawCalls : null,
      dropped: aw ? aw.droppedFrames : 0,
    });
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
})();
"""


def summarize_rafs(rafs: list[dict], start_ms: int = 0, end_ms: int = 999999) -> dict:
    dts = [r["dt"] for r in rafs if start_ms <= r["tMs"] <= end_ms and r["tMs"] > 100]
    if not dts:
        return {"count": 0}
    arr = np.array(dts, dtype=np.float64)
    spikes = [r for r in rafs if start_ms <= r["tMs"] <= end_ms and r["tMs"] > 100 and r["dt"] > 50.0]
    return {
        "samples": len(dts),
        "medianMs": round(float(np.percentile(arr, 50)), 2),
        "p95Ms": round(float(np.percentile(arr, 95)), 2),
        "p99Ms": round(float(np.percentile(arr, 99)), 2),
        "p99_9Ms": round(float(np.percentile(arr, 99.9)), 2),
        "maxMs": round(float(arr.max()), 2),
        "gt16_67ms": int((arr > 16.67).sum()),
        "gt33_33ms": int((arr > 33.33).sum()),
        "gt50ms": int((arr > 50.0).sum()),
        "gt100ms": int((arr > 100.0).sum()),
        "gt250ms": int((arr > 250.0).sum()),
        "topSpikes": sorted(spikes, key=lambda x: -x["dt"])[:15],
    }


def run_probe(pw, name: str, url: str, executable_path: str | None, args: list[str], duration_s: float = 16.0, record_mp4: Path | None = None, save_trace: Path | None = None, viewport=(1920, 1080), setup_fn=None):
    launch_kw = {"headless": False, "args": args}
    if executable_path:
        launch_kw["executable_path"] = executable_path
    br = pw.chromium.launch(**launch_kw)
    ctx_kw = {"viewport": {"width": viewport[0], "height": viewport[1]}, "device_scale_factor": 1}
    if record_mp4:
        ctx_kw["record_video_dir"] = str(RAW_VIDS)
        ctx_kw["record_video_size"] = {"width": viewport[0], "height": viewport[1]}
    ctx = br.new_context(**ctx_kw)
    ctx.add_init_script(INIT_JS)
    pg = ctx.new_page()

    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)

    cdp = None
    trace_events = []
    if save_trace:
        cdp = ctx.new_cdp_session(pg)
        cdp.on("Tracing.dataCollected", lambda params: trace_events.extend(params.get("value", [])))
        cdp.send("Tracing.start", {"categories": "devtools.timeline,disabled-by-default-devtools.timeline,v8.execute"})

    if setup_fn:
        setup_fn(ctx, pg, cdp)

    pg.goto(url, wait_until="domcontentloaded", timeout=30000)

    # Active mouse sweep during post-handoff interval (9s..end)
    t_start = time.time()
    step = 0
    while time.time() - t_start < duration_s:
        elapsed = time.time() - t_start
        if elapsed > 8.5:
            px = viewport[0] * (0.25 + 0.5 * ((step % 20) / 20.0))
            py = viewport[1] * (0.30 + 0.4 * (((step + 7) % 20) / 20.0))
            pg.mouse.move(px, py)
        pg.wait_for_timeout(120)
        step += 1

    if save_trace and cdp:
        done = []
        cdp.on("Tracing.tracingComplete", lambda _: done.append(True))
        cdp.send("Tracing.end")
        for _ in range(40):
            if done:
                break
            pg.wait_for_timeout(100)
        # Keep key long/main-thread/frame/GPU events compactly to avoid 50MB bloat
        compact = [
            e for e in trace_events
            if (e.get("dur", 0) >= 8000) or e.get("name") in ("EvaluateScript", "FunctionCall", "MajorGC", "MinorGC", "RunTask", "Commit", "CompositeLayers")
        ][:6000]
        save_trace.write_text(json.dumps({"name": name, "eventCountTotal": len(trace_events), "filteredEvents": compact}), encoding="utf-8")

    probe = pg.evaluate("() => window.__c1Probe")
    aw = pg.evaluate("() => window.__DATRONIX_AWAKENING__")
    pf = pg.evaluate("() => window.__DATRONIX_PERF__")
    vid_p = Path(pg.video.path()) if pg.video else None
    ctx.close()
    br.close()

    if record_mp4 and vid_p and vid_p.exists():
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(vid_p), "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "19", "-an", "-movflags", "+faststart", str(record_mp4)],
            check=True, capture_output=True,
        )

    rafs = probe["rafs"]
    return {
        "name": name,
        "url": url,
        "viewport": list(viewport),
        "awFinal": aw,
        "perfFinal": pf,
        "errors": errs,
        "longTasks": probe["longTasks"],
        "overallStats": summarize_rafs(rafs),
        "intro0to8s": summarize_rafs(rafs, 0, 8000),
        "handoff5to9s": summarize_rafs(rafs, 5000, 9000),
        "live8sPlus": summarize_rafs(rafs, 8000, 999999),
        "rafsSample": rafs,
    }


def main():
    REV.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    RAW_VIDS.mkdir(parents=True, exist_ok=True)

    results = {}
    with sync_playwright() as pw:
        # 1. Real default headed Google Chrome (default GPU & ANGLE backend!)
        results["chrome_default"] = run_probe(
            pw,
            "chrome_default",
            "http://localhost:3000/",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            [],
            duration_s=18.0,
            record_mp4=REV / "11-desktop-before-fix.mp4",
            save_trace=REV / "06-browser-performance-trace.json",
        )
        # 2. Real default headed Microsoft Edge
        results["edge_default"] = run_probe(
            pw,
            "edge_default",
            "http://localhost:3000/",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            [],
            duration_s=16.0,
        )
        # 3. Chromium ANGLE D3D11 explicit
        results["chromium_d3d11"] = run_probe(
            pw,
            "chromium_d3d11",
            "http://localhost:3000/",
            None,
            ["--use-gl=angle", "--use-angle=d3d11", "--ignore-gpu-blocklist"],
            duration_s=16.0,
        )
        # 4. Chromium ANGLE Vulkan explicit
        results["chromium_vulkan"] = run_probe(
            pw,
            "chromium_vulkan",
            "http://localhost:3000/",
            None,
            ["--use-gl=angle", "--use-angle=vulkan", "--enable-webgl", "--ignore-gpu-blocklist"],
            duration_s=16.0,
        )
        # 5. Chrome Default with Gate C intro bypassed (?fallback=no-match -> sessionCompleted trick via init script)
        def mark_seen(ctx, pg, cdp):
            pg.add_init_script("try{sessionStorage.setItem('datronix:awakening:gate-b2:completed','true')}catch{}")
        results["chrome_default_bypassed"] = run_probe(
            pw,
            "chrome_default_bypassed",
            "http://localhost:3000/",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            [],
            duration_s=14.0,
            setup_fn=mark_seen,
        )

    compact_summary = {
        k: {kk: vv for kk, vv in v.items() if kk != "rafsSample"}
        for k, v in results.items()
    }
    (WORK / "repro_before_fix.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    (REV / "03-gpu-backend-comparison.json").write_text(json.dumps(compact_summary, indent=2), encoding="utf-8")
    for k, v in compact_summary.items():
        r = (v.get("perfFinal") or {}).get("renderer", "N/A")
        print(f"[{k}] renderer={r} | overall={v['overallStats']} | longTasks={v['longTasks']}", flush=True)


if __name__ == "__main__":
    main()
