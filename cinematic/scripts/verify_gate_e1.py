"""
DATRONIX '27 — Gate E1 Visual, Carousel, Responsive, Startup & GPU Regression Suite
Verifies About Datronix and Office Bearers against the protected e670f62 baseline.
Generates all 15 deliverables under reviews/homepage/gate-e1/.
"""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, r"d:\Datronix-27\cinematic\scripts")
import diag_gate_c1 as diag1  # noqa: E402
import diag_gate_c2 as diag2  # noqa: E402
import verify_gate_c2_after_fix as c2_verify  # noqa: E402

REV = Path(r"d:\Datronix-27\reviews\homepage\gate-e1")
WORK = Path(r"d:\Datronix-27\cinematic\.renders\homepage\gate-e1")
RAW_VIDS = WORK / "raw_videos"
URL = "http://127.0.0.1:3006/"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
EDGE_EXE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
VULKAN_ARGS = ["--use-gl=angle", "--use-angle=vulkan", "--enable-webgl", "--ignore-gpu-blocklist"]
D3D11_ARGS = ["--use-gl=angle", "--use-angle=d3d11", "--enable-webgl", "--ignore-gpu-blocklist"]

VIEWPORTS = [
    (1366, 768),
    (1440, 900),
    (1920, 1080),
    (2560, 1440),
    (3440, 1440),
    (768, 1024),
    (390, 844),
    (430, 932),
    (320, 568),
    (844, 390),
]

ROUTES = [
    "/",
    "/events",
    "/trifecta",
    "/command-centre",
    "/dashboard",
    "/admin",
    "/registration",
    "/coordinator",
]


def transcode_mp4(webm_path: Path, out_mp4: Path, fps: int = 30) -> None:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(webm_path),
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-pix_fmt", "yuv420p", "-r", str(fps), "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def settle_hero(pg, fallback_url: str = URL + "?fallback=1"):
    pg.goto(fallback_url, wait_until="networkidle")
    pg.wait_for_timeout(1200)


