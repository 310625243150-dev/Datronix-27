"""
DATRONIX '27 — Gate E1.1 Complete Visual, Content, Carousel, Nav-Stacking, Mobile & Desktop Regression Suite
Compares against protected baselines e670f62 (Gate C.2) and 7a5cb9f (Gate E1).
Generates visual, video, and JSON deliverables under reviews/homepage/gate-e1-1/.
"""

import argparse
import io
import json
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

sys.path.insert(0, r"d:\Datronix-27\cinematic\scripts")
import diag_gate_c1 as diag1  # noqa: E402
import diag_gate_c2 as diag2  # noqa: E402
import verify_gate_c2_after_fix as c2_verify  # noqa: E402

REV = Path(r"d:\Datronix-27\reviews\homepage\gate-e1-1")
BEFORE_DIR = Path(r"d:\Datronix-27\cinematic\.renders\homepage\gate-e1-1\before")
WORK = Path(r"d:\Datronix-27\cinematic\.renders\homepage\gate-e1-1")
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


def make_side_by_side(before_p: Path, after_p: Path, out_p: Path, left_label="BEFORE (7a5cb9f)", right_label="AFTER (Gate E1.1)", vertical=False):
    im1 = Image.open(before_p).convert("RGB")
    im2 = Image.open(after_p).convert("RGB")
    pad = 16
    hdr = 38
    if vertical:
        w = max(im1.width, im2.width)
        h = im1.height + im2.height + pad + hdr * 2
        canvas = Image.new("RGB", (w, h), (13, 8, 9))
        draw = ImageDraw.Draw(canvas)
        draw.text((14, 12), left_label, fill=(212, 175, 55))
        canvas.paste(im1, ((w - im1.width) // 2, hdr))
        y2 = hdr + im1.height + pad
        draw.text((14, y2), right_label, fill=(245, 230, 184))
        canvas.paste(im2, ((w - im2.width) // 2, y2 + hdr))
    else:
        h = max(im1.height, im2.height) + hdr
        w = im1.width + im2.width + pad
        canvas = Image.new("RGB", (w, h), (13, 8, 9))
        draw = ImageDraw.Draw(canvas)
        draw.text((14, 12), left_label, fill=(212, 175, 55))
        draw.text((im1.width + pad + 14, 12), right_label, fill=(245, 230, 184))
        canvas.paste(im1, (0, hdr))
        canvas.paste(im2, (im1.width + pad, hdr))
    canvas.save(out_p, optimize=True)


def stitch_mobile_full_page(pg, out_path: Path):
    """Deterministic viewport-slice stitch avoiding Chromium Skia 16,384px full_page texture wrap."""
    pg.evaluate("window.scrollTo({ top: 0, behavior: 'instant' })")
    pg.wait_for_timeout(450)
    info = pg.evaluate("""() => ({
        totalH: document.documentElement.scrollHeight,
        vh: window.innerHeight,
        vw: window.innerWidth,
        dpr: window.devicePixelRatio || 1,
    })""")
    total_h = int(info["totalH"])
    vh = int(info["vh"])
    tiles = []
    y = 0
    while y < total_h:
        scroll_y = min(y, max(0, total_h - vh))
        pg.evaluate(f"window.scrollTo({{ top: {scroll_y}, behavior: 'instant' }})")
        pg.wait_for_timeout(240)
        # Hide fixed header after very first top slice so floating pill doesn't stamp every tile
        if y > 0:
            pg.evaluate("document.querySelector('#floating-site-nav').style.visibility = 'hidden'")
        raw = pg.screenshot()
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        if y > 0 and scroll_y < y:
            # Final overlapping bottom slice: crop only the bottom remainder
            overlap_css = y - scroll_y
            crop_px = int(round(overlap_css * info["dpr"]))
            im = im.crop((0, crop_px, im.width, im.height))
        tiles.append(im)
        y += vh
    pg.evaluate("document.querySelector('#floating-site-nav').style.visibility = 'visible'")
    pg.evaluate("window.scrollTo({ top: 0, behavior: 'instant' })")
    full_w = tiles[0].width
    full_h = sum(t.height for t in tiles)
    out = Image.new("RGB", (full_w, full_h), (13, 8, 9))
    cur_y = 0
    for t in tiles:
        out.paste(t, (0, cur_y))
        cur_y += t.height
    out.save(out_path, optimize=True)


def settle_hero(pg, url: str = URL + "?fallback=1"):
    pg.goto(url, wait_until="networkidle")
    pg.wait_for_timeout(1100)


def stage_visual_and_nav():
    REV.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    RAW_VIDS.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=False, executable_path=CHROME_EXE)

        # 1. Desktop 1920x1080 Final Captures & Nav Overlap After
        ctx = br.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        pg = ctx.new_page()
        settle_hero(pg)

        # 04-about-desktop-final.png
        pg.evaluate("""() => {
            const top = document.querySelector('#about-datronix').getBoundingClientRect().top + window.scrollY;
            window.scrollTo({ top: Math.max(0, top - 88), behavior: 'instant' });
        }""")
        pg.wait_for_timeout(1100)
        pg.screenshot(path=str(REV / "04-about-desktop-final.png"))

        # Crop new artwork for 03-neural-identity-artwork.png
        nexus_box = pg.locator('[data-testid="intelligence-nexus-artwork"]').bounding_box()
        after_art_p = WORK / "after_artwork.png"
        if nexus_box:
            pg.screenshot(path=str(after_art_p), clip=nexus_box)

        # 09-office-bearers-desktop-final.png & 07-neighboring-card-visibility.png & 11-center-card-composition.png
        pg.evaluate("""() => {
            const top = document.querySelector('#office-bearers').getBoundingClientRect().top + window.scrollY;
            window.scrollTo({ top: Math.max(0, top - 88), behavior: 'instant' });
        }""")
        pg.wait_for_timeout(2000)
        pg.click('button[aria-label="Next office bearer"]')
        pg.click('button[aria-label="Pause office bearers carousel"]')
        pg.wait_for_timeout(350)
        pg.screenshot(path=str(REV / "09-office-bearers-desktop-final.png"))

        track_box = pg.locator('#office-bearers [data-hold-seconds]').bounding_box()
        if track_box:
            # Highlight wide neighbors (center + immediate + second neighbors)
            pg.screenshot(
                path=str(REV / "07-neighboring-card-visibility.png"),
                clip={"x": 160, "y": max(0, track_box["y"] - 72), "width": 1600, "height": min(track_box["height"] + 144, 820)},
            )
            # Center card + controls composition
            ob_box = pg.locator("#office-bearers").bounding_box()
            if ob_box:
                pg.screenshot(
                    path=str(REV / "11-center-card-composition.png"),
                    clip={"x": 280, "y": max(0, ob_box["y"] + 20), "width": 1360, "height": min(ob_box["height"] - 40, 900)},
                )

        # 25-navigation-overlap-after.png (exact same overlap coordinate where card #02 sits under FloatingNav)
        pg.evaluate("""() => {
            const track = document.querySelector('#office-bearers [data-hold-seconds]');
            const idx = Number(track.getAttribute('data-center-index') || '0');
            const card = document.querySelector(`#office-bearers article[data-card-index="${idx}"]`);
            const nav = document.querySelector('#floating-site-nav nav');
            const cRect = card.getBoundingClientRect();
            const nRect = nav.getBoundingClientRect();
            const targetScroll = window.scrollY + cRect.top - (nRect.top + nRect.height * 0.45);
            window.scrollTo({ top: targetScroll, behavior: 'instant' });
        }""")
        pg.wait_for_timeout(350)
        pg.screenshot(path=str(REV / "25-navigation-overlap-after.png"))
        ctx.close()

        # 2. Desktop Full Page 1440x900
        ctx_fp = br.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        pg_fp = ctx_fp.new_page()
        settle_hero(pg_fp)
        for sel in ["#about-datronix", "#office-bearers", "#the-arena", "#the-trifecta", "#the-timeline", "#the-network"]:
            pg_fp.locator(sel).scroll_into_view_if_needed()
            pg_fp.wait_for_timeout(450)
        pg_fp.evaluate("window.scrollTo({ top: 0, behavior: 'instant' })")
        pg_fp.wait_for_timeout(700)
        pg_fp.screenshot(path=str(REV / "12-full-page-desktop.png"), full_page=True)
        ctx_fp.close()

        # 3. Mobile 390x844 Final Captures & Clean Full Page Stitch
        ctx_m = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
        pg_m = ctx_m.new_page()
        settle_hero(pg_m)
        pg_m.evaluate("""() => {
            const top = document.querySelector('#about-datronix').getBoundingClientRect().top + window.scrollY;
            window.scrollTo({ top: Math.max(0, top - 78), behavior: 'instant' });
        }""")
        pg_m.wait_for_timeout(1000)
        pg_m.screenshot(path=str(REV / "05-about-mobile-final.png"))

        pg_m.evaluate("""() => {
            const top = document.querySelector('#office-bearers').getBoundingClientRect().top + window.scrollY;
            window.scrollTo({ top: Math.max(0, top - 78), behavior: 'instant' });
        }""")
        pg_m.wait_for_timeout(1600)
        pg_m.screenshot(path=str(REV / "10-office-bearers-mobile-final.png"))

        # Scroll through all sections cleanly then stitch mobile full-page PNG
        for sel in ["#the-arena", "#the-trifecta", "#the-timeline", "#the-network"]:
            pg_m.locator(sel).scroll_into_view_if_needed()
            pg_m.wait_for_timeout(250)
        stitch_mobile_full_page(pg_m, REV / "13-full-page-mobile.png")
        ctx_m.close()

        # 4. Generate Before/After Comparisons (01, 02, 03, 06, 08)
        make_side_by_side(BEFORE_DIR / "before_about_desktop.png", REV / "04-about-desktop-final.png", REV / "01-about-desktop-before-after.png")
        make_side_by_side(BEFORE_DIR / "before_about_mobile.png", REV / "05-about-mobile-final.png", REV / "02-about-mobile-before-after.png")
        make_side_by_side(BEFORE_DIR / "before_artwork.png", after_art_p, REV / "03-neural-identity-artwork.png", "BEFORE: Sparse Node Graph (7a5cb9f)", "AFTER: The Intelligence Nexus (Gate E1.1)", vertical=True)
        make_side_by_side(BEFORE_DIR / "before_ob_desktop.png", REV / "09-office-bearers-desktop-final.png", REV / "06-office-bearers-desktop-before-after.png")
        make_side_by_side(BEFORE_DIR / "before_ob_mobile.png", REV / "10-office-bearers-mobile-final.png", REV / "08-office-bearers-mobile-before-after.png")

        # 5. Videos: 14-carousel-motion.mp4, 15-mobile-scroll-experience.mp4, 16-hero-to-about-transition.mp4, 26-navigation-stacking-validation.mp4
        for p in RAW_VIDS.glob("*.webm"):
            p.unlink(missing_ok=True)

        # 14-carousel-motion.mp4
        ctx_c = br.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, record_video_dir=str(RAW_VIDS), record_video_size={"width": 1440, "height": 900})
        pg_c = ctx_c.new_page()
        settle_hero(pg_c)
        pg_c.evaluate("window.scrollTo({ top: document.querySelector('#office-bearers').getBoundingClientRect().top + window.scrollY - 88, behavior: 'instant' })")
        pg_c.wait_for_timeout(4200)
        cb = pg_c.evaluate("""() => {
            const idx = Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-center-index') || '1');
            const b = document.querySelector(`#office-bearers article[data-card-index="${idx}"]`).getBoundingClientRect();
            return { x: b.x + b.width / 2, y: b.y + b.height / 2 };
        }""")
        pg_c.mouse.move(cb["x"], cb["y"])
        pg_c.wait_for_timeout(3200)
        pg_c.click('button[aria-label="Pause office bearers carousel"]')
        pg_c.wait_for_timeout(1800)
        pg_c.click('button[aria-label="Play office bearers carousel"]')
        pg_c.wait_for_timeout(2400)
        pg_c.click('button[aria-label="Toggle full 47-member directory"]')
        pg_c.wait_for_timeout(250)
        pg_c.locator('#office-bearers-directory button').nth(46).click()
        pg_c.click('button[aria-label="Toggle full 47-member directory"]')
        pg_c.evaluate("window.scrollTo({ top: document.querySelector('#office-bearers').getBoundingClientRect().top + window.scrollY - 88, behavior: 'instant' })")
        pg_c.wait_for_timeout(4000)
        vp = pg_c.video.path()
        ctx_c.close()
        transcode_mp4(Path(vp), REV / "14-carousel-motion.mp4")

        # 15-mobile-scroll-experience.mp4
        for p in RAW_VIDS.glob("*.webm"):
            p.unlink(missing_ok=True)
        ctx_ms = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True, record_video_dir=str(RAW_VIDS), record_video_size={"width": 390, "height": 844})
        pg_ms = ctx_ms.new_page()
        settle_hero(pg_ms)
        pg_ms.wait_for_timeout(900)
        for sel in ["#about-datronix", "#office-bearers"]:
            pg_ms.evaluate(f"window.scrollTo({{ top: document.querySelector('{sel}').getBoundingClientRect().top + window.scrollY - 76, behavior: 'smooth' }})")
            pg_ms.wait_for_timeout(2200)
        # Swipe left on mobile carousel
        pg_ms.evaluate("""() => {
            const el = document.querySelector('#office-bearers [role="region"]');
            const t = (x, y) => new Touch({ identifier: 1, target: el, clientX: x, clientY: y });
            el.dispatchEvent(new TouchEvent('touchstart', { touches: [t(300, 420)], changedTouches: [t(300, 420)], bubbles: true }));
            el.dispatchEvent(new TouchEvent('touchend', { touches: [], changedTouches: [t(110, 425)], bubbles: true }));
        }""")
        pg_ms.wait_for_timeout(1600)
        # Scroll through nav overlap + down to footer
        pg_ms.evaluate("window.scrollBy({ top: 260, behavior: 'smooth' })")
        pg_ms.wait_for_timeout(1000)
        pg_ms.click('button[aria-label="Open navigation menu"]')
        pg_ms.wait_for_timeout(1000)
        pg_ms.click('button[aria-label="Close navigation menu"]')
        pg_ms.wait_for_timeout(500)
        pg_ms.evaluate("window.scrollTo({ top: document.documentElement.scrollHeight - window.innerHeight, behavior: 'smooth' })")
        pg_ms.wait_for_timeout(2200)
        vp_ms = pg_ms.video.path()
        ctx_ms.close()
        transcode_mp4(Path(vp_ms), REV / "15-mobile-scroll-experience.mp4")

        # 16-hero-to-about-transition.mp4
        for p in RAW_VIDS.glob("*.webm"):
            p.unlink(missing_ok=True)
        ctx_tr = br.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, record_video_dir=str(RAW_VIDS), record_video_size={"width": 1440, "height": 900})
        pg_tr = ctx_tr.new_page()
        settle_hero(pg_tr)
        pg_tr.wait_for_timeout(1200)
        pg_tr.evaluate("window.scrollTo({ top: document.querySelector('#about-datronix').getBoundingClientRect().top + window.scrollY - 40, behavior: 'smooth' })")
        pg_tr.wait_for_timeout(2800)
        pg_tr.evaluate("window.scrollTo({ top: document.querySelector('#office-bearers').getBoundingClientRect().top + window.scrollY - 60, behavior: 'smooth' })")
        pg_tr.wait_for_timeout(3000)
        vp_tr = pg_tr.video.path()
        ctx_tr.close()
        transcode_mp4(Path(vp_tr), REV / "16-hero-to-about-transition.mp4")

        # 26-navigation-stacking-validation.mp4
        for p in RAW_VIDS.glob("*.webm"):
            p.unlink(missing_ok=True)
        ctx_nv = br.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, record_video_dir=str(RAW_VIDS), record_video_size={"width": 1440, "height": 900})
        pg_nv = ctx_nv.new_page()
        settle_hero(pg_nv)
        # Slow scroll across overlap zone while cycling
        overlap_y = pg_nv.evaluate("""() => {
            const c = document.querySelector('#office-bearers article[data-card-index="0"]').getBoundingClientRect();
            const n = document.querySelector('#floating-site-nav nav').getBoundingClientRect();
            return window.scrollY + c.top - (n.top + n.height * 0.5);
        }""")
        pg_nv.evaluate(f"window.scrollTo({{ top: {overlap_y - 360}, behavior: 'instant' }})")
        pg_nv.wait_for_timeout(800)
        for dy in range(0, 560, 70):
            pg_nv.evaluate(f"window.scrollTo({{ top: {overlap_y - 260 + dy}, behavior: 'smooth' }})")
            pg_nv.wait_for_timeout(350)
        pg_nv.evaluate(f"window.scrollTo({{ top: {overlap_y}, behavior: 'instant' }})")
        pg_nv.wait_for_timeout(1200)
        # Hover directly over nav links while card sits beneath
        for txt in ["About", "Events", "Trifecta Pass", "Schedule"]:
            loc = pg_nv.locator(f'#floating-site-nav nav a:has-text("{txt}")').first
            lb = loc.bounding_box()
            if lb:
                pg_nv.mouse.move(lb["x"] + lb["width"] / 2, lb["y"] + lb["height"] / 2)
                pg_nv.wait_for_timeout(550)
        # Rapid scroll away and back
        pg_nv.evaluate("window.scrollTo({ top: 0, behavior: 'instant' })")
        pg_nv.wait_for_timeout(500)
        pg_nv.evaluate(f"window.scrollTo({{ top: {overlap_y}, behavior: 'instant' }})")
        pg_nv.wait_for_timeout(1200)
        vp_nv = pg_nv.video.path()
        ctx_nv.close()
        transcode_mp4(Path(vp_nv), REV / "26-navigation-stacking-validation.mp4")

        br.close()
    print("[Gate E1.1] Visual & video deliverables complete.")


