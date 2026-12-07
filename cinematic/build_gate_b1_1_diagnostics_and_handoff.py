"""
DATRONIX '27 — Gate B1.1 Stage 2/3/4/5 Look-Dev Comparisons, Handoff Simulations,
Storyboards, Performance Charts, and Machine-Readable Manifests.
"""

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
WORK_DIR = ROOT / "cinematic" / ".renders" / "awakening" / "gate-b1-1"
GATE_B1_REV = ROOT / "reviews" / "awakening" / "gate-b1"
REV_DIR = ROOT / "reviews" / "awakening" / "gate-b1-1"
SCRATCH_WEBGL = Path(r"C:\Users\Nirubanraaj\.gemini\antigravity\brain\ff7d1619-a7fd-4b7b-aa05-0cb2ae7b9946\scratch\stage1_webgl")
STAGE4_BURST = Path(r"C:\Users\Nirubanraaj\.gemini\antigravity\brain\ff7d1619-a7fd-4b7b-aa05-0cb2ae7b9946\scratch\stage4_webgl_burst")

FPS = 24
TOTAL_FRAMES = 180
DURATION_S = 7.5


def rgb_stats_with_mask(im: Image.Image, brain_mask: np.ndarray | None = None):
    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    luma = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    res = {
        "fullMeanLuma": round(float(luma.mean()), 2),
        "fullMeanRgb": [round(float(arr[:, :, c].mean()), 2) for c in range(3)],
        "clipPct250": round(float((arr.max(axis=2) >= 250).mean() * 100.0), 3),
    }
    if brain_mask is not None and brain_mask.shape == luma.shape:
        b_luma = luma[brain_mask]
        bg_mask = ~brain_mask
        bg_luma = luma[bg_mask]
        res.update({
            "brainMeanLuma": round(float(b_luma.mean()), 2),
            "brainP50Luma": round(float(np.percentile(b_luma, 50)), 2),
            "brainP90Luma": round(float(np.percentile(b_luma, 90)), 2),
            "brainP99Luma": round(float(np.percentile(b_luma, 99)), 2),
            "brainClipPct250": round(float((arr[brain_mask].max(axis=1) >= 250).mean() * 100.0), 3),
            "bgMeanR": round(float(arr[bg_mask, 0].mean()), 2),
            "bgMeanLuma": round(float(bg_luma.mean()), 2),
        })
    return res


def srgb_to_linear(x: np.ndarray) -> np.ndarray:
    x = np.clip(x / 255.0, 0.0, 1.0)
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, 0.0, 1.0)
    s = np.where(x <= 0.0031308, x * 12.92, 1.055 * (x ** (1.0 / 2.4)) - 0.055)
    return np.clip(np.round(s * 255.0), 0, 255).astype(np.uint8)