def stage_screenshots_and_videos():
    REV.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    RAW_VIDS.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=False, executable_path=CHROME_EXE)

        # 1. Desktop 1920x1080 About & Office Bearers screenshots
        ctx = br.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        pg = ctx.new_page()
        settle_hero(pg)
        pg.evaluate("""() => {
            const top = document.querySelector('#about-datronix').getBoundingClientRect().top + window.scrollY;
            window.scrollTo({ top: Math.max(0, top - 88), behavior: 'instant' });
        }""")
        pg.wait_for_timeout(1100)
        pg.screenshot(path=str(REV / "01-about-desktop.png"))

        pg.evaluate("""() => {
            const top = document.querySelector('#office-bearers').getBoundingClientRect().top + window.scrollY;
            window.scrollTo({ top: Math.max(0, top - 88), behavior: 'instant' });
        }""")
        pg.wait_for_timeout(2000)
        pg.screenshot(path=str(REV / "03-office-bearers-desktop.png"))

        # Focused highlight capture closely framing centered 128% card + immediate neighbors
        track_box = pg.locator('#office-bearers [data-hold-seconds]').bounding_box()
        if track_box:
            pg.screenshot(
                path=str(REV / "04-office-bearers-center-highlight.png"),
                clip={
                    "x": 420,
                    "y": max(0, track_box["y"] - 86),
                    "width": 1080,
                    "height": min(track_box["height"] + 172, 900),
                },
            )
        ctx.close()

        # 2. Full page desktop 1440x900
        ctx_fp = br.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        pg_fp = ctx_fp.new_page()
        settle_hero(pg_fp)
        for sel in ["#about-datronix", "#office-bearers", "#the-arena", "#the-trifecta", "#the-timeline", "#the-network"]:
            pg_fp.locator(sel).scroll_into_view_if_needed()
            pg_fp.wait_for_timeout(550)
        pg_fp.evaluate("window.scrollTo(0, 0)")
        pg_fp.wait_for_timeout(900)
        pg_fp.screenshot(path=str(REV / "06-full-page-desktop.png"), full_page=True)
        ctx_fp.close()

        # 3. Mobile 390x844 About, Office Bearers & Full Page
        ctx_m = br.new_context(
            viewport={"width": 390, "height": 844},
            device_scale_factor=2,
            has_touch=True,
            is_mobile=True,
        )
        pg_m = ctx_m.new_page()
        settle_hero(pg_m)
        pg_m.evaluate("""() => {
            const top = document.querySelector('#about-datronix').getBoundingClientRect().top + window.scrollY;
            window.scrollTo({ top: Math.max(0, top - 78), behavior: 'instant' });
        }""")
        pg_m.wait_for_timeout(1100)
        pg_m.screenshot(path=str(REV / "02-about-mobile.png"))

        pg_m.evaluate("""() => {
            const top = document.querySelector('#office-bearers').getBoundingClientRect().top + window.scrollY;
            window.scrollTo({ top: Math.max(0, top - 78), behavior: 'instant' });
        }""")
        pg_m.wait_for_timeout(2000)
        pg_m.screenshot(path=str(REV / "05-office-bearers-mobile.png"))

        pg_m.locator("#the-timeline").scroll_into_view_if_needed()
        pg_m.wait_for_timeout(400)
        pg_m.locator("#the-network").scroll_into_view_if_needed()
        pg_m.wait_for_timeout(400)
        pg_m.evaluate("window.scrollTo(0, 0)")
        pg_m.wait_for_timeout(800)
        pg_m.screenshot(path=str(REV / "07-full-page-mobile.png"), full_page=True)
        ctx_m.close()

        # 4. Recording 08-carousel-motion.mp4 (leftward motion -> hold/transition -> hover no-pause -> Pause -> Play -> 47->1 wrap)
        for p in RAW_VIDS.glob("*.webm"):
            p.unlink(missing_ok=True)
        ctx_v1 = br.new_context(
            viewport={"width": 1440, "height": 900},
            device_scale_factor=1,
            record_video_dir=str(RAW_VIDS),
            record_video_size={"width": 1440, "height": 900},
        )
        pg_v1 = ctx_v1.new_page()
        settle_hero(pg_v1)
        pg_v1.locator("#office-bearers").scroll_into_view_if_needed()
        pg_v1.wait_for_timeout(4000)  # show leftward transition + observation dwell
        # Hover directly over centered card to demonstrate ZERO hover pause
        cb = pg_v1.evaluate("""() => {
            const track = document.querySelector('#office-bearers [data-hold-seconds]');
            const idx = Number(track?.getAttribute('data-center-index') || '1');
            const card = document.querySelector(`#office-bearers article[data-card-index="${idx}"]`);
            const b = card ? card.getBoundingClientRect() : null;
            return b ? { x: b.x + b.width / 2, y: b.y + b.height / 2 } : null;
        }""")
        if cb:
            pg_v1.mouse.move(cb["x"], cb["y"])
        pg_v1.wait_for_timeout(3200)
        # Manual Pause
        pg_v1.click('button[aria-label="Pause office bearers carousel"]')
        pg_v1.wait_for_timeout(2000)
        # Manual Resume
        pg_v1.click('button[aria-label="Play office bearers carousel"]')
        pg_v1.wait_for_timeout(2400)
        # Seek to card #47 via accessible Directory to capture seamless 47 -> 01 loop wrap
        pg_v1.click('button[aria-label="Toggle full 47-member directory"]')
        pg_v1.wait_for_timeout(300)
        dir_btn_47 = pg_v1.locator('#office-bearers-directory button').nth(46)
        dir_btn_47.click()
        pg_v1.click('button[aria-label="Toggle full 47-member directory"]')
        pg_v1.locator("#office-bearers").scroll_into_view_if_needed()
        pg_v1.wait_for_timeout(4200)
        vid1_path = pg_v1.video.path()
        ctx_v1.close()
        transcode_mp4(Path(vid1_path), REV / "08-carousel-motion.mp4")

        # 5. Recording 09-hero-to-about-transition.mp4
        for p in RAW_VIDS.glob("*.webm"):
            p.unlink(missing_ok=True)
        ctx_v2 = br.new_context(
            viewport={"width": 1440, "height": 900},
            device_scale_factor=1,
            record_video_dir=str(RAW_VIDS),
            record_video_size={"width": 1440, "height": 900},
        )
        pg_v2 = ctx_v2.new_page()
        pg_v2.goto(URL + "?fallback=1", wait_until="networkidle")
        pg_v2.wait_for_timeout(1600)
        # Smooth incremental scroll across Hero -> About -> Office Bearers
        pg_v2.evaluate("""() => {
            const aboutY = document.querySelector('#about-datronix')?.getBoundingClientRect().top + window.scrollY - 24;
            window.scrollTo({ top: aboutY, behavior: 'smooth' });
        }""")
        pg_v2.wait_for_timeout(3200)
        pg_v2.evaluate("""() => {
            const obY = document.querySelector('#office-bearers')?.getBoundingClientRect().top + window.scrollY - 20;
            window.scrollTo({ top: obY, behavior: 'smooth' });
        }""")
        pg_v2.wait_for_timeout(3500)
        vid2_path = pg_v2.video.path()
        ctx_v2.close()
        transcode_mp4(Path(vid2_path), REV / "09-hero-to-about-transition.mp4")

        br.close()
    print("[Gate E1] Screenshots & videos complete.")


