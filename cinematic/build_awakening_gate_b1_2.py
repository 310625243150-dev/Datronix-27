"""
DATRONIX '27 — Gate B1.1: Cinematic Refinement & Seamless Blender-to-WebGL Handoff

Non-destructively extends the Gate R2.1 master scene:
  cinematic/.renders/anatomical_brain_r2_1_lookdev.blend
without modifying any runtime WebGL/Three.js files (02a1fc8) or Gate B1 artifacts.

Key Gate B1.1 Refinements:
  - Champagne-gold neural palette shift matching ACES Filmic live WebGL (gradual Acts I-III warm gold -> Acts IV-V champagne-ivory)
  - Translucent illuminated burgundy cortical core + gentle internal ember transmission (eliminates dark interior)
  - Higher brainstem upward fade + brighter champagne-gold brainstem/cerebellar filaments matching brainShaders.ts
  - Eliminates straight scattered motion-blur particle streaks; generates exact 02a1fc8 Catmull-Rom curved viewport streams & midground Bezier pulses
  - Deep obsidian-burgundy radial world matching DeepAtmosphere shader (meanR ~26 instead of uniform flat 62R)
  - Staged 5-act choreography: Spark -> Curved Convergence -> Progressive Formation -> Coordinated Awakening Climax -> Alive Revelation
  - Render dependency tracking manifest + fast lookdev / keyframes / motion-tests / resumable full sequence modes
"""

import argparse
import hashlib
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parent.parent
BLEND_R2_1 = ROOT / "cinematic" / ".renders" / "anatomical_brain_r2_1_lookdev.blend"
WORK_DIR = ROOT / "cinematic" / ".renders" / "awakening" / "gate-b1-2"
DESK_FRAMES_DIR = WORK_DIR / "desktop_frames"
MOB_FRAMES_DIR = WORK_DIR / "mobile_frames"
LOOKDEV_DIR = WORK_DIR / "lookdev"
BENCH_DIR = WORK_DIR / "benchmarks"
MOTION_DIR = WORK_DIR / "motion_tests"
BLEND_DESK = WORK_DIR / "awakening_gate_b1_2_desktop.blend"
BLEND_MOB = WORK_DIR / "awakening_gate_b1_2_mobile.blend"
REV_DIR = ROOT / "reviews" / "awakening" / "gate-b1-2"

RIG_VERSION = "1.2.0-gate-b1-2"
FPS = 30
DURATION_S = 7.5
TOTAL_FRAMES = 225
SEED = 27022027
BASELINE_COMMIT = "02a1fc8"