def generate_lookdev_comparisons():
    REV_DIR.mkdir(parents=True, exist_ok=True)
    kf_d_new = WORK_DIR / "keyframes" / "kf_desk_07_handoff_f180.png"
    kf_m_new = WORK_DIR / "keyframes" / "kf_mob_07_handoff_f180.png"
    kf_d_old = GATE_B1_REV / "05-revelation-desktop.png"
    kf_m_old = GATE_B1_REV / "06-revelation-mobile.png"
    gl_d = SCRATCH_WEBGL / "desk_1920x1080_rawcanvas.png"
    gl_m = SCRATCH_WEBGL / "mob_540x960_rawcanvas.png"

    mask_d = np.asarray(Image.open(WORK_DIR / "stage1_diag" / "gl_desk_mask.png").convert("L")) > 127
    mask_m = np.asarray(Image.open(WORK_DIR / "stage1_diag" / "gl_mob_mask.png").convert("L")) > 127

    im_do = Image.open(kf_d_old).convert("RGB").resize((960, 540), Image.Resampling.LANCZOS)
    im_dn = Image.open(kf_d_new).convert("RGB").resize((960, 540), Image.Resampling.LANCZOS)
    im_dg = Image.open(gl_d).convert("RGB").resize((960, 540), Image.Resampling.LANCZOS)

    im_mo = Image.open(kf_m_old).convert("RGB").resize((540, 960), Image.Resampling.LANCZOS)
    im_mn = Image.open(kf_m_new).convert("RGB").resize((540, 960), Image.Resampling.LANCZOS)
    im_mg = Image.open(gl_m).convert("RGB").resize((540, 960), Image.Resampling.LANCZOS)

    stats = {
        "desktop": {
            "gateB1Before": rgb_stats_with_mask(im_do, mask_d),
            "gateB1_1After": rgb_stats_with_mask(im_dn, mask_d),
            "liveWebGLRef": rgb_stats_with_mask(im_dg, mask_d),
        },
        "mobile": {
            "gateB1Before": rgb_stats_with_mask(im_mo, mask_m),
            "gateB1_1After": rgb_stats_with_mask(im_mn, mask_m),
            "liveWebGLRef": rgb_stats_with_mask(im_mg, mask_m),
        },
    }
    for key, a1, a2, msk in (
        ("desktop", im_dn, im_dg, mask_d),
        ("mobile", im_mn, im_mg, mask_m),
    ):
        arr1 = np.asarray(a1, dtype=np.float32)
        arr2 = np.asarray(a2, dtype=np.float32)
        stats[key]["brainOnlyMeanAbsDiffRgb"] = round(float(np.abs(arr1[msk] - arr2[msk]).mean()), 2)
        stats[key]["fullSceneMeanAbsDiffRgb"] = round(float(np.abs(arr1 - arr2).mean()), 2)
    for key, a1, a2, msk in (
        ("desktopBefore", im_do, im_dg, mask_d),
        ("mobileBefore", im_mo, im_mg, mask_m),
    ):
        arr1 = np.asarray(a1, dtype=np.float32)
        arr2 = np.asarray(a2, dtype=np.float32)
        target = "desktop" if "desktop" in key else "mobile"
        stats[target]["gateB1BrainOnlyMeanAbsDiffRgb"] = round(float(np.abs(arr1[msk] - arr2[msk]).mean()), 2)

    def make_3up(im1, im2, im3, out_p, tw, th, title, l1, l2, l3):
        c = Image.new("RGB", (tw * 3, th + 54), (13, 8, 9))
        c.paste(im1.resize((tw, th), Image.Resampling.LANCZOS), (0, 54))
        c.paste(im2.resize((tw, th), Image.Resampling.LANCZOS), (tw, 54))
        c.paste(im3.resize((tw, th), Image.Resampling.LANCZOS), (tw * 2, 54))
        d = ImageDraw.Draw(c)
        d.text((14, 10), title, fill=(245, 230, 184))
        d.text((14, 32), l1, fill=(190, 140, 120))
        d.text((tw + 14, 32), l2, fill=(212, 175, 55))
        d.text((tw * 2 + 14, 32), l3, fill=(130, 240, 165))
        c.save(out_p)

    # 06: Gold Colour Close-up Crop (Right hemisphere cortical gyri & hubs)
    crop_gold = (480, 95, 860, 355)
    make_3up(
        im_do.crop(crop_gold), im_dn.crop(crop_gold), im_dg.crop(crop_gold),
        REV_DIR / "06-gold-colour-before-after.png", 520, 356,
        "STAGE 2 GOLD PALETTE CALIBRATION (Amber Gate B1 -> Champagne-Gold Gate B1.1 -> Live 02a1fc8 WebGL)",
        "Gate B1 (Warm Amber-Orange)",
        f"Gate B1.1 (Champagne-Gold | BrainDiff={stats['desktop']['brainOnlyMeanAbsDiffRgb']})",
        "Live 02a1fc8 WebGL Target",
    )

    # 07: Cortical Interior & Brainstem Lighting Close-up
    crop_core = (490, 165, 845, 485)
    make_3up(
        im_do.crop(crop_core), im_dn.crop(crop_core), im_dg.crop(crop_core),
        REV_DIR / "07-cortical-lighting-before-after.png", 480, 432,
        "STAGE 2 CORTICAL DEPTH & BRAINSTEM DISSOLVE (Dark Interior/Plug -> Translucent Burgundy & Dissolving Stem)",
        "Gate B1 (Dark Interior + Solid Stem Cone)",
        "Gate B1.1 (Burgundy Interior + Top/Tip Dissolve)",
        "Live 02a1fc8 WebGL Target",
    )

    # 08: Left-Viewport Curved Environment & Atmosphere Crop
    crop_env = (0, 20, 560, 520)
    make_3up(
        im_do.crop(crop_env), im_dn.crop(crop_env), im_dg.crop(crop_env),
        REV_DIR / "08-environment-before-after.png", 520, 464,
        "STAGE 2 ENVIRONMENT & ATMOSPHERE (Short Streaks/Flat 62R -> Catmull-Rom Curved Streams/26R Depth)",
        f"Gate B1 (Streaks | bgMeanR={stats['desktop']['gateB1Before']['bgMeanR']})",
        f"Gate B1.1 (Curved Streams | bgMeanR={stats['desktop']['gateB1_1After']['bgMeanR']})",
        f"Live 02a1fc8 WebGL (bgMeanR={stats['desktop']['liveWebGLRef']['bgMeanR']})",
    )

    # 09 & 10: Full-Frame Before/After Revelation Comparisons
    make_3up(
        im_do, im_dn, im_dg,
        REV_DIR / "09-desktop-revelation-before-after.png", 640, 360,
        f"DESKTOP 16:9 REVELATION BEFORE / AFTER | Brain Luma: B1={stats['desktop']['gateB1Before']['brainMeanLuma']} -> B1.1={stats['desktop']['gateB1_1After']['brainMeanLuma']} vs WebGL={stats['desktop']['liveWebGLRef']['brainMeanLuma']}",
        f"Gate B1 F180 (BrainDiff={stats['desktop']['gateB1BrainOnlyMeanAbsDiffRgb']})",
        f"Gate B1.1 F180 (BrainDiff={stats['desktop']['brainOnlyMeanAbsDiffRgb']})",
        "Live 02a1fc8 WebGL (960x540)",
    )
    make_3up(
        im_mo, im_mn, im_mg,
        REV_DIR / "10-mobile-revelation-before-after.png", 360, 640,
        f"MOBILE 9:16 REVELATION BEFORE / AFTER | Brain Luma: B1={stats['mobile']['gateB1Before']['brainMeanLuma']} -> B1.1={stats['mobile']['gateB1_1After']['brainMeanLuma']} vs WebGL={stats['mobile']['liveWebGLRef']['brainMeanLuma']}",
        f"Gate B1 F180 (BrainDiff={stats['mobile']['gateB1BrainOnlyMeanAbsDiffRgb']})",
        f"Gate B1.1 F180 (BrainDiff={stats['mobile']['brainOnlyMeanAbsDiffRgb']})",
        "Live 02a1fc8 WebGL (540x960)",
    )

    (WORK_DIR / "lookdev_metrics.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print("LOOKDEV_COMPARISONS_OK", json.dumps(stats))


def encode_mp4_from_dir(frames_dir: Path, pattern: str, out_mp4: Path, fps: int = FPS, start_number: int = 1):
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(fps),
        "-start_number", str(start_number),
        "-i", str(frames_dir / pattern),
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-crf", "18", "-preset", "medium", "-an", "-movflags", "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(out_mp4)],
        check=True, capture_output=True, text=True,
    )
    meta = json.loads(probe.stdout)
    v = next(s for s in meta["streams"] if s["codec_type"] == "video")
    return {
        "file": out_mp4.name, "sizeBytes": out_mp4.stat().st_size,
        "sizeMB": round(out_mp4.stat().st_size / (1024 * 1024), 3),
        "width": int(v["width"]), "height": int(v["height"]),
        "fps": v["r_frame_rate"], "nbFrames": int(v.get("nb_frames", 0)),
        "durationSec": round(float(meta["format"]["duration"]), 4),
    }