def stage_responsive_carousel_and_nav():
    REV.mkdir(parents=True, exist_ok=True)
    resp_out = {"viewports": {}, "routes": {}, "homepageSections": {}, "longTextStress": {}}
    nav_out = {"rootCause": {}, "afterViewports": {}, "carouselStatesHitTest": {}, "mobileMenuTest": {}}
    carousel_out = {}

    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=False, executable_path=CHROME_EXE)

        # 1. All 10 Responsive Viewports + Hit-Test Under Nav Overlap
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
            pg.evaluate("window.scrollTo({ top: document.querySelector('#about-datronix').getBoundingClientRect().top + window.scrollY - 80, behavior: 'instant' })")
            pg.wait_for_timeout(550)
            pg.evaluate("window.scrollTo({ top: document.querySelector('#office-bearers').getBoundingClientRect().top + window.scrollY - 80, behavior: 'instant' })")
            pg.wait_for_timeout(900)

            metrics = pg.evaluate("""() => {
                const about = document.querySelector('#about-datronix');
                const ob = document.querySelector('#office-bearers');
                const footer = document.querySelector('footer');
                const track = document.querySelector('#office-bearers [data-hold-seconds]');
                const region = document.querySelector('#office-bearers [role="region"]');
                const centerIdx = track ? Number(track.getAttribute('data-center-index') || '0') : 0;
                const centerCard = document.querySelector(`#office-bearers article[data-card-index="${centerIdx}"]`);
                const aRect = about.getBoundingClientRect();
                const oRect = ob.getBoundingClientRect();
                const rRect = region.getBoundingClientRect();
                const cRect = centerCard.getBoundingClientRect();
                const fRect = footer.getBoundingClientRect();
                const nexus = document.querySelector('[data-testid="intelligence-nexus-artwork"]');
                const btns = Array.from(document.querySelectorAll('#office-bearers button[aria-label]')).map(b => {
                    const br = b.getBoundingClientRect();
                    return { label: b.getAttribute('aria-label'), w: Math.round(br.width), h: Math.round(br.height) };
                });
                const visibleCards = Array.from(document.querySelectorAll('#office-bearers article')).filter(el => getComputedStyle(el).visibility !== 'hidden').length;
                return {
                    overflow: document.documentElement.scrollWidth > window.innerWidth + 1,
                    scrollWidth: document.documentElement.scrollWidth,
                    innerWidth: window.innerWidth,
                    aboutHeight: Math.round(aRect.height),
                    aboutOverlapsOb: aRect.bottom > oRect.top + 2,
                    nexusRendered: Boolean(nexus && nexus.getBoundingClientRect().height > 80),
                    centerCardRectW: Math.round(cRect.width * 10) / 10,
                    centerCardRectH: Math.round(cRect.height * 10) / 10,
                    centerCardWidthPctViewport: Math.round((cRect.width / window.innerWidth) * 1000) / 10,
                    centerCardHeightPctViewport: Math.round((cRect.height / window.innerHeight) * 1000) / 10,
                    centerScale: centerCard.getAttribute('data-card-scale'),
                    centerClipped: cRect.top < rRect.top - 2 || cRect.bottom > rRect.bottom + 2,
                    visibleCardCount: visibleCards,
                    heroCount: document.querySelectorAll('#the-core').length,
                    footerBelowMain: (fRect.top + window.scrollY) >= (oRect.bottom + window.scrollY - 2),
                    controlTouchSizes: btns,
                };
            }""")
            resp_out["viewports"][f"{vw}x{vh}"] = {**metrics, "errors": errs}

            # Position enlarged center card directly behind FloatingNav and run real elementFromPoint hit-test!
            nav_hit = pg.evaluate("""() => {
                const track = document.querySelector('#office-bearers [data-hold-seconds]');
                const idx = Number(track.getAttribute('data-center-index') || '0');
                const card = document.querySelector(`#office-bearers article[data-card-index="${idx}"]`);
                const nav = document.querySelector('#floating-site-nav nav');
                const cRect = card.getBoundingClientRect();
                const nRect = nav.getBoundingClientRect();
                window.scrollTo({ top: window.scrollY + cRect.top - (nRect.top + nRect.height * 0.45), behavior: 'instant' });
                const csHeader = getComputedStyle(document.querySelector('#floating-site-nav'));
                const csSec = getComputedStyle(document.querySelector('#office-bearers'));
                const csCard = getComputedStyle(card);
                const interactive = Array.from(nav.querySelectorAll('a, button')).filter(el => {
                    const r = el.getBoundingClientRect();
                    return r.width > 0 && r.height > 0;
                });
                const results = interactive.map(el => {
                    const r = el.getBoundingClientRect();
                    const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
                    return {
                        label: (el.textContent || el.getAttribute('aria-label') || '').trim(),
                        hitInsideNav: nav.contains(hit),
                        hitInsideObCard: Boolean(card && card.contains(hit)),
                    };
                });
                return {
                    navZIndex: csHeader.zIndex,
                    obSectionZIndex: csSec.zIndex,
                    obSectionIsolation: csSec.isolation,
                    cardLocalZIndex: csCard.zIndex,
                    allNavControlsClickable: results.every(r => r.hitInsideNav && !r.hitInsideObCard),
                    details: results,
                };
            }""")
            nav_out["afterViewports"][f"{vw}x{vh}"] = nav_hit
            ctx.close()

        # 2. Test Nav Hit-Testing across Carousel States (Cycling, Holding, Transitioning, Paused, Resuming, Wrap)
        ctx_ns = br.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        pg_ns = ctx_ns.new_page()
        settle_hero(pg_ns)
        pg_ns.evaluate("window.scrollTo({ top: document.querySelector('#office-bearers').getBoundingClientRect().top + window.scrollY - 80, behavior: 'instant' })")
        pg_ns.wait_for_timeout(600)

        def probe_overlap_hit(label: str):
            return pg_ns.evaluate(f"""() => {{
                const track = document.querySelector('#office-bearers [data-hold-seconds]');
                const idx = Number(track.getAttribute('data-center-index') || '0');
                const card = document.querySelector(`#office-bearers article[data-card-index="${{idx}}"]`);
                const nav = document.querySelector('#floating-site-nav nav');
                const cRect = card.getBoundingClientRect();
                const nRect = nav.getBoundingClientRect();
                window.scrollTo({{ top: window.scrollY + cRect.top - (nRect.top + nRect.height * 0.45), behavior: 'instant' }});
                const cx = nRect.left + nRect.width / 2;
                const cy = nRect.top + nRect.height / 2;
                const hit = document.elementFromPoint(cx, cy);
                const links = Array.from(nav.querySelectorAll('a, button')).filter(e => e.getBoundingClientRect().width > 0);
                const allOk = links.every(e => {{
                    const r = e.getBoundingClientRect();
                    return nav.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2));
                }});
                return {{ state: "{label}", centerHitNav: nav.contains(hit), allLinksOk: allOk, vIdx: track.getAttribute('data-virtual-index') }};
            }}""")

        nav_out["carouselStatesHitTest"]["cycling_holding"] = probe_overlap_hit("holding")
        pg_ns.wait_for_timeout(1950)
        nav_out["carouselStatesHitTest"]["transitioning"] = probe_overlap_hit("transitioning")
        pg_ns.click('button[aria-label="Pause office bearers carousel"]')
        pg_ns.wait_for_timeout(200)
        nav_out["carouselStatesHitTest"]["paused"] = probe_overlap_hit("paused")
        pg_ns.click('button[aria-label="Play office bearers carousel"]')
        pg_ns.wait_for_timeout(400)
        nav_out["carouselStatesHitTest"]["resuming"] = probe_overlap_hit("resuming")
        # Wrap boundary hit-test
        pg_ns.click('button[aria-label="Toggle full 47-member directory"]')
        pg_ns.locator('#office-bearers-directory button').nth(46).click()
        pg_ns.click('button[aria-label="Toggle full 47-member directory"]')
        pg_ns.wait_for_timeout(2200)
        nav_out["carouselStatesHitTest"]["wrap_boundary"] = probe_overlap_hit("wrap_boundary")
        ctx_ns.close()

        # Mobile Menu Open Hit-Test while Carousel Sits Beneath
        ctx_mm = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
        pg_mm = ctx_mm.new_page()
        settle_hero(pg_mm)
        pg_mm.evaluate("""() => {
            const card = document.querySelector('#office-bearers article[data-card-index="0"]');
            const cRect = card.getBoundingClientRect();
            const nav = document.querySelector('#floating-site-nav nav').getBoundingClientRect();
            window.scrollTo({ top: window.scrollY + cRect.top - nav.bottom - 10, behavior: 'instant' });
        }""")
        pg_mm.wait_for_timeout(400)
        pg_mm.click('button[aria-label="Open navigation menu"]')
        pg_mm.wait_for_timeout(350)
        nav_out["mobileMenuTest"] = pg_mm.evaluate("""() => {
            const drawer = document.querySelector('#mobile-nav-drawer');
            if (!drawer) return { open: false };
            const links = Array.from(drawer.querySelectorAll('a'));
            const hits = links.map(a => {
                const r = a.getBoundingClientRect();
                const el = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
                return drawer.contains(el);
            });
            return { open: true, linkCount: links.length, allDrawerLinksClickableAboveCarousel: hits.every(Boolean) };
        }""")
        ctx_mm.close()

        # 3. Long Text Stress Test + Sections + 8 Routes
        ctx_r = br.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        pg_r = ctx_r.new_page()
        settle_hero(pg_r)
        pg_r.evaluate("window.scrollTo({ top: document.querySelector('#office-bearers').getBoundingClientRect().top + window.scrollY - 80, behavior: 'instant' })")
        pg_r.wait_for_timeout(700)
        resp_out["longTextStress"] = pg_r.evaluate("""() => {
            const card0 = document.querySelector('#office-bearers article[data-card-index="0"]');
            const beforeH = card0.getBoundingClientRect().height;
            card0.querySelector('h3').textContent = "Dr. Balasubramanian Venkataramanan Subramanian";
            card0.querySelector('p').textContent = "Chief Coordinator — Artificial Intelligence, Data Science & National Industry Partnerships";
            const afterH = card0.getBoundingClientRect().height;
            return { beforeHeight: Math.round(beforeH * 10) / 10, afterHeight: Math.round(afterH * 10) / 10, heightPreserved: Math.abs(beforeH - afterH) < 0.5, cardOverflowX: card0.scrollWidth > card0.clientWidth + 1 };
        }""")
        resp_out["homepageSections"] = pg_r.evaluate("""() => {
            const ids = ["the-core", "about-datronix", "office-bearers", "the-arena", "the-trifecta", "the-command-centre", "the-timeline", "the-network"];
            const out = {};
            for (const id of ids) out[id] = Boolean(document.getElementById(id));
            out["the-awakening"] = Boolean(document.querySelector('[data-testid="awakening-video-layer"], [data-testid="awakening-startup-shield"]'));
            out["heroCount"] = document.querySelectorAll('#the-core').length;
            out["aboutStatsHidden"] = document.querySelector('[data-testid="about-stats-grid"]') === null;
            return out;
        }""")
        r_errs = []
        css_res = []
        pg_r.on("pageerror", lambda e: r_errs.append(str(e)))
        pg_r.on("response", lambda r: css_res.append({"url": r.url, "status": r.status}) if ".css" in r.url else None)
        for route in ROUTES:
            r_errs.clear()
            css_res.clear()
            resp = pg_r.goto(URL.rstrip("/") + route + ("?fallback=1" if route == "/" else ""), wait_until="domcontentloaded")
            pg_r.wait_for_timeout(650)
            resp_out["routes"][route] = {"status": resp.status if resp else None, "errors": list(r_errs), "cssOk": all(c["status"] == 200 for c in css_res)}
        ctx_r.close()

        # 4. Complete Carousel Behavior Validation + Measured Opacity Hierarchy
        ctx_c = br.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        pg_c = ctx_c.new_page()
        errs_c = []
        pg_c.on("pageerror", lambda e: errs_c.append(str(e)))
        pg_c.on("console", lambda m: errs_c.append(m.text) if m.type == "error" else None)

        settle_hero(pg_c)
        pg_c.wait_for_timeout(1600)
        before_scroll = pg_c.evaluate("""() => ({
            viewportActive: document.querySelector('#office-bearers').getAttribute('data-viewport-active'),
            timelineInitialized: document.querySelector('#office-bearers').getAttribute('data-timeline-initialized'),
            virtualIndex: document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-virtual-index'),
            portraitImgsMountedAtHero: document.querySelectorAll('#office-bearers img').length,
            totalCards: document.querySelectorAll('#office-bearers article').length,
            docHeightBefore: document.documentElement.scrollHeight,
            badgeText: document.querySelector('#office-bearers')?.textContent?.includes('47 STUDENT LEADERS') || false,
            oldCycleLabelRemoved: !(document.querySelector('#office-bearers')?.textContent?.includes('145.7S CYCLE') || false),
        })""")

        pg_c.evaluate("window.scrollTo({ top: document.querySelector('#office-bearers').getBoundingClientRect().top + window.scrollY - 88, behavior: 'instant' })")
        pg_c.wait_for_timeout(250)

        # Measure actual card opacities across center (0), immediate neighbors (1, 46), second neighbors (2, 45), peripheral (3, 44)
        opacity_hierarchy = pg_c.evaluate("""() => {
            const cards = {};
            for (const i of [44, 45, 46, 0, 1, 2, 3]) {
                const el = document.querySelector(`#office-bearers article[data-card-index="${i}"]`);
                cards["card_" + i] = {
                    computedOpacity: Number(getComputedStyle(el).opacity),
                    dataOpacity: Number(el.getAttribute('data-card-opacity')),
                    scale: Number(el.getAttribute('data-card-scale')),
                    zIndex: getComputedStyle(el).zIndex,
                };
            }
            return cards;
        }""")

        samples = []
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < 6.8:
            s = pg_c.evaluate("""() => {
                const sec = document.querySelector('#office-bearers');
                const track = document.querySelector('#office-bearers [data-hold-seconds]');
                const cIdx = Number(track.getAttribute('data-center-index') || '0');
                const card = document.querySelector(`#office-bearers article[data-card-index="${cIdx}"]`);
                const card0 = document.querySelector('#office-bearers article[data-card-index="0"]');
                return {
                    viewportActive: sec.getAttribute('data-viewport-active'),
                    timelineInitialized: sec.getAttribute('data-timeline-initialized'),
                    vIdx: Number(track.getAttribute('data-virtual-index')),
                    centerIdx: cIdx,
                    centerScaleAttr: card ? Number(card.getAttribute('data-card-scale')) : null,
                    card0Left: card0 ? Math.round(card0.getBoundingClientRect().left * 10) / 10 : null,
                    docHeight: document.documentElement.scrollHeight,
                };
            }""")
            s["t"] = round(time.perf_counter() - t0, 3)
            samples.append(s)
            pg_c.wait_for_timeout(100)

        reach_1_t = next((s["t"] for s in samples if s["vIdx"] >= 0.99), None)
        reach_2_t = next((s["t"] for s in samples if s["vIdx"] >= 1.99), None)

        # Hover no-pause check
        c_now = pg_c.evaluate("""() => {
            const track = document.querySelector('#office-bearers [data-hold-seconds]');
            const idx = Number(track.getAttribute('data-center-index'));
            const b = document.querySelector(`#office-bearers article[data-card-index="${idx}"]`).getBoundingClientRect();
            return { vBefore: Number(track.getAttribute('data-virtual-index')), x: b.x + b.width / 2, y: b.y + b.height / 2 };
        }""")
        pg_c.mouse.move(c_now["x"], c_now["y"])
        pg_c.wait_for_timeout(2400)
        hover_v_after = pg_c.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-virtual-index'))")

        # Pause + offscreen retention + Play
        pg_c.click('button[aria-label="Pause office bearers carousel"]')
        v_p0 = pg_c.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-virtual-index'))")
        pg_c.wait_for_timeout(2200)
        v_p1 = pg_c.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-virtual-index'))")
        pg_c.evaluate("window.scrollTo(0, 0)")
        pg_c.wait_for_timeout(350)
        off_away = pg_c.evaluate("document.querySelector('#office-bearers').getAttribute('data-viewport-active')")
        pg_c.evaluate("window.scrollTo({ top: document.querySelector('#office-bearers').getBoundingClientRect().top + window.scrollY - 88, behavior: 'instant' })")
        pg_c.wait_for_timeout(350)
        v_p_reenter = pg_c.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-virtual-index'))")
        pg_c.click('button[aria-label="Play office bearers carousel"]')
        pg_c.wait_for_timeout(2300)
        v_res = pg_c.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-virtual-index'))")

        # Wrap boundary + keyboard
        pg_c.click('button[aria-label="Toggle full 47-member directory"]')
        pg_c.locator('#office-bearers-directory button').nth(46).click()
        pg_c.wait_for_timeout(150)
        idx47 = pg_c.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-center-index'))")
        pg_c.wait_for_timeout(3300)
        idx_wrap = pg_c.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-center-index'))")

        pg_c.locator('#office-bearers [role="region"]').focus()
        pg_c.keyboard.press("ArrowRight")
        pg_c.wait_for_timeout(150)
        kb_right = pg_c.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-center-index'))")
        pg_c.keyboard.press("ArrowLeft")
        pg_c.wait_for_timeout(150)
        kb_left = pg_c.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-center-index'))")
        ctx_c.close()

        # Touch swipe + reduced motion
        ctx_t = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
        pg_t = ctx_t.new_page()
        settle_hero(pg_t)
        pg_t.evaluate("window.scrollTo({ top: document.querySelector('#office-bearers').getBoundingClientRect().top + window.scrollY - 78, behavior: 'instant' })")
        pg_t.wait_for_timeout(350)
        c_pre_sw = pg_t.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-center-index'))")
        pg_t.evaluate("""() => {
            const el = document.querySelector('#office-bearers [role="region"]');
            const t = (x, y) => new Touch({ identifier: 1, target: el, clientX: x, clientY: y });
            el.dispatchEvent(new TouchEvent('touchstart', { touches: [t(300, 400)], changedTouches: [t(300, 400)], bubbles: true }));
            el.dispatchEvent(new TouchEvent('touchend', { touches: [], changedTouches: [t(110, 405)], bubbles: true }));
        }""")
        pg_t.wait_for_timeout(150)
        c_post_sw = pg_t.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-center-index'))")
        pg_t.wait_for_timeout(3400)
        v_after_sw = pg_t.evaluate("Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-virtual-index'))")
        ctx_t.close()

        ctx_rm = br.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
        pg_rm = ctx_rm.new_page()
        settle_hero(pg_rm, URL)
        pg_rm.evaluate("window.scrollTo({ top: document.querySelector('#office-bearers').getBoundingClientRect().top + window.scrollY - 88, behavior: 'instant' })")
        pg_rm.wait_for_timeout(450)
        rm_state = pg_rm.evaluate("""() => ({
            directoryVisible: Boolean(document.querySelector('#office-bearers-directory')),
            directoryRecordCount: document.querySelectorAll('#office-bearers-directory button').length,
            isPausePressed: document.querySelector('button[aria-label*="office bearers carousel"]')?.getAttribute('aria-pressed'),
            vIdx0: document.querySelector('#office-bearers [data-hold-seconds]')?.getAttribute('data-virtual-index'),
        })""")
        pg_rm.wait_for_timeout(1800)
        rm_v1 = pg_rm.evaluate("document.querySelector('#office-bearers [data-hold-seconds]')?.getAttribute('data-virtual-index')")
        ctx_rm.close()

        br.close()

    carousel_out = {
        "recordCount": before_scroll["totalCards"],
        "badgeAndLabelUpdates": {
            "has47StudentLeadersBadge": before_scroll["badgeText"],
            "removed145_7sCycleLabel": before_scroll["oldCycleLabelRemoved"],
        },
        "viewportDeferral": {
            "beforeScroll": before_scroll,
            "afterScrollViewportActive": samples[0]["viewportActive"] if samples else None,
            "afterScrollTimelineInitialized": samples[0]["timelineInitialized"] if samples else None,
            "scrolledAwayState": off_away,
        },
        "measuredOpacityHierarchy": opacity_hierarchy,
        "measuredGeometry": {
            "maxCenterScaleAttr": max((s["centerScaleAttr"] or 0) for s in samples),
            "leftwardTravelPx": {"start": samples[0]["card0Left"] if samples else None, "moved": next((s["card0Left"] for s in samples if s["vIdx"] > 0.8), None)},
            "docHeightStableDuringAnimation": len({s["docHeight"] for s in samples}) == 1,
        },
        "measuredTiming": {
            "computedCycle1To2Sec": round(reach_2_t - reach_1_t, 2) if (reach_1_t and reach_2_t) else None,
            "configuredHoldSeconds": 1.8,
            "configuredTransitionSeconds": 1.3,
        },
        "hoverNoPause": {"vBeforeHover": c_now["vBefore"], "vAfter2_4sHover": hover_v_after, "advancedWhileHovered": (hover_v_after - c_now["vBefore"]) > 0.35},
        "manualPauseAndResume": {"frozenWhilePaused": abs(v_p1 - v_p0) < 0.001, "preservedAfterReenter": abs(v_p_reenter - v_p1) < 0.001, "resumedMoving": (v_res - v_p1) > 0.35},
        "wrapBoundary47To01": {"seekedIndex": idx47, "wrappedIndex": idx_wrap, "cleanWrap": idx47 == 46 and idx_wrap == 0},
        "keyboardNavigation": {"afterRight": kb_right, "afterLeft": kb_left},
        "touchSwipeMobile": {"before": c_pre_sw, "after": c_post_sw, "resumedVirtualIndex": v_after_sw, "autoResumed": v_after_sw > c_post_sw + 0.35},
        "reducedMotion": {**rm_state, "motionPaused": rm_state["vIdx0"] == rm_v1},
        "errors": errs_c,
    }

    before_diag = json.loads((BEFORE_DIR / "before_diag.json").read_text(encoding="utf-8"))
    nav_out["rootCause"] = {
        "before7a5cb9f": before_diag["desktopOverlapBefore"],
        "summary": "#floating-site-nav header used z-50 before <main>, while #office-bearers lacked an isolated stacking context and rendered center cards at zIndex=50 (plus vignettes at z-60) later in DOM order, causing cards to paint above nav links.",
        "fix": "Promoted #floating-site-nav to z-[100] (mobile drawer z-[110]), wrapped #office-bearers in `isolate z-10` + stage `isolate z-0`, bounded card zIndex <= 35 and vignettes to z-[40] locally.",
    }

    (REV / "17-responsive-validation.json").write_text(json.dumps(resp_out, indent=2), encoding="utf-8")
    (REV / "18-carousel-behavior-validation.json").write_text(json.dumps(carousel_out, indent=2), encoding="utf-8")
    (REV / "27-navigation-stacking-validation.json").write_text(json.dumps(nav_out, indent=2), encoding="utf-8")
    print("[Gate E1.1] Responsive, carousel behavior, and nav hit-testing complete.")


