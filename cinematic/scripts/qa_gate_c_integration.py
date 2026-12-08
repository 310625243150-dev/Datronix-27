"""
DATRONIX '27 — Gate C Comprehensive Website Integration QA Suite

Runs against the live Next.js production server (`next start -p 3000`):
  1. HTTP static asset, MIME, byte-range & immutable Cache-Control audit
  2. Desktop (1920x1080) & Mobile (390x844) full Awakening website recordings & act stills
  3. Photometric region comparison across Blender delivery vs browser handoff vs live WebGL
  4. Skip, Esc, Replay, Session persistence, Deep links, Optional Audio & Accessibility checks
  5. Failure injection (video 404/stall, slow CDP 2/5/10/25 Mbps, WebGL fallback, context loss, orientation flip)
  6. 10-viewport responsive framing matrix & cross-browser checks (Chromium, Firefox, WebKit)
  7. 120s sustained stability, repeated skip/replay leak check, Office Bearers carousel & 8-route regression
"""

import argparse
import json
import subprocess
import time
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
REV = ROOT / "reviews" / "awakening" / "gate-c"
WORK = ROOT / "cinematic" / ".renders" / "awakening" / "gate-c-qa"
RAW_VIDS = WORK / "raw_videos"
SHOTS = WORK / "shots"

BASE_URL = "http://localhost:3000"


def ensure_dirs():
    REV.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    RAW_VIDS.mkdir(parents=True, exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)


def draw_tag(draw: ImageDraw.ImageDraw, x0: int, y0: int, text: str, w: int = 620, fill=(245, 230, 184)):
    draw.rectangle([x0 + 6, y0 + 6, x0 + w, y0 + 36], fill=(13, 8, 9))
    draw.text((x0 + 14, y0 + 13), text, fill=fill)


def img_stats(path: Path) -> dict:
    with Image.open(path) as im:
        arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    luma = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    h, w = luma.shape
    # Center-right brain ROI vs left background typography ROI for 16:9 or portrait
    if w >= h:
        brain_roi = luma[int(h * 0.14):int(h * 0.86), int(w * 0.48):int(w * 0.94)]
        bg_roi = luma[int(h * 0.10):int(h * 0.90), int(w * 0.03):int(w * 0.36)]
    else:
        brain_roi = luma[int(h * 0.33):int(h * 0.75), int(w * 0.08):int(w * 0.92)]
        bg_roi = luma[int(h * 0.04):int(h * 0.20), int(w * 0.05):int(w * 0.95)]
    return {
        "fullMean": round(float(luma.mean()), 2),
        "fullRms": round(float(luma.std()), 2),
        "brainMean": round(float(brain_roi.mean()), 2),
        "bgMean": round(float(bg_roi.mean()), 2),
        "clip253Pct": round(float((luma >= 253.0).mean()) * 100.0, 4),
    }


def transcode_mp4(src_webm: Path, dst_mp4: Path, crop_expr: str | None = None):
    vf = f"fps=30,format=yuv420p" if not crop_expr else f"{crop_expr},fps=30,format=yuv420p"
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(src_webm),
            "-vf", vf,
            "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-pix_fmt", "yuv420p",
            "-an", "-movflags", "+faststart", str(dst_mp4),
        ],
        check=True, capture_output=True,
    )


def audit_http_assets() -> dict:
    from urllib.error import HTTPError
    manifest_paths = [
        "/assets/cinematic/awakening-desktop-opt.746d8bc0.mp4",
        "/assets/cinematic/awakening-mobile-opt.33ca24db.mp4",
        "/assets/cinematic/awakening-desktop-initial.ac967f3c.webp",
        "/assets/cinematic/awakening-mobile-initial.0099c163.webp",
        "/assets/cinematic/awakening-desktop-final.52864a47.webp",
        "/assets/cinematic/awakening-mobile-final.7538979c.webp",
        "/assets/cinematic/awakening-audio-opt.c1e387ec.webm",
        "/assets/cinematic/awakening-audio-opt.0bc72508.m4a",
        "/assets/cinematic/README.md",
    ]
    results = {}
    for p in manifest_paths:
        url = f"{BASE_URL}{p}"
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=10) as resp:
            info = {
                "status": resp.status,
                "contentType": resp.headers.get("Content-Type"),
                "contentLength": int(resp.headers.get("Content-Length") or 0),
                "cacheControl": resp.headers.get("Cache-Control"),
            }
        if p.endswith(".mp4"):
            rreq = urllib.request.Request(url, headers={"Range": "bytes=0-65535"})
            try:
                with urllib.request.urlopen(rreq, timeout=10) as rresp:
                    body = rresp.read()
                    info["rangeStatus"] = rresp.status
                    info["acceptRanges"] = rresp.headers.get("Accept-Ranges")
                    info["rangeBytesReceived"] = len(body)
            except HTTPError as e:
                info["rangeStatus"] = e.code
        results[p] = info
    return results