def stage_responsive_and_carousel():
    REV.mkdir(parents=True, exist_ok=True)
    responsive_out = {"viewports": {}, "routes": {}, "homepageSections": {}, "longTextStress": {}}
    carousel_out = {}

    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=False, executable_path=CHROME_EXE)

        # 1. All 10 Responsive Viewports
        for vw, vh in VIEWPORTS:
            is_mobile = vw < 768 or (vw < 1024 and vh < 540)
            ctx = br.new_context(
                viewport={"width": vw, "height": vh},
                device_scale_factor=2 if vw < 768 else 1,
                has_touch=is_mobile,
                is_mobile=is_mobile,
            )
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)

            settle_hero(pg)
            pg.locator("#about-datronix").scroll_into_view_if_needed()
            pg.wait_for_timeout(500)
            pg.locator("#office-bearers").scroll_into_view_if_needed()
            pg.wait_for_timeout(800)

            metrics = pg.evaluate("""() => {
                const about = document.querySelector('#about-datronix');
                const ob = document.querySelector('#office-bearers');
                const track = document.querySelector('#office-bearers [data-hold-seconds]');
                const region = document.querySelector('#office-bearers [role="region"]');
                const centerIdx = track ? Number(track.getAttribute('data-center-index') || '0') : 0;
                const centerCard = document.querySelector(`#office-bearers article[data-card-index="${centerIdx}"]`);
                const aRect = about ? about.getBoundingClientRect() : null;
                const oRect = ob ? ob.getBoundingClientRect() : null;
                const rRect = region ? region.getBoundingClientRect() : null;
                const cRect = centerCard ? centerCard.getBoundingClientRect() : null;
                const btns = Array.from(document.querySelectorAll('#office-bearers button[aria-label]')).map(b => {
                    const br = b.getBoundingClientRect();
                    return { label: b.getAttribute('aria-label'), w: Math.round(br.width), h: Math.round(br.height) };
                });
                const visibleCards = Array.from(document.querySelectorAll('#office-bearers article')).filter(el => getComputedStyle(el).visibility !== 'hidden').length;
                return {
                    overflow: document.documentElement.scrollWidth > window.innerWidth + 1,
                    scrollWidth: document.documentElement.scrollWidth,
                    innerWidth: window.innerWidth,
                    aboutOverlapsOb: Boolean(aRect && oRect && aRect.bottom > oRect.top + 2),
                    centerScale: centerCard ? centerCard.getAttribute('data-card-scale') : null,
                    centerClipped: Boolean(rRect && cRect && (cRect.top < rRect.top - 2 || cRect.bottom > rRect.bottom + 2)),
                    visibleCardCount: visibleCards,
                    controlTouchSizes: btns,
                };
            }""")
            responsive_out["viewports"][f"{vw}x{vh}"] = {**metrics, "errors": errs}
            ctx.close()

        # Long-name & long-designation card layout stress test + all 9 sections + all 8 routes
        ctx_r = br.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        pg_r = ctx_r.new_page()
        settle_hero(pg_r)
        pg_r.locator("#office-bearers").scroll_into_view_if_needed()
        pg_r.wait_for_timeout(700)
        stress = pg_r.evaluate("""() => {
            const card0 = document.querySelector('#office-bearers article[data-card-index="0"]');
            if (!card0) return null;
            const beforeH = card0.getBoundingClientRect().height;
            const h3 = card0.querySelector('h3');
            const p = card0.querySelector('p');
            if (h3) h3.textContent = "Dr. Balasubramanian Venkataramanan Subramanian";
            if (p) p.textContent = "Chief Coordinator — Artificial Intelligence, Data Science & National Industry Partnerships";
            const afterH = card0.getBoundingClientRect().height;
            return {
                beforeHeight: Math.round(beforeH * 10) / 10,
                afterHeight: Math.round(afterH * 10) / 10,
                heightPreserved: Math.abs(beforeH - afterH) < 0.5,
                cardOverflowX: card0.scrollWidth > card0.clientWidth + 1,
            };
        }""")
        responsive_out["longTextStress"] = stress

        sections = pg_r.evaluate("""() => {
            const ids = ["the-core", "about-datronix", "office-bearers", "the-arena", "the-trifecta", "the-command-centre", "the-timeline", "the-network"];
            const found = {};
            for (const id of ids) {
                found[id] = Boolean(document.getElementById(id));
            }
            found["the-awakening"] = Boolean(document.querySelector('[data-testid="awakening-video-layer"], [data-testid="awakening-startup-shield"]'));
            return found;
        }""")
        responsive_out["homepageSections"] = sections

        r_errs = []
        css_res = []
        pg_r.on("pageerror", lambda e: r_errs.append(str(e)))
        pg_r.on("response", lambda r: css_res.append({"url": r.url, "status": r.status}) if ".css" in r.url else None)
        for route in ROUTES:
            r_errs.clear()
            css_res.clear()
            resp = pg_r.goto(URL.rstrip("/") + route + ("?fallback=1" if route == "/" else ""), wait_until="domcontentloaded")
            pg_r.wait_for_timeout(700)
            responsive_out["routes"][route] = {
                "status": resp.status if resp else None,
                "errors": list(r_errs),
                "cssOk": all(c["status"] == 200 for c in css_res),
            }
        ctx_r.close()

        # 2. Comprehensive Carousel Behavior Validation (12-carousel-behavior-validation.json)
        ctx_c = br.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        pg_c = ctx_c.new_page()
        errs_c = []
        pg_c.on("pageerror", lambda e: errs_c.append(str(e)))
        pg_c.on("console", lambda m: errs_c.append(m.text) if m.type == "error" else None)

        settle_hero(pg_c)
        pg_c.wait_for_timeout(2000)
        before_scroll = pg_c.evaluate("""() => {
            const sec = document.querySelector('#office-bearers');
            const track = document.querySelector('#office-bearers [data-hold-seconds]');
            const imgs = Array.from(document.querySelectorAll('#office-bearers img')).length;
            const totalCards = document.querySelectorAll('#office-bearers article').length;
            const docH = document.documentElement.scrollHeight;
            return {
                viewportActive: sec ? sec.getAttribute('data-viewport-active') : null,
                timelineInitialized: sec ? sec.getAttribute('data-timeline-initialized') : null,
                virtualIndex: track ? track.getAttribute('data-virtual-index') : null,
                portraitImgsMountedAtHero: imgs,
                totalCards,
                docHeightBefore: docH,
            };
        }""")

        # Scroll to Office Bearers & sample timing + leftward motion + scale for ~7.0s
        pg_c.locator("#office-bearers").scroll_into_view_if_needed()
        pg_c.wait_for_timeout(250)
        samples = []
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < 7.0:
            s = pg_c.evaluate("""() => {
                const sec = document.querySelector('#office-bearers');
                const track = document.querySelector('#office-bearers [data-hold-seconds]');
                const cIdx = Number(track.getAttribute('data-center-index') || '0');
                const card = document.querySelector(`#office-bearers article[data-card-index="${cIdx}"]`);
                const card0 = document.querySelector('#office-bearers article[data-card-index="0"]');
                const card1 = document.querySelector('#office-bearers article[data-card-index="1"]');
                return {
                    viewportActive: sec.getAttribute('data-viewport-active'),
                    timelineInitialized: sec.getAttribute('data-timeline-initialized'),
                    vIdx: Number(track.getAttribute('data-virtual-index')),
                    centerIdx: cIdx,
                    centerScaleAttr: card ? Number(card.getAttribute('data-card-scale')) : null,
                    centerVisualRatio: card ? Math.round((card.getBoundingClientRect().width / 244) * 1000) / 1000 : null,
                    neighborScaleAttr: card1 ? Number(card1.getAttribute('data-card-scale')) : null,
                    card0Left: card0 ? Math.round(card0.getBoundingClientRect().left * 10) / 10 : null,
                    docHeight: document.documentElement.scrollHeight,
                };
            }""")
            s["t"] = round(time.perf_counter() - t0, 3)
            samples.append(s)
            pg_c.wait_for_timeout(100)

        # Estimate dwell vs transition from virtualIndex curve
        hold_samples_0 = [s for s in samples if abs(s["vIdx"] - 0.0) < 0.005]
        first_move_t = next((s["t"] for s in samples if s["vIdx"] > 0.01), None)
        reach_1_t = next((s["t"] for s in samples if s["vIdx"] >= 0.99), None)
        end_hold_1_t = next((s["t"] for s in samples if s["vIdx"] > 1.01), None)
        reach_2_t = next((s["t"] for s in samples if s["vIdx"] >= 1.99), None)

        # Hover no-pause check: hover directly on center card for 2.2s
        c_now = pg_c.evaluate("""() => {
            const track = document.querySelector('#office-bearers [data-hold-seconds]');
            const idx = Number(track.getAttribute('data-center-index'));
            const card = document.querySelector(`#office-bearers article[data-card-index="${idx}"]`);
            const b = card ? card.getBoundingClientRect() : null;
            return { vBefore: Number(track.getAttribute('data-virtual-index')), x: b ? b.x + b.width / 2 : 0, y: b ? b.y + b.height / 2 : 0 };
        }""")
        if c_now["x"] > 0:
            pg_c.mouse.move(c_now["x"], c_now["y"])
        pg_c.wait_for_timeout(2400)
        hover_v_after = pg_c.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-virtual-index'))")

        # Manual Pause & Offscreen Persistence check
        pg_c.click('button[aria-label="Pause office bearers carousel"]')
        v_paused_0 = pg_c.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-virtual-index'))")
        pg_c.wait_for_timeout(2200)
        v_paused_1 = pg_c.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-virtual-index'))")
        # Scroll away and back while paused
        pg_c.evaluate("window.scrollTo(0, 0)")
        pg_c.wait_for_timeout(400)
        offscreen_state = pg_c.evaluate("document.querySelector('#office-bearers').getAttribute('data-viewport-active')")
        pg_c.locator("#office-bearers").scroll_into_view_if_needed()
        pg_c.wait_for_timeout(700)
        v_paused_after_reenter = pg_c.evaluate("({v: Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-virtual-index')), paused: document.querySelector('#office-bearers').getAttribute('data-user-paused')})")

        # Manual Resume
        pg_c.click('button[aria-label="Play office bearers carousel"]')
        pg_c.wait_for_timeout(2400)
        v_resumed = pg_c.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-virtual-index'))")

        # Keyboard navigation check (focus region -> ArrowRight / ArrowLeft)
        region = pg_c.locator('#office-bearers [role="region"]')
        region.focus()
        c_before_kb = pg_c.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-center-index'))")
        pg_c.keyboard.press("ArrowRight")
        pg_c.wait_for_timeout(200)
        c_after_right = pg_c.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-center-index'))")
        pg_c.keyboard.press("ArrowLeft")
        pg_c.wait_for_timeout(200)
        c_after_left = pg_c.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-center-index'))")

        # Repeated enter/exit 3x stability check
        reenter_ok = []
        for _ in range(3):
            pg_c.evaluate("window.scrollTo(0, 0)")
            pg_c.wait_for_timeout(250)
            away = pg_c.evaluate("document.querySelector('#office-bearers').getAttribute('data-viewport-active')")
            pg_c.locator("#office-bearers").scroll_into_view_if_needed()
            pg_c.wait_for_timeout(250)
            back = pg_c.evaluate("document.querySelector('#office-bearers').getAttribute('data-viewport-active')")
            reenter_ok.append({"away": away, "back": back})

        # Seamless 47 -> 1 loop wrap check via Directory button #47
        pg_c.click('button[aria-label="Toggle full 47-member directory"]')
        pg_c.wait_for_timeout(200)
        pg_c.locator('#office-bearers-directory button').nth(46).click()
        pg_c.wait_for_timeout(200)
        idx_at_47 = pg_c.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-center-index'))")
        pg_c.wait_for_timeout(3400)
        idx_after_wrap = pg_c.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-center-index'))")
        ctx_c.close()

        # Touch swipe test (390x844 mobile)
        ctx_t = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
        pg_t = ctx_t.new_page()
        settle_hero(pg_t)
        pg_t.locator("#office-bearers").scroll_into_view_if_needed()
        pg_t.wait_for_timeout(400)
        c_pre_swipe = pg_t.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-center-index'))")
        pg_t.evaluate("""() => {
            const el = document.querySelector('#office-bearers [role="region"]');
            const makeTouch = (x, y) => new Touch({ identifier: 1, target: el, clientX: x, clientY: y });
            el.dispatchEvent(new TouchEvent('touchstart', { touches: [makeTouch(300, 400)], changedTouches: [makeTouch(300, 400)], bubbles: true }));
            el.dispatchEvent(new TouchEvent('touchend', { touches: [], changedTouches: [makeTouch(120, 405)], bubbles: true }));
        }""")
        pg_t.wait_for_timeout(200)
        c_post_swipe = pg_t.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-center-index'))")
        pg_t.wait_for_timeout(3400)
        c_after_swipe_resume = pg_t.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-virtual-index'))")
        ctx_t.close()

        # Reduced-motion accessible test
        ctx_rm = br.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
        pg_rm = ctx_rm.new_page()
        settle_hero(pg_rm, URL)
        pg_rm.locator("#office-bearers").scroll_into_view_if_needed()
        pg_rm.wait_for_timeout(500)
        rm_state = pg_rm.evaluate("""() => ({
            directoryVisible: Boolean(document.querySelector('#office-bearers-directory')),
            directoryRecordCount: document.querySelectorAll('#office-bearers-directory button').length,
            isPausePressed: document.querySelector('button[aria-label*="office bearers carousel"]')?.getAttribute('aria-pressed'),
            vIdx0: document.querySelector('#office-bearers [data-hold-seconds]')?.getAttribute('data-virtual-index'),
        })""")
        pg_rm.wait_for_timeout(2000)
        rm_v1 = pg_rm.evaluate("document.querySelector('#office-bearers [data-hold-seconds]')?.getAttribute('data-virtual-index')")
        ctx_rm.close()

        br.close()

    doc_heights = {s["docHeight"] for s in samples}
    carousel_out = {
        "recordCount": before_scroll["totalCards"],
        "viewportDeferral": {
            "beforeScroll": before_scroll,
            "afterScrollViewportActive": samples[0]["viewportActive"] if samples else None,
            "afterScrollTimelineInitialized": samples[0]["timelineInitialized"] if samples else None,
            "scrolledAwayState": offscreen_state,
            "repeatedEnterExit": reenter_ok,
        },
        "measuredGeometry": {
            "maxCenterScaleAttr": max((s["centerScaleAttr"] or 0) for s in samples),
            "maxCenterVisualRatio": max((s["centerVisualRatio"] or 0) for s in samples),
            "firstSampleCard0LeftPx": samples[0]["card0Left"] if samples else None,
            "movedLeftwardCard0LeftPx": next((s["card0Left"] for s in samples if s["vIdx"] > 0.8), None),
            "docHeightStableDuringAnimation": len(doc_heights) == 1,
            "docHeightPx": list(doc_heights),
        },
        "measuredTiming": {
            "observedCard0FirstMoveSec": first_move_t,
            "observedCard1ReachSec": reach_1_t,
            "observedCard1HoldEndSec": end_hold_1_t,
            "observedCard2ReachSec": reach_2_t,
            "computedCycle1To2Sec": round(reach_2_t - reach_1_t, 2) if (reach_1_t and reach_2_t) else None,
            "computedHold1Sec": round(end_hold_1_t - reach_1_t, 2) if (reach_1_t and end_hold_1_t) else None,
            "computedTransition1To2Sec": round(reach_2_t - end_hold_1_t, 2) if (end_hold_1_t and reach_2_t) else None,
        },
        "hoverNoPause": {
            "vBeforeHover": c_now["vBefore"],
            "vAfter2_4sHover": hover_v_after,
            "advancedWhileHovered": round(hover_v_after - c_now["vBefore"], 3) > 0.35,
        },
        "manualPauseAndResume": {
            "vAtPauseStart": v_paused_0,
            "vAfter2_2sPaused": v_paused_1,
            "frozenWhilePaused": abs(v_paused_1 - v_paused_0) < 0.001,
            "afterScrollAwayAndBack": v_paused_after_reenter,
            "vAfter2_4sResume": v_resumed,
            "resumedMoving": round(v_resumed - v_paused_1, 3) > 0.35,
        },
        "keyboardNavigation": {
            "before": c_before_kb,
            "afterArrowRight": c_after_right,
            "afterArrowLeft": c_after_left,
        },
        "touchSwipeMobile": {
            "centerBeforeSwipe": c_pre_swipe,
            "centerAfterSwipe": c_post_swipe,
            "virtualIndexAfter3_4s": c_after_swipe_resume,
            "autoCyclingResumedAfterSwipe": c_after_swipe_resume > c_post_swipe + 0.35,
        },
        "seamlessWrapBoundary": {
            "seekedToLastCard47Index": idx_at_47,
            "indexAfter3_4sTransition": idx_after_wrap,
            "wrappedToCard0": idx_at_47 == 46 and idx_after_wrap == 0,
        },
        "reducedMotionAccessibility": {
            **rm_state,
            "vIdxAfter2s": rm_v1,
            "motionPaused": rm_state["vIdx0"] == rm_v1,
        },
        "errors": errs_c,
    }

    (REV / "10-responsive-validation.json").write_text(json.dumps(responsive_out, indent=2), encoding="utf-8")
    (REV / "12-carousel-behavior-validation.json").write_text(json.dumps(carousel_out, indent=2), encoding="utf-8")
    print("[Gate E1] Responsive & carousel behavior validation complete.")