DEFAULT_CAL = {
    "desktop": {
        "final_exposure": 0.12,
        "world_strength": 0.92,
        "act5_em_mult": 1.18,
        "rev_bloom": 0.54,
        "rev_bloom_thresh": 0.72,
        "cortex_em": 0.14,
    },
    "mobile": {
        "final_exposure": 0.40,
        "world_strength": 1.15,
        "act5_em_mult": 1.54,
        "rev_bloom": 0.66,
        "rev_bloom_thresh": 0.68,
        "cortex_em": 0.24,
    },
}


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def smoothstep(e0, e1, x):
    t = clamp((x - e0) / max(e1 - e0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def smootherstep(e0, e1, x):
    t = clamp((x - e0) / max(e1 - e0, 1e-6), 0.0, 1.0)
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def seeded_js(seed: int) -> float:
    """Exact match of NeuralBrainScene.tsx deterministic LCG/sin hash."""
    x = math.sin(seed * 12.9898 + 78.233) * 43758.5453
    return x - math.floor(x)


def three_to_bl_vec(v):
    return Vector((float(v[0]), float(-v[2]), float(v[1])))


def compute_exact_handoff_camera(bx, by, cam_z, scale, yaw_rad, pitch_rad):
    rot_m = Euler((pitch_rad, yaw_rad, 0.0), "XYZ").to_matrix()
    inv_rot = rot_m.inverted()

    cam_pos_three = inv_rot @ Vector((-bx / scale, -by / scale, cam_z / scale))
    fwd_three = (inv_rot @ Vector((0.0, 0.0, -1.0))).normalized()
    up_three = (inv_rot @ Vector((0.0, 1.0, 0.0))).normalized()

    cam_pos_bl = three_to_bl_vec(cam_pos_three)
    fwd_bl = three_to_bl_vec(fwd_three).normalized()
    up_bl = three_to_bl_vec(up_three).normalized()
    x_axis = fwd_bl.cross(up_bl).normalized()
    y_axis = x_axis.cross(fwd_bl).normalized()
    z_axis = -fwd_bl
    rot_bl = Matrix((x_axis, y_axis, z_axis)).transposed().to_euler("XYZ")
    tgt_bl = cam_pos_bl + fwd_bl * (cam_z / scale)
    return {
        "posBl": cam_pos_bl,
        "rotEulerBl": rot_bl,
        "targetBl": tgt_bl,
        "rotMatrixThree": rot_m,
        "invRotThree": inv_rot,
        "three": {"bx": bx, "by": by, "camZ": cam_z, "scale": scale, "yawRad": yaw_rad, "pitchRad": pitch_rad},
    }


def three_world_to_bl_brain_local(pt_three_world: Vector, three_cfg: dict) -> Vector:
    """Maps a live Three.js world-space point (with brainGroup at bx,by,0) into Blender brain-local world coords."""
    bx = three_cfg["bx"]
    by = three_cfg["by"]
    scale = three_cfg["scale"]
    inv_rot = Euler((three_cfg["pitchRad"], three_cfg["yawRad"], 0.0), "XYZ").to_matrix().inverted()
    p_local_three = inv_rot @ ((pt_three_world - Vector((bx, by, 0.0))) / scale)
    return three_to_bl_vec(p_local_three)


def frame_lookat_camera(pos_bl, target_bl, roll_rad=0.0):
    fwd = (target_bl - pos_bl).normalized()
    world_up = Vector((0.0, 0.0, 1.0))
    if abs(fwd.dot(world_up)) > 0.98:
        world_up = Vector((0.0, 1.0, 0.0))
    x_axis = fwd.cross(world_up).normalized()
    y_axis = x_axis.cross(fwd).normalized()
    if abs(roll_rad) > 1e-6:
        rot_roll = Matrix.Rotation(roll_rad, 3, fwd)
        x_axis = (rot_roll @ x_axis).normalized()
        y_axis = (rot_roll @ y_axis).normalized()
    return Matrix((x_axis, y_axis, -fwd)).transposed().to_euler("XYZ")


def query_nvidia_stats():
    try:
        res = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.used,memory.total,utilization.gpu", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5, check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            parts = [p.strip() for p in res.stdout.strip().splitlines()[0].split(",")]
            if len(parts) >= 4:
                return {"gpuName": parts[0], "usedMiB": int(parts[1]), "totalMiB": int(parts[2]), "utilPct": int(parts[3])}
    except Exception:
        pass
    return None


def activate_cycles_gpu(scene):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    device_name, backend = "CPU", "CPU"
    for try_backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = try_backend
            prefs.get_devices()
            gpu_found = False
            for d in prefs.devices:
                use_d = d.type == try_backend
                d.use = use_d
                if use_d:
                    gpu_found = True
                    device_name = d.name
                    backend = try_backend
            if gpu_found:
                scene.cycles.device = "GPU"
                break
        except Exception:
            continue
    print(f"ACTIVE_CYCLES_BACKEND backend={backend} device={device_name} scene_device={scene.cycles.device}", flush=True)
    return {"backend": backend, "deviceName": device_name}


def setup_optix_render(
    scene,
    res_x,
    res_y,
    samples=32,
    adaptive_thresh=0.02,
    denoiser="OPTIX",
    filter_width=1.25,
    use_motion_blur=False,
    shutter=0.30,
):
    gpu_meta = activate_cycles_gpu(scene)
    device_name = gpu_meta["deviceName"]
    backend = gpu_meta["backend"]

    scene.render.use_persistent_data = True
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = adaptive_thresh > 0.0
    scene.cycles.adaptive_threshold = adaptive_thresh
    if denoiser and denoiser.upper() != "NONE":
        scene.cycles.use_denoising = True
        try:
            scene.cycles.denoiser = denoiser.upper()
        except Exception:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
    else:
        scene.cycles.use_denoising = False
    scene.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    scene.cycles.filter_width = float(filter_width)
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 18
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 2.0
    scene.cycles.volume_max_steps = 12
    scene.cycles.sample_clamp_direct = 16.0
    scene.cycles.sample_clamp_indirect = 5.0
    scene.render.use_motion_blur = bool(use_motion_blur)
    scene.render.motion_blur_position = "CENTER"
    scene.render.motion_blur_shutter = float(shutter)

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES
    scene.render.fps = FPS

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.18
    return {"backend": backend, "deviceName": device_name}


def inject_material_reveal_gate(mat, node_name="AwakeningReveal", radial_feather=0.0, core_pos=(0.0, 0.0, 0.10), max_r=1.35):
    nt = mat.node_tree
    if not nt:
        return None
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if not out or not out.inputs["Surface"].is_linked:
        return None
    orig_socket = out.inputs["Surface"].links[0].from_socket
    for lk in list(out.inputs["Surface"].links):
        nt.links.remove(lk)

    val = nt.nodes.new("ShaderNodeValue")
    val.name = node_name
    val.outputs[0].default_value = 1.0

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.name = f"{node_name}_Mix"
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(orig_socket, mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    if radial_feather > 0.0:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        sub = nt.nodes.new("ShaderNodeVectorMath")
        sub.operation = "SUBTRACT"
        sub.inputs[1].default_value = core_pos
        length_n = nt.nodes.new("ShaderNodeVectorMath")
        length_n.operation = "LENGTH"
        div_n = nt.nodes.new("ShaderNodeMath")
        div_n.operation = "DIVIDE"
        div_n.inputs[1].default_value = max_r

        scale_rev = nt.nodes.new("ShaderNodeMath")
        scale_rev.operation = "MULTIPLY"
        scale_rev.inputs[1].default_value = 1.0 + radial_feather

        diff = nt.nodes.new("ShaderNodeMath")
        diff.operation = "SUBTRACT"

        inv_f = nt.nodes.new("ShaderNodeMath")
        inv_f.operation = "DIVIDE"
        inv_f.use_clamp = True
        inv_f.inputs[1].default_value = max(radial_feather, 0.05)

        nt.links.new(geo.outputs["Position"], sub.inputs[0])
        nt.links.new(sub.outputs["Vector"], length_n.inputs[0])
        nt.links.new(length_n.outputs["Value"], div_n.inputs[0])
        nt.links.new(val.outputs[0], scale_rev.inputs[0])
        nt.links.new(scale_rev.outputs["Value"], diff.inputs[0])
        nt.links.new(div_n.outputs["Value"], diff.inputs[1])
        nt.links.new(diff.outputs["Value"], inv_f.inputs[0])
        nt.links.new(inv_f.outputs["Value"], mix.inputs["Fac"])
    else:
        nt.links.new(val.outputs[0], mix.inputs["Fac"])
    return val


def calibrate_champagne_and_cortex_materials(cal: dict):
    """
    Gate B1.2 Photometric Calibration:
      1. Preserves champagne-gold + royal-ivory WebGL neural ramps with richer G/B warmth
      2. Lifts ruby-crimson internal cortical backscatter/emission to match WebGL interior luminance (no muddy brown shadows)
      3. Preserves double-ended StemTipFadeRamp
    """
    def set_ramp_colors(mat_name, ramp_name, stops):
        m = bpy.data.materials.get(mat_name)
        if not m or not m.node_tree:
            return
        r = m.node_tree.nodes.get(ramp_name)
        if not r:
            return
        elems = r.color_ramp.elements
        while len(elems) > len(stops):
            elems.remove(elems[-1])
        while len(elems) < len(stops):
            elems.new(0.5)
        for elem, (pos, col) in zip(elems, stops):
            elem.position = pos
            elem.color = col

    # 1. Champagne-Gold & Royal-Ivory Neural Pathway Ramps (true #F5E6B8 / #FFF5ED brilliance)
    set_ramp_colors("Mat_PrimaryTrunk", "Color Ramp", [
        (0.00, (0.98, 0.62, 0.20, 1.0)),
        (0.50, (1.00, 0.84, 0.46, 1.0)),
        (0.94, (1.00, 0.95, 0.82, 1.0)),
    ])
    set_ramp_colors("Mat_SecondaryBranch", "Color Ramp", [
        (0.00, (1.00, 0.85, 0.48, 1.0)),
        (0.45, (1.00, 0.70, 0.28, 1.0)),
        (0.96, (0.78, 0.40, 0.12, 1.0)),
    ])
    set_ramp_colors("Mat_TertiaryMicro", "Color Ramp", [
        (0.00, (0.70, 0.36, 0.10, 1.0)),
        (0.50, (1.00, 0.78, 0.38, 1.0)),
        (1.00, (0.70, 0.36, 0.10, 1.0)),
    ])
    set_ramp_colors("Mat_CerebStemFiber", "Color Ramp", [
        (0.00, (0.88, 0.52, 0.16, 1.0)),
        (0.50, (1.00, 0.85, 0.48, 1.0)),
        (1.00, (0.88, 0.52, 0.16, 1.0)),
    ])
    set_ramp_colors("Mat_StemTipFiber", "Color Ramp", [
        (0.00, (1.00, 0.86, 0.52, 1.0)),
        (0.48, (1.00, 0.70, 0.28, 1.0)),
        (0.96, (0.68, 0.34, 0.10, 1.0)),
    ])
    set_ramp_colors("Mat_GoldenParticles", "Color Ramp", [
        (0.00, (0.98, 0.62, 0.20, 1.0)),
        (0.52, (1.00, 0.85, 0.48, 1.0)),
        (0.94, (1.00, 0.96, 0.86, 1.0)),
    ])

    m_halo = bpy.data.materials.get("Mat_SynapticHalo")
    if m_halo and m_halo.node_tree:
        he = m_halo.node_tree.nodes.get("HubHaloEmission")
        if he:
            he.inputs["Color"].default_value = (1.0, 0.76, 0.38, 1.0)
            he.inputs["Strength"].default_value = 4.2

    # 2. Translucent Ruby-Burgundy Cortex Interior (preserves obsidian fold contrast + radiant center)
    c_em = float(cal.get("cortex_em", 0.14))
    for m_name, transp_col, vol_dens, rim_col, is_stem in (
        ("Mat_AnatomicalCortex", (0.58, 0.18, 0.22, 1.0), 0.34, (1.0, 0.72, 0.32, 1.0), False),
        ("Mat_AnatomicalBrainstem", (0.60, 0.20, 0.20, 1.0), 0.20, (1.0, 0.74, 0.34, 1.0), True),
    ):
        m = bpy.data.materials.get(m_name)
        if not m or not m.node_tree:
            continue
        nt = m.node_tree
        tr = next((n for n in nt.nodes if n.type == "BSDF_TRANSPARENT"), None)
        if tr:
            tr.inputs["Color"].default_value = transp_col
        va = next((n for n in nt.nodes if n.type == "VOLUME_ABSORPTION"), None)
        if va:
            va.inputs["Color"].default_value = (0.50, 0.08, 0.12, 1.0)
            va.inputs["Density"].default_value = vol_dens
        rim = nt.nodes.get("AnatomicalRimEmission")
        if rim:
            rim.inputs["Color"].default_value = rim_col
        pr = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if pr:
            pr.inputs["Subsurface Weight"].default_value = 0.14
            pr.inputs["Specular IOR Level"].default_value = 0.20
            pr.inputs["Emission Color"].default_value = (0.28, 0.028, 0.052, 1.0)
            pr.inputs["Emission Strength"].default_value = c_em if not is_stem else (c_em * 0.42)
        tm = nt.nodes.get("TransparencyMixRamp")
        if tm:
            tm.color_ramp.elements[0].color = (0.14, 0.14, 0.14, 1.0)
            tm.color_ramp.elements[-1].color = (0.44 if not is_stem else 0.22, 0.44 if not is_stem else 0.22, 0.44 if not is_stem else 0.22, 1.0)
        if is_stem:
            set_ramp_colors(m_name, "StemTipFadeRamp", [
                (0.42, (0.0, 0.0, 0.0, 1.0)),
                (0.66, (1.0, 1.0, 1.0, 1.0)),
                (0.84, (1.0, 1.0, 1.0, 1.0)),
                (0.95, (0.0, 0.0, 0.0, 1.0)),
            ])


def build_webgl_catmull_rom_streams(scene, composition: str, three_cfg: dict):
    """
    Recreates the EXACT approved 02a1fc8 NeuralBrainScene.tsx buildAmbientViewportStreams &
    curved Convergence inflow trajectories in Blender world space using Blender Catmull-Rom/NURBS curves!
    """
    is_mobile = composition == "mobile"
    stream_count = 12 if is_mobile else 22

    def catmull_rom_chain(pts_ctrl, n_samples=36):
        """Matches THREE.CatmullRomCurve3 interpolation across all segments (p0 -> p1 -> p2 -> p3)."""
        ext_start = 2.0 * pts_ctrl[0] - pts_ctrl[1]
        ext_end = 2.0 * pts_ctrl[-1] - pts_ctrl[-2]
        padded = [ext_start] + list(pts_ctrl) + [ext_end]
        num_segs = len(pts_ctrl) - 1
        out_pts = []
        for s in range(n_samples + 1):
            u_tot = (s / float(n_samples)) * num_segs
            seg_i = min(num_segs - 1, int(math.floor(u_tot)))
            t = u_tot - seg_i
            c0, c1, c2, c3 = padded[seg_i], padded[seg_i + 1], padded[seg_i + 2], padded[seg_i + 3]
            t2, t3 = t * t, t * t * t
            pt = 0.5 * (
                (2.0 * c1)
                + (-c0 + c2) * t
                + (2.0 * c0 - 5.0 * c1 + 4.0 * c2 - c3) * t2
                + (-c0 + 3.0 * c1 - 3.0 * c2 + c3) * t3
            )
            out_pts.append(pt)
        return out_pts

    # Create tapered curved ambient streams mapped directly into final Three.js viewport -> Blender brain-local space
    curve_data = bpy.data.curves.new("Layer7_WebGLAmbientStreamsData", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = 1.0
    curve_data.bevel_resolution = 2
    curve_data.resolution_u = 16

    for i in range(stream_count):
        r0 = seeded_js(i * 11 + 101)
        r1 = seeded_js(i * 11 + 103)
        r2 = seeded_js(i * 11 + 107)
        r3 = seeded_js(i * 11 + 109)

        anchor_x = 0.05 if is_mobile else 1.85
        anchor_y = 0.0 if is_mobile else 0.22
        arc_bow = (r0 - 0.5) * (1.8 if is_mobile else 2.6)
        y_start = (r1 - 0.5) * (5.0 if is_mobile else 6.4)
        y_end = (r2 - 0.5) * (4.8 if is_mobile else 6.2)
        rim_angle = (i / float(stream_count)) * math.pi * 2.0 + r3 * 0.4

        p0 = Vector(((-3.4 - r1 * 1.4) if is_mobile else (-9.8 - r1 * 3.2), y_start, -2.4 + r3 * 2.0))
        p1 = Vector((-1.1 if is_mobile else (-2.6 + r0 * 1.6), y_start * 0.52 + anchor_y * 0.48 + arc_bow, -0.9 + (r1 - 0.5) * 1.1))
        p2 = Vector((anchor_x + math.cos(rim_angle) * (0.65 if is_mobile else 1.05), anchor_y + math.sin(rim_angle) * (0.55 if is_mobile else 0.85), (r2 - 0.5) * 0.8))
        p3 = Vector(((3.5 + r0 * 1.5) if is_mobile else (anchor_x + 4.4 + r0 * 5.8), y_end, -2.0 + r2 * 2.2))

        # Mirror Mobile currentsGroupRotationZ (~0.36 rad) & wider portrait spread (0.78, 1.28)
        pts_three = catmull_rom_chain([p0, p1, p2, p3], 96)
        if is_mobile:
            rot_mob = Matrix.Rotation(0.36, 3, "Z")
            pts_three = [rot_mob @ Vector((pt.x * 0.78, pt.y * 1.28, pt.z)) for pt in pts_three]

        sp = curve_data.splines.new("POLY")
        sp.points.add(len(pts_three) - 1)
        # Silky ultra-fine optical ribbons matching NeuralBrainScene.tsx ambient streams + text-zone attenuation
        base_r = ((0.0038 + r3 * 0.0016) if not is_mobile else (0.0028 + r3 * 0.0012)) / three_cfg["scale"]
        min_r = (0.0028 if not is_mobile else 0.0022) / three_cfg["scale"]
        for k, p3_w in enumerate(pts_three):
            p_bl = three_world_to_bl_brain_local(p3_w, three_cfg)
            u = k / float(len(pts_three) - 1)
            taper = math.sin(u * math.pi)
            ui_att = 1.0
            if not is_mobile and p3_w.x < -0.4 and abs(p3_w.y + 0.05) < 1.8:
                ui_att = 0.36
            sp.points[k].co = (p_bl.x, p_bl.y, p_bl.z, 1.0)
            sp.points[k].radius = max(base_r * (0.72 + 0.28 * taper), min_r) * ui_att

    # Shader: continuous soft champagne-gold baseline filament + smooth moving packet highlight (NO chopped dashes!)
    m_amb = bpy.data.materials.new("Mat_WebGLAmbientStreams")
    m_amb.use_nodes = True
    nt = m_amb.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    em = nt.nodes.new("ShaderNodeEmission")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_obj = nt.nodes.new("ShaderNodeSeparateXYZ")
    phase_v = nt.nodes.new("ShaderNodeValue")
    phase_v.name = "AmbStreamPhase"
    phase_v.outputs[0].default_value = 0.0

    # Vary packet phase per stream using spline Object Z/Y position so pulses spread across full viewport
    y_mul = nt.nodes.new("ShaderNodeMath")
    y_mul.operation = "MULTIPLY"
    y_mul.inputs[1].default_value = 0.37
    ph_add = nt.nodes.new("ShaderNodeMath")
    ph_add.operation = "ADD"

    # Continuous u - (phase + z*0.37) wrapped to [0..1]
    sub = nt.nodes.new("ShaderNodeMath")
    sub.operation = "SUBTRACT"
    mod1 = nt.nodes.new("ShaderNodeMath")
    mod1.operation = "FRACT"

    # Long smooth pulse packet (0.72..0.98) + persistent subtle baseline (0.28) along full curve!
    pkt_ramp = nt.nodes.new("ShaderNodeValToRGB")
    pkt_ramp.color_ramp.elements[0].position = 0.72
    pkt_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e_pk = pkt_ramp.color_ramp.elements.new(0.92)
    e_pk.color = (1.0, 1.0, 1.0, 1.0)
    pkt_ramp.color_ramp.elements[-1].position = 0.995
    pkt_ramp.color_ramp.elements[-1].color = (0.0, 0.0, 0.0, 1.0)

    # Bell taper along spline UV.x so tails stay delicately visible across full viewport edges
    bell_ramp = nt.nodes.new("ShaderNodeValToRGB")
    bell_ramp.color_ramp.elements[0].position = 0.0
    bell_ramp.color_ramp.elements[0].color = (0.25, 0.25, 0.25, 1.0)
    b1 = bell_ramp.color_ramp.elements.new(0.05)
    b1.color = (1.0, 1.0, 1.0, 1.0)
    b2 = bell_ramp.color_ramp.elements.new(0.95)
    b2.color = (1.0, 1.0, 1.0, 1.0)
    bell_ramp.color_ramp.elements[-1].position = 1.0
    bell_ramp.color_ramp.elements[-1].color = (0.25, 0.25, 0.25, 1.0)

    # Alpha = bell * (0.34 + 0.66 * packet) -> delicate ambient optical trails + bright moving champagne pulses
    mul_pkt = nt.nodes.new("ShaderNodeMath")
    mul_pkt.operation = "MULTIPLY"
    mul_pkt.inputs[1].default_value = 0.66
    add_base = nt.nodes.new("ShaderNodeMath")
    add_base.operation = "ADD"
    add_base.inputs[1].default_value = 0.34
    alpha_mul = nt.nodes.new("ShaderNodeMath")
    alpha_mul.operation = "MULTIPLY"

    # Color blends metallicGold (base) -> champagne-ivory (packet)
    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    col_mix.inputs["A"].default_value = (0.98, 0.62, 0.16, 1.0)
    col_mix.inputs["B"].default_value = (1.00, 0.94, 0.80, 1.0)

    # Strength = 0.85 + 2.75 * packet
    str_mul = nt.nodes.new("ShaderNodeMath")
    str_mul.operation = "MULTIPLY"
    str_mul.inputs[1].default_value = 2.75
    str_add = nt.nodes.new("ShaderNodeMath")
    str_add.operation = "ADD"
    str_add.inputs[1].default_value = 0.85

    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], sep_obj.inputs["Vector"])
    nt.links.new(sep_obj.outputs["Z"], y_mul.inputs[0])
    nt.links.new(phase_v.outputs[0], ph_add.inputs[0])
    nt.links.new(y_mul.outputs["Value"], ph_add.inputs[1])
    nt.links.new(sep.outputs["X"], sub.inputs[0])
    nt.links.new(ph_add.outputs["Value"], sub.inputs[1])
    nt.links.new(sub.outputs["Value"], mod1.inputs[0])
    nt.links.new(mod1.outputs["Value"], pkt_ramp.inputs["Fac"])
    nt.links.new(sep.outputs["X"], bell_ramp.inputs["Fac"])

    nt.links.new(pkt_ramp.outputs["Color"], mul_pkt.inputs[0])
    nt.links.new(mul_pkt.outputs["Value"], add_base.inputs[0])
    nt.links.new(bell_ramp.outputs["Color"], alpha_mul.inputs[0])
    nt.links.new(add_base.outputs["Value"], alpha_mul.inputs[1])
    nt.links.new(alpha_mul.outputs["Value"], mix_sh.inputs["Fac"])

    nt.links.new(pkt_ramp.outputs["Color"], col_mix.inputs["Factor"])
    nt.links.new(col_mix.outputs["Result"], em.inputs["Color"])
    nt.links.new(pkt_ramp.outputs["Color"], str_mul.inputs[0])
    nt.links.new(str_mul.outputs["Value"], str_add.inputs[0])
    nt.links.new(str_add.outputs["Value"], em.inputs["Strength"])

    nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    curve_data.materials.append(m_amb)
    amb_obj = bpy.data.objects.new("Layer7_WebGLAmbientStreams", curve_data)
    scene.collection.objects.link(amb_obj)
    return amb_obj, m_amb


def build_awakening_elements(scene, composition: str, three_cfg: dict, cal: dict):
    rng = np.random.default_rng(SEED)
    old_bg = bpy.data.objects.get("CrimsonAtmosphericBackdrop")
    if old_bg:
        old_bg.hide_render = True
        old_bg.hide_viewport = True

    # Tune Gate R2.1 orbital DataStreams too: soften contrast so long curved WebGL streams & orbital ribbons match seamlessly
    m_ds = bpy.data.materials.get("Mat_DataStreams")
    if m_ds and m_ds.node_tree:
        nt_d = m_ds.node_tree
        r0 = nt_d.nodes.get("Color Ramp")
        if r0 and len(r0.color_ramp.elements) >= 3:
            r0.color_ramp.elements[1].color = (0.34, 0.34, 0.34, 1.0)

    # 1. Procedural 360-deg Deep Obsidian-Burgundy World matching WebGL DeepAtmosphere luminance & gradient
    world = scene.world or bpy.data.worlds.new("AwakeningWorld_B1_2")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wbg = wnt.nodes.new("ShaderNodeBackground")
    wbg.inputs["Strength"].default_value = float(cal.get("world_strength", 1.0))

    wtex = wnt.nodes.new("ShaderNodeTexCoord")
    wvec = wnt.nodes.new("ShaderNodeTexNoise")
    wvec.inputs["Scale"].default_value = 1.9
    wvec.inputs["Detail"].default_value = 4.0

    fwd_bl = three_to_bl_vec(three_cfg["invRotThree"] @ Vector((0.0, 0.0, -1.0))).normalized() if "invRotThree" in three_cfg else Vector((-0.90, 0.38, -0.05)).normalized()
    wdot = wnt.nodes.new("ShaderNodeVectorMath")
    wdot.operation = "DOT_PRODUCT"
    wdot.inputs[1].default_value = (fwd_bl.x, fwd_bl.y, fwd_bl.z)

    wmul_n = wnt.nodes.new("ShaderNodeMath")
    wmul_n.operation = "MULTIPLY"
    wmul_n.inputs[1].default_value = 0.22

    wadd = wnt.nodes.new("ShaderNodeMath")
    wadd.operation = "ADD"
    wadd.use_clamp = True

    wramp = wnt.nodes.new("ShaderNodeValToRGB")
    wramp.color_ramp.elements[0].position = 0.0
    wramp.color_ramp.elements[0].color = (0.0014, 0.0005, 0.0008, 1.0)  # True deep #0D0809 periphery vignette
    e1 = wramp.color_ramp.elements.new(0.42)
    e1.color = (0.0110, 0.0016, 0.0032, 1.0)  # Deep Burgundy (#241015) transition
    wramp.color_ramp.elements[-1].position = 0.92
    wramp.color_ramp.elements[-1].color = (0.0680, 0.0044, 0.0125, 1.0)  # Focused Crimson halo behind brain

    w_reveal_mul = wnt.nodes.new("ShaderNodeMix")
    w_reveal_mul.data_type = "RGBA"
    w_reveal_mul.name = "WorldRevealMix"
    w_reveal_mul.inputs["A"].default_value = (0.0003, 0.00015, 0.00025, 1.0)
    w_reveal_mul.inputs["Factor"].default_value = 0.0

    wnt.links.new(wtex.outputs["Generated"], wvec.inputs["Vector"])
    wnt.links.new(wtex.outputs["Generated"], wdot.inputs[0])
    wnt.links.new(wvec.outputs["Fac"], wmul_n.inputs[0])
    wnt.links.new(wdot.outputs["Value"], wadd.inputs[0])
    wnt.links.new(wmul_n.outputs["Value"], wadd.inputs[1])
    wnt.links.new(wadd.outputs["Value"], wramp.inputs["Fac"])
    wnt.links.new(wramp.outputs["Color"], w_reveal_mul.inputs["B"])
    wnt.links.new(w_reveal_mul.outputs["Result"], wbg.inputs["Color"])
    wnt.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

    # 2. Act I Macro Spark Rig (minimal champagne seed spark + delicate ambient field)
    spark_loc = Vector((0.0, 0.0, 0.12))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=0.0038, location=spark_loc)
    spark_core = bpy.context.active_object
    spark_core.name = "AwakeningSpark_Core"
    for p in spark_core.data.polygons:
        p.use_smooth = True
    m_spark = bpy.data.materials.new("Mat_AwakeningSpark")
    m_spark.use_nodes = True
    snt = m_spark.node_tree
    snt.nodes.clear()
    sout = snt.nodes.new("ShaderNodeOutputMaterial")
    s_em = snt.nodes.new("ShaderNodeEmission")
    s_em.name = "SparkEmission"
    s_em.inputs["Color"].default_value = (1.0, 0.86, 0.56, 1.0)  # Champagne-gold Spark
    s_em.inputs["Strength"].default_value = 24.0
    s_tr = snt.nodes.new("ShaderNodeBsdfTransparent")
    s_mix = snt.nodes.new("ShaderNodeMixShader")
    s_mix.name = "SparkRevealMix"
    snt.links.new(s_tr.outputs["BSDF"], s_mix.inputs[1])
    snt.links.new(s_em.outputs["Emission"], s_mix.inputs[2])
    snt.links.new(s_mix.outputs["Shader"], sout.inputs["Surface"])
    spark_core.data.materials.append(m_spark)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=28, radius=0.085, location=spark_loc)
    spark_halo = bpy.context.active_object
    spark_halo.name = "AwakeningSpark_Halo"
    for p in spark_halo.data.polygons:
        p.use_smooth = True
    m_shalo = bpy.data.materials.new("Mat_AwakeningSparkHalo")
    m_shalo.use_nodes = True
    hnt = m_shalo.node_tree
    hnt.nodes.clear()
    hout = hnt.nodes.new("ShaderNodeOutputMaterial")
    hlw = hnt.nodes.new("ShaderNodeLayerWeight")
    hlw.inputs["Blend"].default_value = 0.82
    h_inv = hnt.nodes.new("ShaderNodeMath")
    h_inv.operation = "SUBTRACT"
    h_inv.inputs[0].default_value = 1.0
    h_inv.use_clamp = True
    h_pow = hnt.nodes.new("ShaderNodeMath")
    h_pow.operation = "POWER"
    h_pow.inputs[1].default_value = 7.0
    hem = hnt.nodes.new("ShaderNodeEmission")
    hem.name = "SparkHaloEmission"
    hem.inputs["Color"].default_value = (1.0, 0.62, 0.16, 1.0)
    hem.inputs["Strength"].default_value = 1.35
    htr = hnt.nodes.new("ShaderNodeBsdfTransparent")
    hmix = hnt.nodes.new("ShaderNodeMixShader")
    h_fade = hnt.nodes.new("ShaderNodeMath")
    h_fade.operation = "MULTIPLY"
    h_fade.name = "SparkHaloAlpha"
    h_fade.inputs[1].default_value = 1.0
    hnt.links.new(hlw.outputs["Facing"], h_inv.inputs[1])
    hnt.links.new(h_inv.outputs["Value"], h_pow.inputs[0])
    hnt.links.new(h_pow.outputs["Value"], h_fade.inputs[0])
    hnt.links.new(h_fade.outputs["Value"], hmix.inputs["Fac"])
    hnt.links.new(htr.outputs["BSDF"], hmix.inputs[1])
    hnt.links.new(hem.outputs["Emission"], hmix.inputs[2])
    hnt.links.new(hmix.outputs["Shader"], hout.inputs["Surface"])
    spark_halo.data.materials.append(m_shalo)

    # Spark surrounding microscopic particles
    octa_v = [(0, 0, 1), (1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, -1)]
    octa_f = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)]
    micro_v, micro_f = [], []
    for _ in range(340):
        vec = Vector(rng.normal(0.0, 1.0, 3)).normalized()
        rr = float(rng.uniform(0.06, 0.65) ** 1.15)
        p = spark_loc + vec * rr
        pr = float(rng.uniform(0.00028, 0.00062))
        b = len(micro_v)
        for ox, oy, oz in octa_v:
            micro_v.append((p.x + ox * pr, p.y + oy * pr, p.z + oz * pr))
        for f0, f1, f2 in octa_f:
            micro_f.append((b + f0, b + f1, b + f2))
    micro_mesh = bpy.data.meshes.new("Layer7_SparkMicroFieldMesh")
    micro_mesh.from_pydata(micro_v, [], micro_f)
    micro_mesh.update()
    micro_obj = bpy.data.objects.new("Layer7_SparkMicroField", micro_mesh)
    scene.collection.objects.link(micro_obj)
    m_micro = bpy.data.materials.new("Mat_SparkMicroField")
    m_micro.use_nodes = True
    mnt = m_micro.node_tree
    mnt.nodes.clear()
    mout = mnt.nodes.new("ShaderNodeOutputMaterial")
    mem = mnt.nodes.new("ShaderNodeEmission")
    mem.name = "MicroEmission"
    mem.inputs["Color"].default_value = (1.0, 0.78, 0.34, 1.0)
    mem.inputs["Strength"].default_value = 5.5
    mtr = mnt.nodes.new("ShaderNodeBsdfTransparent")
    mmix = mnt.nodes.new("ShaderNodeMixShader")
    mmix.name = "MicroRevealMix"
    mnt.links.new(mtr.outputs["BSDF"], mmix.inputs[1])
    mnt.links.new(mem.outputs["Emission"], mmix.inputs[2])
    mnt.links.new(mmix.outputs["Shader"], mout.inputs["Surface"])
    micro_obj.data.materials.append(m_micro)

    # 3A. Act II Coordinated Curved Inward Convergence Streams (30 long smooth logarithmic arcs flowing to core)
    conv_curve = bpy.data.curves.new("Layer7_ConvergenceStreamsData", type="CURVE")
    conv_curve.dimensions = "3D"
    conv_curve.bevel_depth = 1.0
    conv_curve.bevel_resolution = 1
    conv_curve.resolution_u = 18
    m_conv = bpy.data.materials["Mat_DataStreams"].copy()
    m_conv.name = "Mat_ConvergenceStreams"
    conv_curve.materials.append(m_conv)
    for i in range(30):
        ang0 = (i / 30.0) * math.pi * 2.0 + float(rng.uniform(-0.10, 0.10))
        elev = float(rng.uniform(-0.65, 0.65))
        sp = conv_curve.splines.new("NURBS")
        ctrl = []
        for s_idx, rr in enumerate((4.2, 2.5, 1.15, 0.32, 0.08)):
            ang = ang0 + s_idx * 0.42
            pt = spark_loc + Vector((math.cos(ang) * rr * 0.72, math.sin(ang) * rr * 0.95, elev * rr * 0.28))
            ctrl.append((pt, 0.00024 * math.sin((s_idx + 0.5) / 5.0 * math.pi)))
        sp.points.add(len(ctrl) - 1)
        sp.use_endpoint_u = True
        sp.order_u = 4
        for k, (pt, rad) in enumerate(ctrl):
            sp.points[k].co = (pt.x, pt.y, pt.z, 1.0)
            sp.points[k].radius = rad
    conv_obj = bpy.data.objects.new("Layer7_ConvergenceStreams", conv_curve)
    scene.collection.objects.link(conv_obj)

    # 3B. Exact 02a1fc8 WebGL Catmull-Rom Ambient Streams
    amb_obj, m_amb = build_webgl_catmull_rom_streams(scene, composition, three_cfg)

    # 3C. Fine Subtle Distant Dust Motes (static subtle drift, zero motion-blur straight streaks!)
    env_v, env_f = [], []
    for _ in range(420):
        vec = Vector(rng.normal(0.0, 1.0, 3)).normalized()
        rr = float(rng.uniform(1.3, 5.4))
        p = Vector((vec.x * rr * 0.9, vec.y * rr * 1.35, vec.z * rr * 0.75))
        pr = float(rng.uniform(0.0008, 0.0019))
        b = len(env_v)
        for ox, oy, oz in octa_v:
            env_v.append((p.x + ox * pr, p.y + oy * pr, p.z + oz * pr))
        for f0, f1, f2 in octa_f:
            env_f.append((b + f0, b + f1, b + f2))
    env_mesh = bpy.data.meshes.new("Layer7_ExpandedParticlesMesh")
    env_mesh.from_pydata(env_v, [], env_f)
    env_mesh.update()
    env_obj = bpy.data.objects.new("Layer7_ExpandedParticles", env_mesh)
    scene.collection.objects.link(env_obj)
    m_env_p = bpy.data.materials["Mat_GoldenParticles"].copy()
    m_env_p.name = "Mat_ExpandedParticles"
    env_obj.data.materials.append(m_env_p)

    return {
        "world": world,
        "spark_core": spark_core,
        "spark_halo": spark_halo,
        "micro_obj": micro_obj,
        "conv_streams": conv_obj,
        "amb_streams": amb_obj,
        "env_particles": env_obj,
        "mat_spark": m_spark,
        "mat_spark_halo": m_shalo,
        "mat_micro": m_micro,
        "mat_conv_streams": m_conv,
        "mat_amb_streams": m_amb,
        "mat_env_particles": m_env_p,
    }


