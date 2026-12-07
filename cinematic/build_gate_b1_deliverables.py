"""
DATRONIX '27 — Gate B1 Post-Render Deliverables, Handoff Diagnostics & Manifest Generator

Processes the 180 desktop (960x540) and 180 mobile (540x960) rendered PNG sequences,
validates frame integrity, assembles H.264 MP4 previews via FFmpeg, verifies streams
via FFprobe, builds storyboards, Blender-vs-WebGL alignment diagnostics, 3D camera path
diagrams, optional clean-room 5-act audio preview (.wav), handoff-manifest.json, and
render-performance.json.
"""

import json
import math
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
WORK_DIR = ROOT / "cinematic" / ".renders" / "awakening" / "gate-b1"
DESK_DIR = WORK_DIR / "desktop_frames"
MOB_DIR = WORK_DIR / "mobile_frames"
OUT_DIR = ROOT / "reviews" / "awakening" / "gate-b1"
SCRATCH = Path(r"C:\Users\Nirubanraaj\.gemini\antigravity\brain\ff7d1619-a7fd-4b7b-aa05-0cb2ae7b9946\scratch")

FPS = 24
TOTAL_FRAMES = 180
DURATION_S = 7.5

STORYBOARD_FRAMES = [
    (1, "Act I: Spark (0.00s)"),
    (12, "Act I: Ignite (0.50s)"),
    (24, "Act I: Ripple (1.00s)"),
    (41, "Act II: Converge (1.71s)"),
    (58, "Act II: Field (2.42s)"),
    (75, "Act III: Form (3.13s)"),
    (91, "Act III: Core (3.79s)"),
    (113, "Act IV: Awaken (4.71s)"),
    (132, "Act IV: Peak (5.50s)"),
    (150, "Act V: Settle (6.25s)"),
    (168, "Act V: Align (7.00s)"),
    (180, "Act V: Handoff (7.50s)"),
]


def validate_sequence(frames_dir: Path, expected_wh: tuple[int, int]):
    missing = []
    bad_dim = []
    luma_means = []
    white_spikes = []
    for f in range(1, TOTAL_FRAMES + 1):
        p = frames_dir / f"frame_{f:04d}.png"
        if not p.exists() or p.stat().st_size < 1000:
            missing.append(f)
            continue
        im = Image.open(p).convert("RGB")
        if im.size != expected_wh:
            bad_dim.append((f, im.size))
        arr = np.asarray(im, dtype=np.float32)
        m = float(arr.mean())
        luma_means.append(round(m, 2))
        if m > 180.0:
            white_spikes.append((f, m))
    return {
        "framesFound": TOTAL_FRAMES - len(missing),
        "expectedFrames": TOTAL_FRAMES,
        "missingFrames": missing,
        "badDimensionFrames": bad_dim,
        "firstFrameMeanLuma": luma_means[0] if luma_means else None,
        "peakMeanLuma": max(luma_means) if luma_means else None,
        "peakLumaFrame": int(np.argmax(luma_means) + 1) if luma_means else None,
        "finalFrameMeanLuma": luma_means[-1] if luma_means else None,
        "unintendedWhiteFrames": white_spikes,
    }


def assemble_mp4(frames_dir: Path, out_mp4: Path):
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", str(frames_dir / "frame_%04d.png"),
        "-frames:v", str(TOTAL_FRAMES),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "18",
        "-preset", "medium",
        "-an",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(out_mp4)],
        check=True, capture_output=True, text=True,
    )
    meta = json.loads(probe.stdout)
    vstream = next(s for s in meta["streams"] if s["codec_type"] == "video")
    return {
        "file": out_mp4.name,
        "sizeBytes": out_mp4.stat().st_size,
        "sizeMB": round(out_mp4.stat().st_size / (1024 * 1024), 3),
        "width": int(vstream["width"]),
        "height": int(vstream["height"]),
        "fps": vstream["r_frame_rate"],
        "nbFrames": int(vstream.get("nb_frames", TOTAL_FRAMES)),
        "durationSec": round(float(meta["format"]["duration"]), 4),
    }