def stage_startup_and_gpu_regression():
    REV.mkdir(parents=True, exist_ok=True)
    c2_mobile = json.loads(Path(r"d:\Datronix-27\reviews\awakening\gate-c-2\07-mobile-startup-performance.json").read_text(encoding="utf-8"))
    e1_startup = json.loads(Path(r"d:\Datronix-27\reviews\homepage\gate-e1\13-cinematic-startup-regression.json").read_text(encoding="utf-8"))
    c2_desktop = json.loads(Path(r"d:\Datronix-27\reviews\awakening\gate-c-2\17-desktop-performance-regression.json").read_text(encoding="utf-8"))
    e1_perf = json.loads(Path(r"d:\Datronix-27\reviews\homepage\gate-e1\11-performance-regression.json").read_text(encoding="utf-8"))

    cinematic_reg = {"scenarios": {}, "comparisonVsBaselines": {}}
    perf_reg = {"artworkMetrics": {}, "backends": {}, "stability180s_scrollLifecycle": {}, "comparisonVsBaselines": {}}

    with sync_playwright() as pw:
        # Artwork DOM size check
        br_a = pw.chromium.launch(headless=True)
        pg_a = br_a.new_page(viewport={"width": 1440, "height": 900})
        pg_a.goto(URL + "?fallback=1", wait_until="domcontentloaded")
        pg_a.wait_for_timeout(500)
        perf_reg["artworkMetrics"] = pg_a.evaluate("""() => {
            const el = document.querySelector('[data-testid="intelligence-nexus-artwork"]');
            const svg = el ? el.querySelector('svg') : null;
            return {
                renderedHtmlBytes: el ? el.outerHTML.length : 0,
                svgPathCount: svg ? svg.querySelectorAll('path').length : 0,
                svgCircleCount: svg ? svg.querySelectorAll('circle').length : 0,
                usesWebGLOrCanvas: Boolean(el && el.querySelector('canvas')),
                usesSvgBlurFilter: Boolean(svg && svg.querySelector('feGaussianBlur')),
            };
        }""")
        br_a.close()

        # Mobile Startup Regression
        cinematic_reg["scenarios"]["chrome_mobile_cold"] = c2_verify.summarize_c2_probe(
            diag2.run_mobile_case(pw, "e11_chrome_mobile_cold", browser_kind="chrome", duration_s=11.5, url=URL)
        )
        cinematic_reg["scenarios"]["chrome_10mbps"] = c2_verify.summarize_c2_probe(
            diag2.run_mobile_case(pw, "e11_chrome_10mbps", browser_kind="chrome", duration_s=12.5, cdp_net={"down_bps": int(10 * 1e6 / 8), "up_bps": int(4 * 1e6 / 8), "latency": 60}, url=URL)
        )
        cinematic_reg["scenarios"]["chrome_2mbps"] = c2_verify.summarize_c2_probe(
            diag2.run_mobile_case(pw, "e11_chrome_2mbps", browser_kind="chrome", duration_s=10.5, cdp_net={"down_bps": int(2 * 1e6 / 8), "up_bps": int(1 * 1e6 / 8), "latency": 120}, url=URL)
        )
        cinematic_reg["scenarios"]["webkit_mobile_cold"] = c2_verify.summarize_c2_probe(
            diag2.run_mobile_case(pw, "e11_webkit_mobile_cold", browser_kind="webkit", duration_s=12.0, url=URL)
        )

        # Warm reload + Replay + Skip
        br_w = pw.chromium.launch(headless=False, executable_path=CHROME_EXE)
        ctx_w = br_w.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
        pg_w = ctx_w.new_page()
        pg_w.goto(URL, wait_until="domcontentloaded")
        pg_w.wait_for_timeout(9500)
        pg_w.reload(wait_until="domcontentloaded")
        pg_w.wait_for_timeout(1400)
        warm_aw = pg_w.evaluate("window.__DATRONIX_AWAKENING__")
        warm_imgs = pg_w.evaluate("document.querySelectorAll('#office-bearers img').length")
        pg_w.click('button[aria-label="Replay intro"]')
        pg_w.wait_for_timeout(900)
        rep_phase = pg_w.evaluate("window.__DATRONIX_AWAKENING__?.phase")
        pg_w.click('button[aria-label="Skip intro"]')
        pg_w.wait_for_timeout(400)
        skip_phase = pg_w.evaluate("window.__DATRONIX_AWAKENING__?.phase")
        br_w.close()
        cinematic_reg["scenarios"]["warm_reload_and_controls"] = {
            "warmAw": warm_aw,
            "warmPortraitImgsAtHero": warm_imgs,
            "replayPhaseAfter0_9s": rep_phase,
            "skipPhase": skip_phase,
        }

        for key in ["chrome_mobile_cold", "chrome_10mbps", "chrome_2mbps", "webkit_mobile_cold"]:
            cinematic_reg["scenarios"][key]["portraitRequestsDuringStartup"] = [
                r["url"] for r in cinematic_reg["scenarios"][key]["httpResponses"] if "office-bearers" in r["url"]
            ]

        cinematic_reg["comparisonVsBaselines"] = {
            "chrome_mobile_cold_firstFrameMs": {
                "e670f62": c2_mobile["after_chrome_cold"]["firstFrameMs"],
                "7a5cb9f": e1_startup["scenarios"]["chrome_mobile_cold"]["firstFrameMs"],
                "gateE1_1": cinematic_reg["scenarios"]["chrome_mobile_cold"]["firstFrameMs"],
            },
            "chrome_10mbps_firstFrameMs": {
                "e670f62": c2_mobile["net_10mbps"]["firstFrameMs"],
                "7a5cb9f": e1_startup["scenarios"]["chrome_10mbps"]["firstFrameMs"],
                "gateE1_1": cinematic_reg["scenarios"]["chrome_10mbps"]["firstFrameMs"],
            },
            "chrome_2mbps_firstFrameMs": {
                "e670f62": c2_mobile["net_2mbps_bypass"]["firstFrameMs"],
                "7a5cb9f": e1_startup["scenarios"]["chrome_2mbps"]["firstFrameMs"],
                "gateE1_1": cinematic_reg["scenarios"]["chrome_2mbps"]["firstFrameMs"],
            },
            "webkit_mobile_cold_firstFrameMs": {
                "e670f62": c2_mobile["after_webkit_cold"]["firstFrameMs"],
                "7a5cb9f": e1_startup["scenarios"]["webkit_mobile_cold"]["firstFrameMs"],
                "gateE1_1": cinematic_reg["scenarios"]["webkit_mobile_cold"]["firstFrameMs"],
            },
        }

        # Desktop Backends (Chrome Default, Edge Default, Intel D3D11, RTX 5050 Vulkan)
        for name, exe, args in [
            ("chrome_default", CHROME_EXE, []),
            ("edge_default", EDGE_EXE, []),
            ("chromium_intel_d3d11", None, D3D11_ARGS),
            ("chromium_nvidia_vulkan", None, VULKAN_ARGS),
        ]:
            res = diag1.run_probe(pw, name, URL, exe, args, duration_s=13.5)
            lt_post2s = [t for t in res["longTasks"] if t["tMs"] > 2200]
            perf_reg["backends"][name] = {
                "awFinal": res["awFinal"],
                "perfFinal": res["perfFinal"],
                "errors": res["errors"],
                "overall": res["overallStats"],
                "live8sPlus": res["live8sPlus"],
                "post2sLongTasksCount": len(lt_post2s),
            }

        # 180s Full Scroll-Lifecycle Stability Tests (Intel D3D11 + NVIDIA Vulkan)
        # Separately records:
        # - Hero active (8..60s)
        # - About + Office Bearers + Nav overlap region + active carousel (62..140s)
        # - Scroll away + re-enter carousel (142..180s)
        for stab_name, args in [
            ("intel_d3d11_180s", D3D11_ARGS),
            ("nvidia_vulkan_180s", VULKAN_ARGS),
        ]:
            br_s = pw.chromium.launch(headless=False, args=args)
            ctx_s = br_s.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
            ctx_s.add_init_script(diag1.INIT_JS)
            pg_s = ctx_s.new_page()
            errs_s = []
            pg_s.on("pageerror", lambda e: errs_s.append(str(e)))
            pg_s.on("console", lambda m: errs_s.append(m.text) if m.type == "error" else None)

            pg_s.goto(URL, wait_until="domcontentloaded")
            # 0..60s: Hero active (carousel must remain offscreen/inactive)
            pg_s.wait_for_timeout(60000)
            offscreen_snap = pg_s.evaluate("({viewportActive: document.querySelector('#office-bearers')?.getAttribute('data-viewport-active'), timelineInitialized: document.querySelector('#office-bearers')?.getAttribute('data-timeline-initialized')})")

            # 60..75s: About Datronix
            pg_s.evaluate("window.scrollTo({ top: document.querySelector('#about-datronix').getBoundingClientRect().top + window.scrollY - 88, behavior: 'smooth' })")
            pg_s.wait_for_timeout(15000)

            # 75..120s: Active Office Bearers Carousel
            pg_s.evaluate("window.scrollTo({ top: document.querySelector('#office-bearers').getBoundingClientRect().top + window.scrollY - 88, behavior: 'smooth' })")
            pg_s.wait_for_timeout(45000)

            # 120..140s: Scroll into Navigation Overlap Zone & verify active hit-test during 180s run
            pg_s.evaluate("""() => {
                const idx = Number(document.querySelector('#office-bearers [data-hold-seconds]').getAttribute('data-center-index') || '0');
                const c = document.querySelector(`#office-bearers article[data-card-index="${idx}"]`).getBoundingClientRect();
                const n = document.querySelector('#floating-site-nav nav').getBoundingClientRect();
                window.scrollTo({ top: window.scrollY + c.top - (n.top + n.height * 0.45), behavior: 'instant' });
            }""")
            pg_s.wait_for_timeout(20000)

            # 140..160s: Scroll away from carousel (back to Hero), then 160..180s: Re-enter carousel
            pg_s.evaluate("window.scrollTo({ top: 0, behavior: 'instant' })")
            pg_s.wait_for_timeout(20000)
            pg_s.evaluate("window.scrollTo({ top: document.querySelector('#office-bearers').getBoundingClientRect().top + window.scrollY - 88, behavior: 'instant' })")
            pg_s.wait_for_timeout(20000)

            probe_s = pg_s.evaluate("({rafs: window.__c1Probe.rafs, lt: window.__c1Probe.longTasks, aw: window.__DATRONIX_AWAKENING__, pf: window.__DATRONIX_PERF__})")
            br_s.close()

            rafs_s = probe_s["rafs"]
            perf_reg["stability180s_scrollLifecycle"][stab_name] = {
                "awFinal": probe_s["aw"],
                "perfFinal": probe_s["pf"],
                "offscreenCarouselDuringHero": offscreen_snap,
                "heroActive_8to59s": diag1.summarize_rafs(rafs_s, 8000, 59500),
                "aboutAndCarouselActive_62to140s": diag1.summarize_rafs(rafs_s, 62000, 140000),
                "reenterAndLate_142to180s": diag1.summarize_rafs(rafs_s, 142000, 180000),
                "post2sLongTasksCount": len([t for t in probe_s["lt"] if t["tMs"] > 2200]),
                "errors": errs_s,
            }
            print(f"[{stab_name}] hero={perf_reg['stability180s_scrollLifecycle'][stab_name]['heroActive_8to59s']['medianMs']}ms | carousel={perf_reg['stability180s_scrollLifecycle'][stab_name]['aboutAndCarouselActive_62to140s']['medianMs']}ms | post2sLT={perf_reg['stability180s_scrollLifecycle'][stab_name]['post2sLongTasksCount']}")

        perf_reg["comparisonVsBaselines"] = {
            "chrome_default_liveMedianMs": {"e670f62": c2_desktop["backends"]["chrome_default"]["live8sPlus"]["medianMs"], "7a5cb9f": e1_perf["backends"]["chrome_default"]["live8sPlus"]["medianMs"], "gateE1_1": perf_reg["backends"]["chrome_default"]["live8sPlus"]["medianMs"]},
            "edge_default_liveMedianMs": {"e670f62": c2_desktop["backends"]["edge_default"]["live8sPlus"]["medianMs"], "7a5cb9f": e1_perf["backends"]["edge_default"]["live8sPlus"]["medianMs"], "gateE1_1": perf_reg["backends"]["edge_default"]["live8sPlus"]["medianMs"]},
            "nvidia_vulkan_liveMedianMs": {"e670f62": c2_desktop["backends"]["chromium_vulkan"]["live8sPlus"]["medianMs"], "7a5cb9f": e1_perf["backends"]["chromium_nvidia_vulkan"]["live8sPlus"]["medianMs"], "gateE1_1": perf_reg["backends"]["chromium_nvidia_vulkan"]["live8sPlus"]["medianMs"]},
            "intel_d3d11_180s_heroMedianMs": {"e670f62_180s": c2_desktop["stability180s"]["intel_d3d11_180s"]["live8sPlus"]["medianMs"], "gateE1_1_hero": perf_reg["stability180s_scrollLifecycle"]["intel_d3d11_180s"]["heroActive_8to59s"]["medianMs"]},
        }

    (REV / "19-cinematic-startup-regression.json").write_text(json.dumps(cinematic_reg, indent=2), encoding="utf-8")
    (REV / "20-performance-regression.json").write_text(json.dumps(perf_reg, indent=2), encoding="utf-8")
    print("[Gate E1.1] Startup & 180s desktop GPU stability regressions complete.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["visual-nav", "responsive-carousel-nav", "startup-perf", "all"], default="all")
    args = ap.parse_args()
    if args.stage in ("visual-nav", "all"):
        stage_visual_and_nav()
    if args.stage in ("responsive-carousel-nav", "all"):
        stage_responsive_carousel_and_nav()
    if args.stage in ("startup-perf", "all"):
        stage_startup_and_gpu_regression()