def configure_five_act_animation(scene, extras, cal: dict):
    mats = {
        "cortex": bpy.data.materials["Mat_AnatomicalCortex"],
        "stem": bpy.data.materials["Mat_AnatomicalBrainstem"],
        "primary": bpy.data.materials["Mat_PrimaryTrunk"],
        "secondary": bpy.data.materials["Mat_SecondaryBranch"],
        "tertiary": bpy.data.materials["Mat_TertiaryMicro"],
        "cereb": bpy.data.materials["Mat_CerebStemFiber"],
        "stem_tip": bpy.data.materials["Mat_StemTipFiber"],
        "streams": bpy.data.materials["Mat_DataStreams"],
        "conv_streams": extras["mat_conv_streams"],
        "amb_streams": extras["mat_amb_streams"],
        "particles": bpy.data.materials["Mat_GoldenParticles"],
        "env_particles": extras["mat_env_particles"],
        "bokeh": bpy.data.materials["Mat_SoftBokeh"],
        "hub_hero": bpy.data.materials["Mat_hub_core_hero"],
        "hub_mid": bpy.data.materials["Mat_hub_core_mid"],
        "hub_minor": bpy.data.materials["Mat_hub_core_minor"],
        "hub_halo": bpy.data.materials["Mat_SynapticHalo"],
    }

    rev_nodes = {
        "primary": inject_material_reveal_gate(mats["primary"], "AwakeningReveal", radial_feather=0.22),
        "secondary": inject_material_reveal_gate(mats["secondary"], "AwakeningReveal", radial_feather=0.28),
        "cortex": inject_material_reveal_gate(mats["cortex"], "AwakeningReveal", radial_feather=0.20),
        "tertiary": inject_material_reveal_gate(mats["tertiary"], "AwakeningReveal", radial_feather=0.25),
        "hub_hero": inject_material_reveal_gate(mats["hub_hero"], "AwakeningReveal", radial_feather=0.0),
        "hub_mid": inject_material_reveal_gate(mats["hub_mid"], "AwakeningReveal", radial_feather=0.0),
        "hub_minor": inject_material_reveal_gate(mats["hub_minor"], "AwakeningReveal", radial_feather=0.0),
        "hub_halo": inject_material_reveal_gate(mats["hub_halo"], "AwakeningReveal", radial_feather=0.0),
        "particles": inject_material_reveal_gate(mats["particles"], "AwakeningReveal", radial_feather=0.35),
        "cereb": inject_material_reveal_gate(mats["cereb"], "AwakeningReveal", radial_feather=0.22, core_pos=(0.0, 0.45, -0.45)),
        "stem": inject_material_reveal_gate(mats["stem"], "AwakeningReveal", radial_feather=0.20, core_pos=(0.0, 0.20, -0.55)),
        "stem_tip": inject_material_reveal_gate(mats["stem_tip"], "AwakeningReveal", radial_feather=0.22, core_pos=(0.0, 0.20, -0.55)),
        "streams": inject_material_reveal_gate(mats["streams"], "AwakeningReveal", radial_feather=0.0),
        "conv_streams": inject_material_reveal_gate(mats["conv_streams"], "AwakeningReveal", radial_feather=0.0),
        "amb_streams": inject_material_reveal_gate(mats["amb_streams"], "AwakeningReveal", radial_feather=0.0),
        "env_particles": inject_material_reveal_gate(mats["env_particles"], "AwakeningReveal", radial_feather=0.0),
        "bokeh": inject_material_reveal_gate(mats["bokeh"], "AwakeningReveal", radial_feather=0.0),
    }

    vol_nodes = {}
    for k in ("cortex", "stem"):
        va = next((n for n in mats[k].node_tree.nodes if n.type == "VOLUME_ABSORPTION"), None)
        if va:
            vol_nodes[k] = (va, float(va.inputs["Density"].default_value))

    # Store calibrated champagne-gold emission baselines matching live WebGL Revelation
    base_em_map = {
        "cortex": ("RimGlowScale", 0.44),
        "stem": ("RimGlowScale", 0.28),
        "primary": ("StrengthScale", 4.35),
        "secondary": ("StrengthScale", 4.05),
        "tertiary": ("StrengthScale", 2.75),
        "cereb": ("StrengthScale", 5.25),
        "stem_tip": ("StrengthScale", 8.40),
        "hub_halo": ("HubHaloEmission", 4.50),
        "particles": ("ParticleEmission", 8.20),
        "env_particles": ("ParticleEmission", 4.80),
    }
    em_nodes = {}
    for k, (node_name, base_v) in base_em_map.items():
        n = mats[k].node_tree.nodes.get(node_name)
        if n:
            em_nodes[k] = (n, base_v)

    sample_frames = sorted(set(list(range(1, TOTAL_FRAMES + 1, 2)) + [1, 15, 30, 52, 72, 95, 114, 130, 150, 165, 166, 180, 195, 210, 220, 221, 222, 223, 224, 225]))
    world_mix = extras["world"].node_tree.nodes["WorldRevealMix"]
    spark_em = extras["mat_spark"].node_tree.nodes["SparkEmission"]
    spark_mix = extras["mat_spark"].node_tree.nodes["SparkRevealMix"]
    spark_halo_a = extras["mat_spark_halo"].node_tree.nodes["SparkHaloAlpha"]
    micro_mix = extras["mat_micro"].node_tree.nodes["MicroRevealMix"]
    micro_em = extras["mat_micro"].node_tree.nodes["MicroEmission"]
    amb_phase_n = extras["mat_amb_streams"].node_tree.nodes["AmbStreamPhase"]

    bloom = scene.compositing_node_group.nodes["BloomGlare"]
    streaks = scene.compositing_node_group.nodes["StarGlare"]

    base_lights = {
        "KeyAmberRim": bpy.data.lights.get("KeyAmberRim"),
        "LeftSculptFill": bpy.data.lights.get("LeftSculptFill"),
        "ImperialCrimsonBack": bpy.data.lights.get("ImperialCrimsonBack"),
        "TopCrownSpecular": bpy.data.lights.get("TopCrownSpecular"),
        "StemWarmCore": bpy.data.lights.get("StemWarmCore"),
    }
    base_light_e = {"KeyAmberRim": 32.0, "LeftSculptFill": 16.0, "ImperialCrimsonBack": 265.0, "TopCrownSpecular": 20.0, "StemWarmCore": 4.2}
    hub_lights = [o.data for o in bpy.data.objects if o.type == "LIGHT" and o.name not in base_lights]
    hub_light_base = [float(l.energy) for l in hub_lights]

    for f in sample_frames:
        t = (f - 1) / float(TOTAL_FRAMES - 1) * DURATION_S

        # --- World Background (Obsidian f1 -> layered crimson nebula settling cleanly before 5.65s) ---
        w_rev = smootherstep(0.80, 2.40, t) * 0.55 + smootherstep(2.40, 4.90, t) * 0.45
        climax = smoothstep(3.85, 4.75, t) * (1.0 - smoothstep(4.90, 5.65, t))
        w_rev = clamp(w_rev + climax * 0.16, 0.0, 1.16)
        world_mix.inputs["Factor"].default_value = w_rev
        world_mix.inputs["Factor"].keyframe_insert(data_path="default_value", frame=f)

        # --- Gate B1.2 Exposure Ramp (-0.18 Acts I-III -> calibrated Act V target by 6.6s so F166..F225 stays bright) ---
        exp_t = smootherstep(3.60, 6.50, t)
        scene.view_settings.exposure = -0.18 + (float(cal["final_exposure"]) - (-0.18)) * exp_t
        scene.view_settings.keyframe_insert(data_path="exposure", frame=f)

        # --- Taper motion-blur shutter into Revelation stillness so F225 matches razor-sharp live WebGL ---
        scene.render.motion_blur_shutter = max(0.03, 0.30 * (1.0 - 0.90 * smoothstep(5.50, 7.10, t)))
        scene.render.keyframe_insert(data_path="motion_blur_shutter", frame=f)

        # --- Act I Spark (0-1.0s minimal core, fades gently into Formation by 3.2s) ---
        sp_in = smootherstep(0.06, 0.42, t)
        sp_flicker = 1.0 + 0.18 * math.sin(t * 11.0) + 0.10 * math.cos(t * 19.0)
        sp_out = 1.0 - smootherstep(2.25, 3.20, t)
        sp_vis = sp_in * sp_out
        spark_mix.inputs["Fac"].default_value = sp_vis
        spark_mix.inputs["Fac"].keyframe_insert(data_path="default_value", frame=f)
        spark_em.inputs["Strength"].default_value = 24.0 * sp_flicker * sp_in
        spark_em.inputs["Strength"].keyframe_insert(data_path="default_value", frame=f)
        spark_halo_a.inputs[1].default_value = 0.78 * sp_vis * (0.85 + 0.20 * math.sin(t * 8.0))
        spark_halo_a.inputs[1].keyframe_insert(data_path="default_value", frame=f)

        halo_scale = 0.24 + 0.34 * smootherstep(0.10, 1.90, t)
        extras["spark_halo"].scale = (halo_scale, halo_scale, halo_scale)
        extras["spark_halo"].keyframe_insert(data_path="scale", frame=f)

        # Visibility gating before Formation avoids any transparent black silhouette shadow
        hide_map = [
            (["CerebralHemisphere_Left", "CerebralHemisphere_Right"], t < 2.68),
            (["Cerebellum_Left", "Cerebellum_Right", "Brainstem_Pons_Medulla"], t < 3.42),
            (["Layer2_PrimaryOpticalFibers"], t < 2.34),
            (["Layer3A_SecondaryBranches"], t < 2.70),
            (["Layer3B_TertiaryMicrofibers"], t < 2.98),
            (["Layer5_VolumetricParticles"], t < 3.25),
            (["Layer6A_CerebellumBrainstemFibers", "Layer6A_BrainstemHelicalTracts"], t < 3.45),
            (["Layer4_SynapticHubs"], t < 3.25),
            (["Layer5_ForegroundBokeh"], t < 4.20),
            (["Layer6B_DataStreams"], True),
            (["Layer7_WebGLAmbientStreams"], t < 2.50),
            (["Layer7_ConvergenceStreams"], t < 0.85 or t > 3.70),
            (["AwakeningSpark_Core", "AwakeningSpark_Halo", "Layer7_SparkMicroField"], t > 3.55),
        ]
        for names, should_hide in hide_map:
            for nm in names:
                ob = bpy.data.objects.get(nm)
                if ob:
                    ob.hide_render = should_hide
                    ob.keyframe_insert(data_path="hide_render", frame=f)
                    for ch in ob.children_recursive:
                        ch.hide_render = should_hide
                        ch.keyframe_insert(data_path="hide_render", frame=f)

        # Act I-II Spark micro field
        m_vis = smootherstep(0.18, 0.70, t) * (1.0 - smoothstep(2.35, 3.45, t))
        micro_mix.inputs["Fac"].default_value = m_vis
        micro_mix.inputs["Fac"].keyframe_insert(data_path="default_value", frame=f)
        micro_em.inputs["Strength"].default_value = 3.2 + 5.5 * smootherstep(0.4, 1.8, t)
        micro_em.inputs["Strength"].keyframe_insert(data_path="default_value", frame=f)

        # --- Act II Curved Convergence -> Act III-V WebGL Streams ---
        conv_str_vis = smootherstep(0.95, 1.65, t) * (1.0 - smoothstep(2.65, 3.60, t))
        rev_nodes["conv_streams"].outputs[0].default_value = conv_str_vis
        rev_nodes["conv_streams"].outputs[0].keyframe_insert(data_path="default_value", frame=f)
        # Gentle coordinated orbital flow in Convergence (no violent tornado/motion blur)
        extras["conv_streams"].rotation_euler = (0.0, 0.0, -t * 0.16)
        extras["conv_streams"].keyframe_insert(data_path="rotation_euler", frame=f)

        amb_vis = smootherstep(2.55, 4.10, t)
        rev_nodes["amb_streams"].outputs[0].default_value = amb_vis
        rev_nodes["amb_streams"].outputs[0].keyframe_insert(data_path="default_value", frame=f)
        amb_phase_n.outputs[0].default_value = t * 0.14
        amb_phase_n.outputs[0].keyframe_insert(data_path="default_value", frame=f)

        env_p_vis = smootherstep(1.00, 2.30, t) * 0.85
        rev_nodes["env_particles"].outputs[0].default_value = env_p_vis
        rev_nodes["env_particles"].outputs[0].keyframe_insert(data_path="default_value", frame=f)

        str_vis = smootherstep(3.00, 4.40, t) * 0.28
        rev_nodes["streams"].outputs[0].default_value = str_vis
        rev_nodes["streams"].outputs[0].keyframe_insert(data_path="default_value", frame=f)

        bok_vis = smootherstep(4.25, 5.60, t) * 0.45
        rev_nodes["bokeh"].outputs[0].default_value = bok_vis
        rev_nodes["bokeh"].outputs[0].keyframe_insert(data_path="default_value", frame=f)

        # --- Act III Ordered Self-Construction Sequence (Section 9) ---
        # 2.40-2.75 Primary | 2.75-3.05 Secondary+Cortex | 3.05-3.35 Microfibers | 3.35-3.60 Hubs+Particles | 3.60-3.85 Cerebellum+Brainstem
        p_rev = smootherstep(2.38, 2.95, t)
        s_rev = smootherstep(2.74, 3.25, t)
        c_rev = smootherstep(2.82, 3.45, t)
        t_rev = smootherstep(3.04, 3.55, t)
        h_rev = smootherstep(3.32, 3.72, t)
        gp_rev = smootherstep(3.36, 3.76, t)
        cb_rev = smootherstep(3.48, 3.88, t)

        rev_nodes["primary"].outputs[0].default_value = p_rev
        rev_nodes["secondary"].outputs[0].default_value = s_rev
        rev_nodes["cortex"].outputs[0].default_value = c_rev
        rev_nodes["tertiary"].outputs[0].default_value = t_rev
        rev_nodes["hub_hero"].outputs[0].default_value = h_rev
        rev_nodes["hub_mid"].outputs[0].default_value = h_rev
        rev_nodes["hub_minor"].outputs[0].default_value = h_rev
        rev_nodes["hub_halo"].outputs[0].default_value = h_rev
        rev_nodes["particles"].outputs[0].default_value = gp_rev
        rev_nodes["cereb"].outputs[0].default_value = cb_rev
        rev_nodes["stem"].outputs[0].default_value = cb_rev
        rev_nodes["stem_tip"].outputs[0].default_value = cb_rev
        for rk in rev_nodes:
            rev_nodes[rk].outputs[0].keyframe_insert(data_path="default_value", frame=f)

        for vk, (va_node, base_dens) in vol_nodes.items():
            vr = c_rev if vk == "cortex" else cb_rev
            va_node.inputs["Density"].default_value = base_dens * vr
            va_node.inputs["Density"].keyframe_insert(data_path="default_value", frame=f)

        # --- Act IV Climax Wave & Act V Matched Live WebGL Illumination (always alive!) ---
        rev_lift = 1.0 + (float(cal["act5_em_mult"]) - 1.0) * smoothstep(5.00, 7.20, t)
        climax_gain = (1.0 + 0.42 * climax) * rev_lift
        for k, (node_obj, base_v) in em_nodes.items():
            mult = climax_gain if k not in ("cortex", "stem") else (1.0 + 0.26 * climax) * rev_lift
            if "Strength" in node_obj.inputs:
                node_obj.inputs["Strength"].default_value = base_v * mult
                node_obj.inputs["Strength"].keyframe_insert(data_path="default_value", frame=f)
            elif len(node_obj.inputs) > 1:
                node_obj.inputs[1].default_value = base_v * mult
                node_obj.inputs[1].keyframe_insert(data_path="default_value", frame=f)

        imp_node = mats["primary"].node_tree.nodes.get("ImpulsePhase")
        if imp_node:
            imp_val = t * 0.46 + 0.24 * smoothstep(3.85, 5.45, t)
            imp_node.outputs[0].default_value = imp_val
            imp_node.outputs[0].keyframe_insert(data_path="default_value", frame=f)

        for sm in (mats["streams"], mats["conv_streams"]):
            spn = sm.node_tree.nodes.get("StreamPhase")
            if spn:
                spn.outputs[0].default_value = t * (0.95 if sm == mats["conv_streams"] else 0.36)
                spn.outputs[0].keyframe_insert(data_path="default_value", frame=f)

        # Synaptic Hubs: strong Act IV wave settling into soft champagne optical equilibrium in Act V
        for hk, base_e, amp, shift in [
            ("hub_hero", 42.0, 28.0, 0.0),
            ("hub_mid", 21.0, 14.0, 1.7),
            ("hub_minor", 9.5, 6.0, 3.4),
        ]:
            hn = mats[hk].node_tree.nodes.get("HubCoreEmission")
            if hn:
                wave = 0.5 + 0.5 * math.sin(t * 2.8 + shift)
                hn.inputs["Strength"].default_value = (base_e + amp * wave * climax) * h_rev * (1.0 + 0.25 * climax)
                hn.inputs["Strength"].keyframe_insert(data_path="default_value", frame=f)

        for lname, ldata in base_lights.items():
            if ldata:
                ldata.energy = base_light_e[lname] * c_rev * (1.0 + 0.28 * climax)
                ldata.keyframe_insert(data_path="energy", frame=f)

        for idx, (hl, hb) in enumerate(zip(hub_lights, hub_light_base)):
            pulse = 1.0 + 0.48 * math.sin(t * 3.1 + idx * 0.7) * climax
            hl.energy = hb * h_rev * pulse
            hl.keyframe_insert(data_path="energy", frame=f)

        # Controlled optical Bloom matching UnrealBloomPass halos & soft restrained Streaks
        rev_bl = smoothstep(5.3, 7.2, t)
        bloom.inputs["Threshold"].default_value = 0.80 + (float(cal["rev_bloom_thresh"]) - 0.80) * rev_bl
        bloom.inputs["Strength"].default_value = 0.48 + 0.18 * climax + (float(cal["rev_bloom"]) - 0.48) * rev_bl
        bloom.inputs["Size"].default_value = 0.72 + 0.08 * rev_bl
        bloom.inputs["Threshold"].keyframe_insert(data_path="default_value", frame=f)
        bloom.inputs["Strength"].keyframe_insert(data_path="default_value", frame=f)
        bloom.inputs["Size"].keyframe_insert(data_path="default_value", frame=f)

        streaks.inputs["Threshold"].default_value = 5.4 + 0.8 * rev_bl
        streaks.inputs["Strength"].default_value = (0.14 + 0.16 * climax - 0.04 * rev_bl) * smootherstep(3.2, 4.2, t)
        streaks.inputs["Threshold"].keyframe_insert(data_path="default_value", frame=f)
        streaks.inputs["Strength"].keyframe_insert(data_path="default_value", frame=f)