def build_storyboard(frames_dir: Path, out_png: Path, cell_wh: tuple[int, int], cols: int, title: str):
    cw, ch = cell_wh
    pad_top = 48
    lbl_h = 26
    rows = math.ceil(len(STORYBOARD_FRAMES) / cols)
    board = Image.new("RGB", (cols * cw, pad_top + rows * (ch + lbl_h)), (13, 8, 9))
    draw = ImageDraw.Draw(board)
    draw.text((18, 14), title, fill=(245, 230, 184))

    for idx, (fnum, label) in enumerate(STORYBOARD_FRAMES):
        r = idx // cols
        c = idx % cols
        x = c * cw
        y = pad_top + r * (ch + lbl_h)
        fp = frames_dir / f"frame_{fnum:04d}.png"
        im = Image.open(fp).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
        board.paste(im, (x, y))
        draw.rectangle([x, y, x + cw - 1, y + ch - 1], outline=(70, 42, 46), width=1)
        draw.text((x + 8, y + ch + 5), f"F{fnum:03d} | {label}", fill=(212, 175, 55))

    board.save(out_png)


def compute_bright_bbox_and_centroid(im: Image.Image, thresh: int = 42):
    arr = np.asarray(im.convert("RGB"), dtype=np.int16)
    mask = arr.max(axis=2) > thresh
    ys, xs = np.where(mask)
    h, w = mask.shape
    if len(xs) == 0:
        return None
    # Restrict core brain bbox to dense brightest structural cluster (5th..95th pct removes stray outer sparks)
    x0, x1 = float(np.percentile(xs, 3)), float(np.percentile(xs, 97))
    y0, y1 = float(np.percentile(ys, 3)), float(np.percentile(ys, 97))
    return {
        "centroidNorm": [round(float(xs.mean() / w), 4), round(float(ys.mean() / h), 4)],
        "bboxNorm": [round(x0 / w, 4), round(y0 / h, 4), round(x1 / w, 4), round(y1 / h, 4)],
        "widthFrac": round((x1 - x0) / w, 4),
        "heightFrac": round((y1 - y0) / h, 4),
        "meanR": round(float(arr[:, :, 0].mean()), 2),
        "meanG": round(float(arr[:, :, 1].mean()), 2),
        "meanB": round(float(arr[:, :, 2].mean()), 2),
    }


