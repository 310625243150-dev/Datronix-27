"""
DATRONIX '27 — Gate B1: The Awakening — Cinematic Previsualization
Theme: Genesis of Intelligence (0.0s - 7.5s | 180 frames @ 24 FPS)

Loads the approved Gate R2.1 master Blender scene cleanly:
  cinematic/.renders/anatomical_brain_r2_1_lookdev.blend
without altering the anatomical sculpt or runtime GLB/WebGL pipeline.

Implements:
  - 5-Act Deterministic Choreography:
      Act I   (0.0 - 1.0s | f1 - f24):   The Spark (macro obsidian darkness, single champagne particle & micro disturbance)
      Act II  (1.0 - 2.4s | f25 - f58):  Convergence (curved inward data streams & golden particles forming intelligence field + emerging crimson depth)
      Act III (2.4 - 3.8s | f59 - f91):  Formation (progressive shader reveal: primary -> secondary -> cortex silhouette -> microfibers -> hubs -> particles -> cerebellum & brainstem)
      Act IV  (3.8 - 5.5s | f92 - f132): Awakening (cohesive chain-reaction synaptic firing, traveling neural pulses, environmental current expansion, peak glow)
      Act V   (5.5 - 7.5s | f133 - f180): Revelation (smooth settling onto exact 02a1fc8 live WebGL Desktop 16:9 & Mobile 9:16 compositions)
  - Full-viewport expanded environment matching checkpoint 02a1fc8 (procedural Catmull-Rom ambient streams, midground orbital embers, 360-deg procedural crimson-burgundy world shader)
  - Independent Desktop (960x540) and Mobile (540x960) spline camera rigs calibrated mathematically to live Three.js (Y-up, Vertical FOV 42 deg)
  - Resumable numbered PNG sequence rendering on NVIDIA RTX 5050 OptiX with adaptive sampling & denoising
"""

import argparse
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parent.parent
BLEND_R2_1 = ROOT / "cinematic" / ".renders" / "anatomical_brain_r2_1_lookdev.blend"
WORK_DIR = ROOT / "cinematic" / ".renders" / "awakening" / "gate-b1"
DESK_FRAMES_DIR = WORK_DIR / "desktop_frames"
MOB_FRAMES_DIR = WORK_DIR / "mobile_frames"
BLEND_B1_DESK = WORK_DIR / "awakening_gate_b1_desktop.blend"
BLEND_B1_MOB = WORK_DIR / "awakening_gate_b1_mobile.blend"
REVIEW_DIR = ROOT / "reviews" / "awakening" / "gate-b1"

FPS = 24
DURATION_S = 7.5
TOTAL_FRAMES = 180
SEED = 27022027
BASELINE_COMMIT = "02a1fc8"