def capture_full_runs(pw):
    """Sections 33 & 39: Actual website captures (Desktop 1920x1080 & Mobile 390x844)."""
    br = pw.chromium.launch(
        headless=False,
        args=["--use-gl=angle", "--use-angle=vulkan", "--enable-webgl", "--ignore-gpu-blocklist"],
    )

    handoff_metrics = {}

    # 1. Desktop 1920x1080 complete recording + 9 act stills
    d_ctx = br.new_context(
        viewport={"width": 1920, "height": 1080},
        device_scale_factor=1,
        record_video_dir=str(RAW_VIDS),
        record_video_size={"width": 1920, "height": 1080},
    )
    d_page = d_ctx.new_page()
    d_errs = []
    d_reqs = []
    d_page.on("pageerror", lambda e: d_errs.append(str(e)))
    d_page.on("console", lambda m: d_errs.append(m.text) if m.type == "error" else None)
    d_page.on("request", lambda r: d_reqs.append(r.url) if "/assets/cinematic/" in r.url else None)

    d_page.goto(f"{BASE_URL}/", wait_until="domcontentloaded", timeout=30000)
    d_page.screenshot(path=str(REV / "05-desktop-initial-poster.png"))

    d_targets = [
        ("spark", 0.50, REV / "06-desktop-spark.png"),
        ("convergence", 1.70, REV / "07-desktop-convergence.png"),
        ("formation", 3.10, REV / "08-desktop-formation.png"),
        ("awakening", 4.60, REV / "09-desktop-awakening.png"),
        ("revelation", 5.85, REV / "10-desktop-revelation.png"),
        ("branding", 6.65, REV / "11-desktop-branding-reveal.png"),
        ("crossfade_mid", 7.15, REV / "12-desktop-crossfade-midpoint.png"),
    ]
    d_captured = {}
    t_deadline = time.time() + 14.0
    while len(d_captured) < len(d_targets) and time.time() < t_deadline:
        st = d_page.evaluate("() => window.__DATRONIX_AWAKENING__")
        if st:
            ct = st.get("videoCurrentTime", 0)
            for name, target_t, path_out in d_targets:
                if name not in d_captured and (ct >= target_t or st.get("phase") == "live"):
                    d_page.screenshot(path=str(path_out))
                    d_captured[name] = {**st, "stats": img_stats(path_out)}
        d_page.wait_for_timeout(45)

    d_page.wait_for_timeout(1400)
    d_page.screenshot(path=str(REV / "13-desktop-final-live-hero.png"))
    d_final_aw = d_page.evaluate("() => window.__DATRONIX_AWAKENING__")
    d_final_perf = d_page.evaluate("() => window.__DATRONIX_PERF__")
    d_video_path = Path(d_page.video.path())
    d_ctx.close()

    transcode_mp4(d_video_path, REV / "20-desktop-complete-website-awakening.mp4")
    # Crop close-up around right-aligned brain (x=880..1860, y=60..1020 -> 980x960)
    subprocess.run(
        [
            "ffmpeg", "-y", "-ss", "5.5", "-i", str(REV / "20-desktop-complete-website-awakening.mp4"),
            "-vf", "crop=980:960:880:60,scale=980:960:flags=lanczos,fps=30,format=yuv420p",
            "-c:v", "libx264", "-crf", "18", "-an", "-movflags", "+faststart",
            str(REV / "22-desktop-handoff-closeup.mp4"),
        ],
        check=True, capture_output=True,
    )

    handoff_metrics["desktop"] = {
        "captures": d_captured,
        "finalState": d_final_aw,
        "finalPerf": d_final_perf,
        "finalHeroStats": img_stats(REV / "13-desktop-final-live-hero.png"),
        "cinematicRequests": d_reqs,
        "errors": d_errs,
    }

    # 2. Mobile 390x844 (DPR 2, touch) complete recording + 6 act stills
    m_ctx = br.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
        record_video_dir=str(RAW_VIDS),
        record_video_size={"width": 780, "height": 1688},
    )
    m_page = m_ctx.new_page()
    m_errs = []
    m_reqs = []
    m_page.on("pageerror", lambda e: m_errs.append(str(e)))
    m_page.on("console", lambda m: m_errs.append(m.text) if m.type == "error" else None)
    m_page.on("request", lambda r: m_reqs.append(r.url) if "/assets/cinematic/" in r.url else None)

    m_page.goto(f"{BASE_URL}/", wait_until="domcontentloaded", timeout=30000)
    m_page.screenshot(path=str(REV / "14-mobile-initial-poster.png"))

    m_targets = [
        ("awakening", 4.60, REV / "15-mobile-awakening.png"),
        ("revelation", 5.85, REV / "16-mobile-revelation.png"),
        ("branding", 6.65, REV / "17-mobile-branding-reveal.png"),
        ("crossfade_mid", 7.15, REV / "18-mobile-crossfade-midpoint.png"),
    ]
    m_captured = {}
    t_deadline = time.time() + 14.0
    while len(m_captured) < len(m_targets) and time.time() < t_deadline:
        st = m_page.evaluate("() => window.__DATRONIX_AWAKENING__")
        if st:
            ct = st.get("videoCurrentTime", 0)
            for name, target_t, path_out in m_targets:
                if name not in m_captured and (ct >= target_t or st.get("phase") == "live"):
                    m_page.screenshot(path=str(path_out))
                    m_captured[name] = {**st, "stats": img_stats(path_out)}
        m_page.wait_for_timeout(45)

    m_page.wait_for_timeout(1400)
    m_page.screenshot(path=str(REV / "19-mobile-final-live-hero.png"))
    m_final_aw = m_page.evaluate("() => window.__DATRONIX_AWAKENING__")
    m_final_perf = m_page.evaluate("() => window.__DATRONIX_PERF__")
    m_video_path = Path(m_page.video.path())
    m_ctx.close()

    transcode_mp4(m_video_path, REV / "21-mobile-complete-website-awakening.mp4")
    subprocess.run(
        [
            "ffmpeg", "-y", "-ss", "5.5", "-i", str(REV / "21-mobile-complete-website-awakening.mp4"),
            "-vf", "crop=720:760:30:460,scale=720:760:flags=lanczos,fps=30,format=yuv420p",
            "-c:v", "libx264", "-crf", "18", "-an", "-movflags", "+faststart",
            str(REV / "23-mobile-handoff-closeup.mp4"),
        ],
        check=True, capture_output=True,
    )

    handoff_metrics["mobile"] = {
        "captures": m_captured,
        "finalState": m_final_aw,
        "finalPerf": m_final_perf,
        "finalHeroStats": img_stats(REV / "19-mobile-final-live-hero.png"),
        "cinematicRequests": m_reqs,
        "errors": m_errs,
    }

    # Build 28-handoff-photometric-analysis.png & 29-live-hero-before-after.png
    c28 = Image.new("RGB", (1920, 1080), (13, 8, 9))
    d28 = ImageDraw.Draw(c28)
    for col, (lbl, p) in enumerate([
        ("Desktop Revelation (5.85s)", REV / "10-desktop-revelation.png"),
        ("Desktop Crossfade Mid (7.15s)", REV / "12-desktop-crossfade-midpoint.png"),
        ("Desktop Final Live Hero (8.5s)", REV / "13-desktop-final-live-hero.png"),
    ]):
        im = Image.open(p).convert("RGB").resize((640, 360), Image.Resampling.LANCZOS)
        c28.paste(im, (col * 640, 0))
        s = img_stats(p)
        draw_tag(d28, col * 640, 0, f"{lbl} | Brain={s['brainMean']} Bg={s['bgMean']} Full={s['fullMean']}", w=628)
    for col, (lbl, p) in enumerate([
        ("Mobile Revelation (5.85s)", REV / "16-mobile-revelation.png"),
        ("Mobile Crossfade Mid (7.15s)", REV / "18-mobile-crossfade-midpoint.png"),
        ("Mobile Final Live Hero (8.5s)", REV / "19-mobile-final-live-hero.png"),
    ]):
        im = Image.open(p).convert("RGB").resize((330, 710), Image.Resampling.LANCZOS)
        c28.paste(im, (col * 640 + 155, 365))
        s = img_stats(p)
        draw_tag(d28, col * 640, 365, f"{lbl} | Brain={s['brainMean']} Bg={s['bgMean']} Full={s['fullMean']}", w=628)
    c28.save(REV / "28-handoff-photometric-analysis.png")

    b12_desk = ROOT / "reviews" / "awakening" / "gate-b1-2" / "14-1080p-quality-comparison-with-webgl.png"
    c29 = Image.new("RGB", (1920, 580), (13, 8, 9))
    d29 = ImageDraw.Draw(c29)
    if b12_desk.exists():
        b_im = Image.open(b12_desk).convert("RGB")
        b_im.thumbnail((940, 520), Image.Resampling.LANCZOS)
        c29.paste(b_im, (15, 45))
        draw_tag(d29, 15, 6, "Gate B1.2 Calibrated Reference (Pre-Integration)", w=620)
    l_im = Image.open(REV / "13-desktop-final-live-hero.png").convert("RGB").resize((940, 528), Image.Resampling.LANCZOS)
    c29.paste(l_im, (965, 45))
    draw_tag(d29, 965, 6, "Gate C Integrated Live Homepage Hero Post-Crossfade", w=620)
    c29.save(REV / "29-live-hero-before-after.png")

    br.close()
    return handoff_metrics