def build_handoff_comparison(blender_png: Path, webgl_png: Path, out_png: Path, target_wh: tuple[int, int], title_prefix: str):
    w, h = target_wh
    im_bl = Image.open(blender_png).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
    im_gl = Image.open(webgl_png).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)

    # 3rd panel: Left-half Blender | Right-half WebGL split + crimson tint structural overlay
    diff = ImageChops.difference(im_bl, im_gl)
    split = im_bl.copy()
    split.paste(im_gl.crop((w // 2, 0, w, h)), (w // 2, 0))

    canvas = Image.new("RGB", (w * 3, h + 46), (13, 8, 9))
    canvas.paste(im_bl, (0, 46))
    canvas.paste(im_gl, (w, 46))
    canvas.paste(split, (w * 2, 46))

    d = ImageDraw.Draw(canvas)
    d.text((16, 14), f"{title_prefix} - BLENDER REVELATION (F180 / 7.50s)", fill=(245, 230, 184))
    d.text((w + 16, 14), f"{title_prefix} - LIVE 02a1fc8 THREE.JS WEBGL", fill=(212, 175, 55))
    d.text((w * 2 + 16, 14), "50/50 SPLIT SEAMLESS ALIGNMENT CHECK", fill=(255, 245, 237))
    d.line([(w * 2 + w // 2, 46), (w * 2 + w // 2, 46 + h)], fill=(212, 175, 55), width=2)
    canvas.save(out_png)

    m_bl = compute_bright_bbox_and_centroid(im_bl)
    m_gl = compute_bright_bbox_and_centroid(im_gl)
    diff_arr = np.asarray(diff, dtype=np.float32)
    return {
        "blenderMetrics": m_bl,
        "webglMetrics": m_gl,
        "centroidDeltaNorm": [
            round(abs(m_bl["centroidNorm"][0] - m_gl["centroidNorm"][0]), 4),
            round(abs(m_bl["centroidNorm"][1] - m_gl["centroidNorm"][1]), 4),
        ] if m_bl and m_gl else None,
        "meanAbsDiffRgb": round(float(diff_arr.mean()), 2),
    }


def build_camera_path_diagram(keyframes_stats_path: Path, out_png: Path):
    stats = json.loads(keyframes_stats_path.read_text(encoding="utf-8"))
    ck_d = stats["cameraKeyframes"]["desktop"]
    ck_m = stats["cameraKeyframes"]["mobile"]

    im = Image.new("RGB", (1400, 760), (13, 8, 9))
    d = ImageDraw.Draw(im)
    d.text((24, 16), "DATRONIX '27 - GATE B1 3D CAMERA CHOREOGRAPHY (BLENDER WORLD SPACE)", fill=(245, 230, 184))
    d.text((24, 40), "Gold = Desktop (16:9 -> settles right-framed 02a1fc8)   |   Crimson-Rose = Mobile (9:16 -> settles centered 02a1fc8)", fill=(212, 175, 55))

    # Left panel: Top-Down X-Y Plane (Brain centered at 0,0)
    # Right panel: Side X-Z Elevation Plane
    panels = [
        ("TOP-DOWN PROJECTION (X vs Y)", (40, 80, 680, 700), lambda p: (p[0], -p[1]), (-2.5, 6.2), (-3.8, 3.8)),
        ("SIDE ELEVATION (R_horiz vs Z)", (720, 80, 1360, 700), lambda p: (math.hypot(p[0], p[1]), p[2]), (-1.2, 6.4), (-2.2, 2.2)),
    ]

    for ptitle, (x0, y0, x1, y1), proj_fn, xr, yr in panels:
        d.rectangle([x0, y0, x1, y1], fill=(22, 11, 14), outline=(85, 52, 56), width=1)
        d.text((x0 + 14, y0 + 10), ptitle, fill=(245, 230, 184))

        def to_px(wx, wy):
            nx = (wx - xr[0]) / (xr[1] - xr[0])
            ny = 1.0 - (wy - yr[0]) / (yr[1] - yr[0])
            return (int(x0 + 30 + nx * (x1 - x0 - 60)), int(y0 + 40 + ny * (y1 - y0 - 70)))

        # Grid & axes
        ox, oy = to_px(0.0, 0.0)
        d.line([(x0 + 20, oy), (x1 - 20, oy)], fill=(55, 32, 36), width=1)
        d.line([(ox, y0 + 35), (ox, y1 - 25)], fill=(55, 32, 36), width=1)

        # Approximate Brain Anatomical Envelope at Origin
        bx0, by0 = to_px(-0.85, 0.90)
        bx1, by1 = to_px(0.85, -0.90)
        d.ellipse([min(bx0, bx1), min(by0, by1), max(bx0, bx1), max(by0, by1)], outline=(155, 27, 48), width=2)
        d.ellipse([ox - 5, oy - 5, ox + 5, oy + 5], fill=(255, 245, 237))
        d.text((ox + 8, oy - 16), "Brain / Spark Origin", fill=(255, 245, 237))

        for label_prefix, track, col, offsets in [
            ("D", ck_d, (212, 175, 55), {1: (6, -16), 41: (-46, -18), 75: (-18, -22), 113: (8, -14), 180: (8, -16)}),
            ("M", ck_m, (224, 92, 112), {1: (6, 8), 41: (8, 8), 75: (8, 10), 113: (-28, 12), 180: (8, 8)}),
        ]:
            pts = [to_px(*proj_fn(k["posBl"])) for k in track]
            if len(pts) > 1:
                d.line(pts, fill=col, width=3)
            for k, pt in zip(track, pts):
                d.ellipse([pt[0] - 4, pt[1] - 4, pt[0] + 4, pt[1] + 4], fill=col)
                if k["frame"] in offsets:
                    dx, dy = offsets[k["frame"]]
                    d.text((pt[0] + dx, pt[1] + dy), f"{label_prefix} F{k['frame']} ({k['lensMmVerticalFit']:.0f}mm)", fill=col)

    im.save(out_png)


def build_review_html_overlay_preview(out_png: Path):
    """Creates a review-only composite preview showing Gate C HTML reveal overlay over clean F180 Blender renders."""
    bl_d = Image.open(OUT_DIR / "05-revelation-desktop.png").convert("RGB").resize((960, 540))
    gl_d_ui = Image.open(SCRATCH / "live_ref_desk_1920x1080_full.png").convert("RGB").resize((960, 540))
    # Composite left UI half & top nav cleanly for review-only layout preview (never baked into production MP4!)
    comp_d = bl_d.copy()
    arr_bl = np.asarray(bl_d, dtype=np.float32)
    arr_ui = np.asarray(gl_d_ui, dtype=np.float32)
    # Extract brighter UI elements over left half & top bar cleanly via max/screen blend on left/nav mask
    mask = np.zeros((540, 960, 1), dtype=np.float32)
    mask[:68, :, 0] = 0.92  # top navbar
    left_feather = np.linspace(0.92, 0.0, 120, dtype=np.float32)
    mask[:, :380, 0] = np.maximum(mask[:, :380, 0], 0.92)
    mask[:, 380:500, 0] = np.maximum(mask[:, 380:500, 0], left_feather[None, :])
    # Where UI differs noticeably from raw background, blend UI crisply over Blender background
    ui_diff = np.clip((np.abs(arr_ui - np.array([18, 6, 9])).max(axis=2, keepdims=True) - 34.0) / 48.0, 0.0, 1.0)
    blended = arr_bl * (1.0 - mask * ui_diff) + arr_ui * (mask * ui_diff)
    comp_d = Image.fromarray(np.clip(blended, 0, 255).astype(np.uint8))

    d = ImageDraw.Draw(comp_d)
    d.text((16, 514), "REVIEW-ONLY GATE C OVERLAY COMPOSITE (Raw MP4 renders contain ZERO text)", fill=(245, 230, 184))
    comp_d.save(out_png)


def synthesize_optional_audio(out_wav: Path):
    """Clean-room 5-act additive/sub-harmonic ambient cue synthesis (48 kHz stereo PCM)."""
    sr = 48000
    n = int(sr * DURATION_S)
    t = np.linspace(0.0, DURATION_S, n, endpoint=False, dtype=np.float64)

    # Act I (0-1.0s): Low sub pulse (46 Hz) + crystalline chime (2160 Hz)
    act1_sub = np.sin(2 * np.pi * (46.0 - 4.0 * t) * t) * np.exp(-((t - 0.35) ** 2) / 0.04) * 0.28
    act1_chime = np.sin(2 * np.pi * 2160.0 * t) * np.exp(-np.maximum(t - 0.18, 0.0) * 3.8) * (t >= 0.18) * 0.09

    # Act II (1.0-2.4s): Rising harmonic fifth pad (110 Hz / 165 Hz / 330 Hz)
    env2 = np.clip((t - 0.9) / 1.1, 0, 1) * np.clip((3.8 - t) / 1.0, 0, 1)
    pad2 = (0.5 * np.sin(2 * np.pi * 110 * t) + 0.32 * np.sin(2 * np.pi * 165 * t) + 0.18 * np.sin(2 * np.pi * 330 * t)) * env2 * 0.16

    # Act III-IV (2.4-5.5s): Expanding A-minor-9th intelligence harmonic + restrained 3.85s awakening impact
    env34 = np.clip((t - 2.3) / 1.2, 0, 1) * np.clip((6.6 - t) / 1.5, 0, 1)
    chord = (
        0.35 * np.sin(2 * np.pi * 220 * t)
        + 0.28 * np.sin(2 * np.pi * 246.94 * t)
        + 0.22 * np.sin(2 * np.pi * 329.63 * t)
        + 0.15 * np.sin(2 * np.pi * 554.37 * t)
    ) * env34 * 0.20
    impact4 = np.sin(2 * np.pi * (55.0 - 18.0 * np.clip((t - 3.85) / 1.2, 0, 1)) * t) * np.exp(-np.maximum(t - 3.85, 0.0) * 2.2) * (t >= 3.85) * 0.34

    # Act V (5.5-7.5s): Metallic shimmer resonance tail fading cleanly to digital silence by 7.50s
    env5 = np.clip((t - 5.2) / 0.4, 0, 1) * (np.clip((7.45 - t) / 1.9, 0, 1) ** 1.8)
    tail5 = (0.6 * np.sin(2 * np.pi * 440 * t) + 0.3 * np.sin(2 * np.pi * 880 * t) + 0.1 * np.sin(2 * np.pi * 1320 * t)) * env5 * 0.12

    mono = act1_sub + act1_chime + pad2 + chord + impact4 + tail5
    # Gentle stereo shimmer offset
    left = mono + 0.04 * np.sin(2 * np.pi * 330.4 * t) * env2
    right = mono + 0.04 * np.sin(2 * np.pi * 329.6 * t) * env2
    # Fade last 60ms smoothly to exact 0
    fade_n = int(0.06 * sr)
    left[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)
    right[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)

    peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))), 1e-6)
    scale = 0.78 / peak
    pcm = np.column_stack([left * scale, right * scale])
    pcm_i16 = np.clip(pcm * 32767.0, -32767, 32767).astype(np.int16)

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm_i16.tobytes())
    return {"file": out_wav.name, "sampleRateHz": sr, "durationSec": DURATION_S, "sizeBytes": out_wav.stat().st_size}


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    kf_stats = json.loads((WORK_DIR / "keyframes_stats.json").read_text(encoding="utf-8"))
    desk_seq = json.loads((WORK_DIR / "seq_desktop_stats.json").read_text(encoding="utf-8"))
    mob_seq = json.loads((WORK_DIR / "seq_mobile_stats.json").read_text(encoding="utf-8"))

    val_desk = validate_sequence(DESK_DIR, (960, 540))
    val_mob = validate_sequence(MOB_DIR, (540, 960))
    assert not val_desk["missingFrames"], f"Missing desktop frames: {val_desk['missingFrames']}"
    assert not val_mob["missingFrames"], f"Missing mobile frames: {val_mob['missingFrames']}"

    mp4_desk = assemble_mp4(DESK_DIR, OUT_DIR / "09-desktop-cinematic-preview.mp4")
    mp4_mob = assemble_mp4(MOB_DIR, OUT_DIR / "10-mobile-cinematic-preview.mp4")

    build_storyboard(DESK_DIR, OUT_DIR / "07-desktop-storyboard.png", (320, 180), 4, "DATRONIX '27 - THE AWAKENING DESKTOP STORYBOARD (960x540 @ 24fps | 7.5s)")
    build_storyboard(MOB_DIR, OUT_DIR / "08-mobile-storyboard.png", (216, 384), 4, "DATRONIX '27 - THE AWAKENING MOBILE STORYBOARD (540x960 @ 24fps | 7.5s)")

    handoff_d = build_handoff_comparison(
        OUT_DIR / "05-revelation-desktop.png",
        SCRATCH / "live_ref_desk_1920x1080_rawcanvas.png",
        OUT_DIR / "11-desktop-blender-vs-webgl-handoff.png",
        (640, 360),
        "DESKTOP 16:9",
    )
    handoff_m = build_handoff_comparison(
        OUT_DIR / "06-revelation-mobile.png",
        SCRATCH / "live_ref_mob_540x960_rawcanvas.png",
        OUT_DIR / "12-mobile-blender-vs-webgl-handoff.png",
        (360, 640),
        "MOBILE 9:16",
    )

    build_camera_path_diagram(WORK_DIR / "keyframes_stats.json", OUT_DIR / "13-camera-path-preview.png")
    build_review_html_overlay_preview(OUT_DIR / "14-revelation-html-overlay-preview.png")
    audio_info = synthesize_optional_audio(OUT_DIR / "awakening-preview-audio.wav")

    # Machine-Readable Handoff Manifest (Section 12.3)
    d_final_ck = kf_stats["cameraKeyframes"]["desktop"][-1]
    m_final_ck = kf_stats["cameraKeyframes"]["mobile"][-1]
    handoff_manifest = {
        "manifestVersion": "1.0.0-awakening-gate-b1",
        "approvedHeroBaselineCommit": "02a1fc8",
        "stableReleaseTag": "v0.2.0-hero-stable",
        "sourceAssets": {
            "masterBlend": "cinematic/.renders/anatomical_brain_r2_1_lookdev.blend",
            "awakeningDesktopBlend": "cinematic/.renders/awakening/gate-b1/awakening_gate_b1_desktop.blend",
            "awakeningMobileBlend": "cinematic/.renders/awakening/gate-b1/awakening_gate_b1_mobile.blend",
            "webglGlbLods": [
                "public/assets/brain/brain-high.glb",
                "public/assets/brain/brain-balanced.glb",
                "public/assets/brain/brain-mobile.glb",
            ],
            "webglNetworkBinary": "public/assets/brain/neural-network-r3.bin",
        },
        "coordinateConversion": {
            "blenderToThree": "three = (bl.x, bl.z, -bl.y)",
            "threeToBlender": "bl = (three.x, -three.z, three.y)",
            "sceneScale": 1.0,
        },
        "projection": {
            "type": "PERSPECTIVE",
            "verticalFovDeg": 42.0,
            "blenderSensorFit": "VERTICAL",
            "blenderSensorHeightMm": 24.0,
            "blenderFinalFocalLengthMm": 31.261,
        },
        "desktopFinalTransform": {
            "resolutionRef": [1920, 1080],
            "blenderCameraPos": d_final_ck["posBl"],
            "blenderCameraTarget": d_final_ck["targetBl"],
            "blenderCameraEulerDeg": d_final_ck["rotDegBl"],
            "threeCameraPos": [0.0, 0.0, 6.45],
            "threeBrainPos": [1.84869, 0.22, 0.0],
            "threeBrainEulerRad": [-0.045, -1.177, 0.0],
            "threeBrainScale": 2.04701,
            "aspectFramingNotes": "Three.js dynamically computes visibleHalfW and clamps brainTargetX/Scale across 1280x800 to 3840x2160 ultrawide; 16:9 Gate B2 video uses cover object-right framing matching NeuralBrainFallback.",
        },
        "mobileFinalTransform": {
            "resolutionRef": [540, 960],
            "blenderCameraPos": m_final_ck["posBl"],
            "blenderCameraTarget": m_final_ck["targetBl"],
            "blenderCameraEulerDeg": m_final_ck["rotDegBl"],
            "threeCameraPos": [0.0, 0.0, 6.95],
            "threeBrainPos": [0.05, -0.04, 0.0],
            "threeBrainEulerRad": [-0.045, -1.177, 0.0],
            "threeBrainScale": 1.2519,
            "aspectFramingNotes": "Mobile 9:16 video rendered natively centered (not cropped from desktop), preserving top wordmark & bottom countdown/CTA safe zones down to 320x568 and 390x844.",
        },
        "colorAndLighting": {
            "blenderViewTransform": "AgX",
            "blenderLook": "AgX - Medium High Contrast",
            "blenderFinalExposure": -0.18,
            "threeToneMapping": "ACESFilmicToneMapping",
            "threeExposure": 0.96,
            "blenderBloomApproximation": {"type": "CompositorBloom+Streaks", "threshold": 0.88, "strength": 0.48, "streaksStrength": 0.26},
            "threeBloom": {"strength": 0.24, "radius": 0.34, "threshold": 0.90},
            "knownRendererDifferences": [
                "Cycles volumetric glass cortex + AgX highlight rolloff renders deeper interior contrast than ACES Filmic real-time fresnel approximation",
                "Particle positions in WebGL neural-network-r3.bin match anatomical distribution deterministically via SEED 27022027, whereas dynamic ambient pulse phase cannot lock to exact wall-clock start across variable user decode times",
            ],
        },
        "deterministicSeed": 27022027,
        "timeline": {
            "fps": FPS,
            "totalFrames": TOTAL_FRAMES,
            "durationSeconds": DURATION_S,
            "finalFrameIndex": TOTAL_FRAMES,
            "finalFrameTimestampSec": DURATION_S,
            "htmlRevealTimingsSec": {
                "brainSettling": [5.5, 6.3],
                "wordmarkReveal": [6.15, 6.75],
                "institutionAndTagline": [6.45, 6.95],
                "dateAndCountdown": [6.75, 7.25],
                "navAndCtas": [6.95, 7.5],
            },
            "proposedCrossfadeSec": {
                "start": 6.8,
                "end": 7.5,
                "duration": 0.7,
                "syncRequirements": [
                    "HTMLVideoElement currentTime >= 6.80s & readyState >= 3",
                    "NeuralBrainScene GLBs/textures decoded & shader warmup compiled",
                    "At least 1 confirmed rendered WebGL frame (onSceneReady)",
                    "Hold final frame or matching poster if WebGL still initializing (never fade to black)",
                ],
            },
        },
        "fallbackPosters": {
            "desktop": "public/assets/brain/hero-poster-desktop.webp",
            "mobile": "public/assets/brain/hero-poster-mobile.webp",
        },
        "handoffMeasurements": {
            "desktop": handoff_d,
            "mobile": handoff_m,
        },
    }
    (OUT_DIR / "handoff-manifest.json").write_text(json.dumps(handoff_manifest, indent=2), encoding="utf-8")

    render_perf = {
        "gpu": kf_stats["gpuInfo"],
        "keyframes": kf_stats["keyframes"],
        "desktopSequence": {**desk_seq, "validation": val_desk, "mp4": mp4_desk},
        "mobileSequence": {**mob_seq, "validation": val_mob, "mp4": mp4_mob},
        "optionalAudio": audio_info,
        "futureGateB2Targets": {
            "desktop": {"resolution": [1920, 1080], "fps": 30, "frames": 225, "durationSec": 7.5, "samples": "64-128 Adaptive", "motionBlurShutter": 0.30, "targetSizeMB": "2-5"},
            "mobile": {"resolution": [1080, 1920], "fps": 30, "frames": 225, "durationSec": 7.5, "samples": "64-96 Adaptive", "motionBlurShutter": 0.30, "targetSizeMB": "1-2.5"},
        },
    }
    (OUT_DIR / "render-performance.json").write_text(json.dumps(render_perf, indent=2), encoding="utf-8")
    print("DELIVERABLES_COMPLETE", json.dumps({"mp4_desk": mp4_desk, "mp4_mob": mp4_mob, "audio": audio_info}), flush=True)


if __name__ == "__main__":
    main()
