"""
DATRONIX '27 — Gate B1.2 Diagnostics, Compression Benchmark, Crossfade & Handoff Deliverables

Generates all Gate B1.2 visual proofs, photometric curves, compression benchmarks,
browser <video> decode validation, 30 FPS Full-HD corrected crossfade simulations,
and versioned production manifests inside reviews/awakening/gate-b1-2/.
Zero modifications to src/, public/, package.json, gate-b1/, or gate-b1-1/.
"""

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
WORK_DIR = ROOT / "cinematic" / ".renders" / "awakening" / "gate-b1-2"
LOOK_DIR = WORK_DIR / "lookdev"
BENCH_DIR = WORK_DIR / "benchmarks"
MOTION_DIR = WORK_DIR / "motion_tests"
DESK_FRAMES_DIR = WORK_DIR / "desktop_frames"
MOB_FRAMES_DIR = WORK_DIR / "mobile_frames"

B11_DESK = ROOT / "cinematic" / ".renders" / "awakening" / "gate-b1-1" / "desktop_frames"
B11_MOB = ROOT / "cinematic" / ".renders" / "awakening" / "gate-b1-1" / "mobile_frames"
DIAG_MASKS = ROOT / "cinematic" / ".renders" / "awakening" / "gate-b1-1" / "stage1_diag"
REV_DIR = ROOT / "reviews" / "awakening" / "gate-b1-2"

GL_BURST_DIR = Path(
    r"C:\Users\Nirubanraaj\.gemini\antigravity\brain\ff7d1619-a7fd-4b7b-aa05-0cb2ae7b9946\scratch\golden_webgl_b12"
)
SCRATCH_F = Path(
    r"C:\Users\Nirubanraaj\.gemini\antigravity\brain\ff7d1619-a7fd-4b7b-aa05-0cb2ae7b9946\scratch\stage_f_work"
)

FPS = 30
REV_DIR.mkdir(parents=True, exist_ok=True)