def pchip_sample_array(t_q, t_arr, y_arr):
    n = len(t_arr)
    m = np.zeros(n)
    for i in range(1, n - 1):
        d0 = (y_arr[i] - y_arr[i - 1]) / (t_arr[i] - t_arr[i - 1])
        d1 = (y_arr[i + 1] - y_arr[i]) / (t_arr[i + 1] - t_arr[i])
        if d0 * d1 > 0:
            m[i] = 2.0 * d0 * d1 / (d0 + d1)
    m[0] = (y_arr[1] - y_arr[0]) / (t_arr[1] - t_arr[0]) * 0.65
    m[-1] = 0.0
    idx = max(0, min(n - 2, int(np.searchsorted(t_arr, t_q, side="right")) - 1))
    h = t_arr[idx + 1] - t_arr[idx]
    u = clamp((t_q - t_arr[idx]) / h, 0.0, 1.0)
    u2, u3 = u * u, u * u * u
    return float((2 * u3 - 3 * u2 + 1) * y_arr[idx] + (u3 - 2 * u2 + u) * h * m[idx] + (-2 * u3 + 3 * u2) * y_arr[idx + 1] + (u3 - u2) * h * m[idx + 1])


def apply_camera_trajectory(scene, anchors, final_cam):
    cam_obj = bpy.data.objects["CinematicHeroCam"]
    cam = cam_obj.data
    cam.sensor_fit = "VERTICAL"
    cam.sensor_height = 24.0
    cam.clip_start = 0.02
    cam.clip_end = 100.0
    cam.dof.use_dof = True

    ts = np.array([a[0] for a in anchors])
    px = np.array([a[1].x for a in anchors])
    py = np.array([a[1].y for a in anchors])
    pz = np.array([a[1].z for a in anchors])
    tx = np.array([a[2].x for a in anchors])
    ty = np.array([a[2].y for a in anchors])
    tz = np.array([a[2].z for a in anchors])
    ls = np.array([a[3] for a in anchors])
    fs = np.array([a[4] for a in anchors])

    keyframes_log = []
    for f in range(1, TOTAL_FRAMES + 1):
        t = (f - 1) / float(TOTAL_FRAMES - 1) * DURATION_S
        if f >= TOTAL_FRAMES - 2:
            # Final 3 frames lock smoothly onto exact 02a1fc8 camera projection (zero snap!)
            blend_tail = smoothstep(DURATION_S - 0.12, DURATION_S, t)
        if f == TOTAL_FRAMES:
            pos = final_cam["posBl"]
            tgt = final_cam["targetBl"]
            rot = final_cam["rotEulerBl"]
            lens = ls[-1]
            fstop = fs[-1]
        else:
            pos = Vector((pchip_sample_array(t, ts, px), pchip_sample_array(t, ts, py), pchip_sample_array(t, ts, pz)))
            tgt = Vector((pchip_sample_array(t, ts, tx), pchip_sample_array(t, ts, ty), pchip_sample_array(t, ts, tz)))
            lens = pchip_sample_array(t, ts, ls)
            fstop = pchip_sample_array(t, ts, fs)
            look_rot = frame_lookat_camera(pos, tgt)
            orient_blend = smootherstep(5.4, 7.5, t)
            rot = look_rot.to_quaternion().slerp(final_cam["rotEulerBl"].to_quaternion(), orient_blend).to_euler("XYZ")

        cam_obj.location = pos
        cam_obj.rotation_euler = rot
        cam.lens = lens
        cam.dof.focus_distance = (tgt - pos).length
        cam.dof.aperture_fstop = fstop

        cam_obj.keyframe_insert(data_path="location", frame=f)
        cam_obj.keyframe_insert(data_path="rotation_euler", frame=f)
        cam.keyframe_insert(data_path="lens", frame=f)
        cam.dof.keyframe_insert(data_path="focus_distance", frame=f)
        cam.dof.keyframe_insert(data_path="aperture_fstop", frame=f)

        if f in (1, 31, 45, 73, 91, 114, 136, 166, 195, 205, 225):
            keyframes_log.append({
                "frame": f, "tSec": round(t, 3),
                "posBl": [round(v, 4) for v in pos], "targetBl": [round(v, 4) for v in tgt],
                "rotDegBl": [round(math.degrees(v), 2) for v in rot],
                "lensMmVerticalFit": round(lens, 3),
            })
    return keyframes_log