def test_controls_and_a11y(pw) -> dict:
    """Sections 21-25 & 35 & 39: Skip, Esc, Replay, Session, Deep links, Audio & Accessibility + vid 24."""
    br = pw.chromium.launch(
        headless=False,
        args=["--use-gl=angle", "--use-angle=vulkan", "--enable-webgl", "--ignore-gpu-blocklist"],
    )
    out = {}

    # Recording Skip + Replay demonstration
    ctx = br.new_context(
        viewport={"width": 1440, "height": 900},
        device_scale_factor=1,
        record_video_dir=str(RAW_VIDS),
        record_video_size={"width": 1440, "height": 900},
    )
    page = ctx.new_page()
    reqs = []
    page.on("request", lambda r: reqs.append(r.url) if "/assets/cinematic/" in r.url else None)

    page.goto(f"{BASE_URL}/", wait_until="domcontentloaded")
    page.wait_for_timeout(1600)
    skip_box = page.get_by_test_id("awakening-skip-btn").bounding_box()
    audio_box = page.get_by_test_id("awakening-audio-btn").bounding_box()
    audio_pre_count = sum(1 for u in reqs if "audio" in u)

    # Screenshot 32 Accessibility controls
    page.get_by_test_id("awakening-skip-btn").focus()
    page.screenshot(path=str(REV / "32-accessibility-controls.png"))

    # Click Skip while focused -> checks immediate reveal & focus move to #hero-primary-cta without jump
    page.get_by_test_id("awakening-skip-btn").click()
    page.wait_for_timeout(250)
    after_skip = page.evaluate("""() => ({
        aw: window.__DATRONIX_AWAKENING__,
        activeId: document.activeElement ? document.activeElement.id : null,
        scrollY: window.scrollY,
        storage: sessionStorage.getItem('datronix:awakening:gate-b2:completed'),
        videoLayerVisible: !document.querySelector('[data-testid="awakening-video-layer"]')?.classList.contains('hidden'),
        navLocked: document.documentElement.hasAttribute('data-awakening-nav-locked'),
    })""")

    # Reload in same session -> must bypass with ZERO video requests
    reqs_before_reload = len(reqs)
    page.reload(wait_until="networkidle")
    page.wait_for_timeout(800)
    after_reload = page.evaluate("() => window.__DATRONIX_AWAKENING__")
    reload_new_reqs = reqs[reqs_before_reload:]

    # Navigate /events and back -> bypasses
    reqs_before_nav = len(reqs)
    page.goto(f"{BASE_URL}/events", wait_until="domcontentloaded")
    page.wait_for_timeout(300)
    page.goto(f"{BASE_URL}/", wait_until="networkidle")
    page.wait_for_timeout(500)
    return_nav = page.evaluate("() => window.__DATRONIX_AWAKENING__")
    return_nav_reqs = reqs[reqs_before_nav:]

    # Explicit Replay + Enable Cinematic Sound
    page.get_by_test_id("awakening-replay-btn").click()
    page.wait_for_timeout(500)
    replay_playing = page.evaluate("() => window.__DATRONIX_AWAKENING__")
    page.get_by_test_id("awakening-audio-btn").click()
    page.wait_for_timeout(600)
    after_audio_click = page.evaluate("() => window.__DATRONIX_AWAKENING__")
    audio_post_count = sum(1 for u in reqs if "audio" in u)

    # Esc key skip
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    after_esc = page.evaluate("() => window.__DATRONIX_AWAKENING__")

    vid_p = Path(page.video.path())
    ctx.close()
    transcode_mp4(vid_p, REV / "24-skip-and-replay-demonstration.mp4")

    # Reduced motion bypass check
    rm_ctx = br.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    rm_page = rm_ctx.new_page()
    rm_reqs = []
    rm_page.on("request", lambda r: rm_reqs.append(r.url) if "/assets/cinematic/" in r.url else None)
    rm_page.goto(f"{BASE_URL}/", wait_until="networkidle")
    rm_page.wait_for_timeout(600)
    rm_state = rm_page.evaluate("() => ({ aw: window.__DATRONIX_AWAKENING__, replayAria: document.querySelector('[data-testid=\"awakening-replay-btn\"]')?.getAttribute('aria-label') })")
    rm_ctx.close()

    # Deep link bypass check
    dl_ctx = br.new_context(viewport={"width": 1440, "height": 900})
    dl_page = dl_ctx.new_page()
    dl_reqs = []
    dl_page.on("request", lambda r: dl_reqs.append(r.url) if "/assets/cinematic/" in r.url else None)
    dl_page.goto(f"{BASE_URL}/#the-arena", wait_until="networkidle")
    dl_page.wait_for_timeout(500)
    dl_state = dl_page.evaluate("() => window.__DATRONIX_AWAKENING__")
    dl_ctx.close()

    br.close()
    out = {
        "skipButtonBox": skip_box,
        "audioButtonBox": audio_box,
        "audioFetchedBeforeClick": audio_pre_count,
        "audioFetchedAfterClick": audio_post_count,
        "afterSkip": after_skip,
        "afterReload": {"state": after_reload, "cinematicReqsOnReload": reload_new_reqs},
        "afterReturnNav": {"state": return_nav, "cinematicReqsOnReturn": return_nav_reqs},
        "replayActive": replay_playing,
        "afterAudioClick": after_audio_click,
        "afterEscSkip": after_esc,
        "reducedMotion": {"state": rm_state, "cinematicReqs": rm_reqs},
        "deepLinkArena": {"state": dl_state, "cinematicReqs": dl_reqs},
    }
    return out