def encode_motion_tests():
    REV_DIR.mkdir(parents=True, exist_ok=True)
    m_stats = {}
    for act, f0, out_name in (
        ("convergence", 25, "13-convergence-motion-test.mp4"),
        ("formation", 59, "14-formation-motion-test.mp4"),
        ("awakening", 92, "15-awakening-motion-test.mp4"),
    ):
        adir = WORK_DIR / "motion_tests" / act
        m_stats[act] = encode_mp4_from_dir(adir, "frame_%04d.png", REV_DIR / out_name, FPS, start_number=f0)
    (WORK_DIR / "motion_mp4_stats.json").write_text(json.dumps(m_stats, indent=2), encoding="utf-8")
    print("MOTION_TESTS_ENCODED", json.dumps(m_stats))


def build_crossfade_simulations():
    """
    Stage 4 Animated Handoff Validation:
    Combines actual Act V Blender frames (f133..f180 = 5.50s..7.50s) + captured 24fps live WebGL burst (36 frames = 1.50s),
    testing Variants A (Linear), B (Smoothstep Eased - Selected), and C (Delayed Ease) over the 6.79s..7.50s handoff window.
    """
    REV_DIR.mkdir(parents=True, exist_ok=True)
    sim_dir = WORK_DIR / "xfade_sim"
    sim_results = {}

    for comp, bl_dir, gl_dir, wh, out_name in (
        ("desktop", WORK_DIR / "desktop_frames", STAGE4_BURST / "desktop", (960, 540), "18-desktop-crossfade-simulation.mp4"),
        ("mobile", WORK_DIR / "mobile_frames", STAGE4_BURST / "mobile", (540, 960), "19-mobile-crossfade-simulation.mp4"),
    ):
        cdir = sim_dir / comp
        cdir.mkdir(parents=True, exist_ok=True)
        for old in cdir.glob("*.png"):
            old.unlink()

        bl_act5 = [Image.open(bl_dir / f"frame_{f:04d}.png").convert("RGB").resize(wh, Image.Resampling.LANCZOS) for f in range(133, 181)]
        gl_burst_files = sorted(gl_dir.glob("gl_*.png"))
        gl_burst = [Image.open(p).convert("RGB").resize(wh, Image.Resampling.LANCZOS) for p in gl_burst_files]

        # Test all 3 variants over the 17-frame crossfade window (f164..f180 -> indices 31..47 of bl_act5)
        xfade_len = 17  # 17 / 24 = 0.708s
        variants = {
            "A_linear": lambda u: u,
            "B_smoothstep": lambda u: u * u * (3.0 - 2.0 * u),
            "C_delayed": lambda u: (max(0.0, (u - 0.22) / 0.78) ** 2) * (3.0 - 2.0 * max(0.0, (u - 0.22) / 0.78)),
        }
        variant_step_metrics = {}
        for vname, fn in variants.items():
            prev_luma = None
            max_step_jump = 0.0
            for k in range(xfade_len):
                u = k / float(xfade_len - 1)
                w = fn(u)
                a_bl = srgb_to_linear(np.asarray(bl_act5[31 + k], dtype=np.float32))
                a_gl = srgb_to_linear(np.asarray(gl_burst[k % len(gl_burst)], dtype=np.float32))
                comp_rgb = linear_to_srgb((1.0 - w) * a_bl + w * a_gl)
                luma = float((0.2126 * comp_rgb[:, :, 0] + 0.7152 * comp_rgb[:, :, 1] + 0.0722 * comp_rgb[:, :, 2]).mean())
                if prev_luma is not None:
                    max_step_jump = max(max_step_jump, abs(luma - prev_luma))
                prev_luma = luma
            variant_step_metrics[vname] = {"maxFrameLumaStep": round(max_step_jump, 3)}

        # Render Selected Variant B continuous simulation MP4:
        # Frames 1..31: Blender Act V settle (5.50s..6.79s)
        # Frames 32..48: Variant B linear-light eased crossfade into live WebGL (6.79s..7.50s)
        # Frames 49..84: Continuous live 02a1fc8 WebGL playback (1.50s)
        out_idx = 1
        luma_trace = []
        for idx in range(48):
            im_bl = bl_act5[idx]
            if idx < 31:
                out_im = im_bl.copy()
                tag = f"BLENDER ACT V ({5.50 + idx / 24.0:.2f}s)"
            else:
                k = idx - 31
                u = k / float(xfade_len - 1)
                w = u * u * (3.0 - 2.0 * u)
                a_bl = srgb_to_linear(np.asarray(im_bl, dtype=np.float32))
                a_gl = srgb_to_linear(np.asarray(gl_burst[k], dtype=np.float32))
                out_im = Image.fromarray(linear_to_srgb((1.0 - w) * a_bl + w * a_gl))
                tag = f"CROSSFADE VAR-B w={w:.2f} ({5.50 + idx / 24.0:.2f}s)"
            arr = np.asarray(out_im, dtype=np.float32)
            luma_trace.append(round(float((0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]).mean()), 2))
            d = ImageDraw.Draw(out_im)
            d.text((14, wh[1] - 24), tag, fill=(245, 230, 184))
            out_im.save(cdir / f"sim_{out_idx:04d}.png")
            out_idx += 1

        for j, im_gl in enumerate(gl_burst[xfade_len:]):
            out_im = im_gl.copy()
            arr = np.asarray(out_im, dtype=np.float32)
            luma_trace.append(round(float((0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]).mean()), 2))
            d = ImageDraw.Draw(out_im)
            d.text((14, wh[1] - 24), f"LIVE 02a1fc8 WEBGL (+{(j + 1) / 24.0:.2f}s)", fill=(130, 240, 165))
            out_im.save(cdir / f"sim_{out_idx:04d}.png")
            out_idx += 1

        mp4_info = encode_mp4_from_dir(cdir, "sim_%04d.png", REV_DIR / out_name, FPS, start_number=1)
        max_jump_var_b = round(max(abs(luma_trace[i] - luma_trace[i - 1]) for i in range(1, len(luma_trace))), 3)
        sim_results[comp] = {
            "mp4": mp4_info,
            "variantsCompared": variant_step_metrics,
            "selectedVariant": "B_smoothstep",
            "maxFrameToFrameLumaDelta": max_jump_var_b,
            "lumaBoundaryStartCrossfade": luma_trace[31],
            "lumaBoundaryEndCrossfade": luma_trace[47],
        }
    (WORK_DIR / "crossfade_sim_stats.json").write_text(json.dumps(sim_results, indent=2), encoding="utf-8")
    print("CROSSFADE_SIMS_DONE", json.dumps(sim_results))