# Representative review timestamps & exact 1-based frames at 24 FPS
KEYFRAME_SPECS = [
    ("01-spark-keyframe.png", "desktop", 12, 0.50, "Act I - The Spark"),
    ("02-convergence-keyframe.png", "desktop", 41, 1.71, "Act II - Convergence"),
    ("03-formation-keyframe.png", "desktop", 75, 3.13, "Act III - Formation"),
    ("04-awakening-keyframe.png", "desktop", 113, 4.71, "Act IV - Awakening"),
    ("05-revelation-desktop.png", "desktop", 180, 7.50, "Act V - Revelation (Desktop)"),
    ("06-revelation-mobile.png", "mobile", 180, 7.50, "Act V - Revelation (Mobile)"),
]


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def smoothstep(e0, e1, x):
    t = clamp((x - e0) / max(e1 - e0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def smootherstep(e0, e1, x):
    t = clamp((x - e0) / max(e1 - e0, 1e-6), 0.0, 1.0)
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def three_to_bl_vec(v):
    """Inverse of export_gate_r3_webgl.py bl_to_three_vec: Three.js (X, Y, Z) -> Blender (X, -Z, Y)."""
    return Vector((float(v[0]), float(-v[2]), float(v[1])))


def bl_to_three_vec(v):
    """Blender Z-up (X, Y, Z) -> Three.js Y-up (X, Z, -Y)."""
    return Vector((float(v[0]), float(v[2]), float(-v[1])))


def compute_exact_handoff_camera(bx, by, cam_z, scale, yaw_rad, pitch_rad):
    """
    Computes exact Blender camera transform corresponding to live NeuralBrainScene.tsx:
      Three.js camera at (0, 0, cam_z), lookAt (0, 0, 0), Vertical FOV 42 deg,
      Brain group at (bx, by, 0), Euler('XYZ', pitch_rad, yaw_rad, 0), scalar scale.
    """
    rot_m = Euler((pitch_rad, yaw_rad, 0.0), "XYZ").to_matrix()
    inv_rot = rot_m.inverted()

    cam_pos_three = inv_rot @ Vector((-bx / scale, -by / scale, cam_z / scale))
    fwd_three = (inv_rot @ Vector((0.0, 0.0, -1.0))).normalized()
    up_three = (inv_rot @ Vector((0.0, 1.0, 0.0))).normalized()

    cam_pos_bl = three_to_bl_vec(cam_pos_three)
    fwd_bl = three_to_bl_vec(fwd_three).normalized()
    up_bl = three_to_bl_vec(up_three).normalized()
    # Orthonormal basis matching camera local +X, +Y, +Z (view along -Z)
    x_axis = fwd_bl.cross(up_bl).normalized()
    y_axis = x_axis.cross(fwd_bl).normalized()
    z_axis = -fwd_bl
    rot_bl = Matrix((x_axis, y_axis, z_axis)).transposed().to_euler("XYZ")

    # Target point at distance (cam_z / scale) along view ray
    tgt_bl = cam_pos_bl + fwd_bl * (cam_z / scale)
    return {
        "posBl": cam_pos_bl,
        "rotEulerBl": rot_bl,
        "targetBl": tgt_bl,
        "dist": cam_z / scale,
        "three": {"bx": bx, "by": by, "camZ": cam_z, "scale": scale, "yawRad": yaw_rad, "pitchRad": pitch_rad},
    }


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
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            parts = [p.strip() for p in res.stdout.strip().splitlines()[0].split(",")]
            if len(parts) >= 4:
                return {
                    "gpuName": parts[0],
                    "usedMiB": int(parts[1]),
                    "totalMiB": int(parts[2]),
                    "utilPct": int(parts[3]),
                }
    except Exception:
        pass
    return None


def setup_optix_preview(scene, res_x, res_y, samples=24):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    device_name = "CPU"
    backend = "CPU"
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

    scene.render.use_persistent_data = True
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.use_denoising = True
    if backend == "OPTIX":
        try:
            scene.cycles.denoiser = "OPTIX"
        except Exception:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 16
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 1.8
    scene.cycles.volume_max_steps = 16
    scene.cycles.sample_clamp_direct = 18.0
    scene.cycles.sample_clamp_indirect = 6.0

    # Gate B1 fast persistent-data previsualization keeps OptiX BVH hot (~0.8-1.5s/frame);
    # Gate B2 production target enables full Cycles shutter motion blur (0.35s).
    scene.render.use_motion_blur = False
    scene.render.motion_blur_shutter = 0.35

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
    """
    Wraps a material's existing Output surface with Transparent BSDF mixed by a keyframes-driven
    AwakeningReveal Value node. Optionally adds organic radial wavefront growth from core_pos.
    """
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
        # Lightweight radial wavefront expansion from core_pos (fast OptiX evaluation, zero 3D TexNoise overhead)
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


def build_awakening_elements(scene):
    """Adds Spark, Convergence streams, Expanded 02a1fc8 Viewport Streams, and Procedural World Backdrop."""
    rng = np.random.default_rng(SEED)

    # Remove flat static plane backdrop so 360-deg procedural crimson world works for moving desktop & mobile cameras
    old_bg = bpy.data.objects.get("CrimsonAtmosphericBackdrop")
    if old_bg:
        old_bg.hide_render = True
        old_bg.hide_viewport = True

    # 1. Procedural 360-deg Obsidian-Burgundy-Crimson World (matches live 02a1fc8 DeepAtmosphere)
    world = scene.world or bpy.data.worlds.new("AwakeningWorld")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wbg = wnt.nodes.new("ShaderNodeBackground")
    wbg.name = "WorldStrengthControl"
    wbg.inputs["Strength"].default_value = 1.0

    wtex = wnt.nodes.new("ShaderNodeTexCoord")
    # Camera-independent spherical crimson halo around World origin (brain sits at 0,0,0) + directional glow
    wvec = wnt.nodes.new("ShaderNodeTexNoise")
    wvec.inputs["Scale"].default_value = 2.4
    wvec.inputs["Detail"].default_value = 3.0

    # Dot generated direction with direction toward brain from camera region for asymmetric crimson aura
    wdot = wnt.nodes.new("ShaderNodeVectorMath")
    wdot.operation = "DOT_PRODUCT"
    wdot.inputs[1].default_value = (-0.88, 0.36, -0.06)

    wmul_n = wnt.nodes.new("ShaderNodeMath")
    wmul_n.operation = "MULTIPLY"
    wmul_n.inputs[1].default_value = 0.22

    wadd = wnt.nodes.new("ShaderNodeMath")
    wadd.operation = "ADD"
    wadd.use_clamp = True

    wramp = wnt.nodes.new("ShaderNodeValToRGB")
    wramp.color_ramp.elements[0].position = 0.0
    wramp.color_ramp.elements[0].color = (0.0018, 0.0006, 0.0010, 1.0)  # Obsidian #0D0809
    e1 = wramp.color_ramp.elements.new(0.42)
    e1.color = (0.018, 0.0020, 0.0046, 1.0)  # Deep Burgundy #241015
    wramp.color_ramp.elements[-1].position = 0.94
    wramp.color_ramp.elements[-1].color = (0.072, 0.0048, 0.014, 1.0)  # Rich Imperial Crimson halo

    w_reveal_mul = wnt.nodes.new("ShaderNodeMix")
    w_reveal_mul.data_type = "RGBA"
    w_reveal_mul.name = "WorldRevealMix"
    w_reveal_mul.inputs["A"].default_value = (0.0004, 0.0002, 0.0003, 1.0)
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

    # 2. Act I Macro Spark Rig at Brain Core (0.0, 0.0, 0.12)
    spark_loc = Vector((0.0, 0.0, 0.12))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=0.0042, location=spark_loc)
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
    s_em.inputs["Color"].default_value = (1.0, 0.78, 0.36, 1.0)
    s_em.inputs["Strength"].default_value = 26.0
    s_tr = snt.nodes.new("ShaderNodeBsdfTransparent")
    s_mix = snt.nodes.new("ShaderNodeMixShader")
    s_mix.name = "SparkRevealMix"
    snt.links.new(s_tr.outputs["BSDF"], s_mix.inputs[1])
    snt.links.new(s_em.outputs["Emission"], s_mix.inputs[2])
    snt.links.new(s_mix.outputs["Shader"], sout.inputs["Surface"])
    spark_core.data.materials.append(m_spark)

    # Smooth exponential spark aura (high power Facing^6 guarantees 0.00 alpha well inside sphere edge - zero polygon boundary)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=28, radius=0.09, location=spark_loc)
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
    hlw.inputs["Blend"].default_value = 0.80
    h_inv = hnt.nodes.new("ShaderNodeMath")
    h_inv.operation = "SUBTRACT"
    h_inv.inputs[0].default_value = 1.0
    h_inv.use_clamp = True
    h_pow = hnt.nodes.new("ShaderNodeMath")
    h_pow.operation = "POWER"
    h_pow.inputs[1].default_value = 6.5
    hem = hnt.nodes.new("ShaderNodeEmission")
    hem.name = "SparkHaloEmission"
    hem.inputs["Color"].default_value = (1.0, 0.44, 0.04, 1.0)
    hem.inputs["Strength"].default_value = 1.55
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

    # Spark surrounding microscopic particles (Act I-II delicate dust grains)
    octa_v = [(0, 0, 1), (1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, -1)]
    octa_f = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)]
    micro_v, micro_f = [], []
    for _ in range(380):
        vec = Vector(rng.normal(0.0, 1.0, 3)).normalized()
        rr = float(rng.uniform(0.055, 0.68) ** 1.15)
        p = spark_loc + vec * rr
        pr = float(rng.uniform(0.00030, 0.00072))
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
    mem.inputs["Color"].default_value = (1.0, 0.68, 0.20, 1.0)
    mem.inputs["Strength"].default_value = 6.5
    mtr = mnt.nodes.new("ShaderNodeBsdfTransparent")
    mmix = mnt.nodes.new("ShaderNodeMixShader")
    mmix.name = "MicroRevealMix"
    mnt.links.new(mtr.outputs["BSDF"], mmix.inputs[1])
    mnt.links.new(mem.outputs["Emission"], mmix.inputs[2])
    mnt.links.new(mmix.outputs["Shader"], mout.inputs["Surface"])
    micro_obj.data.materials.append(m_micro)

    # 3A. Act II Convergence Inward Golden Spiral Streams (curving in from outer space toward spark core)
    conv_curve = bpy.data.curves.new("Layer7_ConvergenceStreamsData", type="CURVE")
    conv_curve.dimensions = "3D"
    conv_curve.bevel_depth = 1.0
    conv_curve.bevel_resolution = 1
    conv_curve.resolution_u = 16
    m_conv = bpy.data.materials["Mat_DataStreams"].copy()
    m_conv.name = "Mat_ConvergenceStreams"
    conv_curve.materials.append(m_conv)
    for i in range(28):
        ang0 = (i / 28.0) * math.pi * 2.0 + float(rng.uniform(-0.15, 0.15))
        elev = float(rng.uniform(-0.75, 0.75))
        sp = conv_curve.splines.new("NURBS")
        ctrl = []
        for s_idx, rr in enumerate((3.8, 2.3, 1.05, 0.22)):
            ang = ang0 + s_idx * 0.62
            pt = spark_loc + Vector((math.cos(ang) * rr * 0.72, math.sin(ang) * rr, elev * rr * 0.45))
            ctrl.append((pt, 0.00028 * (1.0 - s_idx * 0.18)))
        sp.points.add(len(ctrl) - 1)
        sp.use_endpoint_u = True
        sp.order_u = 4
        for k, (pt, rad) in enumerate(ctrl):
            sp.points[k].co = (pt.x, pt.y, pt.z, 1.0)
            sp.points[k].radius = rad
    conv_obj = bpy.data.objects.new("Layer7_ConvergenceStreams", conv_curve)
    scene.collection.objects.link(conv_obj)

    # 3B. Expanded 02a1fc8 Full-Viewport Ambient Streams (fine silky fibers across wide desktop/mobile)
    curve_data = bpy.data.curves.new("Layer7_ExpandedAmbientStreamsData", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = 1.0
    curve_data.bevel_resolution = 1
    curve_data.resolution_u = 16

    m_exp_streams = bpy.data.materials["Mat_DataStreams"].copy()
    m_exp_streams.name = "Mat_ExpandedStreams"
    curve_data.materials.append(m_exp_streams)

    for i in range(18):
        theta = (i / 18.0) * math.pi * 2.0 + float(rng.uniform(-0.16, 0.16))
        r_outer = float(rng.uniform(4.4, 7.6))
        z_outer = float(rng.uniform(-2.6, 2.8))
        p0 = Vector((math.cos(theta) * r_outer * 0.55, math.sin(theta) * r_outer, z_outer))
        p1 = Vector((math.cos(theta + 0.55) * 1.75, math.sin(theta + 0.55) * 2.25, z_outer * 0.35))
        p2 = Vector((math.cos(theta + 1.15) * 0.92, math.sin(theta + 1.15) * 1.25, float(rng.uniform(-0.55, 0.55))))
        p3 = Vector((math.cos(theta + 1.95) * r_outer * 0.65, math.sin(theta + 1.95) * r_outer, -z_outer * 0.65))
        sp = curve_data.splines.new("NURBS")
        ctrl = [p0, p1, p2, p3]
        sp.points.add(len(ctrl) - 1)
        sp.use_endpoint_u = True
        sp.order_u = 4
        r_base = float(rng.uniform(0.00044, 0.00074))
        for k, pt in enumerate(ctrl):
            sp.points[k].co = (pt.x, pt.y, pt.z, 1.0)
            t_u = k / (len(ctrl) - 1)
            sp.points[k].radius = r_base * (0.25 + 0.75 * math.sin(t_u * math.pi))

    exp_obj = bpy.data.objects.new("Layer7_ExpandedAmbientStreams", curve_data)
    scene.collection.objects.link(exp_obj)

    # Expanded full-viewport environmental particles (Act II-V surround depth)
    env_v, env_f = [], []
    for _ in range(950):
        vec = Vector(rng.normal(0.0, 1.0, 3)).normalized()
        rr = float(rng.uniform(1.05, 5.2))
        p = Vector((vec.x * rr * 0.85, vec.y * rr * 1.35, vec.z * rr * 0.72))
        pr = float(rng.uniform(0.0012, 0.0030))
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
        "exp_streams": exp_obj,
        "env_particles": env_obj,
        "mat_spark": m_spark,
        "mat_spark_halo": m_shalo,
        "mat_micro": m_micro,
        "mat_conv_streams": m_conv,
        "mat_exp_streams": m_exp_streams,
        "mat_env_particles": m_env_p,
    }