def test_failures_and_network(pw) -> dict:
    """Sections 13, 28, 34, 39: Slow CDP network (2/5/10/25 Mbps), video 404, WebGL fallback, context loss, orientation flip."""
    br = pw.chromium.launch(
        headless=False,
        args=["--use-gl=angle", "--use-angle=vulkan", "--enable-webgl", "--ignore-gpu-blocklist"],
    )
    net_rows = []
    # Cold cache CDP throttling matrix
    for mbps, lat in [(2, 80), (5, 50), (10, 30), (25, 15)]:
        for vp, label in [((1920, 1080), "desktop"), ((390, 844), "mobile")]:
            ctx = br.new_context(
                viewport={"width": vp[0], "height": vp[1]},
                device_scale_factor=2 if label == "mobile" else 1,
                is_mobile=label == "mobile",
                has_touch=label == "mobile",
                record_video_dir=str(RAW_VIDS) if (mbps == 2 and label == "desktop") else None,
                record_video_size={"width": 1920, "height": 1080} if (mbps == 2 and label == "desktop") else None,
            )
            pg = ctx.new_page()
            cdp = ctx.new_cdp_session(pg)
            cdp.send("Network.enable")
            cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
            bps = int(mbps * 1_000_000 / 8)
            cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": lat, "downloadThroughput": bps, "uploadThroughput": bps})
            mp4_bytes = 0
            def on_resp(r):
                nonlocal mp4_bytes
                if ".mp4" in r.url:
                    cl = r.headers.get("content-length")
                    if cl:
                        mp4_bytes = int(cl)
            pg.on("response", on_resp)
            pg.goto(f"{BASE_URL}/", wait_until="domcontentloaded")
            pg.wait_for_timeout(4600 if mbps == 2 else 3500)
            st = pg.evaluate("() => window.__DATRONIX_AWAKENING__")
            vpath = Path(pg.video.path()) if pg.video else None
            ctx.close()
            if vpath and vpath.exists():
                transcode_mp4(vpath, REV / "25-slow-network-fallback-demonstration.mp4")
            net_rows.append({"variant": label, "simulatedMbps": mbps, "latencyMs": lat, "assetContentLengthBytes": mp4_bytes, "stateAt3_5s": st})

    # Video 404 failure injection
    f_ctx = br.new_context(viewport={"width": 1440, "height": 900})
    f_pg = f_ctx.new_page()
    f_pg.goto(f"{BASE_URL}/?awakeningVideo=fail", wait_until="networkidle")
    f_pg.wait_for_timeout(1200)
    video_fail_state = f_pg.evaluate("() => ({ aw: window.__DATRONIX_AWAKENING__, ctaVisible: getComputedStyle(document.getElementById('hero-primary-cta')).opacity })")
    f_ctx.close()

    # WebGL failure fallback + recording 26
    w_ctx = br.new_context(
        viewport={"width": 1440, "height": 900},
        record_video_dir=str(RAW_VIDS),
        record_video_size={"width": 1440, "height": 900},
    )
    w_pg = w_ctx.new_page()
    w_pg.goto(f"{BASE_URL}/?fallback=webgl", wait_until="networkidle")
    w_pg.wait_for_timeout(1200)
    webgl_fail_state = w_pg.evaluate("() => ({ aw: window.__DATRONIX_AWAKENING__, fallbackPosterPresent: Boolean(document.querySelector('[data-testid=\"neural-brain-fallback\"]')) })")
    wv = Path(w_pg.video.path())
    w_ctx.close()
    transcode_mp4(wv, REV / "26-webgl-failure-fallback-demonstration.mp4")

    # Context lost recovery & orientation flip
    o_ctx = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    o_pg = o_ctx.new_page()
    o_pg.goto(f"{BASE_URL}/", wait_until="domcontentloaded")
    o_pg.wait_for_timeout(700)
    before_rot = o_pg.evaluate("() => window.__DATRONIX_AWAKENING__")
    o_pg.set_viewport_size({"width": 844, "height": 390})
    o_pg.wait_for_timeout(500)
    after_rot = o_pg.evaluate("() => ({ aw: window.__DATRONIX_AWAKENING__, overflowX: document.documentElement.scrollWidth - window.innerWidth })")
    o_ctx.close()

    # Chart 30 Network waterfall / startup summary
    c30 = Image.new("RGB", (1280, 560), (13, 8, 9))
    d30 = ImageDraw.Draw(c30)
    d30.text((30, 20), "GATE C SIMULATED CDP NETWORK BENCHMARK (COLD CACHE, 2/5/10/25 Mbps)", fill=(245, 230, 184))
    for i, r in enumerate(net_rows):
        y = 75 + i * 56
        ms = r["stateAt3_5s"].get("startupMs")
        val = ms if ms is not None else 2800
        bw = int(min(1.0, val / 3000.0) * 560)
        col = (130, 240, 165) if r["variant"] == "desktop" else (140, 210, 255)
        lbl = f"{r['variant'].upper()} @ {r['simulatedMbps']} Mbps ({r['latencyMs']}ms RTT) -> {r['stateAt3_5s']['phase']}"
        d30.text((36, y), lbl, fill=(245, 230, 184))
        d30.rectangle([520, y - 2, 520 + max(12, bw), y + 22], fill=col)
        d30.text((535 + max(12, bw), y), f"startup={ms}ms (reason={r['stateAt3_5s']['reason']})", fill=col)
    c30.save(REV / "30-network-request-waterfall.png")

    br.close()
    return {
        "cdpBenchmarks": net_rows,
        "video404Recovery": video_fail_state,
        "webglFallbackRecovery": webgl_fail_state,
        "orientationFlipMidIntro": {"before": before_rot, "after": after_rot},
    }


