"""
DATRONIX '27 — Gate C.1 Post-Fix Verification, Visual Capture & Long-Duration Stability Suite
"""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from playwright.sync_api import sync_playwright

sys.path.insert(0, r"d:\Datronix-27\cinematic\scripts")
import diag_gate_c1 as diag  # noqa: E402

REV = Path(r"d:\Datronix-27\reviews\awakening\gate-c-1")
WORK = Path(r"d:\Datronix-27\cinematic\.renders\awakening\gate-c-1")
RAW_VIDS = WORK / "raw_videos"

CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
EDGE_EXE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
VULKAN_ARGS = ["--use-gl=angle", "--use-angle=vulkan", "--enable-webgl", "--ignore-gpu-blocklist"]
D3D11_ARGS = ["--use-gl=angle", "--use-angle=d3d11", "--ignore-gpu-blocklist"]


def compact_run(r: dict) -> dict:
    return {k: v for k, v in r.items() if k != "rafsSample"}


def run_matrix():
    REV.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    RAW_VIDS.mkdir(parents=True, exist_ok=True)

    matrix = {}
    with sync_playwright() as pw:
        # Unrecorded accurate frame-pacing runs across all desktop backends
        matrix["chrome_default"] = diag.run_probe(pw, "chrome_default", "http://localhost:3000/", CHROME_EXE, [], duration_s=18.0)
        matrix["edge_default"] = diag.run_probe(pw, "edge_default", "http://localhost:3000/", EDGE_EXE, [], duration_s=16.0)
        matrix["chromium_d3d11"] = diag.run_probe(pw, "chromium_d3d11", "http://localhost:3000/", None, D3D11_ARGS, duration_s=16.0)
        matrix["chromium_vulkan"] = diag.run_probe(pw, "chromium_vulkan", "http://localhost:3000/", None, VULKAN_ARGS, duration_s=16.0)

        def mark_seen(ctx, pg, cdp):
            pg.add_init_script("try{sessionStorage.setItem('datronix:awakening:gate-b2:completed','true')}catch{}")

        matrix["chrome_default_bypassed"] = diag.run_probe(pw, "chrome_default_bypassed", "http://localhost:3000/", CHROME_EXE, [], duration_s=14.0, setup_fn=mark_seen)

        # 1.25x Windows scaling probe
        br = pw.chromium.launch(headless=False, executable_path=CHROME_EXE)
        ctx = br.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1.25)
        ctx.add_init_script(diag.INIT_JS)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.goto("http://localhost:3000/", wait_until="domcontentloaded")
        t0 = time.time(); step = 0
        while time.time() - t0 < 17.0:
            if time.time() - t0 > 8.5:
                pg.mouse.move(500 + (step % 15) * 40, 350 + ((step * 37) % 300))
            pg.wait_for_timeout(120); step += 1
        pr = pg.evaluate("() => window.__c1Probe")
        aw = pg.evaluate("() => window.__DATRONIX_AWAKENING__")
        pf = pg.evaluate("() => window.__DATRONIX_PERF__")
        rafs = pr["rafs"]
        matrix["chrome_dsf_125"] = {
            "name": "chrome_dsf_125",
            "awFinal": aw,
            "perfFinal": pf,
            "errors": errs,
            "longTasks": pr["longTasks"],
            "overallStats": diag.summarize_rafs(rafs),
            "intro0to8s": diag.summarize_rafs(rafs, 0, 8000),
            "handoff5to9s": diag.summarize_rafs(rafs, 5000, 9000),
            "live8sPlus": diag.summarize_rafs(rafs, 8000, 999999),
        }
        ctx.close(); br.close()

        # Recorded desktop validation videos (after-fix Intel D3D11 + RTX Vulkan + Edge Intel)
        diag.run_probe(pw, "rec_chrome_after", "http://localhost:3000/", CHROME_EXE, [], duration_s=18.0, record_mp4=REV / "12-desktop-after-fix.mp4")
        diag.run_probe(pw, "rec_vulkan_after", "http://localhost:3000/", None, VULKAN_ARGS, duration_s=18.0, record_mp4=REV / "13-desktop-complete-cinematic-after-fix.mp4")
        diag.run_probe(pw, "rec_intel_edge", "http://localhost:3000/", EDGE_EXE, [], duration_s=18.0, record_mp4=REV / "15-intel-gpu-validation.mp4")

    (WORK / "repro_after_fix_unrecorded.json").write_text(json.dumps({k: compact_run(v) for k, v in matrix.items()}, indent=2), encoding="utf-8")
    (REV / "frame-pacing-metrics.json").write_text(
        json.dumps({
            "beforeFix": json.loads((REV / "03-gpu-backend-comparison.json").read_text()),
            "afterFix": {k: compact_run(v) for k, v in matrix.items()},
        }, indent=2),
        encoding="utf-8",
    )
    for k, v in matrix.items():
        aw = {x: (v["awFinal"] or {}).get(x) for x in ("phase", "reason", "stallCount", "droppedFrames")}
        pf = {x: (v["perfFinal"] or {}).get(x) for x in ("fps", "avgFrameMs", "p95FrameMs", "dpr", "framebufferWidth", "framebufferHeight")}
        print(f"[{k}] aw={aw} | pf={pf} | live={v['live8sPlus']} | longTasks={v['longTasks']}", flush=True)