def build_rig(
    composition: str,
    cal: dict | None = None,
    samples: int = 32,
    thresh: float = 0.02,
    denoiser: str = "OPTIX",
    filter_width: float = 1.25,
    use_motion_blur: bool = False,
):
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_R2_1))
    scene = bpy.context.scene
    res_x, res_y = (1920, 1080) if composition == "desktop" else (1080, 1920)
    c_cfg = dict(DEFAULT_CAL[composition])
    if cal:
        c_cfg.update(cal)
    gpu_info = setup_optix_render(
        scene, res_x=res_x, res_y=res_y,
        samples=samples, adaptive_thresh=thresh,
        denoiser=denoiser, filter_width=filter_width,
        use_motion_blur=use_motion_blur, shutter=0.30,
    )

    final_lens = 24.0 / (2.0 * math.tan(math.radians(42.0) / 2.0))  # 31.2610 mm = 42 deg vertical FOV
    spark_pt = Vector((0.0, 0.0, 0.12))
    core_center = Vector((0.0, 0.02, 0.05))

    if composition == "desktop":
        final_cam = compute_exact_handoff_camera(bx=1.84869, by=0.22, cam_z=6.45, scale=2.04701, yaw_rad=-1.177, pitch_rad=-0.045)
        anchors = [
            (0.00, Vector((0.88, -0.62, 0.38)), spark_pt, 54.0, 3.6),
            (1.00, Vector((0.76, -0.52, 0.32)), spark_pt, 48.0, 3.8),
            (2.40, Vector((2.35, -1.65, 0.50)), core_center, 38.0, 4.4),
            (3.80, Vector((2.95, -1.78, 0.52)), Vector((0.04, -0.05, 0.02)), 33.5, 5.0),
            (5.50, final_cam["posBl"] * 0.90 + Vector((0.12, -0.20, 0.10)), final_cam["targetBl"] * 0.45, 32.0, 6.4),
            (7.50, final_cam["posBl"], final_cam["targetBl"], final_lens, 16.0),
        ]
        blend_out = BLEND_DESK
    else:
        vis_h_m = math.tan(math.radians(42.0) / 2.0) * 6.95
        vis_w_m = vis_h_m * (1080.0 / 1920.0)
        scale_m = min((vis_w_m * 2 * 0.93) / 2.16, (vis_h_m * 2 * 0.42) / 1.79)
        final_cam = compute_exact_handoff_camera(bx=0.05, by=-0.04, cam_z=6.95, scale=scale_m, yaw_rad=-1.177, pitch_rad=-0.045)
        anchors = [
            (0.00, Vector((0.92, -0.66, 0.40)), spark_pt, 52.0, 3.6),
            (1.00, Vector((0.80, -0.56, 0.34)), spark_pt, 46.0, 3.8),
            (2.40, Vector((2.65, -1.88, 0.52)), core_center, 36.5, 4.4),
            (3.80, Vector((3.55, -2.10, 0.56)), Vector((0.02, 0.0, 0.0)), 33.0, 5.2),
            (5.50, final_cam["posBl"] * 0.88 + Vector((0.15, -0.18, 0.14)), final_cam["targetBl"] * 0.55, 31.8, 6.4),
            (7.50, final_cam["posBl"], final_cam["targetBl"], final_lens, 16.0),
        ]
        blend_out = BLEND_MOB

    calibrate_champagne_and_cortex_materials(c_cfg)
    extras = build_awakening_elements(scene, composition, final_cam["three"] | {"invRotThree": final_cam["invRotThree"]}, c_cfg)
    configure_five_act_animation(scene, extras, c_cfg)
    cam_kfs = apply_camera_trajectory(scene, anchors, final_cam)

    WORK_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    return gpu_info, cam_kfs