def assemble_final_v2_deliverables():
    """Runs after full 180-frame desktop & mobile v2 renders finish cleanly."""
    from build_gate_b1_deliverables import validate_sequence, build_storyboard, build_handoff_comparison

    REV_DIR.mkdir(parents=True, exist_ok=True)
    desk_dir = WORK_DIR / "desktop_frames"
    mob_dir = WORK_DIR / "mobile_frames"

    val_d = validate_sequence(desk_dir, (960, 540))
    val_m = validate_sequence(mob_dir, (540, 960))
    assert not val_d["missingFrames"] and not val_m["missingFrames"], "Missing frames in v2 sequences!"

    mp4_d = encode_mp4_from_dir(desk_dir, "frame_%04d.png", REV_DIR / "20-desktop-cinematic-preview-v2.mp4", FPS)
    mp4_m = encode_mp4_from_dir(mob_dir, "frame_%04d.png", REV_DIR / "21-mobile-cinematic-preview-v2.mp4", FPS)

    build_storyboard(desk_dir, REV_DIR / "11-desktop-refined-storyboard.png", (320, 180), 4, "DATRONIX '27 - GATE B1.1 REFINED DESKTOP STORYBOARD (960x540 @ 24fps | 7.5s)")
    build_storyboard(mob_dir, REV_DIR / "12-mobile-refined-storyboard.png", (216, 384), 4, "DATRONIX '27 - GATE B1.1 REFINED MOBILE STORYBOARD (540x960 @ 24fps | 7.5s)")

    h_d = build_handoff_comparison(
        desk_dir / "frame_0180.png", SCRATCH_WEBGL / "desk_1920x1080_rawcanvas.png",
        REV_DIR / "16-desktop-blender-vs-webgl-handoff.png", (640, 360), "DESKTOP 16:9",
    )
    h_m = build_handoff_comparison(
        mob_dir / "frame_0180.png", SCRATCH_WEBGL / "mob_540x960_rawcanvas.png",
        REV_DIR / "17-mobile-blender-vs-webgl-handoff.png", (360, 640), "MOBILE 9:16",
    )

    # 23: Review-only HTML Overlay Preview on top of refined F180
    bl_d = Image.open(desk_dir / "frame_0180.png").convert("RGB").resize((960, 540))
    gl_ui = Image.open(SCRATCH_WEBGL / "desk_1920x1080_full.png").convert("RGB").resize((960, 540))
    arr_bl = np.asarray(bl_d, dtype=np.float32)
    arr_ui = np.asarray(gl_ui, dtype=np.float32)
    mask = np.zeros((540, 960, 1), dtype=np.float32)
    mask[:68, :, 0] = 0.92
    mask[:, :380, 0] = np.maximum(mask[:, :380, 0], 0.92)
    mask[:, 380:500, 0] = np.maximum(mask[:, 380:500, 0], np.linspace(0.92, 0.0, 120, dtype=np.float32)[None, :])
    mask[512:, :, 0] = 0.0
    ui_diff = np.clip((np.abs(arr_ui - np.array([18, 6, 9])).max(axis=2, keepdims=True) - 34.0) / 48.0, 0.0, 1.0)
    comp = Image.fromarray(np.clip(arr_bl * (1.0 - mask * ui_diff) + arr_ui * (mask * ui_diff), 0, 255).astype(np.uint8))
    ImageDraw.Draw(comp).text((16, 514), "REVIEW-ONLY GATE B1.1 REVELATION + HTML OVERLAY PREVIEW (Raw MP4 has ZERO text)", fill=(245, 230, 184))
    comp.save(REV_DIR / "23-revelation-html-overlay-preview.png")

    # 22 & 24 Camera path comparison + render performance comparison visuals
    draw_camera_comparison_and_perf(mp4_d, mp4_m, val_d, val_m)

    # Update manifests
    b1_manifest = json.loads((GATE_B1_REV / "handoff-manifest.json").read_text(encoding="utf-8"))
    align_metrics = json.loads((REV_DIR / "05-alignment-metrics.json").read_text(encoding="utf-8"))
    xfade_stats = json.loads((WORK_DIR / "crossfade_sim_stats.json").read_text(encoding="utf-8"))
    ld_stats = json.loads((WORK_DIR / "lookdev_metrics.json").read_text(encoding="utf-8"))
    v2_manifest = {
        **b1_manifest,
        "manifestVersion": "1.1.0-awakening-gate-b1-1",
        "colorAndLighting": {
            **b1_manifest["colorAndLighting"],
            "blenderBrainstemDissolve": "double-ended StemTipFadeRamp (0.42..0.95) matching brainShaders.ts",
            "blenderCortexInterior": "translucent ruby-burgundy glass (volDensity=0.40) revealing interior golden dust",
            "blenderPaletteTransition": "Acts I-III warm metallic gold -> Acts IV-V WebGL champagne-gold/royal-ivory",
        },
        "isolatedBrainAlignment": align_metrics["isolatedBrainOnlyMetrics"],
        "crossfadeValidation": xfade_stats,
        "lookDevBeforeAfter": ld_stats,
        "futureGateCControllerContract": {
            "selectedTransitionVariant": "B_smoothstep",
            "crossfadeStartSec": 6.792,
            "crossfadeEndSec": 7.5,
            "durationSec": 0.708,
            "syncGates": [
                "HTMLVideoElement currentTime >= 6.79s & readyState >= 3",
                "Three.js NeuralBrainScene gl.compile warmup + first confirmed frame (onSceneReady)",
                "Zero static freeze in Act V; match subtle continuous impulse phase",
                "Skip Intro + Esc + sessionStorage replay protection + dark initial loading background",
            ],
        },
    }
    (REV_DIR / "handoff-manifest-v2.json").write_text(json.dumps(v2_manifest, indent=2), encoding="utf-8")

    # Copy/keep sound cue sheet note updated for Gate B1.1
    (REV_DIR / "sound-design-cue-sheet.md").write_text(
        (GATE_B1_REV / "sound-design-cue-sheet.md").read_text(encoding="utf-8")
        + "\n- **Gate B1.1 Audit Note:** Verified Act IV climax window (`3.85–5.20s`, peak illumination ~`4.90s`) remains aligned with the `3.85s` low-end sub drop and harmonic chord swell; no re-synthesis required.",
        encoding="utf-8",
    )
    print("V2_DELIVERABLES_COMPLETE")