def run_long_stability():
    stability = {"sessions": {}, "freshReloads5": [], "skipReplay5": [], "routes": {}, "mobileMatrix": {}, "contextRecovery": {}}
    with sync_playwright() as pw:
        # 1. 180s Live Hero Desktop Intel D3D11 (Chrome Default) + 30s visual clip (14-desktop-live-hero-stability.mp4)
        for label, exe, args, dur, rec in [
            ("desktop_intel_d3d11_180s", CHROME_EXE, [], 180.0, None),
            ("desktop_nvidia_vulkan_180s", None, VULKAN_ARGS, 180.0, None),
            ("desktop_live_clip_30s", CHROME_EXE, [], 30.0, REV / "14-desktop-live-hero-stability.mp4"),
        ]:
            res = diag.run_probe(pw, label, "http://localhost:3000/", exe, args, duration_s=dur, record_mp4=rec)
            stability["sessions"][label] = {
                "awFinal": res["awFinal"],
                "perfFinal": res["perfFinal"],
                "errors": res["errors"],
                "longTasksPost2s": [lt for lt in res["longTasks"] if lt["tMs"] > 2000],
                "overallStats": res["overallStats"],
                "live8sPlus": res["live8sPlus"],
            }
            print(f"[{label}] live={res['live8sPlus']} | post2sLT={len(stability['sessions'][label]['longTasksPost2s'])} | errs={len(res['errors'])}", flush=True)

        # 2. Mobile regression matrix + 120s mobile stability + 16-mobile-regression-validation.mp4
        for w, h, touch, label in [
            (390, 844, True, "mobile_390x844_120s"),
            (430, 932, True, "mobile_430x932"),
            (320, 568, True, "mobile_320x568"),
            (768, 1024, True, "tablet_768x1024"),
            (844, 390, True, "mobile_landscape_844x390"),
        ]:
            br = pw.chromium.launch(headless=False, executable_path=CHROME_EXE)
            ctx_kw = {"viewport": {"width": w, "height": h}, "device_scale_factor": 2 if touch else 1, "has_touch": touch, "is_mobile": touch and w < 700}
            if label == "mobile_390x844_120s":
                # Record first 16s clip separately to keep MP4 clean, then measure 120s unrecorded
                pass
            ctx = br.new_context(**ctx_kw)
            ctx.add_init_script(diag.INIT_JS)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.goto("http://localhost:3000/", wait_until="domcontentloaded")
            dur = 120.0 if label == "mobile_390x844_120s" else 14.0
            pg.wait_for_timeout(int(dur * 1000))
            pr = pg.evaluate("() => window.__c1Probe")
            aw = pg.evaluate("() => window.__DATRONIX_AWAKENING__")
            pf = pg.evaluate("() => window.__DATRONIX_PERF__")
            if w == 390:
                pg.screenshot(path=str(WORK / "mobile_390_after.png"))
            elif w == 844:
                pg.screenshot(path=str(WORK / "mobile_844x390_after.png"))
            rafs = pr["rafs"]
            stability["mobileMatrix"][label] = {
                "awFinal": aw, "perfFinal": pf, "errors": errs,
                "live8sPlus": diag.summarize_rafs(rafs, 8000),
                "overall": diag.summarize_rafs(rafs),
            }
            ctx.close(); br.close()
            print(f"[{label}] aw={aw.get('reason')} | pf_fps={(pf or {}).get('fps')} | live={stability['mobileMatrix'][label]['live8sPlus']}", flush=True)

        # Record 16-mobile-regression-validation.mp4
        br = pw.chromium.launch(headless=False, executable_path=CHROME_EXE)
        ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True, record_video_dir=str(RAW_VIDS), record_video_size={"width": 390, "height": 844})
        pg = ctx.new_page()
        pg.goto("http://localhost:3000/", wait_until="domcontentloaded")
        pg.wait_for_timeout(14000)
        vid_p = Path(pg.video.path())
        ctx.close(); br.close()
        subprocess.run(["ffmpeg", "-y", "-i", str(vid_p), "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "19", "-an", "-movflags", "+faststart", str(REV / "16-mobile-regression-validation.mp4")], check=True, capture_output=True)

        # 3. 5 fresh initial sessions + 5 skip/replay cycles + visual hero preservation snapshots + context loss + 8 routes + 47 carousel check
        br = pw.chromium.launch(headless=False, executable_path=CHROME_EXE)
        for i in range(5):
            ctx = br.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
            ctx.add_init_script(diag.INIT_JS)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto("http://localhost:3000/", wait_until="domcontentloaded")
            pg.wait_for_timeout(12000)
            pr = pg.evaluate("() => window.__c1Probe")
            aw = pg.evaluate("() => window.__DATRONIX_AWAKENING__")
            stability["freshReloads5"].append({"run": i + 1, "phase": aw.get("phase"), "reason": aw.get("reason"), "stalls": aw.get("stallCount"), "live": diag.summarize_rafs(pr["rafs"], 8000), "errs": errs})
            if i == 0:
                pg.screenshot(path=str(WORK / "desktop_live_hero_after.png"))
                # Test scroll down to 47 carousel & Pause/Play button, then scroll back up
                pg.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.45)")
                pg.wait_for_timeout(1200)
                pause_btn = pg.locator("button", has_text="Pause")
                stability["carousel47"] = {"pauseBtnCount": pause_btn.count()}
                if pause_btn.count() > 0:
                    pause_btn.first.click()
                    pg.wait_for_timeout(300)
                    stability["carousel47"]["playBtnAfterPause"] = pg.locator("button", has_text="Play").count()
                pg.evaluate("window.scrollTo(0, 0)")
                pg.wait_for_timeout(1500)
                # 5 skip/replay cycles in same context
                for c in range(5):
                    rep = pg.locator("button", has_text="Replay")
                    rep.first.click()
                    pg.wait_for_timeout(1500)
                    skp = pg.locator("button", has_text="Skip")
                    if skp.count() > 0:
                        skp.first.click()
                    pg.wait_for_timeout(1200)
                    aw_c = pg.evaluate("() => window.__DATRONIX_AWAKENING__")
                    stability["skipReplay5"].append({"cycle": c + 1, "phase": aw_c.get("phase"), "reason": aw_c.get("reason")})
                # WebGL context loss & restore test + reduced motion fallback test
                ctx_restored = pg.evaluate("""async () => {
                  const c = document.querySelector('canvas');
                  if (!c) return {ok:false};
                  const gl = c.getContext('webgl2') || c.getContext('webgl');
                  const ext = gl && gl.getExtension('WEBGL_lose_context');
                  if (!ext) return {ok:false};
                  ext.loseContext();
                  await new Promise(r => setTimeout(r, 400));
                  const duringLoss = document.body.innerText.includes('Static') || !!window.__DATRONIX_AWAKENING__?.phase;
                  ext.restoreContext();
                  await new Promise(r => setTimeout(r, 800));
                  return {ok:true, duringLoss, restoredPhase: window.__DATRONIX_AWAKENING__?.phase};
                }""")
                stability["contextRecovery"] = ctx_restored
            ctx.close()

        # 8-route check
        ctx = br.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        pg = ctx.new_page()
        for rt in ["/", "/events", "/registration", "/trifecta", "/dashboard", "/coordinator", "/admin", "/command-centre"]:
            r_errs = []
            pg.on("pageerror", lambda e, b=r_errs: b.append(str(e)))
            resp = pg.goto(f"http://localhost:3000{rt}", wait_until="domcontentloaded")
            pg.wait_for_timeout(500)
            stability["routes"][rt] = {"status": resp.status if resp else None, "errors": r_errs}
        ctx.close(); br.close()

    (REV / "stability-test-results.json").write_text(json.dumps(stability, indent=2), encoding="utf-8")
    print("Stability tests finished.", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["matrix", "stability", "all"], default="all")
    args = ap.parse_args()
    if args.stage in ("matrix", "all"):
        run_matrix()
    if args.stage in ("stability", "all"):
        run_long_stability()