def render_lookdev_revelation(cal_desk: dict, cal_mob: dict, samples: int = 32, thresh: float = 0.03, only: str = "both"):
    """Stage C Full-HD calibration renders of Revelation keyframes (F166, F195, F225 + F136)."""
    LOOKDEV_DIR.mkdir(parents=True, exist_ok=True)
    tests = []
    ck_d, ck_m, gpu_info = [], [], {}
    if only in ("both", "desktop"):
        gpu_info, ck_d = build_rig("desktop", cal_desk, samples=samples, thresh=thresh)
        tests.append(("desktop", BLEND_DESK, 1920, 1080, [(136, "c_desk_f136.png"), (166, "c_desk_f166.png"), (195, "c_desk_f195.png"), (225, "c_desk_f225.png")]))
    if only in ("both", "mobile"):
        gpu_info, ck_m = build_rig("mobile", cal_mob, samples=samples, thresh=thresh)
        tests.append(("mobile", BLEND_MOB, 1080, 1920, [(166, "c_mob_f166.png"), (195, "c_mob_f195.png"), (225, "c_mob_f225.png")]))
    timings = []
    for comp, bpath, rx, ry, flist in tests:
        bpy.ops.wm.open_mainfile(filepath=str(bpath))
        sc = bpy.context.scene
        gpu_info = activate_cycles_gpu(sc)
        sc.render.use_persistent_data = True
        sc.render.resolution_x = rx
        sc.render.resolution_y = ry
        sc.cycles.samples = samples
        sc.cycles.adaptive_threshold = thresh
        for fnum, fname in flist:
            sc.frame_set(fnum)
            sc.render.filepath = str(LOOKDEV_DIR / fname)
            t0 = time.time()
            bpy.ops.render.render(write_still=True)
            dt = round(time.time() - t0, 2)
            nv = query_nvidia_stats()
            timings.append({"comp": comp, "frame": fnum, "file": fname, "sec": dt, "vramMiB": nv["usedMiB"] if nv else None})
            print(f"STAGE_C_OK {fname} ({dt}s)", flush=True)
    (WORK_DIR / "stage_c_timings.json").write_text(json.dumps({"gpu": gpu_info, "timings": timings, "camKeyframes": {"desktop": ck_d, "mobile": ck_m}}, indent=2), encoding="utf-8")
    print("STAGE_C_DONE", json.dumps(timings), flush=True)