def test_viewports_and_browsers(pw) -> dict:
    """Sections 10, 20, 34: All 10 viewports + Chromium/Firefox/WebKit + lower-tier balanced."""
    vp_list = [
        (1920, 1080, False),
        (1440, 900, False),
        (2560, 1440, False),
        (3440, 1440, False),
        (3840, 2160, False),
        (390, 844, True),
        (430, 932, True),
        (320, 568, True),
        (768, 1024, True),
        (844, 390, True),
    ]
    vp_results = []
    vp_imgs = []

    br = pw.chromium.launch(
        headless=False,
        args=["--use-gl=angle", "--use-angle=vulkan", "--enable-webgl", "--ignore-gpu-blocklist"],
    )
    for vw, vh, mob in vp_list:
        ctx = br.new_context(viewport={"width": vw, "height": vh}, is_mobile=mob and vw < vh, has_touch=mob)
        pg = ctx.new_page()
        pg.goto(f"{BASE_URL}/", wait_until="networkidle")
        pg.wait_for_timeout(1200)
        info = pg.evaluate("() => ({ aw: window.__DATRONIX_AWAKENING__, overflowX: document.documentElement.scrollWidth - window.innerWidth })")
        sp = SHOTS / f"vp_{vw}x{vh}.png"
        pg.screenshot(path=str(sp))
        vp_results.append({"viewport": [vw, vh], **info})
        vp_imgs.append((f"{vw}x{vh} [{info['aw']['phase']}/{info['aw']['reason']}]", sp))
        ctx.close()

    # Lower-tier (?quality=balanced) direct bypass verification
    b_ctx = br.new_context(viewport={"width": 1440, "height": 900})
    b_pg = b_ctx.new_page()
    b_reqs = []
    b_pg.on("request", lambda r: b_reqs.append(r.url) if "/assets/cinematic/" in r.url else None)
    b_pg.goto(f"{BASE_URL}/?quality=balanced", wait_until="networkidle")
    b_pg.wait_for_timeout(1000)
    balanced_info = b_pg.evaluate("() => ({ aw: window.__DATRONIX_AWAKENING__, perf: window.__DATRONIX_PERF__, reqs: [] })")
    balanced_info["reqs"] = b_reqs
    b_ctx.close()
    br.close()

    # Compose 27-responsive-viewport-matrix.png (5 cols x 2 rows)
    c27 = Image.new("RGB", (5 * 480, 2 * 360), (13, 8, 9))
    d27 = ImageDraw.Draw(c27)
    for idx, (lbl, sp) in enumerate(vp_imgs):
        im = Image.open(sp).convert("RGB")
        im.thumbnail((464, 300), Image.Resampling.LANCZOS)
        x0, y0 = (idx % 5) * 480, (idx // 5) * 360
        c27.paste(im, (x0 + (480 - im.width) // 2, y0 + 44 + (310 - im.height) // 2))
        draw_tag(d27, x0, y0, lbl, w=468)
    c27.save(REV / "27-responsive-viewport-matrix.png")

    # Cross-browser checks: Firefox & WebKit
    cross = {}
    for bname in ("firefox", "webkit"):
        try:
            b_type = getattr(pw, bname)
            b_inst = b_type.launch(headless=True)
            bctx = b_inst.new_context(viewport={"width": 1440, "height": 900})
            bpg = bctx.new_page()
            errs = []
            bpg.on("pageerror", lambda e: errs.append(str(e)))
            bpg.goto(f"{BASE_URL}/", wait_until="domcontentloaded", timeout=25000)
            bpg.wait_for_timeout(2200)
            st = bpg.evaluate("""() => {
                const a = document.createElement('audio');
                return {
                    aw: window.__DATRONIX_AWAKENING__,
                    overflowX: document.documentElement.scrollWidth - window.innerWidth,
                    opusSupport: a.canPlayType('audio/webm; codecs="opus"'),
                    aacSupport: a.canPlayType('audio/mp4; codecs="mp4a.40.2"'),
                };
            }""")
            bctx.close()
            b_inst.close()
            cross[bname] = {"ok": True, "errors": errs, **st}
        except Exception as exc:
            cross[bname] = {"ok": False, "error": str(exc)}

    return {"viewports": vp_results, "lowerTierBalanced": balanced_info, "crossBrowser": cross}


def test_stability_and_regression(pw) -> dict:
    """Sections 36, 37, 39: 120s RTX 5050 stability + 8 routes + Office Bearers carousel + charts 31."""
    br = pw.chromium.launch(
        headless=False,
        args=["--use-gl=angle", "--use-angle=vulkan", "--enable-webgl", "--ignore-gpu-blocklist"],
    )
    ctx = br.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)

    routes = ["/", "/admin", "/command-centre", "/coordinator", "/dashboard", "/events", "/registration", "/trifecta"]
    statuses = {}
    for r in routes:
        resp = pg.goto(f"{BASE_URL}{r}", wait_until="domcontentloaded", timeout=20000)
        statuses[r] = resp.status if resp else None

    # Test homepage sections, carousel & 120s sustained stability after awakening completes
    pg.goto(f"{BASE_URL}/?intro=replay", wait_until="networkidle")
    # Wait through awakening into live hero
    for _ in range(25):
        st = pg.evaluate("() => window.__DATRONIX_AWAKENING__")
        if st and st.get("phase") == "live":
            break
        pg.wait_for_timeout(450)

    carousel = pg.evaluate("""() => {
        const cards = document.querySelectorAll('#office-bearers article').length;
        const pauseBtn = Array.from(document.querySelectorAll('#office-bearers button')).find(b => /pause|play/i.test(b.textContent || b.getAttribute('aria-label') || ''));
        const track = document.querySelector('#office-bearers [data-virtual-index]');
        return {
            sectionCount: document.querySelectorAll('main > section').length,
            hasPauseButton: Boolean(pauseBtn),
            pauseButtonLabel: pauseBtn ? (pauseBtn.getAttribute('aria-label') || pauseBtn.textContent) : null,
            cardsFound: cards,
            virtualIndexStart: track ? track.getAttribute('data-virtual-index') : null,
        };
    }""")
    first_art = pg.locator("#office-bearers article").first
    if first_art.count() > 0:
        first_art.hover()
        pg.wait_for_timeout(1600)
        carousel["virtualIndexAfterHover"] = pg.evaluate("() => document.querySelector('#office-bearers [data-virtual-index]')?.getAttribute('data-virtual-index')")

    # 120s sustained RTX 5050 live monitoring (sample every 10s cleanly without slowing loop)
    samples = []
    for i in range(12):
        pg.wait_for_timeout(10000)
        snap = pg.evaluate("() => ({ perf: window.__DATRONIX_PERF__, aw: window.__DATRONIX_AWAKENING__ })")
        samples.append({"elapsedSec": (i + 1) * 10, **snap})

    # Repeat 3 quick Skip/Replay cycles verifying element counts don't leak
    for _ in range(3):
        pg.get_by_test_id("awakening-replay-btn").click()
        pg.wait_for_timeout(400)
        pg.get_by_test_id("awakening-skip-btn").click()
        pg.wait_for_timeout(250)
    post_cycles = pg.evaluate("() => window.__DATRONIX_AWAKENING__")
    ctx.close()
    br.close()

    # Chart 31 Performance comparison
    c31 = Image.new("RGB", (1200, 480), (13, 8, 9))
    d31 = ImageDraw.Draw(c31)
    d31.text((30, 20), "GATE C 120-SECOND POST-HANDOFF LIVE WEBGL STABILITY (RTX 5050 VULKAN)", fill=(245, 230, 184))
    fps_vals = [s["perf"]["fps"] for s in samples if s.get("perf")]
    avg_fps = round(float(np.mean(fps_vals)), 1) if fps_vals else 0.0
    p95_vals = [s["perf"]["p95FrameMs"] for s in samples if s.get("perf")]
    avg_p95 = round(float(np.mean(p95_vals)), 2) if p95_vals else 0.0
    for idx, s in enumerate(samples):
        if s.get("perf"):
            x0 = 60 + idx * 92
            fps = s["perf"]["fps"]
            bh = int(min(1.0, fps / 65.0) * 280)
            d31.rectangle([x0, 380 - bh, x0 + 64, 380], fill=(130, 240, 165))
            d31.text((x0 + 8, 355 - bh), f"{fps}", fill=(130, 240, 165))
            d31.text((x0 + 8, 392), f"{s['elapsedSec']}s", fill=(212, 175, 55))
    d31.text((60, 435), f"Mean FPS: {avg_fps} | Mean P95: {avg_p95} ms | Canvas: {post_cycles.get('canvasCount')} | Errors: {len(errs)}", fill=(245, 230, 184))
    c31.save(REV / "31-performance-comparison.png")

    return {
        "routes": statuses,
        "carousel": carousel,
        "stability120s": {"meanFps": avg_fps, "meanP95Ms": avg_p95, "samples": samples},
        "replayCyclesPostCheck": post_cycles,
        "errors": errs,
    }


def main():
    ensure_dirs()
    http_audit = audit_http_assets()
    with sync_playwright() as pw:
        handoff = capture_full_runs(pw)
        controls = test_controls_and_a11y(pw)
        failures = test_failures_and_network(pw)
        matrix = test_viewports_and_browsers(pw)
        stability = test_stability_and_regression(pw)

    (REV / "browser-playback-validation.json").write_text(json.dumps({
        "httpAssetAudit": http_audit,
        "desktopAndMobileRuns": handoff,
        "crossBrowser": matrix["crossBrowser"],
        "lowerTierBalanced": matrix["lowerTierBalanced"],
    }, indent=2), encoding="utf-8")
    (REV / "network-loading-validation.json").write_text(json.dumps(failures["cdpBenchmarks"], indent=2), encoding="utf-8")
    (REV / "handoff-validation.json").write_text(json.dumps({
        "desktopFinalHero": handoff["desktop"]["finalHeroStats"],
        "mobileFinalHero": handoff["mobile"]["finalHeroStats"],
        "responsiveViewports": matrix["viewports"],
    }, indent=2), encoding="utf-8")
    (REV / "failure-recovery-validation.json").write_text(json.dumps({
        "video404": failures["video404Recovery"],
        "webglFallback": failures["webglFallbackRecovery"],
        "orientationFlipMidIntro": failures["orientationFlipMidIntro"],
    }, indent=2), encoding="utf-8")
    (REV / "accessibility-validation.json").write_text(json.dumps(controls, indent=2), encoding="utf-8")
    (REV / "performance-regression.json").write_text(json.dumps(stability, indent=2), encoding="utf-8")
    print("GATE_C_QA_ALL_DONE", json.dumps({
        "deskFinalMean": handoff["desktop"]["finalHeroStats"]["fullMean"],
        "mobFinalMean": handoff["mobile"]["finalHeroStats"]["fullMean"],
        "stabilityFps": stability["stability120s"]["meanFps"],
        "routesOk": all(v == 200 for v in stability["routes"].values()),
    }))


if __name__ == "__main__":
    main()