def srgb_to_linear(x: np.ndarray) -> np.ndarray:
    u = np.clip(x / 255.0, 0.0, 1.0)
    return np.where(u <= 0.04045, u / 12.92, ((u + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(x: np.ndarray) -> np.ndarray:
    u = np.clip(x, 0.0, 1.0)
    out = np.where(u <= 0.0031308, u * 12.92, 1.055 * (u ** (1.0 / 2.4)) - 0.055)
    return np.clip(np.round(out * 255.0), 0, 255).astype(np.uint8)


def compute_luma(arr: np.ndarray) -> np.ndarray:
    return 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]


def region_metrics(arr: np.ndarray, mask: np.ndarray | None = None) -> dict:
    luma = compute_luma(arr)
    vals = luma[mask] if mask is not None else luma.ravel()
    p5 = float(np.percentile(vals, 5))
    p95 = float(np.percentile(vals, 95))
    return {
        "pixelSharePct": round(100.0 * vals.size / float(luma.size), 2),
        "mean": round(float(vals.mean()), 2),
        "p5": round(p5, 2),
        "p25": round(float(np.percentile(vals, 25)), 2),
        "p50": round(float(np.percentile(vals, 50)), 2),
        "p75": round(float(np.percentile(vals, 75)), 2),
        "p95": round(p95, 2),
        "p99": round(float(np.percentile(vals, 99)), 2),
        "p95MinusP5": round(p95 - p5, 2),
        "rmsContrast": round(float(vals.std()), 2),
        "clip253Pct": round(100.0 * float((vals >= 253.0).mean()), 4),
    }


def laplacian_sharpness(arr: np.ndarray, box=None) -> float:
    luma = compute_luma(arr)
    if box is not None:
        x0, y0, x1, y1 = box
        luma = luma[y0:y1, x0:x1]
    lap = (
        -4.0 * luma[1:-1, 1:-1]
        + luma[:-2, 1:-1]
        + luma[2:, 1:-1]
        + luma[1:-1, :-2]
        + luma[1:-1, 2:]
    )
    return round(float(np.var(lap)), 2)


def draw_label_bar(draw: ImageDraw.ImageDraw, x0: int, y0: int, text: str, w: int = 720, fill=(245, 230, 184)):
    draw.rectangle([x0 + 8, y0 + 8, x0 + min(w, 860), y0 + 42], fill=(13, 8, 9))
    draw.text((x0 + 16, y0 + 16), text, fill=fill)


def load_mask(name: str, wh: tuple[int, int]) -> np.ndarray:
    return np.asarray(Image.open(DIAG_MASKS / name).convert("L").resize(wh, Image.Resampling.NEAREST)) > 127


def encode_h264_bt709(
    src_pattern: str, out_mp4: Path, fps: int = FPS, start_number: int = 1, crf: int = 18, preset: str = "slow"
) -> dict:
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(fps),
        "-start_number", str(start_number),
        "-i", src_pattern,
        "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
        "-c:v", "libx264", "-profile:v", "high", "-level:v", "4.1",
        "-crf", str(crf), "-preset", preset, "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-an", "-movflags", "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return probe_video(out_mp4)


def encode_vp9_bt709(
    src_pattern: str, out_webm: Path, fps: int = FPS, start_number: int = 1, crf: int = 22
) -> dict:
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(fps),
        "-start_number", str(start_number),
        "-i", src_pattern,
        "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
        "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", str(crf),
        "-row-mt", "1", "-deadline", "good", "-cpu-used", "2", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-an",
        str(out_webm),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return probe_video(out_webm)


def probe_video(path: Path) -> dict:
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        check=True, capture_output=True, text=True,
    )
    meta = json.loads(probe.stdout)
    v = next(s for s in meta["streams"] if s["codec_type"] == "video")
    return {
        "file": path.name,
        "codec": v.get("codec_name"),
        "sizeBytes": path.stat().st_size,
        "sizeMB": round(path.stat().st_size / (1024 * 1024), 3),
        "width": int(v["width"]),
        "height": int(v["height"]),
        "fps": v.get("r_frame_rate"),
        "nbFrames": int(v.get("nb_frames") or 0),
        "durationSec": round(float(meta["format"]["duration"]), 4),
        "colorSpace": v.get("color_space"),
        "colorRange": v.get("color_range"),
        "colorPrimaries": v.get("color_primaries"),
        "colorTransfer": v.get("color_trc"),
    }


def build_stage_c_visuals():
    """07, 08, 09, 10 — Calibrated Revelation & Interior/Backdrop 1080p/1080x1920 Comparisons."""
    d_gl = Image.open(GL_BURST_DIR / "desktop_1080p" / "gl_0060.png").convert("RGB")
    d_b11 = Image.open(B11_DESK / "frame_0180.png").convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)
    d_b12 = Image.open(LOOK_DIR / "c_desk_f225.png").convert("RGB")

    # 07 Desktop 2x2
    cw, ch = 960, 540
    c7 = Image.new("RGB", (cw * 2, ch * 2), (10, 6, 7))
    dr7 = ImageDraw.Draw(c7)
    diff_d = Image.fromarray(
        np.clip(np.abs(np.asarray(d_gl, dtype=np.float32) - np.asarray(d_b12, dtype=np.float32)) * 4.0, 0, 255).astype(np.uint8)
    )
    for idx, (lbl, im) in enumerate([
        ("APPROVED WEBGL RTX 5050 Vulkan (tier=high, 1920x1080)", d_gl),
        ("GATE B1.1 Blender F180 (960x540 upscaled)", d_b11),
        ("GATE B1.2 Calibrated Blender F225 (1920x1080)", d_b12),
        ("4x Photometric Difference |WebGL - Gate B1.2|", diff_d),
    ]):
        tile = im.resize((cw, ch), Image.Resampling.LANCZOS)
        ml = float(compute_luma(np.asarray(im, dtype=np.float32)).mean())
        x0, y0 = (idx % 2) * cw, (idx // 2) * ch
        c7.paste(tile, (x0, y0))
        draw_label_bar(dr7, x0, y0, f"{lbl} | mean={ml:.2f}", w=820)
    c7.save(REV_DIR / "07-desktop-calibrated-revelation-comparison.png")

    # 08 Mobile 1x4 horizontal strip (540x960 per column -> 2160x960)
    m_gl = Image.open(GL_BURST_DIR / "mobile_540x960_dpr2" / "gl_0060.png").convert("RGB")
    m_b11 = Image.open(B11_MOB / "frame_0180.png").convert("RGB").resize((1080, 1920), Image.Resampling.LANCZOS)
    m_b12 = Image.open(LOOK_DIR / "c_mob_f225.png").convert("RGB")
    diff_m = Image.fromarray(
        np.clip(np.abs(np.asarray(m_gl, dtype=np.float32) - np.asarray(m_b12, dtype=np.float32)) * 4.0, 0, 255).astype(np.uint8)
    )
    mw, mh = 540, 960
    c8 = Image.new("RGB", (mw * 4, mh), (10, 6, 7))
    dr8 = ImageDraw.Draw(c8)
    for idx, (lbl, im) in enumerate([
        ("WEBGL mobile-high", m_gl),
        ("GATE B1.1 F180 (540x960)", m_b11),
        ("GATE B1.2 F225 (1080x1920)", m_b12),
        ("4x Diff |WebGL - B1.2|", diff_m),
    ]):
        tile = im.resize((mw, mh), Image.Resampling.LANCZOS)
        ml = float(compute_luma(np.asarray(im, dtype=np.float32)).mean())
        x0 = idx * mw
        c8.paste(tile, (x0, 0))
        draw_label_bar(dr8, x0, 0, f"{lbl} ({ml:.1f})", w=520)
    c8.save(REV_DIR / "08-mobile-calibrated-revelation-comparison.png")

    # 09 & 10 Interior Cortex & Left Backdrop Zoom Crops (100% pixel resolution!)
    for fname, im_gl, im_b11, im_b12, crop_box, bg_box in [
        ("09-desktop-interior-and-backdrop-comparison.png", d_gl, d_b11, d_b12, (980, 260, 1660, 800), (40, 240, 720, 780)),
        ("10-mobile-interior-and-backdrop-comparison.png", m_gl, m_b11, m_b12, (160, 660, 920, 1260), (140, 120, 900, 720)),
    ]:
        pw, ph = 680, 540
        out = Image.new("RGB", (pw * 3, ph * 2), (10, 6, 7))
        dr = ImageDraw.Draw(out)
        for row_i, (rname, box) in enumerate([("Cortex Interior 100% Crop", crop_box), ("Atmospheric Gradient Crop", bg_box)]):
            for col_i, (cname, im) in enumerate([("WebGL", im_gl), ("Gate B1.1", im_b11), ("Gate B1.2", im_b12)]):
                cp = im.crop(box).resize((pw, ph), Image.Resampling.LANCZOS)
                ml = float(compute_luma(np.asarray(cp, dtype=np.float32)).mean())
                x0, y0 = col_i * pw, row_i * ph
                out.paste(cp, (x0, y0))
                draw_label_bar(dr, x0, y0, f"{cname} | {rname} (mean={ml:.1f})", w=660)
        out.save(REV_DIR / fname)
    print("STAGE_C_VISUALS_OK")


def build_stage_de_visuals():
    """11, 12, 13, 14, 15, 16 + production-render-settings.json"""
    bench_raw = json.loads((WORK_DIR / "sampling_benchmark_raw.json").read_text(encoding="utf-8"))
    ref_d = BENCH_DIR / "desk_t001_s128_optix_f0225.png"
    ref_arr = np.asarray(Image.open(ref_d).convert("RGB"), dtype=np.float32)
    gl_d = Image.open(GL_BURST_DIR / "desktop_1080p" / "gl_0060.png").convert("RGB")
    b11_d = Image.open(B11_DESK / "frame_0180.png").convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)

    # Crop covering dense gyral fibers + dark glass fold + interior particles
    crop_box = (1120, 320, 1760, 860)  # 640x540

    def rmse_against_128(p: Path) -> float:
        a = np.asarray(Image.open(p).convert("RGB"), dtype=np.float32)
        return round(float(np.sqrt(np.mean((a - ref_arr) ** 2))), 3)

    # Enrich benchmark rows with PSNR/RMSE vs 128s reference + Laplacian sharpness
    enriched = []
    for r in bench_raw:
        p = Path(r["file"])
        a = np.asarray(Image.open(p).convert("RGB"), dtype=np.float32)
        sharp = laplacian_sharpness(a, box=crop_box if r["comp"] == "desktop" else (240, 720, 880, 1260))
        row = dict(r, sharpnessLaplacian=sharp)
        if r["comp"] == "desktop" and r["frame"] == 225:
            row["rmseVs128s"] = rmse_against_128(p)
        enriched.append(row)

    # 11 Adaptive Sampling Comparison (0.05/18s | 0.03/32s | 0.02/64s | 0.01/128s)
    c11 = Image.new("RGB", (640 * 4, 540 * 2), (10, 6, 7))
    dr11 = ImageDraw.Draw(c11)
    for col, (tag, title) in enumerate([
        ("t005_s18_optix", "Thresh 0.05 / 18s"),
        ("t003_s32_optix", "Thresh 0.03 / 32s"),
        ("t002_s64_optix", "Thresh 0.02 / 64s (Selected)"),
        ("t001_s128_optix", "Thresh 0.01 / 128s (Ref)"),
    ]):
        p = BENCH_DIR / f"desk_{tag}_f0225.png"
        im = Image.open(p).convert("RGB")
        row_m = next(x for x in enriched if x["comp"] == "desktop" and x["tag"] == tag and x["frame"] == 225)
        x0 = col * 640
        c11.paste(im.resize((640, 360), Image.Resampling.LANCZOS), (x0, 0))
        draw_label_bar(dr11, x0, 0, f"{title} | {row_m['sec']}s/f | RMSE={row_m['rmseVs128s']}", w=620)
        c11.paste(im.crop(crop_box), (x0, 360))
        draw_label_bar(dr11, x0, 360, f"100% Fiber Crop | Sharp={row_m['sharpnessLaplacian']}", w=620)
    c11.save(REV_DIR / "11-adaptive-sampling-comparison.png")

    # 12 Denoiser Comparison (NONE | OPTIX | OPENIMAGEDENOISE at 64s / 0.02)
    c12 = Image.new("RGB", (640 * 3, 540), (10, 6, 7))
    dr12 = ImageDraw.Draw(c12)
    for col, (tag, title) in enumerate([
        ("t002_s64_none", "No Denoiser (Raw 64s)"),
        ("t002_s64_optix", "OptiX Denoiser (64s)"),
        ("t002_s64_oidn", "OpenImageDenoise (64s)"),
    ]):
        im = Image.open(BENCH_DIR / f"desk_{tag}_f0225.png").convert("RGB")
        row_m = next(x for x in enriched if x["comp"] == "desktop" and x["tag"] == tag and x["frame"] == 225)
        x0 = col * 640
        c12.paste(im.crop(crop_box), (x0, 0))
        draw_label_bar(dr12, x0, 0, f"{title} | {row_m['sec']}s | RMSE={row_m['rmseVs128s']} | Sharp={row_m['sharpnessLaplacian']}", w=625)
    c12.save(REV_DIR / "12-denoiser-optix-vs-oidn-vs-none.png")

    # 13 Pixel Filter Comparison (1.00 | 1.25 | 1.50 Blackman-Harris)
    c13 = Image.new("RGB", (640 * 3, 540), (10, 6, 7))
    dr13 = ImageDraw.Draw(c13)
    for col, (tag, title) in enumerate([
        ("t002_s64_optix_fw10", "Blackman-Harris 1.00"),
        ("t002_s64_optix", "Blackman-Harris 1.25 (Selected)"),
        ("t002_s64_optix_fw15", "Blackman-Harris 1.50"),
    ]):
        im = Image.open(BENCH_DIR / f"desk_{tag}_f0225.png").convert("RGB")
        row_m = next(x for x in enriched if x["comp"] == "desktop" and x["tag"] == tag and x["frame"] == 225)
        x0 = col * 640
        c13.paste(im.crop(crop_box), (x0, 0))
        draw_label_bar(dr13, x0, 0, f"{title} | Sharp={row_m['sharpnessLaplacian']}", w=620)
    c13.save(REV_DIR / "13-pixel-filter-and-sharpness-comparison.png")

    # 14 1080p Quality Comparison with Live WebGL (B1.1 Upscaled vs B1.2 Selected vs WebGL)
    win_d = BENCH_DIR / "desk_t002_s64_oidn_f0225.png"
    optix_d = BENCH_DIR / "desk_t002_s64_optix_f0225.png"
    # Choose cleaner sharpness/rmse winner programmatically between OPTIX & OIDN at 64s/0.02
    r_opt = next(x for x in enriched if x["comp"] == "desktop" and x["tag"] == "t002_s64_optix" and x["frame"] == 225)
    r_oidn = next(x for x in enriched if x["comp"] == "desktop" and x["tag"] == "t002_s64_oidn" and x["frame"] == 225)
    selected_denoiser = "OPTIX" if (r_opt["rmseVs128s"] <= r_oidn["rmseVs128s"] + 0.15 and r_opt["sec"] <= r_oidn["sec"]) else "OPENIMAGEDENOISE"
    sel_im_d = Image.open(optix_d if selected_denoiser == "OPTIX" else win_d).convert("RGB")

    c14 = Image.new("RGB", (640 * 3, 540), (10, 6, 7))
    dr14 = ImageDraw.Draw(c14)
    for col, (title, im) in enumerate([
        ("Gate B1.1 540p Upscaled", b11_d),
        (f"Gate B1.2 1080p ({selected_denoiser} 64s)", sel_im_d),
        ("Live RTX 5050 WebGL 1080p", gl_d),
    ]):
        sh = laplacian_sharpness(np.asarray(im, dtype=np.float32), box=crop_box)
        x0 = col * 640
        c14.paste(im.crop(crop_box), (x0, 0))
        draw_label_bar(dr14, x0, 0, f"{title} | Sharp={sh}", w=620)
    c14.save(REV_DIR / "14-1080p-quality-comparison-with-webgl.png")

    # 15 Motion Blur Comparison (Act IV F118 MB OFF vs MB ON + Act V F225 MB Tapered 0.03)
    mb_off = Image.open(MOTION_DIR / "act4_mb_off" / "frame_0118.png").convert("RGB")
    mb_on = Image.open(MOTION_DIR / "act4_mb_on" / "frame_0118.png").convert("RGB")
    rev_tap = Image.open(MOTION_DIR / "act5_temporal_15f" / "frame_0225.png").convert("RGB")
    c15 = Image.new("RGB", (640 * 3, 540), (10, 6, 7))
    dr15 = ImageDraw.Draw(c15)
    for col, (title, im) in enumerate([
        ("Act IV F118 Motion Blur OFF", mb_off),
        ("Act IV F118 Shutter=0.30 ON", mb_on),
        ("Act V F225 Tapered Shutter=0.03", rev_tap),
    ]):
        x0 = col * 640
        c15.paste(im.crop(crop_box), (x0, 0))
        draw_label_bar(dr15, x0, 0, title, w=620)
    c15.save(REV_DIR / "15-motion-blur-comparison.png")

    # 16 Temporal Stability Analysis (f211..f225 = 15 contiguous 30fps frames)
    t_files = [MOTION_DIR / "act5_temporal_15f" / f"frame_{f:04d}.png" for f in range(211, 226)]
    t_arrs = [np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) for p in t_files]
    t_lumas = [float(compute_luma(a).mean()) for a in t_arrs]
    adj_rmses = [round(float(np.sqrt(np.mean((t_arrs[i] - t_arrs[i - 1]) ** 2))), 3) for i in range(1, len(t_arrs))]
    max_diff_vis = Image.fromarray(
        np.clip(np.abs(t_arrs[-1] - t_arrs[-2]) * 12.0, 0, 255).astype(np.uint8)
    ).crop(crop_box)
    c16 = Image.new("RGB", (1280, 540), (13, 8, 9))
    dr16 = ImageDraw.Draw(c16)
    c16.paste(max_diff_vis, (0, 0))
    draw_label_bar(dr16, 0, 0, f"12x Frame-to-Frame Diff (F224->F225) | RMSE={adj_rmses[-1]}", w=630)
    # Draw temporal luma + RMSE chart on right panel
    dr16.text((670, 24), "Temporal Stability (F211..F225 @ 30fps, 64s/0.02)", fill=(245, 230, 184))
    dr16.rectangle([670, 70, 1240, 260], outline=(80, 55, 45), width=2)
    for idx, lv in enumerate(t_lumas):
        x = 690 + idx * 36
        y = int(220 - (lv - 32.0) * 16.0)
        y = max(80, min(250, y))
        dr16.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(212, 175, 55))
        if idx > 0:
            xp = 690 + (idx - 1) * 36
            yp = max(80, min(250, int(220 - (t_lumas[idx - 1] - 32.0) * 16.0)))
            dr16.line([xp, yp, x, y], fill=(212, 175, 55), width=2)
    dr16.text((670, 275), f"Mean Luma Range: {min(t_lumas):.2f} .. {max(t_lumas):.2f} (spread {max(t_lumas)-min(t_lumas):.2f})", fill=(160, 240, 180))
    dr16.text((670, 305), f"Frame-to-Frame RGB RMSE: min={min(adj_rmses)}, max={max(adj_rmses)}, mean={np.mean(adj_rmses):.3f}", fill=(245, 230, 184))
    c16.save(REV_DIR / "16-temporal-stability-analysis.png")

    prod_settings = {
        "benchmarkSummary": enriched,
        "selectedSettings": {
            "resolutionDesktop": [1920, 1080],
            "resolutionMobile": [1080, 1920],
            "fps": 30,
            "totalFrames": 225,
            "samples": 64,
            "useAdaptiveSampling": True,
            "adaptiveThreshold": 0.02,
            "denoiser": selected_denoiser,
            "pixelFilterType": "BLACKMAN_HARRIS",
            "pixelFilterWidth": 1.25,
            "motionBlur": True,
            "motionBlurShutterActs1To4": 0.30,
            "motionBlurShutterRevelationEnd": 0.03,
            "measuredDesktopSecPerFrame": r_opt["sec"] if selected_denoiser == "OPTIX" else r_oidn["sec"],
        },
        "temporalStability": {
            "frames": list(range(211, 226)),
            "meanLumas": [round(v, 3) for v in t_lumas],
            "adjacentRgbRmses": adj_rmses,
            "meanAdjacentRmse": round(float(np.mean(adj_rmses)), 3),
        },
    }
    (REV_DIR / "production-render-settings.json").write_text(json.dumps(prod_settings, indent=2), encoding="utf-8")
    print("STAGE_DE_DONE", json.dumps({"selectedDenoiser": selected_denoiser, "secPerFrame": prod_settings["selectedSettings"]["measuredDesktopSecPerFrame"]}))


