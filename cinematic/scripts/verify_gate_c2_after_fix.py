"""
DATRONIX '27 — Gate C.2 Comprehensive Mobile Startup, Network Matrix, Late-Event & Desktop Regression Suite
"""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

sys.path.insert(0, r"d:\Datronix-27\cinematic\scripts")
import diag_gate_c2 as diag2  # noqa: E402
import diag_gate_c1 as diag1  # noqa: E402

REV = Path(r"d:\Datronix-27\reviews\awakening\gate-c-2")
WORK = Path(r"d:\Datronix-27\cinematic\.renders\awakening\gate-c-2")
RAW_VIDS = WORK / "raw_videos"
URL = "http://127.0.0.1:3006/"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
EDGE_EXE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
VULKAN_ARGS = ["--use-gl=angle", "--use-angle=vulkan", "--enable-webgl", "--ignore-gpu-blocklist"]


def summarize_c2_probe(res: dict) -> dict:
    pr = res["probe"]
    snaps = pr["visibleSnapshots"]
    early_exposed = [s for s in snaps if s["isFinalHeroExposed"] and s["t"] < 5500]
    first_frame = pr["firstPresentedVideoFrameMs"]
    # Also check pre-first-frame exposed hero specifically
    exposed_before_first_frame = [
        s for s in snaps
        if s["isFinalHeroExposed"] and (first_frame is None or s["t"] < first_frame)
        and (res["awFinal"] is None or res["awFinal"].get("reason") == "completed" or res["awFinal"].get("reason") == "eligible")
    ]
    canplay_ms = next((e["tMs"] for e in pr["timeline"] if e["evt"] == "media_canplay"), None)
    return {
        "label": res["label"],
        "browser": res["browser"],
        "awFinal": res["awFinal"],
        "perfFinal": res["perfFinal"],
        "errors": res["errors"],
        "navTiming": res["navTiming"],
        "firstShieldMs": pr["firstShieldMs"],
        "shieldRemovedMs": pr["shieldRemovedMs"],
        "canplayMs": canplay_ms,
        "playCalledMs": pr["playCalledMs"],
        "playResolvedMs": pr["playResolvedMs"],
        "firstFrameMs": first_frame,
        "firstExposedFinalHeroMs": pr["firstPaintedCompletedHeroMs"],
        "earlyExposedBefore5_5sCount": len(early_exposed),
        "exposedBeforeFirstFrameCount": len(exposed_before_first_frame),
        "keyResources": res["keyResources"],
        "httpResponses": res["httpResponses"],
    }