def stage_startup_and_gpu_regression():
    REV.mkdir(parents=True, exist_ok=True)

    # Load e670f62 baseline numbers for honest comparison
    c2_mobile = json.loads(Path(r"d:\Datronix-27\reviews\awakening\gate-c-2\07-mobile-startup-performance.json").read_text(encoding="utf-8"))
    c2_desktop = json.loads(Path(r"d:\Datronix-27\reviews\awakening\gate-c-2\17-desktop-performance-regression.json").read_text(encoding="utf-8"))

    cinematic_reg = {"scenarios": {}, "baselineComparison_e670f62": {}}
    desktop_reg = {"backends": {}, "offscreenVsVisibleStability": {}, "baselineComparison_e670f62": {}}

    with sync_playwright() as pw:
        # --- Mobile Startup Matrix (Cold, Warm, Unthrottled, 10 Mbps, 2 Mbps, WebKit, Skip/Replay) ---
        r_cold = diag2.run_mobile_case(pw, "e1_chrome_mobile_cold", browser_kind="chrome", duration_s=11.5, url=URL)
        cinematic_reg["scenarios"]["chrome_mobile_cold"] = c2_verify.summarize_c2_probe(r_cold)

        # Warm cache reload + same-tab persistence + replay check
        br_w = pw.chromium.launch(headless=False, executable_path=CHROME_EXE)
        ctx_w = br_w.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
        ctx_w.add_init_script(diag2.STARTUP_PROBE_JS)
        pg_w = ctx_w.new_page()
        pg_w.goto(URL, wait_until="domcontentloaded")
        pg_w.wait_for_timeout(9500)
        pg_w.reload(wait_until="domcontentloaded")
        pg_w.wait_for_timeout(1600)
        warm_aw = pg_w.evaluate("window.__DATRONIX_AWAKENING__")
        warm_ob_portraits = pg_w.evaluate("document.querySelectorAll('#office-bearers img').length")
        # Replay button check
        pg_w.click('button[aria-label="Replay intro"]')
        pg_w.wait_for_timeout(1000)
        replay_phase = pg_w.evaluate("window.__DATRONIX_AWAKENING__?.phase")
        pg_w.click('button[aria-label="Skip intro"]')
        pg_w.wait_for_timeout(500)
        skip_phase = pg_w.evaluate("window.__DATRONIX_AWAKENING__?.phase")
        br_w.close()
        cinematic_reg["scenarios"]["warm_reload_and_controls"] = {
            "warmAw": warm_aw,
            "warmPortraitImgsAtHero": warm_ob_portraits,
            "replayPhaseAfter1s": replay_phase,
            "skipPhase": skip_phase,
        }

        # 10 Mbps & 2 Mbps mobile throttling
        r_10m = diag2.run_mobile_case(
            pw, "e1_chrome_10mbps", browser_kind="chrome", duration_s=12.5,
            cdp_net={"down_bps": int(10 * 1e6 / 8), "up_bps": int(4 * 1e6 / 8), "latency": 60}, url=URL
        )
        cinematic_reg["scenarios"]["chrome_10mbps"] = c2_verify.summarize_c2_probe(r_10m)

        r_2m = diag2.run_mobile_case(
            pw, "e1_chrome_2mbps", browser_kind="chrome", duration_s=10.5,
            cdp_net={"down_bps": int(2 * 1e6 / 8), "up_bps": int(1 * 1e6 / 8), "latency": 120}, url=URL
        )
        cinematic_reg["scenarios"]["chrome_2mbps"] = c2_verify.summarize_c2_probe(r_2m)

        r_wk = diag2.run_mobile_case(pw, "e1_webkit_mobile_cold", browser_kind="webkit", duration_s=12.0, url=URL)
        cinematic_reg["scenarios"]["webkit_mobile_cold"] = c2_verify.summarize_c2_probe(r_wk)

        # Count portrait image requests across startup scenarios
        for key in ["chrome_mobile_cold", "chrome_10mbps", "chrome_2mbps", "webkit_mobile_cold"]:
            sc = cinematic_reg["scenarios"][key]
            sc["portraitRequestsDuringStartup"] = [
                r["url"] for r in sc["httpResponses"] if "office-bearers" in r["url"]
            ]

        # Comparison table vs e670f62
        cinematic_reg["baselineComparison_e670f62"] = {
            "chrome_mobile_cold": {
                "e670f62_firstFrameMs": c2_mobile["after_chrome_cold"]["firstFrameMs"],
                "gateE1_firstFrameMs": cinematic_reg["scenarios"]["chrome_mobile_cold"]["firstFrameMs"],
                "e670f62_earlyExposed": c2_mobile["after_chrome_cold"]["earlyExposedBefore5_5sCount"],
                "gateE1_earlyExposed": cinematic_reg["scenarios"]["chrome_mobile_cold"]["earlyExposedBefore5_5sCount"],
            },
            "chrome_10mbps": {
                "e670f62_firstFrameMs": c2_mobile["net_10mbps"]["firstFrameMs"],
                "gateE1_firstFrameMs": cinematic_reg["scenarios"]["chrome_10mbps"]["firstFrameMs"],
                "e670f62_stalls": c2_mobile["net_10mbps"]["awFinal"]["stallCount"],
                "gateE1_stalls": cinematic_reg["scenarios"]["chrome_10mbps"]["awFinal"]["stallCount"],
            },
            "chrome_2mbps": {
                "e670f62_firstFrameMs": c2_mobile["net_2mbps_bypass"]["firstFrameMs"],
                "gateE1_firstFrameMs": cinematic_reg["scenarios"]["chrome_2mbps"]["firstFrameMs"],
                "e670f62_earlyExposed": c2_mobile["net_2mbps_bypass"]["earlyExposedBefore5_5sCount"],
                "gateE1_earlyExposed": cinematic_reg["scenarios"]["chrome_2mbps"]["earlyExposedBefore5_5sCount"],
            },
            "webkit_mobile_cold": {
                "e670f62_firstFrameMs": c2_mobile["after_webkit_cold"]["firstFrameMs"],
                "gateE1_firstFrameMs": cinematic_reg["scenarios"]["webkit_mobile_cold"]["firstFrameMs"],
                "e670f62_earlyExposed": c2_mobile["after_webkit_cold"]["earlyExposedBefore5_5sCount"],
                "gateE1_earlyExposed": cinematic_reg["scenarios"]["webkit_mobile_cold"]["earlyExposedBefore5_5sCount"],
            },
        }

        # --- Desktop GPU Regression Matrix (Chrome, Edge, Intel D3D11, RTX 5050 Vulkan) ---
        for name, exe, args in [
            ("chrome_default", CHROME_EXE, []),
            ("edge_default", EDGE_EXE, []),
            ("chromium_intel_d3d11", None, D3D11_ARGS),
            ("chromium_nvidia_vulkan", None, VULKAN_ARGS),
        ]:
            res = diag1.run_probe(pw, name, URL, exe, args, duration_s=13.5)
            lt_post2s = [t for t in res["longTasks"] if t["tMs"] > 2200]
            desktop_reg["backends"][name] = {
                "awFinal": res["awFinal"],
                "perfFinal": res["perfFinal"],
                "errors": res["errors"],
                "overall": res["overallStats"],
                "live8sPlus": res["live8sPlus"],
                "post2sLongTasksCount": len(lt_post2s),
            }

        # 60s Offscreen Hero (0-30s) vs Visible Office Bearers Carousel (30-60s) stability on Intel D3D11 and NVIDIA Vulkan
        for stab_name, args in [
            ("intel_d3d11_60s", D3D11_ARGS),
            ("nvidia_vulkan_60s", VULKAN_ARGS),
        ]:
            br_s = pw.chromium.launch(headless=False, args=args)
            ctx_s = br_s.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
            ctx_s.add_init_script(diag1.INIT_JS)
            pg_s = ctx_s.new_page()
            errs_s = []
            pg_s.on("pageerror", lambda e: errs_s.append(str(e)))
            pg_s.on("console", lambda m: errs_s.append(m.text) if m.type == "error" else None)
            pg_s.goto(URL, wait_until="domcontentloaded")
            pg_s.wait_for_timeout(30000)
            offscreen_hero_snap = pg_s.evaluate("""() => ({
                viewportActive: document.querySelector('#office-bearers')?.getAttribute('data-viewport-active'),
                timelineInitialized: document.querySelector('#office-bearers')?.getAttribute('data-timeline-initialized'),
            })""")
            pg_s.locator("#office-bearers").scroll_into_view_if_needed()
            pg_s.wait_for_timeout(30000)
            visible_ob_snap = pg_s.evaluate("""() => ({
                viewportActive: document.querySelector('#office-bearers')?.getAttribute('data-viewport-active'),
                timelineInitialized: document.querySelector('#office-bearers')?.getAttribute('data-timeline-initialized'),
                virtualIndex: document.querySelector('#office-bearers [data-hold-seconds]')?.getAttribute('data-virtual-index'),
            })""")
            probe_s = pg_s.evaluate("({rafs: window.__c1Probe.rafs, lt: window.__c1Probe.longTasks, aw: window.__DATRONIX_AWAKENING__, pf: window.__DATRONIX_PERF__})")
            br_s.close()

            rafs_s = probe_s["rafs"]
            desktop_reg["offscreenVsVisibleStability"][stab_name] = {
                "awFinal": probe_s["aw"],
                "perfFinal": probe_s["pf"],
                "offscreenCarouselState": offscreen_hero_snap,
                "visibleCarouselState": visible_ob_snap,
                "heroLive8to30s": diag1.summarize_rafs(rafs_s, 8000, 29500),
                "carouselVisible30to60s": diag1.summarize_rafs(rafs_s, 30500, 60000),
                "post2sLongTasksCount": len([t for t in probe_s["lt"] if t["tMs"] > 2200]),
                "errors": errs_s,
            }

        desktop_reg["baselineComparison_e670f62"] = {
            "chrome_default_live_medianMs": {
                "e670f62": c2_desktop["backends"]["chrome_default"]["live8sPlus"]["medianMs"],
                "gateE1": desktop_reg["backends"]["chrome_default"]["live8sPlus"]["medianMs"],
            },
            "edge_default_live_medianMs": {
                "e670f62": c2_desktop["backends"]["edge_default"]["live8sPlus"]["medianMs"],
                "gateE1": desktop_reg["backends"]["edge_default"]["live8sPlus"]["medianMs"],
            },
            "nvidia_vulkan_live_medianMs": {
                "e670f62": c2_desktop["backends"]["chromium_vulkan"]["live8sPlus"]["medianMs"],
                "gateE1": desktop_reg["backends"]["chromium_nvidia_vulkan"]["live8sPlus"]["medianMs"],
            },
            "intel_180s_vs_60s_medianMs": {
                "e670f62_180s": c2_desktop["stability180s"]["intel_d3d11_180s"]["live8sPlus"]["medianMs"],
                "gateE1_heroLive": desktop_reg["offscreenVsVisibleStability"]["intel_d3d11_60s"]["heroLive8to30s"]["medianMs"],
                "gateE1_carouselVisible": desktop_reg["offscreenVsVisibleStability"]["intel_d3d11_60s"]["carouselVisible30to60s"]["medianMs"],
            },
        }

    (REV / "13-cinematic-startup-regression.json").write_text(json.dumps(cinematic_reg, indent=2), encoding="utf-8")
    (REV / "11-performance-regression.json").write_text(json.dumps(desktop_reg, indent=2), encoding="utf-8")
    print("[Gate E1] Startup & GPU performance regression complete.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--stage",
        choices=["screenshots-videos", "responsive-carousel", "startup-perf", "all"],
        default="all",
    )
    args = ap.parse_args()
    if args.stage in ("screenshots-videos", "all"):
        stage_screenshots_and_videos()
    if args.stage in ("responsive-carousel", "all"):
        stage_responsive_and_carousel()
    if args.stage in ("startup-perf", "all"):
        stage_startup_and_gpu_regression()