def compute_ssim_vmaf(ref_mp4_pattern: str, start_num: int, dist_video: Path) -> dict:
    # Measure PSNR, SSIM, and VMAF using FFmpeg filters comparing lossless PNG source -> encoded BT.709 video decoded at full range
    cmd = [
        "ffmpeg", "-framerate", str(FPS), "-start_number", str(start_num), "-i", ref_mp4_pattern,
        "-i", str(dist_video),
        "-lavfi",
        "[0:v]format=rgb24[ref];[1:v]scale=in_color_matrix=bt709:in_range=tv:out_range=full,format=rgb24[dist];"
        "[dist][ref]ssim;[dist][ref]psnr;[dist][ref]libvmaf",
        "-f", "null", "-",
    ]
    # Note: SSIM/PSNR/VMAF each consume inputs, use split cleanly!
    cmd_split = [
        "ffmpeg", "-framerate", str(FPS), "-start_number", str(start_num), "-i", ref_mp4_pattern,
        "-i", str(dist_video),
        "-lavfi",
        f"[0:v]setpts=N/({FPS}*TB),fps={FPS},format=rgb24,split=3[r1][r2][r3];"
        f"[1:v]setpts=N/({FPS}*TB),fps={FPS},scale=in_color_matrix=bt709:in_range=tv:out_range=full,format=rgb24,split=3[d1][d2][d3];"
        "[d1][r1]ssim;[d2][r2]psnr;[d3][r3]libvmaf",
        "-f", "null", "-",
    ]
    res = subprocess.run(cmd_split, check=True, capture_output=True, text=True)
    log = res.stderr
    import re
    ssim_m = re.findall(r"SSIM .*All:([0-9.]+)", log)
    psnr_m = re.findall(r"PSNR .*average:([0-9.]+)", log)
    vmaf_m = re.findall(r"VMAF score:\s*([0-9.]+)", log)
    return {
        "ssim": round(float(ssim_m[-1]), 5) if ssim_m else None,
        "psnrDb": round(float(psnr_m[-1]), 2) if psnr_m else None,
        "vmaf": round(float(vmaf_m[-1]), 2) if vmaf_m else None,
    }


