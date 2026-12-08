"""
DATRONIX '27 — Gate E1.1 Before-State (7a5cb9f) Capture & Root-Cause Verification
"""

import json
from pathlib import Path
from playwright.sync_api import sync_playwright

REV = Path(r"d:\Datronix-27\reviews\homepage\gate-e1-1")
WORK = Path(r"d:\Datronix-27\cinematic\.renders\homepage\gate-e1-1\before")
URL = "http://127.0.0.1:3006/?fallback=1"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def main():
    REV.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)

    diag = {}
    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=False, executable_path=CHROME_EXE)

        # 1. Desktop 1920x1080 Before States + Nav Overlap Reproduction
        ctx = br.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        pg = ctx.new_page()
        pg.goto(URL, wait_until="networkidle")
        pg.wait_for_timeout(1200)

        # About desktop before
        pg.evaluate("""() => {
            const top = document.querySelector('#about-datronix').getBoundingClientRect().top + window.scrollY;
            window.scrollTo({ top: Math.max(0, top - 88), behavior: 'instant' });
        }""")
        pg.wait_for_timeout(900)
        pg.screenshot(path=str(WORK / "before_about_desktop.png"))
        art_box = pg.locator("#about-datronix svg").first.bounding_box()
        if art_box:
            pg.screenshot(path=str(WORK / "before_artwork.png"), clip=art_box)

        # Office bearers desktop before
        pg.evaluate("""() => {
            const top = document.querySelector('#office-bearers').getBoundingClientRect().top + window.scrollY;
            window.scrollTo({ top: Math.max(0, top - 88), behavior: 'instant' });
        }""")
        pg.wait_for_timeout(1400)
        pg.screenshot(path=str(WORK / "before_ob_desktop.png"))

        # Pause carousel briefly at center highlight and scroll until top of centered card overlaps floating nav
        pg.click('button[aria-label="Pause office bearers carousel"]')
        pg.wait_for_timeout(200)
        overlap_info = pg.evaluate("""() => {
            const track = document.querySelector('#office-bearers [data-hold-seconds]');
            const idx = Number(track.getAttribute('data-center-index') || '0');
            const card = document.querySelector(`#office-bearers article[data-card-index="${idx}"]`);
            const nav = document.querySelector('#floating-site-nav nav');
            const cRect = card.getBoundingClientRect();
            const nRect = nav.getBoundingClientRect();
            const targetScroll = window.scrollY + cRect.top - (nRect.top + nRect.height * 0.45);
            window.scrollTo({ top: targetScroll, behavior: 'instant' });
            return { idx, targetScroll };
        }""")
        pg.wait_for_timeout(350)
        hit_before = pg.evaluate("""() => {
            const nav = document.querySelector('#floating-site-nav nav');
            const links = Array.from(document.querySelectorAll('#floating-site-nav nav a, #floating-site-nav nav button'));
            const track = document.querySelector('#office-bearers [data-hold-seconds]');
            const idx = Number(track.getAttribute('data-center-index') || '0');
            const card = document.querySelector(`#office-bearers article[data-card-index="${idx}"]`);
            const csNav = getComputedStyle(document.querySelector('#floating-site-nav'));
            const csSec = getComputedStyle(document.querySelector('#office-bearers'));
            const csCard = getComputedStyle(card);
            const nRect = nav.getBoundingClientRect();
            const cx = nRect.left + nRect.width / 2;
            const cy = nRect.top + nRect.height / 2;
            const hitEl = document.elementFromPoint(cx, cy);
            const sampleHits = links.map(el => {
                const r = el.getBoundingClientRect();
                if (r.width === 0 || r.height === 0) return null;
                const h = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
                return {
                    text: el.textContent.trim(),
                    hitInsideNav: nav.contains(h),
                    hitTag: h ? h.tagName : null,
                    hitClass: h ? String(h.className).slice(0, 60) : null,
                };
            }).filter(Boolean);
            return {
                navHeaderZIndex: csNav.zIndex,
                obSectionZIndex: csSec.zIndex,
                obSectionIsolation: csSec.isolation,
                cardZIndex: csCard.zIndex,
                centerPointHitInsideNav: nav.contains(hitEl),
                centerPointHitTag: hitEl ? hitEl.tagName : null,
                centerPointHitInsideObCard: Boolean(card && card.contains(hitEl)),
                linkHits: sampleHits,
                cardRectTop: Math.round(card.getBoundingClientRect().top),
                navRectBottom: Math.round(nRect.bottom),
            };
        }""")
        pg.screenshot(path=str(REV / "24-navigation-overlap-before.png"))
        diag["desktopOverlapBefore"] = {**overlap_info, **hit_before}
        ctx.close()

        # 2. Mobile 390x844 Before States + Repeated Hero Investigation
        ctx_m = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
        pg_m = ctx_m.new_page()
        pg_m.goto(URL, wait_until="networkidle")
        pg_m.wait_for_timeout(1200)

        pg_m.evaluate("""() => {
            const top = document.querySelector('#about-datronix').getBoundingClientRect().top + window.scrollY;
            window.scrollTo({ top: Math.max(0, top - 78), behavior: 'instant' });
        }""")
        pg_m.wait_for_timeout(900)
        pg_m.screenshot(path=str(WORK / "before_about_mobile.png"))

        pg_m.evaluate("""() => {
            const top = document.querySelector('#office-bearers').getBoundingClientRect().top + window.scrollY;
            window.scrollTo({ top: Math.max(0, top - 78), behavior: 'instant' });
        }""")
        pg_m.wait_for_timeout(1400)
        pg_m.screenshot(path=str(WORK / "before_ob_mobile.png"))

        mobile_dom_audit = pg_m.evaluate("""() => {
            const heroes = document.querySelectorAll('#the-core');
            const canvases = document.querySelectorAll('canvas');
            const sections = Array.from(document.querySelectorAll('main section, footer')).map(el => ({
                tag: el.tagName,
                id: el.id || null,
                topDoc: Math.round(el.getBoundingClientRect().top + window.scrollY),
                bottomDoc: Math.round(el.getBoundingClientRect().bottom + window.scrollY),
                height: Math.round(el.getBoundingClientRect().height),
            }));
            const footer = document.querySelector('footer');
            return {
                heroCount: heroes.length,
                canvasCount: canvases.length,
                scrollHeight: document.documentElement.scrollHeight,
                footerBottomDoc: footer ? Math.round(footer.getBoundingClientRect().bottom + window.scrollY) : null,
                sections,
            };
        }""")

        # Capture footer viewport cleanly when scrolled to actual bottom
        pg_m.evaluate("window.scrollTo({ top: document.documentElement.scrollHeight - window.innerHeight, behavior: 'instant' })")
        pg_m.wait_for_timeout(400)
        pg_m.screenshot(path=str(WORK / "before_mobile_real_bottom.png"))
        footer_vis = pg_m.evaluate("""() => {
            const footer = document.querySelector('footer');
            const hero = document.querySelector('#the-core');
            const fr = footer.getBoundingClientRect();
            const hr = hero.getBoundingClientRect();
            return {
                scrollYAtBottom: window.scrollY,
                footerRectTop: Math.round(fr.top),
                footerRectBottom: Math.round(fr.bottom),
                heroRectTop: Math.round(hr.top),
                heroRectBottom: Math.round(hr.bottom),
            };
        }""")
        diag["mobileDomInvestigation"] = {**mobile_dom_audit, "atRealBottom": footer_vis}
        ctx_m.close()
        br.close()

    (WORK / "before_diag.json").write_text(json.dumps(diag, indent=2), encoding="utf-8")
    print(json.dumps(diag, indent=2))


if __name__ == "__main__":
    main()