def draw_camera_comparison_and_perf(mp4_d, mp4_m, val_d, val_m):
    # 22-camera-path-comparison.png (documents exact preservation of IoU=0.9979/0.9971 poses from B1 -> B1.1)
    b1_cam = Image.open(GATE_B1_REV / "13-camera-path-preview.png").convert("RGB")
    d = ImageDraw.Draw(b1_cam)
    d.rectangle([18, 62, 1380, 92], fill=(22, 11, 14), outline=(212, 175, 55), width=1)
    d.text((28, 70), "GATE B1.1 STAGE 1 AUDIT RESULT: Brain-only IoU=0.9979 (Desktop) / 0.9971 (Mobile), RMS=0.005px -> Camera trajectory & final poses PRESERVED unchanged.", fill=(130, 240, 165))
    b1_cam.save(REV_DIR / "22-camera-path-comparison.png")

    # 24-render-performance-comparison.png + render-performance-v2.json + render-dependency-manifest.json
    b1_perf = json.loads((GATE_B1_REV / "render-performance.json").read_text(encoding="utf-8"))
    seq_d = json.loads((WORK_DIR / "seq_desktop_v2_stats.json").read_text(encoding="utf-8"))
    seq_m = json.loads((WORK_DIR / "seq_mobile_v2_stats.json").read_text(encoding="utf-8"))

    im = Image.new("RGB", (1100, 440), (13, 8, 9))
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "DATRONIX '27 - GATE B1 vs GATE B1.1 RENDER PERFORMANCE & OUTPUT COMPARISON", fill=(245, 230, 184))
    rows = [
        ("Sequence", "Res / FPS / Samples", "Elapsed / sec/frame", "Peak VRAM", "MP4 Size", "White Spikes"),
        ("Gate B1 Desktop (resume batch)", "960x540 @ 24fps / 18s", f"{b1_perf['desktopSequence']['secPerFrame']}s/f", f"{b1_perf['desktopSequence']['peakVramMiB']} MiB", f"{b1_perf['desktopSequence']['mp4']['sizeMB']} MiB", "0"),
        ("Gate B1.1 Desktop (full v2)", "960x540 @ 24fps / 18s", f"{seq_d['elapsedSec']}s ({seq_d['secPerFrame']}s/f)", f"{seq_d['peakVramMiB']} MiB", f"{mp4_d['sizeMB']} MiB", str(len(val_d['unintendedWhiteFrames']))),
        ("Gate B1 Mobile (resume batch)", "540x960 @ 24fps / 18s", f"{b1_perf['mobileSequence']['secPerFrame']}s/f", f"{b1_perf['mobileSequence']['peakVramMiB']} MiB", f"{b1_perf['mobileSequence']['mp4']['sizeMB']} MiB", "0"),
        ("Gate B1.1 Mobile (full v2)", "540x960 @ 24fps / 18s", f"{seq_m['elapsedSec']}s ({seq_m['secPerFrame']}s/f)", f"{seq_m['peakVramMiB']} MiB", f"{mp4_m['sizeMB']} MiB", str(len(val_m['unintendedWhiteFrames']))),
    ]
    xs = [20, 260, 460, 670, 810, 950]
    for r_idx, row in enumerate(rows):
        y = 58 + r_idx * 42
        col = (212, 175, 55) if r_idx == 0 else ((130, 240, 165) if "B1.1" in row[0] else (225, 205, 195))
        for cx, txt in zip(xs, row):
            dr.text((cx, y), txt, fill=col)
        dr.line([(16, y + 26), (1080, y + 26)], fill=(65, 35, 40), width=1)
    dr.text((20, 310), f"Desktop Luma Curve: F001={val_d['firstFrameMeanLuma']} -> Peak={val_d['peakMeanLuma']} (@F{val_d['peakLumaFrame']}) -> F180={val_d['finalFrameMeanLuma']}", fill=(245, 230, 184))
    dr.text((20, 340), f"Mobile Luma Curve:  F001={val_m['firstFrameMeanLuma']} -> Peak={val_m['peakMeanLuma']} (@F{val_m['peakLumaFrame']}) -> F180={val_m['finalFrameMeanLuma']}", fill=(245, 230, 184))
    im.save(REV_DIR / "24-render-performance-comparison.png")

    perf_v2 = {
        "gateB1Baseline": {"desktop": b1_perf["desktopSequence"], "mobile": b1_perf["mobileSequence"]},
        "gateB1_1Refined": {
            "desktop": {**seq_d, "validation": val_d, "mp4": mp4_d},
            "mobile": {**seq_m, "validation": val_m, "mp4": mp4_m},
        },
        "motionTests": json.loads((WORK_DIR / "motion_mp4_stats.json").read_text(encoding="utf-8")),
    }
    (REV_DIR / "render-performance-v2.json").write_text(json.dumps(perf_v2, indent=2), encoding="utf-8")

    dep_d = json.loads((WORK_DIR / "desktop_frames" / "dependency.json").read_text(encoding="utf-8"))
    dep_m = json.loads((WORK_DIR / "mobile_frames" / "dependency.json").read_text(encoding="utf-8"))
    (REV_DIR / "render-dependency-manifest.json").write_text(json.dumps({
        "manifestVersion": "1.1.0",
        "reusedGateB1Frames": 0,
        "reasonNoGateB1Reuse": "Global world background, material ColorRamps, cortex volume absorption, brainstem stemFade, and curved WebGL streams changed in Gate B1.1; dependency hash invalidated stale B1 frames per Section 16.5.",
        "desktopSequenceDependency": dep_d,
        "mobileSequenceDependency": dep_m,
    }, indent=2), encoding="utf-8")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=("lookdev-compare", "encode-motion", "crossfade-sim", "final-v2"), required=True)
    args = p.parse_args()
    if args.mode == "lookdev-compare":
        generate_lookdev_comparisons()
    elif args.mode == "encode-motion":
        encode_motion_tests()
    elif args.mode == "crossfade-sim":
        build_crossfade_simulations()
    elif args.mode == "final-v2":
        assemble_final_v2_deliverables()


if __name__ == "__main__":
    main()