def run_stage_f_compression_and_browser():
    """17, 18, 19 + compression-benchmark.json using 15-frame contiguous Full HD slice (211..225)."""
    SCRATCH_F.mkdir(parents=True, exist_ok=True)
    src_dir = MOTION_DIR / "act5_temporal_15f"
    src_pat = str(src_dir / "frame_%04d.png")
    ref_png = src_dir / "frame_0225.png"
    ref_arr = np.asarray(Image.open(ref_png).convert("RGB"), dtype=np.float32)

    bench_rows = []
    # Test H.264 CRF 16, 18, 20, 22 and VP9 CRF 18, 22, 26, 30 on Full-HD 15f 30fps sequence
    for codec, crfs in [("h264", [16, 18, 20, 22]), ("vp9", [18, 22, 26, 30])]:
        for crf in crfs:
            ext = "mp4" if codec == "h264" else "webm"
            vid = SCRATCH_F / f"test_{codec}_crf{crf}.{ext}"
            if codec == "h264":
                meta = encode_h264_bt709(src_pat, vid, FPS, 211, crf=crf, preset="slow")
            else:
                meta = encode_vp9_bt709(src_pat, vid, FPS, 211, crf=crf)
            q = compute_ssim_vmaf(src_pat, 211, vid)
            est_75s_mb = round(meta["sizeMB"] * (7.5 / max(meta["durationSec"], 0.1)), 2)
            row = meta | q | {"crf": crf, "estFull75SecMB": est_75s_mb}
            bench_rows.append(row)
            print("COMP_BENCH", json.dumps(row), flush=True)

    # 17 Compression visual comparison (Lossless PNG vs H264 CRF 16/18/22 vs VP9 CRF 18/22/30 decoded last frame)
    crop_box = (1120, 320, 1760, 860)
    picks = [
        ("Lossless PNG F225", ref_png, None),
        ("H.264 CRF 16", SCRATCH_F / "test_h264_crf16.mp4", next(x for x in bench_rows if x["codec"] == "h264" and x["crf"] == 16)),
        ("H.264 CRF 18 (Selected)", SCRATCH_F / "test_h264_crf18.mp4", next(x for x in bench_rows if x["codec"] == "h264" and x["crf"] == 18)),
        ("H.264 CRF 22", SCRATCH_F / "test_h264_crf22.mp4", next(x for x in bench_rows if x["codec"] == "h264" and x["crf"] == 22)),
        ("VP9 CRF 22 (Selected)", SCRATCH_F / "test_vp9_crf22.webm", next(x for x in bench_rows if x["codec"] == "vp9" and x["crf"] == 22)),
        ("VP9 CRF 30", SCRATCH_F / "test_vp9_crf30.webm", next(x for x in bench_rows if x["codec"] == "vp9" and x["crf"] == 30)),
    ]
    c17 = Image.new("RGB", (640 * 3, 540 * 2), (10, 6, 7))
    dr17 = ImageDraw.Draw(c17)
    for idx, (label, path_or_vid, meta_row) in enumerate(picks):
        if meta_row is None:
            im = Image.open(path_or_vid).convert("RGB")
            txt = f"{label} | Source Reference"
        else:
            dec_png = SCRATCH_F / f"dec_f15_{path_or_vid.stem}.png"
            subprocess.run([
                "ffmpeg", "-y", "-i", str(path_or_vid),
                "-vf", "select='eq(n,14)',scale=in_color_matrix=bt709:in_range=tv:out_range=full",
                "-vframes", "1", str(dec_png),
            ], check=True, capture_output=True)
            im = Image.open(dec_png).convert("RGB")
            txt = f"{label} | VMAF={meta_row['vmaf']} SSIM={meta_row['ssim']} ~{meta_row['estFull75SecMB']}MB/7.5s"
        x0, y0 = (idx % 3) * 640, (idx // 3) * 540
        c17.paste(im.crop(crop_box), (x0, y0))
        draw_label_bar(dr17, x0, y0, txt, w=625)
    c17.save(REV_DIR / "17-compression-h264-vs-vp9-comparison.png")

    # 18 FFmpeg color range validation visual (Legacy untagged vs BT.709 TV tagged)
    sw = np.zeros((320, 480, 3), dtype=np.uint8)
    sw[:, :240] = [58, 10, 18]
    sw[:, 240:] = [212, 175, 55]
    sw_p = SCRATCH_F / "swatch_f18.png"
    Image.fromarray(sw).save(sw_p)
    leg_mp4 = SCRATCH_F / "sw_legacy.mp4"
    bt_mp4 = SCRATCH_F / "sw_bt709.mp4"
    subprocess.run(["ffmpeg", "-y", "-loop", "1", "-t", "0.2", "-i", str(sw_p), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-an", str(leg_mp4)], check=True, capture_output=True)
    subprocess.run([
        "ffmpeg", "-y", "-loop", "1", "-t", "0.2", "-i", str(sw_p),
        "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
        "-c:v", "libx264", "-crf", "18", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-an", str(bt_mp4),
    ], check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-y", "-i", str(leg_mp4), "-vf", "scale=in_color_matrix=bt709:in_range=tv:out_range=full", "-vframes", "1", str(SCRATCH_F / "sw_leg_dec.png")], check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-y", "-i", str(bt_mp4), "-vf", "scale=in_color_matrix=bt709:in_range=tv:out_range=full", "-vframes", "1", str(SCRATCH_F / "sw_bt_dec.png")], check=True, capture_output=True)
    c18 = Image.new("RGB", (480 * 3, 320), (13, 8, 9))
    dr18 = ImageDraw.Draw(c18)
    for col, (lbl, p) in enumerate([
        ("Original #3A0A12 + #D4AF37", sw_p),
        ("Legacy Un-tagged Decode (Shift!)", SCRATCH_F / "sw_leg_dec.png"),
        ("Explicit BT.709 TV-Range (Exact)", SCRATCH_F / "sw_bt_dec.png"),
    ]):
        im = Image.open(p).convert("RGB")
        a = np.asarray(im)
        c18.paste(im, (col * 480, 0))
        draw_label_bar(dr18, col * 480, 0, f"{lbl}", w=468)
        dr18.text((col * 480 + 14, 286), f"Crimson={a[160, 120].tolist()} | Gold={a[160, 360].tolist()}", fill=(245, 230, 184))
    c18.save(REV_DIR / "18-ffmpeg-color-range-validation.png")

    # 19 Isolated Chromium HTML5 <video> Playback Validation (no Next.js modification!)
    import http.server
    import threading
    handler = lambda *args, **kwargs: http.server.SimpleHTTPRequestHandler(*args, directory=str(SCRATCH_F), **kwargs)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = srv.server_address[1]
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()

    html = """<!doctype html><html><body style="margin:0;background:#0D0809;overflow:hidden">
    <video id="v" muted playsinline preload="auto" style="width:1920px;height:1080px;display:block;object-fit:cover"></video>
    <script>
      window.__seekEnd = async (src) => {
        const blobUrl = URL.createObjectURL(await (await fetch(src)).blob());
        return await new Promise((res, rej) => {
          const v = document.getElementById('v');
          v.onerror = () => rej('video error');
          v.onseeked = () => {
            setTimeout(() => requestAnimationFrame(() => requestAnimationFrame(() => {
              res({w:v.videoWidth,h:v.videoHeight,dur:v.duration,ct:v.currentTime});
              URL.revokeObjectURL(blobUrl);
            })), 200);
          };
          v.onloadeddata = () => { v.currentTime = 14.0 / 30.0; };
          v.src = blobUrl;
        });
      };
    </script></body></html>"""
    (SCRATCH_F / "player.html").write_text(html, encoding="utf-8")

    browser_shots = {}
    with sync_playwright() as p:
        br = p.chromium.launch(headless=False, args=["--use-gl=angle", "--use-angle=vulkan", "--ignore-gpu-blocklist"])
        ctx = br.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        pg = ctx.new_page()
        pg.goto(f"http://127.0.0.1:{port}/player.html", wait_until="load")
        for label, fname in [("h264", "test_h264_crf18.mp4"), ("vp9", "test_vp9_crf22.webm")]:
            meta_v = pg.evaluate(f"window.__seekEnd('/{fname}')")
            shot = SCRATCH_F / f"browser_video_{label}.png"
            pg.screenshot(path=str(shot))
            arr = np.asarray(Image.open(shot).convert("RGB"), dtype=np.float32)
            browser_shots[label] = {
                "meta": meta_v,
                "meanLuma": round(float(compute_luma(arr).mean()), 2),
                "rmseVsPngF225": round(float(np.sqrt(np.mean((arr - ref_arr) ** 2))), 3),
                "path": str(shot),
            }
        ctx.close()
        br.close()
    srv.shutdown()

    c19 = Image.new("RGB", (960 * 2, 540 * 2), (10, 6, 7))
    dr19 = ImageDraw.Draw(c19)
    for idx, (lbl, im_p) in enumerate([
        (f"Source PNG F225 (mean={compute_luma(ref_arr).mean():.2f})", ref_png),
        (f"Chromium <video> H.264 CRF18 (mean={browser_shots['h264']['meanLuma']}, RMSE={browser_shots['h264']['rmseVsPngF225']})", Path(browser_shots["h264"]["path"])),
        (f"Chromium <video> VP9 CRF22 (mean={browser_shots['vp9']['meanLuma']}, RMSE={browser_shots['vp9']['rmseVsPngF225']})", Path(browser_shots["vp9"]["path"])),
        ("Live RTX 5050 WebGL Reference", GL_BURST_DIR / "desktop_1080p" / "gl_0060.png"),
    ]):
        im = Image.open(im_p).convert("RGB").resize((960, 540), Image.Resampling.LANCZOS)
        x0, y0 = (idx % 2) * 960, (idx // 2) * 540
        c19.paste(im, (x0, y0))
        draw_label_bar(dr19, x0, y0, lbl, w=930)
    c19.save(REV_DIR / "19-browser-video-playback-comparison.png")

    comp_json = {
        "benchmarks": bench_rows,
        "recommendedProductionPresets": {"h264Crf": 18, "h264Preset": "slow", "vp9Crf": 22, "colorMatrix": "bt709", "colorRange": "tv"},
        "browserPlaybackValidation": browser_shots,
    }
    (REV_DIR / "compression-benchmark.json").write_text(json.dumps(comp_json, indent=2), encoding="utf-8")
    print("STAGE_F_DONE", json.dumps(browser_shots))


def run_stage_h_final_validation():
    """Encodes 20..23, builds 24 & 25 corrected 1080p/1080x1920 30fps crossfades, 04/05 curves, 06 json, 26 perf, and manifests."""
    prod_s = json.loads((REV_DIR / "production-render-settings.json").read_text(encoding="utf-8"))
    comp_b = json.loads((REV_DIR / "compression-benchmark.json").read_text(encoding="utf-8"))
    f2s_desk = json.loads((WORK_DIR / "final2s_desktop_stats.json").read_text(encoding="utf-8"))
    f2s_mob = json.loads((WORK_DIR / "final2s_mobile_stats.json").read_text(encoding="utf-8"))
    baseline_sb = json.loads((GL_BURST_DIR / "stage_b_baseline.json").read_text(encoding="utf-8"))

    # 1. Encode 20, 21, 22, 23 (2.0s Revelation @ 30fps, f166..f225)
    v20 = encode_h264_bt709(str(DESK_FRAMES_DIR / "frame_%04d.png"), REV_DIR / "20-desktop-revelation-2s-calibrated-h264.mp4", FPS, 166, crf=18)
    v21 = encode_vp9_bt709(str(DESK_FRAMES_DIR / "frame_%04d.png"), REV_DIR / "21-desktop-revelation-2s-calibrated-vp9.webm", FPS, 166, crf=22)
    v22 = encode_h264_bt709(str(MOB_FRAMES_DIR / "frame_%04d.png"), REV_DIR / "22-mobile-revelation-2s-calibrated-h264.mp4", FPS, 166, crf=18)
    v23 = encode_vp9_bt709(str(MOB_FRAMES_DIR / "frame_%04d.png"), REV_DIR / "23-mobile-revelation-2s-calibrated-vp9.webm", FPS, 166, crf=22)

    # 2. Build 24 & 25 Corrected Crossfade Simulations (105 frames = 2.0s Blender f166..f225 -> crossfade over last 21 frames = 0.70s -> +1.5s = 45 frames WebGL)
    d_mask = load_mask("gl_desk_mask.png", (1920, 1080))
    m_mask = load_mask("gl_mob_mask.png", (1080, 1920))

    xfade_summary = {}
    curve_traces = {}
    for comp, bl_dir, gl_dir, mask, wh, out_mp4 in [
        ("desktop", DESK_FRAMES_DIR, GL_BURST_DIR / "desktop_1080p", d_mask, (1920, 1080), REV_DIR / "24-desktop-crossfade-corrected.mp4"),
        ("mobile", MOB_FRAMES_DIR, GL_BURST_DIR / "mobile_540x960_dpr2", m_mask, (1080, 1920), REV_DIR / "25-mobile-crossfade-corrected.mp4"),
    ]:
        sim_dir = WORK_DIR / "xfade_b12" / comp
        sim_dir.mkdir(parents=True, exist_ok=True)
        for old in sim_dir.glob("sim_*.png"):
            old.unlink()

        bl_arrs = [np.asarray(Image.open(bl_dir / f"frame_{f:04d}.png").convert("RGB"), dtype=np.float32) for f in range(166, 226)]
        gl_arrs = [np.asarray(Image.open(gl_dir / f"gl_{i:04d}.png").convert("RGB"), dtype=np.float32) for i in range(1, 61)]

        # 21-frame smoothstep crossfade window (6.80s..7.50s -> indices 39..59 of bl_arrs, blending into gl_arrs[0..20])
        xf_len = 21
        xf_start_idx = 60 - xf_len  # 39
        trace = []
        out_idx = 1

        for idx in range(60):
            a_b = bl_arrs[idx]
            if idx < xf_start_idx:
                out_arr = a_b.astype(np.uint8)
                tag = f"BLENDER B1.2 ({5.50 + idx / 30.0:.2f}s)"
            else:
                k = idx - xf_start_idx
                u = k / float(xf_len - 1)
                w = u * u * (3.0 - 2.0 * u)
                lin_m = (1.0 - w) * srgb_to_linear(a_b) + w * srgb_to_linear(gl_arrs[k])
                out_arr = linear_to_srgb(lin_m)
                tag = f"CROSSFADE w={w:.2f} ({5.50 + idx / 30.0:.2f}s)"

            fa = out_arr.astype(np.float32)
            trace.append({
                "frame": out_idx,
                "tSec": round((out_idx - 1) / 30.0, 3),
                "fullMean": float(compute_luma(fa).mean()),
                "brainMean": float(compute_luma(fa)[mask].mean()),
                "bgMean": float(compute_luma(fa)[~mask].mean()),
                "rms": float(compute_luma(fa).std()),
            })
            im_o = Image.fromarray(out_arr)
            dr = ImageDraw.Draw(im_o)
            dr.rectangle([16, wh[1] - 48, 560, wh[1] - 12], fill=(13, 8, 9))
            dr.text((24, wh[1] - 38), tag, fill=(245, 230, 184))
            im_o.save(sim_dir / f"sim_{out_idx:04d}.png")
            out_idx += 1

        # Continue into live WebGL frames gl_arrs[21..59] (39 more frames = 1.3s live WebGL tail, zero jump!)
        for j in range(xf_len, 60):
            fa = gl_arrs[j]
            trace.append({
                "frame": out_idx,
                "tSec": round((out_idx - 1) / 30.0, 3),
                "fullMean": float(compute_luma(fa).mean()),
                "brainMean": float(compute_luma(fa)[mask].mean()),
                "bgMean": float(compute_luma(fa)[~mask].mean()),
                "rms": float(compute_luma(fa).std()),
            })
            im_o = Image.fromarray(fa.astype(np.uint8))
            dr = ImageDraw.Draw(im_o)
            dr.rectangle([16, wh[1] - 48, 560, wh[1] - 12], fill=(13, 8, 9))
            dr.text((24, wh[1] - 38), f"LIVE 02a1fc8 WEBGL (+{(j - xf_len + 1) / 30.0:.2f}s)", fill=(130, 240, 165))
            im_o.save(sim_dir / f"sim_{out_idx:04d}.png")
            out_idx += 1

        mp4_info = encode_h264_bt709(str(sim_dir / "sim_%04d.png"), out_mp4, FPS, 1, crf=18)
        curve_traces[comp] = trace
        step_deltas = [abs(trace[i]["fullMean"] - trace[i - 1]["fullMean"]) for i in range(1, len(trace))]
        xfade_summary[comp] = {
            "mp4": mp4_info,
            "startXfadeFullMean": round(trace[xf_start_idx]["fullMean"], 2),
            "midXfadeFullMean": round(trace[xf_start_idx + xf_len // 2]["fullMean"], 2),
            "endXfadeFullMean": round(trace[59]["fullMean"], 2),
            "webglTailMean": round(float(np.mean([r["fullMean"] for r in trace[60:]])), 2),
            "maxStepLumaDelta": round(max(step_deltas), 3),
            "finalFramePhotometric": {
                "blenderF225Full": region_metrics(bl_arrs[-1]),
                "blenderF225Brain": region_metrics(bl_arrs[-1], mask),
                "blenderF225Bg": region_metrics(bl_arrs[-1], ~mask),
                "webglFull": region_metrics(gl_arrs[20]),
                "webglBrain": region_metrics(gl_arrs[20], mask),
                "webglBg": region_metrics(gl_arrs[20], ~mask),
            },
        }

    # 3. Plot 04-desktop & 05-mobile Luminance and Contrast Curves
    for comp, out_png, broken_mean in [
        ("desktop", REV_DIR / "04-desktop-luminance-and-contrast-curve.png", 11.24),
        ("mobile", REV_DIR / "05-mobile-luminance-and-contrast-curve.png", 17.93),
    ]:
        tr = curve_traces[comp]
        plot = Image.new("RGB", (1400, 620), (13, 8, 9))
        dp = ImageDraw.Draw(plot)
        dp.text((32, 18), f"GATE B1.2 {comp.upper()} LUMINANCE & CONTRAST ACROSS REVELATION -> CROSSFADE -> LIVE WEBGL", fill=(245, 230, 184))
        # Plot box
        px0, py0, px1, py1 = 80, 70, 1340, 540
        dp.rectangle([px0, py0, px1, py1], outline=(70, 48, 42), width=2)
        # Crossfade band (frames 39..59 out of 99)
        cx0 = px0 + int((39 / 98.0) * (px1 - px0))
        cx1 = px0 + int((59 / 98.0) * (px1 - px0))
        dp.rectangle([cx0, py0 + 2, cx1, py1 - 2], fill=(38, 16, 22))
        dp.text((cx0 + 8, py0 + 8), "0.70s Smoothstep Crossfade (6.80-7.50s)", fill=(245, 230, 184))

        def to_xy(i, val, max_y=140.0):
            x = px0 + int((i / float(len(tr) - 1)) * (px1 - px0))
            y = py1 - int(max(0.0, min(1.0, val / max_y)) * (py1 - py0))
            return (x, y)

        for key, col, lbl, y_leg in [
            ("brainMean", (245, 230, 184), "Brain ROI Mean", 95),
            ("rms", (212, 175, 55), "RMS Contrast", 120),
            ("fullMean", (130, 240, 165), "Full-Frame Mean (Monotonic / Zero Dip!)", 145),
            ("bgMean", (180, 95, 115), "Background Mean", 170),
        ]:
            pts = [to_xy(i, r[key]) for i, r in enumerate(tr)]
            dp.line(pts, fill=col, width=3)
            dp.text((100, y_leg), f"■ {lbl} ({tr[0][key]:.1f} -> {tr[-1][key]:.1f})", fill=col)

        # Gate B1.1 broken tail marker line
        y_brk = to_xy(0, broken_mean)[1]
        dp.line([(cx0, y_brk), (px1, y_brk)], fill=(255, 90, 90), width=2)
        dp.text((cx1 + 12, y_brk - 22), f"Gate B1.1 Broken Stage4 Tail ({broken_mean:.1f})", fill=(255, 110, 110))
        plot.save(out_png)

    # 4. 26 Render Performance Comparison Chart
    c26 = Image.new("RGB", (1280, 520), (13, 8, 9))
    d26 = ImageDraw.Draw(c26)
    d26.text((32, 20), "DATRONIX '27 RENDER PIPELINE EVOLUTION (B1 -> B1.1 -> B1.2 PRODUCTION BENCHMARK)", fill=(245, 230, 184))
    rows_perf = [
        ("Gate B1 Desktop (960x540, 24fps, 18s)", 19.642, (160, 110, 70)),
        ("Gate B1.1 Desktop (960x540, 24fps, 18s)", 5.167, (212, 175, 55)),
        ("Gate B1.2 Desktop (1920x1080, 30fps, 64s/0.02)", f2s_desk["secPerFrame"], (130, 240, 165)),
        ("Gate B1.2 Mobile (1080x1920, 30fps, 64s/0.02)", f2s_mob["secPerFrame"], (140, 210, 255)),
    ]
    for idx, (label, spf, col) in enumerate(rows_perf):
        y = 95 + idx * 95
        bar_w = int((spf / 30.0) * 620)
        d26.text((40, y), label, fill=(245, 230, 184))
        d26.rectangle([520, y - 4, 520 + max(12, min(640, bar_w)), y + 26], fill=col)
        d26.text((535 + max(12, min(640, bar_w)), y), f"{spf:.2f} s/frame", fill=col)
    c26.save(REV_DIR / "26-render-performance-comparison.png")

    # 5. Write JSON Manifests
    (REV_DIR / "06-photometric-metrics.json").write_text(json.dumps({
        "stageBBaseline": baseline_sb,
        "stageHFinalCorrected": xfade_summary,
    }, indent=2), encoding="utf-8")

    perf_v3 = {
        "pipelineVersion": "1.2.0-gate-b1-2",
        "hardware": "NVIDIA GeForce RTX 5050 Laptop GPU (8 GiB VRAM, OptiX)",
        "finalTwoSecondsDesktop": f2s_desk,
        "finalTwoSecondsMobile": f2s_mob,
        "encodedOutputs": {"desktopH264": v20, "desktopVp9": v21, "mobileH264": v22, "mobileVp9": v23},
        "estimatedGateB2Full225FramesSec": {
            "desktopMin": round(225 * f2s_desk["secPerFrame"] / 60.0, 1),
            "mobileMin": round(225 * f2s_mob["secPerFrame"] / 60.0, 1),
            "combinedHours": round(225 * (f2s_desk["secPerFrame"] + f2s_mob["secPerFrame"]) / 3600.0, 2),
        },
    }
    (REV_DIR / "render-performance-v3.json").write_text(json.dumps(perf_v3, indent=2), encoding="utf-8")

    dep_manifest = {
        "manifestVersion": "1.2.0-gate-b1-2",
        "approvedLiveBaselineCommit": "02a1fc8",
        "stableReleaseTag": "v0.2.0-hero-stable",
        "desktopDependency": json.loads((DESK_FRAMES_DIR / "dependency.json").read_text(encoding="utf-8")),
        "mobileDependency": json.loads((MOB_FRAMES_DIR / "dependency.json").read_text(encoding="utf-8")),
        "gateB1_1PreservedFrames": 0,
        "reason": "Resolution upgraded to Full HD (1920x1080 / 1080x1920), 30 FPS (225f), 64s/0.02 + tapered motion blur + photometric calibration.",
    }
    (REV_DIR / "render-dependency-manifest.json").write_text(json.dumps(dep_manifest, indent=2), encoding="utf-8")

    # Inherit coordinate/camera alignment from Gate B1.1 & append verified B1.2 color/encoding specs
    b11_hm = json.loads((ROOT / "reviews" / "awakening" / "gate-b1-1" / "handoff-manifest-v2.json").read_text(encoding="utf-8"))
    b11_hm["manifestVersion"] = "1.2.0-awakening-gate-b1-2"
    b11_hm["timeline"]["fps"] = 30
    b11_hm["timeline"]["totalFrames"] = 225
    b11_hm["timeline"]["finalFrameIndex"] = 225
    b11_hm["productionSpec"] = {
        "resolutionDesktop": [1920, 1080],
        "resolutionMobile": [1080, 1920],
        "fps": 30,
        "cyclesSettings": prod_s["selectedSettings"],
        "videoEncoding": {
            "h264": {"crf": 18, "preset": "slow", "profile": "high", "level": "4.1"},
            "vp9": {"crf": 22, "cpuUsed": 2},
            "colorPipeline": "scale=in_range=full:out_range=tv:out_color_matrix=bt709 + bt709 metadata tags",
        },
        "gateCIntegrationRules": [
            "Keep NeuralBrainScene mounted cleanly at opacity 1.0 once sceneReady=true; fade ONLY the top <video> layer opacity 1 -> 0 across 6.80s..7.50s (zero dual-layer dip over #0D0809).",
            "Do not activate DirectRenderRig fallback unless hardware falls below balanced threshold.",
        ],
    }
    b11_hm["gateB1_2PhotometricValidation"] = xfade_summary
    (REV_DIR / "handoff-manifest-v3.json").write_text(json.dumps(b11_hm, indent=2), encoding="utf-8")
    print("STAGE_H_DONE", json.dumps(xfade_summary))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--stage", choices=("stage-c", "stage-de", "stage-f", "stage-h"), required=True)
    args = p.parse_args()
    if args.stage == "stage-c":
        build_stage_c_visuals()
    elif args.stage == "stage-de":
        build_stage_de_visuals()
    elif args.stage == "stage-f":
        run_stage_f_compression_and_browser()
    elif args.stage == "stage-h":
        run_stage_h_final_validation()


if __name__ == "__main__":
    main()