def configure_five_act_animation(scene, extras):
    """Configures deterministic 5-act material, particle, light, and compositor keyframes (f1..f180)."""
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
        "exp_streams": extras["mat_exp_streams"],
        "particles": bpy.data.materials["Mat_GoldenParticles"],
        "env_particles": extras["mat_env_particles"],
        "bokeh": bpy.data.materials["Mat_SoftBokeh"],
        "hub_hero": bpy.data.materials["Mat_hub_core_hero"],
        "hub_mid": bpy.data.materials["Mat_hub_core_mid"],
        "hub_minor": bpy.data.materials["Mat_hub_core_minor"],
        "hub_halo": bpy.data.materials["Mat_SynapticHalo"],
    }

    # Inject progressive reveal gates into brain & environment shaders
    rev_nodes = {
        "primary": inject_material_reveal_gate(mats["primary"], "AwakeningReveal", radial_feather=0.22),
        "secondary": inject_material_reveal_gate(mats["secondary"], "AwakeningReveal", radial_feather=0.28),
        "cortex": inject_material_reveal_gate(mats["cortex"], "AwakeningReveal", radial_feather=0.18),
        "tertiary": inject_material_reveal_gate(mats["tertiary"], "AwakeningReveal", radial_feather=0.24),
        "hub_hero": inject_material_reveal_gate(mats["hub_hero"], "AwakeningReveal", radial_feather=0.0),
        "hub_mid": inject_material_reveal_gate(mats["hub_mid"], "AwakeningReveal", radial_feather=0.0),
        "hub_minor": inject_material_reveal_gate(mats["hub_minor"], "AwakeningReveal", radial_feather=0.0),
        "hub_halo": inject_material_reveal_gate(mats["hub_halo"], "AwakeningReveal", radial_feather=0.0),
        "particles": inject_material_reveal_gate(mats["particles"], "AwakeningReveal", radial_feather=0.35),
        "cereb": inject_material_reveal_gate(mats["cereb"], "AwakeningReveal", radial_feather=0.20, core_pos=(0.0, 0.45, -0.45)),
        "stem": inject_material_reveal_gate(mats["stem"], "AwakeningReveal", radial_feather=0.18, core_pos=(0.0, 0.2, -0.55)),
        "stem_tip": inject_material_reveal_gate(mats["stem_tip"], "AwakeningReveal", radial_feather=0.22, core_pos=(0.0, 0.2, -0.55)),
        "streams": inject_material_reveal_gate(mats["streams"], "AwakeningReveal", radial_feather=0.0),
        "conv_streams": inject_material_reveal_gate(mats["conv_streams"], "AwakeningReveal", radial_feather=0.0),
        "exp_streams": inject_material_reveal_gate(mats["exp_streams"], "AwakeningReveal", radial_feather=0.0),
        "env_particles": inject_material_reveal_gate(mats["env_particles"], "AwakeningReveal", radial_feather=0.0),
        "bokeh": inject_material_reveal_gate(mats["bokeh"], "AwakeningReveal", radial_feather=0.0),
    }

    # Ensure cortex/stem volume density scales with reveal so Act I-II has zero dark occlusion
    vol_nodes = {}
    for k in ("cortex", "stem"):
        va = next((n for n in mats[k].node_tree.nodes if n.type == "VOLUME_ABSORPTION"), None)
        if va:
            vol_nodes[k] = (va, float(va.inputs["Density"].default_value))

    # Calibrated Gate R2.1 hybrid base emission strengths matching live 02a1fc8 WebGL
    for k, node_name, base_v in [
        ("cortex", "RimGlowScale", 0.42),
        ("stem", "RimGlowScale", 0.36),
        ("primary", "StrengthScale", 4.55),
        ("secondary", "StrengthScale", 3.35),
        ("tertiary", "StrengthScale", 1.85),
        ("cereb", "StrengthScale", 4.45),
        ("stem_tip", "StrengthScale", 6.20),
        ("hub_halo", "HubHaloEmission", 7.8),
        ("particles", "ParticleEmission", 7.2),
        ("env_particles", "ParticleEmission", 6.4),
    ]:
        n = mats[k].node_tree.nodes.get(node_name)
        if n:
            if "Strength" in n.inputs:
                n.inputs["Strength"].default_value = base_v
            elif len(n.inputs) > 1:
                n.inputs[1].default_value = base_v

    # Keyframe material animations smoothly across f1..f180 (step 3 frames + exact act bounds)
    sample_frames = sorted(set(list(range(1, 181, 3)) + [1, 12, 24, 41, 58, 75, 91, 113, 132, 160, 180]))
    world_mix = extras["world"].node_tree.nodes["WorldRevealMix"]
    spark_em = extras["mat_spark"].node_tree.nodes["SparkEmission"]
    spark_mix = extras["mat_spark"].node_tree.nodes["SparkRevealMix"]
    spark_halo_a = extras["mat_spark_halo"].node_tree.nodes["SparkHaloAlpha"]
    micro_mix = extras["mat_micro"].node_tree.nodes["MicroRevealMix"]
    micro_em = extras["mat_micro"].node_tree.nodes["MicroEmission"]

    bloom = scene.compositing_node_group.nodes["BloomGlare"]
    streaks = scene.compositing_node_group.nodes["StarGlare"]

    base_lights = {
        "KeyAmberRim": bpy.data.lights.get("KeyAmberRim"),
        "LeftSculptFill": bpy.data.lights.get("LeftSculptFill"),
        "ImperialCrimsonBack": bpy.data.lights.get("ImperialCrimsonBack"),
        "TopCrownSpecular": bpy.data.lights.get("TopCrownSpecular"),
        "StemWarmCore": bpy.data.lights.get("StemWarmCore"),
    }
    base_light_e = {"KeyAmberRim": 28.0, "LeftSculptFill": 12.0, "ImperialCrimsonBack": 210.0, "TopCrownSpecular": 18.0, "StemWarmCore": 3.6}
    hub_lights = [o.data for o in bpy.data.objects if o.type == "LIGHT" and o.name not in base_lights]
    hub_light_base = [float(l.energy) for l in hub_lights]

    for f in sample_frames:
        t = (f - 1) / float(TOTAL_FRAMES - 1) * DURATION_S

        # --- World Background (Obsidian darkness f1 -> Crimson depth f25..180) ---
        w_rev = smootherstep(0.65, 2.40, t) * 0.52 + smootherstep(2.40, 4.70, t) * 0.48
        # Slight climax boost in Act IV, settling cleanly to 1.0 in Act V
        w_rev = clamp(w_rev + smoothstep(3.8, 4.7, t) * (1.0 - smoothstep(4.9, 6.2, t)) * 0.22, 0.0, 1.22)
        world_mix.inputs["Factor"].default_value = w_rev
        world_mix.inputs["Factor"].keyframe_insert(data_path="default_value", frame=f)

        # --- Act I Spark (f1..f75 fades out smoothly as brain reveals) ---
        sp_in = smootherstep(0.06, 0.45, t)
        sp_flicker = 1.0 + 0.24 * math.sin(t * 14.0) + 0.14 * math.cos(t * 23.0)
        sp_out = 1.0 - smootherstep(2.25, 3.30, t)
        sp_vis = sp_in * sp_out
        spark_mix.inputs["Fac"].default_value = sp_vis
        spark_mix.inputs["Fac"].keyframe_insert(data_path="default_value", frame=f)
        spark_em.inputs["Strength"].default_value = 28.0 * sp_flicker * sp_in
        spark_em.inputs["Strength"].keyframe_insert(data_path="default_value", frame=f)
        spark_halo_a.inputs[1].default_value = 0.85 * sp_vis * (0.85 + 0.25 * math.sin(t * 9.0))
        spark_halo_a.inputs[1].keyframe_insert(data_path="default_value", frame=f)

        halo_scale = 0.28 + 0.38 * smootherstep(0.10, 1.80, t)
        extras["spark_halo"].scale = (halo_scale, halo_scale, halo_scale)
        extras["spark_halo"].keyframe_insert(data_path="scale", frame=f)

        # Hide unrevealed brain layers completely before Formation so Act I-II never cast transparent ray silhouettes
        hide_map = [
            (["CerebralHemisphere_Left", "CerebralHemisphere_Right"], t < 2.75),
            (["Cerebellum_Left", "Cerebellum_Right", "Brainstem_Pons_Medulla"], t < 3.15),
            (["Layer2_PrimaryOpticalFibers"], t < 2.28),
            (["Layer3A_SecondaryBranches"], t < 2.60),
            (["Layer3B_TertiaryMicrofibers"], t < 2.90),
            (["Layer5_VolumetricParticles"], t < 3.10),
            (["Layer6A_CerebellumBrainstemFibers", "Layer6A_BrainstemHelicalTracts"], t < 3.18),
            (["Layer4_SynapticHubs"], t < 3.05),
            (["Layer5_ForegroundBokeh"], t < 4.10),
            (["Layer6B_DataStreams"], t < 1.15),
            (["Layer7_ConvergenceStreams"], t < 0.75 or t > 3.75),
            (["AwakeningSpark_Core", "AwakeningSpark_Halo", "Layer7_SparkMicroField"], t > 3.70),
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
        m_vis = smootherstep(0.18, 0.70, t) * (1.0 - smootherstep(2.40, 3.60, t))
        micro_mix.inputs["Fac"].default_value = m_vis
        micro_mix.inputs["Fac"].keyframe_insert(data_path="default_value", frame=f)
        micro_em.inputs["Strength"].default_value = 3.5 + 6.5 * smootherstep(0.4, 1.8, t)
        micro_em.inputs["Strength"].keyframe_insert(data_path="default_value", frame=f)
        extras["micro_obj"].rotation_euler = (0.0, 0.0, t * 0.22)
        extras["micro_obj"].keyframe_insert(data_path="rotation_euler", frame=f)

        # --- Act II-V Convergence & Expanded Streams & Environment Particles ---
        conv_str_vis = smootherstep(0.85, 1.65, t) * (1.0 - smootherstep(2.60, 3.65, t))
        rev_nodes["conv_streams"].outputs[0].default_value = conv_str_vis
        rev_nodes["conv_streams"].outputs[0].keyframe_insert(data_path="default_value", frame=f)
        extras["conv_streams"].rotation_euler = (0.0, 0.0, -t * 0.28)
        extras["conv_streams"].keyframe_insert(data_path="rotation_euler", frame=f)

        env_p_vis = smootherstep(0.95, 2.20, t)
        rev_nodes["env_particles"].outputs[0].default_value = env_p_vis
        rev_nodes["env_particles"].outputs[0].keyframe_insert(data_path="default_value", frame=f)

        # Convergence inward scale modulation on ExpandedParticles in Act II (1.55 -> 1.00)
        conv_s = 1.0 + 0.42 * (1.0 - smootherstep(1.0, 2.8, t))
        extras["env_particles"].scale = (conv_s, conv_s, conv_s)
        extras["env_particles"].rotation_euler = (0.0, 0.0, t * 0.045)
        extras["env_particles"].keyframe_insert(data_path="scale", frame=f)
        extras["env_particles"].keyframe_insert(data_path="rotation_euler", frame=f)

        exp_str_vis = smootherstep(1.05, 2.35, t)
        rev_nodes["exp_streams"].outputs[0].default_value = exp_str_vis
        rev_nodes["exp_streams"].outputs[0].keyframe_insert(data_path="default_value", frame=f)

        str_vis = smootherstep(1.20, 2.55, t)
        rev_nodes["streams"].outputs[0].default_value = str_vis
        rev_nodes["streams"].outputs[0].keyframe_insert(data_path="default_value", frame=f)

        bok_vis = smootherstep(4.20, 5.50, t)
        rev_nodes["bokeh"].outputs[0].default_value = bok_vis
        rev_nodes["bokeh"].outputs[0].keyframe_insert(data_path="default_value", frame=f)

        # --- Act III Ordered Anatomical Formation ---
        p_rev = smootherstep(2.35, 3.15, t)
        s_rev = smootherstep(2.68, 3.45, t)
        c_rev = smootherstep(2.82, 3.60, t)
        t_rev = smootherstep(3.00, 3.65, t)
        h_rev = smootherstep(3.15, 3.78, t)
        gp_rev = smootherstep(3.20, 3.75, t)
        cb_rev = smootherstep(3.28, 3.85, t)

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

        # --- Act IV-V Lighting, Neural Impulse Speed & Climax -> WebGL Parity Cool-down ---
        climax = smoothstep(3.80, 4.65, t) * (1.0 - smoothstep(5.05, 6.95, t))
        em_mult = 1.0 + 0.34 * climax

        # Traveling impulse & stream wave phases (never freeze abruptly at 7.5s!)
        imp_node = mats["primary"].node_tree.nodes.get("ImpulsePhase")
        if imp_node:
            imp_val = t * 0.44 + 0.18 * smoothstep(3.8, 5.5, t)
            imp_node.outputs[0].default_value = imp_val
            imp_node.outputs[0].keyframe_insert(data_path="default_value", frame=f)

        for sm in (mats["streams"], mats["conv_streams"], mats["exp_streams"]):
            spn = sm.node_tree.nodes.get("StreamPhase")
            if spn:
                spn.outputs[0].default_value = t * (0.85 if sm == mats["conv_streams"] else 0.52)
                spn.outputs[0].keyframe_insert(data_path="default_value", frame=f)

        # Synaptic Hub Chain Reaction in Act IV settling into gentle idle waves in Act V
        for hk, base_e, amp, shift in [
            ("hub_hero", 54.0, 22.0, 0.0),
            ("hub_mid", 26.0, 11.0, 1.7),
            ("hub_minor", 11.0, 5.0, 3.4),
        ]:
            hn = mats[hk].node_tree.nodes.get("HubCoreEmission")
            if hn:
                wave = 0.5 + 0.5 * math.sin(t * 2.8 + shift)
                hn.inputs["Strength"].default_value = (base_e + amp * wave * climax) * h_rev * (1.0 + 0.18 * climax)
                hn.inputs["Strength"].keyframe_insert(data_path="default_value", frame=f)

        # Area/Rim lights fade in cleanly with anatomical reveal & cool gracefully in Act V
        for lname, ldata in base_lights.items():
            if ldata:
                ldata.energy = base_light_e[lname] * c_rev * (1.0 + 0.25 * climax)
                ldata.keyframe_insert(data_path="energy", frame=f)

        for idx, (hl, hb) in enumerate(zip(hub_lights, hub_light_base)):
            pulse = 1.0 + 0.45 * math.sin(t * 3.1 + idx * 0.7) * climax
            hl.energy = hb * h_rev * pulse
            hl.keyframe_insert(data_path="energy", frame=f)

        # Compositor Bloom + Streaks peak softly in Act IV and match live WebGL bloom in Act V
        bloom.inputs["Threshold"].default_value = 0.78 + 0.10 * smoothstep(5.5, 7.5, t)
        bloom.inputs["Strength"].default_value = 0.58 + 0.16 * climax - 0.10 * smoothstep(5.6, 7.5, t)
        bloom.inputs["Threshold"].keyframe_insert(data_path="default_value", frame=f)
        bloom.inputs["Strength"].keyframe_insert(data_path="default_value", frame=f)

        streaks.inputs["Threshold"].default_value = 4.2 + 0.6 * smoothstep(5.5, 7.5, t)
        streaks.inputs["Strength"].default_value = (0.34 + 0.26 * climax - 0.08 * smoothstep(5.6, 7.5, t)) * smootherstep(2.8, 3.9, t)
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
    idx = int(np.searchsorted(t_arr, t_q, side="right")) - 1
    idx = max(0, min(n - 2, idx))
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
            # Smoothly blend orientation into exact Three.js camera Euler over Act V (5.5..7.5s)
            orient_blend = smootherstep(5.4, 7.5, t)
            q_look = look_rot.to_quaternion()
            q_final = final_cam["rotEulerBl"].to_quaternion()
            rot = q_look.slerp(q_final, orient_blend).to_euler("XYZ")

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

        # Zero motion blur on the very last transition frames so Frame 180 is razor crisp for WebGL handoff
        if f in (1, 24, 41, 58, 75, 91, 113, 132, 160, 180):
            keyframes_log.append({
                "frame": f,
                "tSec": round(t, 3),
                "posBl": [round(v, 4) for v in pos],
                "targetBl": [round(v, 4) for v in tgt],
                "rotDegBl": [round(math.degrees(v), 2) for v in rot],
                "lensMmVerticalFit": round(lens, 3),
                "vFovDeg": round(math.degrees(2.0 * math.atan(24.0 / (2.0 * lens))), 2),
                "focusDist": round((tgt - pos).length, 4),
                "fstop": round(fstop, 2),
            })
    return keyframes_log


def build_rig_for_composition(composition):
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_R2_1))
    scene = bpy.context.scene
    res_x, res_y = (960, 540) if composition == "desktop" else (540, 960)
    gpu_info = setup_optix_preview(scene, res_x=res_x, res_y=res_y, samples=22)

    extras = build_awakening_elements(scene)
    configure_five_act_animation(scene, extras)

    final_lens = 24.0 / (2.0 * math.tan(math.radians(42.0) / 2.0))  # 31.2610 mm = 42 deg vertical FOV
    spark_pt = Vector((0.0, 0.0, 0.12))
    core_center = Vector((0.0, 0.02, 0.05))

    if composition == "desktop":
        # Live 02a1fc8 16:9 desktop calibration
        final_cam = compute_exact_handoff_camera(bx=1.84869, by=0.22, cam_z=6.45, scale=2.04701, yaw_rad=-1.177, pitch_rad=-0.045)
        anchors = [
            (0.00, Vector((0.88, -0.62, 0.38)), spark_pt, 54.0, 3.6),
            (1.00, Vector((0.76, -0.52, 0.32)), spark_pt, 48.0, 3.8),
            (2.40, Vector((2.35, -1.65, 0.50)), core_center, 38.0, 4.4),
            (3.80, Vector((2.95, -1.78, 0.52)), Vector((0.04, -0.05, 0.02)), 33.5, 5.0),
            (5.50, final_cam["posBl"] * 0.90 + Vector((0.12, -0.20, 0.10)), final_cam["targetBl"] * 0.45, 32.0, 6.4),
            (7.50, final_cam["posBl"], final_cam["targetBl"], final_lens, 16.0),
        ]
        blend_out = BLEND_B1_DESK
    else:
        # Independent portrait 9:16 mobile calibration matching live 02a1fc8 portrait composition
        final_cam = compute_exact_handoff_camera(bx=0.05, by=-0.04, cam_z=6.95, scale=1.2519, yaw_rad=-1.177, pitch_rad=-0.045)
        anchors = [
            (0.00, Vector((0.92, -0.66, 0.40)), spark_pt, 52.0, 3.6),
            (1.00, Vector((0.80, -0.56, 0.34)), spark_pt, 46.0, 3.8),
            (2.40, Vector((2.65, -1.88, 0.52)), core_center, 36.5, 4.4),
            (3.80, Vector((3.55, -2.10, 0.56)), Vector((0.02, 0.0, 0.0)), 33.0, 5.2),
            (5.50, final_cam["posBl"] * 0.88 + Vector((0.15, -0.18, 0.14)), final_cam["targetBl"] * 0.55, 31.8, 6.4),
            (7.50, final_cam["posBl"], final_cam["targetBl"], final_lens, 16.0),
        ]
        blend_out = BLEND_B1_MOB

    cam_keyframes = apply_camera_trajectory(scene, anchors, final_cam)

    # Reduce motion blur cleanly near end of Act V for sharp handoff frame
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    return scene, gpu_info, cam_keyframes, final_cam