def run_sampling_and_filter_benchmarks(cal_desk: dict, cal_mob: dict):
    """Stage D Full-HD benchmark matrix across thresholds, sample caps, denoisers, and pixel filter widths."""
    BENCH_DIR.mkdir(parents=True, exist_ok=True)
    if not BLEND_DESK.exists():
        build_rig("desktop", cal_desk)
    if not BLEND_MOB.exists():
        build_rig("mobile", cal_mob)

    results = []
    # 1. Desktop F225 & F120 across Adaptive Sampling + Thresholds + Denoisers
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_DESK))
    sc = bpy.context.scene
    activate_cycles_gpu(sc)
    sc.render.use_persistent_data = True
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.cycles.pixel_filter_type = "BLACKMAN_HARRIS"

    configs = [
        ("t005_s18_optix", 18, 0.05, "OPTIX", 1.25, [225]),
        ("t003_s32_optix", 32, 0.03, "OPTIX", 1.25, [225]),
        ("t002_s64_optix", 64, 0.02, "OPTIX", 1.25, [120, 225]),
        ("t001_s128_optix", 128, 0.01, "OPTIX", 1.25, [225]),
        ("t002_s64_oidn", 64, 0.02, "OPENIMAGEDENOISE", 1.25, [120, 225]),
        ("t002_s64_none", 64, 0.02, "NONE", 1.25, [225]),
        ("t002_s64_optix_fw10", 64, 0.02, "OPTIX", 1.00, [225]),
        ("t002_s64_optix_fw15", 64, 0.02, "OPTIX", 1.50, [225]),
    ]
    for tag, samp, thr, den, fw, frames in configs:
        sc.cycles.samples = samp
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.adaptive_threshold = thr
        sc.cycles.filter_width = fw
        if den == "NONE":
            sc.cycles.use_denoising = False
        else:
            sc.cycles.use_denoising = True
            sc.cycles.denoiser = den
        for f in frames:
            out_p = BENCH_DIR / f"desk_{tag}_f{f:04d}.png"
            sc.frame_set(f)
            sc.render.filepath = str(out_p)
            t0 = time.time()
            bpy.ops.render.render(write_still=True)
            dt = round(time.time() - t0, 2)
            nv = query_nvidia_stats()
            row = {"comp": "desktop", "tag": tag, "frame": f, "samples": samp, "threshold": thr, "denoiser": den, "filterWidth": fw, "sec": dt, "vramMiB": nv["usedMiB"] if nv else None, "file": str(out_p)}
            results.append(row)
            print("BENCH_OK", json.dumps(row), flush=True)

    # 2. Mobile 1080x1920 F225 timing & denoiser check at winning candidate presets
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_MOB))
    sc = bpy.context.scene
    activate_cycles_gpu(sc)
    sc.render.use_persistent_data = True
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    for tag, samp, thr, den, fw in [
        ("t003_s32_optix", 32, 0.03, "OPTIX", 1.25),
        ("t002_s64_optix", 64, 0.02, "OPTIX", 1.25),
        ("t002_s64_oidn", 64, 0.02, "OPENIMAGEDENOISE", 1.25),
    ]:
        sc.cycles.samples = samp
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.adaptive_threshold = thr
        sc.cycles.filter_width = fw
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = den
        out_p = BENCH_DIR / f"mob_{tag}_f0225.png"
        sc.frame_set(225)
        sc.render.filepath = str(out_p)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = round(time.time() - t0, 2)
        nv = query_nvidia_stats()
        row = {"comp": "mobile", "tag": tag, "frame": 225, "samples": samp, "threshold": thr, "denoiser": den, "filterWidth": fw, "sec": dt, "vramMiB": nv["usedMiB"] if nv else None, "file": str(out_p)}
        results.append(row)
        print("BENCH_OK", json.dumps(row), flush=True)

    (WORK_DIR / "sampling_benchmark_raw.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("BENCH_SAMPLING_DONE", flush=True)


def run_motion_and_temporal_benchmarks(samples: int = 64, thresh: float = 0.02, denoiser: str = "OPTIX", filter_width: float = 1.25):
    """Stage E Full-HD 30fps motion blur (NO vs tapered YES) + 15-frame contiguous temporal stability test."""
    MOTION_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_DESK))
    sc = bpy.context.scene
    activate_cycles_gpu(sc)
    sc.render.use_persistent_data = True
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = thresh
    sc.cycles.use_denoising = denoiser != "NONE"
    if denoiser != "NONE":
        sc.cycles.denoiser = denoiser
    sc.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    sc.cycles.filter_width = filter_width

    out = {"samples": samples, "threshold": thresh, "denoiser": denoiser, "filterWidth": filter_width, "slices": []}
    # A. Dynamic Act IV frames (115..120) MB OFF vs MB ON (shutter=0.30)
    for mb_on, tag in [(False, "act4_mb_off"), (True, "act4_mb_on")]:
        sdir = MOTION_DIR / tag
        sdir.mkdir(parents=True, exist_ok=True)
        sc.render.use_motion_blur = mb_on
        t0 = time.time()
        for f in range(115, 121):
            fp = sdir / f"frame_{f:04d}.png"
            if not (fp.exists() and fp.stat().st_size > 1500):
                sc.frame_set(f)
                sc.render.filepath = str(fp)
                bpy.ops.render.render(write_still=True)
        dt = round(time.time() - t0, 2)
        out["slices"].append({"tag": tag, "frames": "115..120", "elapsedSec": dt})
        print("MOTION_SLICE_DONE", tag, dt, flush=True)

    # B. Contiguous 15-frame Act V Revelation slice (211..225) with tapered shutter motion blur
    sdir = MOTION_DIR / "act5_temporal_15f"
    sdir.mkdir(parents=True, exist_ok=True)
    sc.render.use_motion_blur = True
    t0 = time.time()
    for f in range(211, 226):
        fp = sdir / f"frame_{f:04d}.png"
        if not (fp.exists() and fp.stat().st_size > 1500):
            sc.frame_set(f)
            sc.render.filepath = str(fp)
            bpy.ops.render.render(write_still=True)
    dt = round(time.time() - t0, 2)
    out["slices"].append({"tag": "act5_temporal_15f", "frames": "211..225", "elapsedSec": dt, "secPerFrame": round(dt / 15.0, 2)})
    (WORK_DIR / "motion_temporal_raw.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("MOTION_TEMPORAL_DONE", json.dumps(out), flush=True)


def dependency_fingerprint(comp: str, samples: int, thresh: float, denoiser: str, filter_width: float, mb: bool) -> str:
    h = hashlib.sha256()
    h.update(f"{RIG_VERSION}|{BASELINE_COMMIT}|{SEED}|{comp}|1920x1080|1080x1920|{FPS}|{samples}|{thresh}|{denoiser}|{filter_width}|{mb}".encode())
    h.update(Path(__file__).read_bytes())
    return h.hexdigest()[:16]


def render_final_two_seconds(comp: str, cal: dict, samples: int, thresh: float, denoiser: str, filter_width: float, mb: bool):
    """Stage G: Renders final 2 seconds (f166..f225 = 60 frames @ 30fps) at Full HD with verified settings."""
    bpath = BLEND_DESK if comp == "desktop" else BLEND_MOB
    out_dir = DESK_FRAMES_DIR if comp == "desktop" else MOB_FRAMES_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    rx, ry = (1920, 1080) if comp == "desktop" else (1080, 1920)
    dep_hash = dependency_fingerprint(comp, samples, thresh, denoiser, filter_width, mb)
    dep_file = out_dir / "dependency.json"

    stale_rig = True
    if dep_file.exists():
        old_dep = json.loads(dep_file.read_text(encoding="utf-8"))
        if old_dep.get("hash") == dep_hash and bpath.exists():
            stale_rig = False
    if stale_rig:
        for stale in out_dir.glob("frame_*.png"):
            stale.unlink()
        build_rig(comp, cal, samples=samples, thresh=thresh, denoiser=denoiser, filter_width=filter_width, use_motion_blur=mb)

    dep_file.write_text(json.dumps({
        "rigVersion": RIG_VERSION, "sourceBlend": str(BLEND_R2_1), "baselineCommit": BASELINE_COMMIT,
        "composition": comp, "resolution": [rx, ry], "fps": FPS, "frameRange": [166, 225],
        "samples": samples, "adaptiveThreshold": thresh, "denoiser": denoiser,
        "filterWidth": filter_width, "motionBlur": mb, "seed": SEED, "hash": dep_hash,
    }, indent=2), encoding="utf-8")

    bpy.ops.wm.open_mainfile(filepath=str(bpath))
    sc = bpy.context.scene
    activate_cycles_gpu(sc)
    sc.render.use_persistent_data = True
    sc.render.resolution_x = rx
    sc.render.resolution_y = ry
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = thresh > 0.0
    sc.cycles.adaptive_threshold = thresh
    sc.cycles.use_denoising = denoiser != "NONE"
    if denoiser != "NONE":
        sc.cycles.denoiser = denoiser
    sc.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    sc.cycles.filter_width = filter_width
    sc.render.use_motion_blur = mb

    t0 = time.time()
    rendered = 0
    skipped = 0
    peak_vram = 0
    for f in range(166, 226):
        fp = out_dir / f"frame_{f:04d}.png"
        if fp.exists() and fp.stat().st_size > 1500:
            skipped += 1
            continue
        sc.frame_set(f)
        sc.render.filepath = str(fp)
        bpy.ops.render.render(write_still=True)
        rendered += 1
        if f in (166, 180, 195, 210, 225) or rendered % 15 == 0:
            nv = query_nvidia_stats()
            if nv and nv["usedMiB"] > peak_vram:
                peak_vram = nv["usedMiB"]
            print(f"FINAL2S_{comp.upper()} {f}/225 ({round(time.time() - t0, 1)}s)", flush=True)

    dt = round(time.time() - t0, 2)
    res = {
        "composition": comp, "frameRange": [166, 225], "framesTotal": 60, "framesRendered": rendered,
        "framesSkippedExisting": skipped, "elapsedSec": dt, "secPerFrame": round(dt / max(rendered, 1), 3),
        "peakVramMiB": peak_vram, "dependencyHash": dep_hash,
        "settings": {"samples": samples, "threshold": thresh, "denoiser": denoiser, "filterWidth": filter_width, "motionBlur": mb},
    }
    (WORK_DIR / f"final2s_{comp}_stats.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"FINAL2S_{comp.upper()}_DONE", json.dumps(res), flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=("lookdev-rev", "bench-sampling", "bench-motion-temporal", "render-final-2s-desktop", "render-final-2s-mobile"), required=True)
    p.add_argument("--desk-exp", type=float, default=DEFAULT_CAL["desktop"]["final_exposure"])
    p.add_argument("--mob-exp", type=float, default=DEFAULT_CAL["mobile"]["final_exposure"])
    p.add_argument("--desk-world", type=float, default=DEFAULT_CAL["desktop"]["world_strength"])
    p.add_argument("--mob-world", type=float, default=DEFAULT_CAL["mobile"]["world_strength"])
    p.add_argument("--desk-em", type=float, default=DEFAULT_CAL["desktop"]["act5_em_mult"])
    p.add_argument("--mob-em", type=float, default=DEFAULT_CAL["mobile"]["act5_em_mult"])
    p.add_argument("--bloom-str", type=float, default=None)
    p.add_argument("--cortex-em", type=float, default=None)
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--thresh", type=float, default=0.02)
    p.add_argument("--denoiser", type=str, default="OPTIX")
    p.add_argument("--filter-width", type=float, default=1.25)
    p.add_argument("--motion-blur", action="store_true")
    p.add_argument("--only", choices=("both", "desktop", "mobile"), default="both")
    args = p.parse_args(argv)

    cal_desk = dict(DEFAULT_CAL["desktop"])
    cal_desk["final_exposure"] = args.desk_exp
    cal_desk["world_strength"] = args.desk_world
    cal_desk["act5_em_mult"] = args.desk_em
    if args.bloom_str is not None:
        cal_desk["rev_bloom"] = args.bloom_str
    if args.cortex_em is not None:
        cal_desk["cortex_em"] = args.cortex_em

    cal_mob = dict(DEFAULT_CAL["mobile"])
    cal_mob["final_exposure"] = args.mob_exp
    cal_mob["world_strength"] = args.mob_world
    cal_mob["act5_em_mult"] = args.mob_em
    if args.bloom_str is not None:
        cal_mob["rev_bloom"] = args.bloom_str * 1.12
    if args.cortex_em is not None:
        cal_mob["cortex_em"] = args.cortex_em * 1.25

    if args.mode == "lookdev-rev":
        render_lookdev_revelation(cal_desk, cal_mob, samples=args.samples, thresh=args.thresh, only=args.only)
    elif args.mode == "bench-sampling":
        run_sampling_and_filter_benchmarks(cal_desk, cal_mob)
    elif args.mode == "bench-motion-temporal":
        run_motion_and_temporal_benchmarks(samples=args.samples, thresh=args.thresh, denoiser=args.denoiser, filter_width=args.filter_width)
    elif args.mode == "render-final-2s-desktop":
        render_final_two_seconds("desktop", cal_desk, samples=args.samples, thresh=args.thresh, denoiser=args.denoiser, filter_width=args.filter_width, mb=args.motion_blur)
    elif args.mode == "render-final-2s-mobile":
        render_final_two_seconds("mobile", cal_mob, samples=args.samples, thresh=args.thresh, denoiser=args.denoiser, filter_width=args.filter_width, mb=args.motion_blur)


if __name__ == "__main__":
    main()