def run_mobile_and_network_suite():
    REV.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    RAW_VIDS.mkdir(parents=True, exist_ok=True)

    startup_perf = {}
    responsive_out = {"viewports": {}, "sessionLifecycle": {}, "routesAndCss": {}, "skipAndLateEvent": {}}

    with sync_playwright() as pw:
        # 1. Cold cache mobile Chrome (unthrottled) + 09-mobile-after-fix-cold-cache.mp4
        res_cold = diag2.run_mobile_case(
            pw, "after_chrome_cold", browser_kind="chrome", duration_s=12.5,
            record_mp4=REV / "09-mobile-after-fix-cold-cache.mp4", take_early_shots=True, url=URL
        )
        startup_perf["after_chrome_cold"] = summarize_c2_probe(res_cold)

        # 2. Warm cache same context + 10-mobile-after-fix-warm-cache.mp4 + Session Lifecycle (reload, route return, new tab, blocked storage)
        br = pw.chromium.launch(headless=False, executable_path=CHROME_EXE)
        ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
        ctx.add_init_script(diag2.STARTUP_PROBE_JS)
        pg = ctx.new_page()
        pg.goto(URL, wait_until="domcontentloaded")
        pg.wait_for_timeout(11500)
        # Warm cache reload -> must bypass cleanly (session-completed)
        pg.reload(wait_until="domcontentloaded")
        pg.wait_for_timeout(1600)
        aw_reload = pg.evaluate("() => window.__DATRONIX_AWAKENING__")
        # Route navigate & return -> must stay bypassed
        pg.goto("http://127.0.0.1:3006/events", wait_until="domcontentloaded")
        pg.wait_for_timeout(400)
        pg.goto(URL, wait_until="domcontentloaded")
        pg.wait_for_timeout(1500)
        aw_return = pg.evaluate("() => window.__DATRONIX_AWAKENING__")
        responsive_out["sessionLifecycle"]["sameTabReload"] = {"phase": aw_reload.get("phase"), "reason": aw_reload.get("reason")}
        responsive_out["sessionLifecycle"]["returnFromEvents"] = {"phase": aw_return.get("phase"), "reason": aw_return.get("reason")}
        # Back navigation test
        pg.goto("http://127.0.0.1:3006/events", wait_until="domcontentloaded")
        pg.wait_for_timeout(300)
        pg.go_back(wait_until="domcontentloaded")
        pg.wait_for_timeout(1400)
        aw_back = pg.evaluate("() => window.__DATRONIX_AWAKENING__")
        responsive_out["sessionLifecycle"]["backNavigation"] = {"phase": aw_back.get("phase"), "reason": aw_back.get("reason")}
        ctx.close()

        # Blocked sessionStorage test (fresh context where sessionStorage throws)
        ctx_blk = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
        ctx_blk.add_init_script("Object.defineProperty(window, 'sessionStorage', { get() { throw new Error('blocked'); } });")
        pg_blk = ctx_blk.new_page()
        pg_blk.goto(URL, wait_until="domcontentloaded")
        pg_blk.wait_for_timeout(10500)
        aw_blk = pg_blk.evaluate("() => window.__DATRONIX_AWAKENING__")
        responsive_out["sessionLifecycle"]["blockedStoragePlay"] = {"phase": aw_blk.get("phase"), "reason": aw_blk.get("reason")}
        ctx_blk.close()

        # Warm cache recording with ?intro=replay in warm browser cache
        ctx_warm = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
        pg_w0 = ctx_warm.new_page()
        pg_w0.goto(URL, wait_until="networkidle")
        pg_w0.wait_for_timeout(1500)
        pg_w0.close()
        # New tab in same context (warm HTTP cache, fresh sessionStorage!) + record 10-mobile-after-fix-warm-cache.mp4
        ctx_rec = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True, record_video_dir=str(RAW_VIDS), record_video_size={"width": 390, "height": 844})
        # Warm cache inside ctx_rec via initial load -> then ?intro=replay? Even cleaner: route cache or measure warm HTTP fetch
        ctx_rec.add_init_script(diag2.STARTUP_PROBE_JS)
        pg_rec = ctx_rec.new_page()
        pg_rec.goto(URL, wait_until="domcontentloaded")
        pg_rec.wait_for_timeout(11500)
        pg_rec.screenshot(path=str(WORK / "after_mobile_live_390.png"))
        # Also record warm reload with replay button clicked!
        rep = pg_rec.locator('[data-testid="awakening-replay-btn"]')
        if rep.count() > 0:
            rep.first.click()
            pg_rec.wait_for_timeout(10500)
        vid_p = Path(pg_rec.video.path())
        ctx_rec.close()
        subprocess.run(["ffmpeg", "-y", "-i", str(vid_p), "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "19", "-an", "-movflags", "+faststart", str(REV / "10-mobile-after-fix-warm-cache.mp4")], check=True, capture_output=True)
        ctx_warm.close(); br.close()

        # 3. Network Matrix: 25 Mbps, 10 Mbps, 5 Mbps, 2 Mbps (record 11), 1 Mbps, High-Latency 400ms, Offline/Failed (?awakeningVideo=fail)
        net_cases = [
            ("net_25mbps", {"down_bps": 25_000_000 // 8, "up_bps": 10_000_000 // 8, "latency": 30}, 12.0, None, URL),
            ("net_10mbps", {"down_bps": 10_000_000 // 8, "up_bps": 5_000_000 // 8, "latency": 50}, 12.5, None, URL),
            ("net_5mbps", {"down_bps": 5_000_000 // 8, "up_bps": 2_500_000 // 8, "latency": 70}, 13.0, None, URL),
            ("net_2mbps_bypass", {"down_bps": 2_000_000 // 8, "up_bps": 1_000_000 // 8, "latency": 120}, 12.0, REV / "11-mobile-slow-network-bypass.mp4", URL),
            ("net_1mbps", {"down_bps": 1_000_000 // 8, "up_bps": 500_000 // 8, "latency": 160}, 12.0, None, URL),
            ("net_high_latency_400ms", {"down_bps": 8_000_000 // 8, "up_bps": 2_000_000 // 8, "latency": 400}, 12.0, None, URL),
            ("net_failed_media", None, 7.0, None, f"{URL}?awakeningVideo=fail"),
        ]
        for lbl, cdp_cfg, dur, rec_p, tgt_url in net_cases:
            r = diag2.run_mobile_case(pw, lbl, browser_kind="chrome", cdp_net=cdp_cfg, duration_s=dur, record_mp4=rec_p, url=tgt_url)
            startup_perf[lbl] = summarize_c2_probe(r)
            print(f"[{lbl}] aw={r['awFinal'].get('phase')}/{r['awFinal'].get('reason')} | canplay={startup_perf[lbl]['canplayMs']} | 1stFrame={startup_perf[lbl]['firstFrameMs']} | earlyExp={startup_perf[lbl]['earlyExposedBefore5_5sCount']} | stalls={r['awFinal'].get('stallCount')}", flush=True)

        # 4. Playwright WebKit Mobile (390x844)
        res_wk = diag2.run_mobile_case(pw, "after_webkit_cold", browser_kind="webkit", duration_s=12.5, take_early_shots=True, url=URL)
        startup_perf["after_webkit_cold"] = summarize_c2_probe(res_wk)

        # 5. Skip During Preparation (12-mobile-skip-during-preparation.mp4) & Late Event Protection (13-mobile-late-event-protection.mp4)
        br = pw.chromium.launch(headless=False, executable_path=CHROME_EXE)
        # 12: Skip during preparation (throttle to 1.5 Mbps so preparation lasts ~1.5s, click Skip right at ~650ms after hydration, then wait 6s verifying ZERO late playback!)
        ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True, record_video_dir=str(RAW_VIDS), record_video_size={"width": 390, "height": 844})
        pg = ctx.new_page()
        cdp = ctx.new_cdp_session(pg)
        cdp.send("Network.enable")
        cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 120, "downloadThroughput": 180_000, "uploadThroughput": 100_000})
        pg.goto(URL, wait_until="domcontentloaded")
        pg.wait_for_selector('[data-testid="awakening-skip-btn"]', timeout=10000)
        pg.locator('[data-testid="awakening-skip-btn"]').click()
        aw_just_skipped = pg.evaluate("() => window.__DATRONIX_AWAKENING__")
        pg.wait_for_timeout(6000)
        aw_later_skipped = pg.evaluate("() => window.__DATRONIX_AWAKENING__")
        responsive_out["skipAndLateEvent"]["skipDuringPrep"] = {"immediately": aw_just_skipped.get("phase"), "after6s": aw_later_skipped.get("phase"), "reasonAfter6s": aw_later_skipped.get("reason")}
        vid_p = Path(pg.video.path())
        ctx.close()
        subprocess.run(["ffmpeg", "-y", "-i", str(vid_p), "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "19", "-an", "-movflags", "+faststart", str(REV / "12-mobile-skip-during-preparation.mp4")], check=True, capture_output=True)

        # 13: Late Event Protection (delay video response by 3.5s -> triggers startup-timeout at 2.8s -> response arrives at 3.5s -> verify intro stays live/fallback and NEVER restarts!)
        ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True, record_video_dir=str(RAW_VIDS), record_video_size={"width": 390, "height": 844})
        pg = ctx.new_page()
        def delay_mp4(route):
            time.sleep(3.5)
            try:
                route.continue_()
            except Exception:
                pass
        pg.route("**/awakening-mobile-opt*.mp4", delay_mp4)
        pg.goto(URL, wait_until="domcontentloaded")
        pg.wait_for_timeout(8500)
        aw_late = pg.evaluate("""() => {
          const v = document.querySelector('video');
          return { aw: window.__DATRONIX_AWAKENING__, vPaused: v?.paused, vSrc: v?.getAttribute('src'), vCt: v?.currentTime };
        }""")
        responsive_out["skipAndLateEvent"]["lateMediaEventProtection"] = aw_late
        vid_p = Path(pg.video.path())
        ctx.close()
        subprocess.run(["ffmpeg", "-y", "-i", str(vid_p), "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "19", "-an", "-movflags", "+faststart", str(REV / "13-mobile-late-event-protection.mp4")], check=True, capture_output=True)

        # 6. Mobile Responsive Matrix (320x568, 390x844, 430x932, 768x1024, 844x390)
        for w, h in [(320, 568), (390, 844), (430, 932), (768, 1024), (844, 390)]:
            ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, has_touch=True, is_mobile=w < 700)
            ctx.add_init_script(diag2.STARTUP_PROBE_JS)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(URL, wait_until="domcontentloaded")
            pg.wait_for_timeout(10500)
            aw = pg.evaluate("() => window.__DATRONIX_AWAKENING__")
            pf = pg.evaluate("() => window.__DATRONIX_PERF__")
            overflow = pg.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
            pr = pg.evaluate("() => window.__c2Probe")
            if w == 320:
                pg.screenshot(path=str(WORK / "after_mobile_320.png"))
            elif w == 844:
                pg.screenshot(path=str(WORK / "after_mobile_844.png"))
            responsive_out["viewports"][f"{w}x{h}"] = {
                "awPhase": aw.get("phase"), "awReason": aw.get("reason"),
                "assetUrl": aw.get("assetUrl"),
                "fps": (pf or {}).get("fps"), "tier": (pf or {}).get("tier"),
                "overflow": overflow,
                "earlyExposed": len([s for s in pr["visibleSnapshots"] if s["isFinalHeroExposed"] and s["t"] < 5500]),
                "errors": errs,
            }
            ctx.close()

        # 7. All 8 routes + CSS HTTP headers + 47 carousel Pause/Play check
        ctx = br.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        pg = ctx.new_page()
        css_hits = []
        pg.on("response", lambda r: css_hits.append({"url": r.url.replace("http://127.0.0.1:3006", ""), "status": r.status, "ct": r.headers.get("content-type", "")}) if ".css" in r.url else None)
        for rt in ["/", "/events", "/registration", "/trifecta", "/dashboard", "/coordinator", "/admin", "/command-centre"]:
            r_errs = []
            pg.on("pageerror", lambda e, b=r_errs: b.append(str(e)))
            resp = pg.goto(f"http://127.0.0.1:3006{rt}", wait_until="domcontentloaded")
            pg.wait_for_timeout(500)
            responsive_out["routesAndCss"][rt] = {"status": resp.status if resp else None, "errors": r_errs}
            if rt == "/":
                pg.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.45)")
                pg.wait_for_timeout(800)
                responsive_out["routesAndCss"]["carouselPauseBtn"] = pg.locator("button", has_text="Pause").count()
        responsive_out["routesAndCss"]["stylesheets"] = css_hits[:5]
        ctx.close(); br.close()

    (REV / "07-mobile-startup-performance.json").write_text(json.dumps(startup_perf, indent=2), encoding="utf-8")
    (REV / "16-responsive-validation.json").write_text(json.dumps(responsive_out, indent=2), encoding="utf-8")
    print("Mobile & Network C.2 suite complete.", flush=True)


def run_desktop_regression():
    desk = {"backends": {}, "fresh5": [], "skipReplay5": [], "stability180s": {}}
    with sync_playwright() as pw:
        # Backends + 14-desktop-regression-validation.mp4
        desk["backends"]["chrome_default"] = {
            k: v for k, v in diag1.run_probe(pw, "chrome_default", URL, CHROME_EXE, [], duration_s=18.0, record_mp4=REV / "14-desktop-regression-validation.mp4").items()
            if k != "rafsSample"
        }
        desk["backends"]["edge_default"] = {
            k: v for k, v in diag1.run_probe(pw, "edge_default", URL, EDGE_EXE, [], duration_s=16.0).items()
            if k != "rafsSample"
        }
        desk["backends"]["chromium_vulkan"] = {
            k: v for k, v in diag1.run_probe(pw, "chromium_vulkan", URL, None, VULKAN_ARGS, duration_s=16.0).items()
            if k != "rafsSample"
        }

        # 5 fresh sessions & 5 skip/replay cycles
        br = pw.chromium.launch(headless=False, executable_path=CHROME_EXE)
        for i in range(5):
            ctx = br.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
            ctx.add_init_script(diag1.INIT_JS)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(URL, wait_until="domcontentloaded")
            pg.wait_for_timeout(12000)
            pr = pg.evaluate("() => window.__c1Probe")
            aw = pg.evaluate("() => window.__DATRONIX_AWAKENING__")
            desk["fresh5"].append({"run": i + 1, "phase": aw.get("phase"), "reason": aw.get("reason"), "stalls": aw.get("stallCount"), "live": diag1.summarize_rafs(pr["rafs"], 8000), "errs": errs})
            if i == 0:
                for c in range(5):
                    pg.locator("button", has_text="Replay").first.click()
                    pg.wait_for_timeout(1200)
                    skp = pg.locator("button", has_text="Skip")
                    if skp.count() > 0:
                        skp.first.click()
                    pg.wait_for_timeout(1000)
                    aw_c = pg.evaluate("() => window.__DATRONIX_AWAKENING__")
                    desk["skipReplay5"].append({"cycle": c + 1, "phase": aw_c.get("phase"), "reason": aw_c.get("reason")})
            ctx.close()
        br.close()

        # 180s Intel + 180s NVIDIA Vulkan stability
        for lbl, exe, args in [
            ("intel_d3d11_180s", CHROME_EXE, []),
            ("nvidia_vulkan_180s", None, VULKAN_ARGS),
        ]:
            r = diag1.run_probe(pw, lbl, URL, exe, args, duration_s=180.0)
            desk["stability180s"][lbl] = {
                "awFinal": r["awFinal"], "perfFinal": r["perfFinal"],
                "live8sPlus": r["live8sPlus"], "errors": r["errors"],
                "post2sLongTasks": [lt for lt in r["longTasks"] if lt["tMs"] > 2000],
            }
            print(f"[desktop_{lbl}] live={r['live8sPlus']} | post2sLT={len(desk['stability180s'][lbl]['post2sLongTasks'])}", flush=True)

    (REV / "17-desktop-performance-regression.json").write_text(json.dumps(desk, indent=2), encoding="utf-8")
    print("Desktop regression suite complete.", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["mobile", "desktop", "all"], default="all")
    args = ap.parse_args()
    if args.stage in ("mobile", "all"):
        run_mobile_and_network_suite()
    if args.stage in ("desktop", "all"):
        run_desktop_regression()