def render_keyframes():
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    stats = {"keyframes": [], "gpuInfo": {}, "cameraKeyframes": {}}

    # Build both rigs once cleanly and save .blends for fast resumable rendering
    scene_d, gpu_d, ck_d, final_d = build_rig_for_composition("desktop")
    scene_m, gpu_m, ck_m, final_m = build_rig_for_composition("mobile")
    stats["gpuInfo"] = gpu_d
    stats["cameraKeyframes"] = {"desktop": ck_d, "mobile": ck_m}

    peak_vram = 0
    for comp_target in ("desktop", "mobile"):
        blend_p = BLEND_B1_DESK if comp_target == "desktop" else BLEND_B1_MOB
        bpy.ops.wm.open_mainfile(filepath=str(blend_p))
        scene = bpy.context.scene
        scene.render.use_persistent_data = True
        for fname, comp, frame_num, t_sec, desc in KEYFRAME_SPECS:
            if comp != comp_target:
                continue
            scene.frame_set(frame_num)
            out_p = REVIEW_DIR / fname
            scene.render.filepath = str(out_p)
            t0 = time.time()
            bpy.ops.render.render(write_still=True)
            dt = round(time.time() - t0, 2)
            nv = query_nvidia_stats()
            if nv and nv["usedMiB"] > peak_vram:
                peak_vram = nv["usedMiB"]
            stats["keyframes"].append({
                "file": fname,
                "composition": comp,
                "frame": frame_num,
                "tSec": t_sec,
                "act": desc,
                "renderSec": dt,
                "vramUsedMiB": nv["usedMiB"] if nv else None,
                "gpuUtilPct": nv["utilPct"] if nv else None,
            })
            print(f"KEYFRAME_OK {fname} ({dt}s)", flush=True)

    stats["peakVramMiB"] = peak_vram
    (WORK_DIR / "keyframes_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print("ALL_KEYFRAMES_DONE", flush=True)


def render_sequence(comp):
    blend_p = BLEND_B1_DESK if comp == "desktop" else BLEND_B1_MOB
    out_dir = DESK_FRAMES_DIR if comp == "desktop" else MOB_FRAMES_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    if not blend_p.exists():
        build_rig_for_composition(comp)

    bpy.ops.wm.open_mainfile(filepath=str(blend_p))
    scene = bpy.context.scene
    scene.render.use_persistent_data = True
    scene.cycles.samples = 18
    scene.cycles.adaptive_threshold = 0.028

    t0 = time.time()
    rendered = 0
    skipped = 0
    peak_vram = 0

    for f in range(1, TOTAL_FRAMES + 1):
        fpath = out_dir / f"frame_{f:04d}.png"
        if fpath.exists() and fpath.stat().st_size > 2000:
            skipped += 1
            continue
        scene.frame_set(f)
        scene.render.use_motion_blur = f < 168
        scene.render.filepath = str(fpath)
        bpy.ops.render.render(write_still=True)
        rendered += 1
        if f in (1, 24, 48, 72, 96, 120, 144, 168, 180):
            nv = query_nvidia_stats()
            if nv and nv["usedMiB"] > peak_vram:
                peak_vram = nv["usedMiB"]
            print(f"SEQ_{comp.upper()} {f}/{TOTAL_FRAMES} ({round(time.time() - t0, 1)}s)", flush=True)

    dt = round(time.time() - t0, 2)
    seq_stats = {
        "composition": comp,
        "framesTotal": TOTAL_FRAMES,
        "framesRendered": rendered,
        "framesSkippedExisting": skipped,
        "elapsedSec": dt,
        "secPerFrame": round(dt / max(rendered, 1), 3),
        "peakVramMiB": peak_vram,
    }
    (WORK_DIR / f"seq_{comp}_stats.json").write_text(json.dumps(seq_stats, indent=2), encoding="utf-8")
    print(f"SEQ_{comp.upper()}_DONE", json.dumps(seq_stats), flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("keyframes", "desktop", "mobile"), required=True)
    args = parser.parse_args(argv)

    if args.mode == "keyframes":
        render_keyframes()
    elif args.mode == "desktop":
        render_sequence("desktop")
    elif args.mode == "mobile":
        render_sequence("mobile")


if __name__ == "__main__":
    main()
