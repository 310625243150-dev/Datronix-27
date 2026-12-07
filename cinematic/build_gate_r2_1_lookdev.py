"""
DATRONIX '27 — Gate R2.1 Final Reference-Matching Cinematic Refinement
Blender Cycles RTX 5050 OptiX Pipeline

Upgrades Gate R2 Variant B (d8bc760) to achieve close artistic parity with
cinematic/references/neural-brain-target.png without replacing the clean-room
5-part anatomical sculpt:
  1. Cortical Volume: Satin obsidian-burgundy glass volume with gyral-crest amber glow
     and deep dark sulcal valleys.
  2. Neural Fiber Hierarchy:
     - Primary: Mesh-geodesic A* gyral-contour pathways + curved white-matter internal arcs
     - Secondary: Tangent-smooth bifurcating branches fading cleanly to zero radius/alpha
     - Tertiary: Dense ~2,200 hair-thin cortical microfibers aligned to N x grad(CorticalSulc)
  3. Synaptic Hubs: Tiered intensity (Hero/Mid/Minor) with pinhole Royal Ivory cores,
     exponential amber-orange outer haloes, 6-spoke starburst streaks, and bounce lights.
  4. Volumetric Micro-Particles: Non-uniform ~16,000 multi-depth embers clustered around
     primary fibers, hub basins, gyral crowns, cerebellar folia, and internal tracts.
  5. Cerebellum & Brainstem: Folia-flow cerebellar ribbons + glowing interconnected helical
     brainstem cords dissolving downward into tapering strands and golden particle mist.
  6. Data Currents & Animation: Sweeping orbital data ribbons + traveling wave packets +
     staggered hub pulses + gentle 5-second camera motion preview.
"""

import heapq
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

ROOT = Path(__file__).resolve().parent.parent
BLEND_R2 = ROOT / "cinematic" / ".renders" / "anatomical_brain_r2.blend"
BLEND_R2_1 = ROOT / "cinematic" / ".renders" / "anatomical_brain_r2_1_lookdev.blend"
OUT_DIR = ROOT / "reviews" / "reference-driven-brain" / "gate-r2-1"
GATE_R2_VAR_B = ROOT / "reviews" / "reference-driven-brain" / "gate-r2" / "03-variant-b-hybrid-intelligence.png"
TARGET_REF = ROOT / "cinematic" / "references" / "neural-brain-target.png"
SEED = 27022027


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def query_nvidia_vram():
    try:
        res = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.used,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            parts = [p.strip() for p in res.stdout.strip().splitlines()[0].split(",")]
            if len(parts) >= 3:
                return {"gpuName": parts[0], "usedMiB": int(parts[1]), "totalMiB": int(parts[2])}
    except Exception:
        pass
    return None


def setup_cycles_optix(scene, samples=128, res_x=1600, res_y=900):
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
                is_gpu = d.type == try_backend
                d.use = is_gpu
                if is_gpu:
                    gpu_found = True
                    device_name = d.name
                    backend = try_backend
            if gpu_found:
                scene.cycles.device = "GPU"
                break
        except Exception:
            continue

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    if backend == "OPTIX":
        try:
            scene.cycles.denoiser = "OPTIX"
        except Exception:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 12
    scene.cycles.volume_bounces = 1
    scene.cycles.volume_step_rate = 1.4
    scene.cycles.volume_max_steps = 64
    scene.cycles.sample_clamp_direct = 20.0
    scene.cycles.sample_clamp_indirect = 8.0

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.18
    scene.view_settings.gamma = 1.0
    return {"device": device_name, "backend": backend}


def setup_compositor(scene):
    scene.use_nodes = True
    nt = bpy.data.node_groups.new("DatronixR2_1Compositor", "CompositorNodeTree")
    scene.compositing_node_group = nt
    nt.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = nt.nodes.new("CompositorNodeRLayers")

    bloom = nt.nodes.new("CompositorNodeGlare")
    bloom.name = "BloomGlare"
    bloom.inputs["Type"].default_value = "Bloom"
    bloom.inputs["Quality"].default_value = "High"
    bloom.inputs["Threshold"].default_value = 0.78
    bloom.inputs["Size"].default_value = 0.72
    bloom.inputs["Strength"].default_value = 0.64
    bloom.inputs["Tint"].default_value = (1.0, 0.54, 0.10, 1.0)

    # Crisp optical diffraction streaks triggered cleanly on pinhole Hero/Mid ivory cores
    streaks = nt.nodes.new("CompositorNodeGlare")
    streaks.name = "StarGlare"
    streaks.inputs["Type"].default_value = "Streaks"
    streaks.inputs["Quality"].default_value = "High"
    streaks.inputs["Threshold"].default_value = 4.2
    streaks.inputs["Strength"].default_value = 0.48
    streaks.inputs["Streaks"].default_value = 6
    streaks.inputs["Streaks Angle"].default_value = math.radians(22.0)
    streaks.inputs["Fade"].default_value = 0.86
    streaks.inputs["Tint"].default_value = (1.0, 0.66, 0.20, 1.0)

    out_node = nt.nodes.new("NodeGroupOutput")
    nt.links.new(rl.outputs["Image"], bloom.inputs["Image"])
    nt.links.new(bloom.outputs["Image"], streaks.inputs["Image"])
    nt.links.new(streaks.outputs["Image"], out_node.inputs["Image"])
    return nt, bloom, streaks


def build_materials():
    mats = {}

    # 1. Cortical & Brainstem Volume (Obsidian #0D0809 sulci + Deep Burgundy #241015 + gyral amber glow)
    def make_anatomical_mat(name, is_stem=False):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        mix_glass = nt.nodes.new("ShaderNodeMixShader")
        add_rim = nt.nodes.new("ShaderNodeAddShader")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        rim_em = nt.nodes.new("ShaderNodeEmission")
        rim_em.name = "AnatomicalRimEmission"

        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.38

        transp.inputs["Color"].default_value = (0.38, 0.10, 0.06, 1.0) if not is_stem else (0.44, 0.14, 0.06, 1.0)

        attr = nt.nodes.new("ShaderNodeAttribute")
        attr.attribute_name = "CorticalSulc"

        ramp_col = nt.nodes.new("ShaderNodeValToRGB")
        ramp_col.color_ramp.elements[0].position = 0.20
        ramp_col.color_ramp.elements[0].color = (0.0025, 0.0008, 0.0012, 1.0)  # Deep Obsidian recessed sulcus
        e1 = ramp_col.color_ramp.elements.new(0.58)
        e1.color = (0.015, 0.0028, 0.0052, 1.0)                                # Deep Burgundy fold wall
        ramp_col.color_ramp.elements[-1].position = 0.92
        ramp_col.color_ramp.elements[-1].color = (0.042, 0.0075, 0.010, 1.0)   # Rich crimson-obsidian gyral crest

        ramp_rough = nt.nodes.new("ShaderNodeValToRGB")
        ramp_rough.color_ramp.elements[0].position = 0.18
        ramp_rough.color_ramp.elements[0].color = (0.74, 0.74, 0.74, 1.0)    # Matte deep sulcus
        ramp_rough.color_ramp.elements[-1].position = 0.90
        ramp_rough.color_ramp.elements[-1].color = (0.44, 0.44, 0.44, 1.0)   # Satin ridge (never wet plastic or bronze!)

        bsdf.inputs["Base Color"].default_value = (0.022, 0.005, 0.008, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.08
        bsdf.inputs["IOR"].default_value = 1.40
        bsdf.inputs["Coat Weight"].default_value = 0.10
        bsdf.inputs["Coat Roughness"].default_value = 0.42
        bsdf.inputs["Specular IOR Level"].default_value = 0.34
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.14
            bsdf.inputs["Subsurface Scale"].default_value = 0.05

        if not is_stem:
            nt.links.new(attr.outputs["Fac"], ramp_col.inputs["Fac"])
            nt.links.new(ramp_col.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(attr.outputs["Fac"], ramp_rough.inputs["Fac"])
            nt.links.new(ramp_rough.outputs["Color"], bsdf.inputs["Roughness"])
        else:
            bsdf.inputs["Roughness"].default_value = 0.46

        # Controlled amber edge sheen strictly along grazing gyral crowns (keeps interior obsidian-burgundy!)
        rim_lw = nt.nodes.new("ShaderNodeLayerWeight")
        rim_lw.inputs["Blend"].default_value = 0.30
        rim_pow = nt.nodes.new("ShaderNodeMath")
        rim_pow.operation = "POWER"
        rim_pow.inputs[1].default_value = 3.6
        ridge_bias = nt.nodes.new("ShaderNodeMath")
        ridge_bias.operation = "MULTIPLY_ADD"
        ridge_bias.inputs[1].default_value = 0.96
        ridge_bias.inputs[2].default_value = 0.04  # Preserve dark obsidian volume on forward-facing cortex

        rim_mul = nt.nodes.new("ShaderNodeMath")
        rim_mul.operation = "MULTIPLY"
        rim_mul.name = "RimGlowScale"
        rim_mul.inputs[1].default_value = 0.34

        if not is_stem:
            sulc_pow = nt.nodes.new("ShaderNodeMath")
            sulc_pow.operation = "POWER"
            sulc_pow.inputs[1].default_value = 2.6
            sulc_mask = nt.nodes.new("ShaderNodeMath")
            sulc_mask.operation = "MULTIPLY"
            nt.links.new(rim_lw.outputs["Fresnel"], rim_pow.inputs[0])
            nt.links.new(rim_pow.outputs["Value"], ridge_bias.inputs[0])
            nt.links.new(attr.outputs["Fac"], sulc_pow.inputs[0])
            nt.links.new(ridge_bias.outputs["Value"], sulc_mask.inputs[0])
            nt.links.new(sulc_pow.outputs["Value"], sulc_mask.inputs[1])
            nt.links.new(sulc_mask.outputs["Value"], rim_mul.inputs[0])
        else:
            nt.links.new(rim_lw.outputs["Fresnel"], rim_pow.inputs[0])
            nt.links.new(rim_pow.outputs["Value"], ridge_bias.inputs[0])
            nt.links.new(ridge_bias.outputs["Value"], rim_mul.inputs[0])

        rim_em.inputs["Color"].default_value = (1.00, 0.36, 0.03, 1.0)
        ramp_fac = nt.nodes.new("ShaderNodeValToRGB")
        ramp_fac.name = "TransparencyMixRamp"
        ramp_fac.color_ramp.elements[0].position = 0.0
        ramp_fac.color_ramp.elements[0].color = (0.20, 0.20, 0.20, 1.0) if not is_stem else (0.14, 0.14, 0.14, 1.0)
        ramp_fac.color_ramp.elements[-1].position = 0.78
        ramp_fac.color_ramp.elements[-1].color = (0.68, 0.68, 0.68, 1.0) if not is_stem else (0.42, 0.42, 0.42, 1.0)
        nt.links.new(lw.outputs["Facing"], ramp_fac.inputs["Fac"])

        if not is_stem:
            nt.links.new(ramp_fac.outputs["Color"], mix_glass.inputs["Fac"])
            nt.links.new(rim_mul.outputs["Value"], rim_em.inputs["Strength"])
        else:
            # Smoothly transition brainstem volume to warm illuminated pons top -> gentle bottom fade
            tc_st = nt.nodes.new("ShaderNodeTexCoord")
            sep_st = nt.nodes.new("ShaderNodeSeparateXYZ")
            fade_st = nt.nodes.new("ShaderNodeValToRGB")
            fade_st.name = "StemTipFadeRamp"
            fade_st.color_ramp.elements[0].position = 0.10
            fade_st.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
            e_st1 = fade_st.color_ramp.elements.new(0.45)
            e_st1.color = (1.0, 1.0, 1.0, 1.0)
            e_st2 = fade_st.color_ramp.elements.new(0.76)
            e_st2.color = (0.88, 0.88, 0.88, 1.0)
            fade_st.color_ramp.elements[-1].position = 0.94
            fade_st.color_ramp.elements[-1].color = (0.0, 0.0, 0.0, 1.0)
            mul_st = nt.nodes.new("ShaderNodeMath")
            mul_st.operation = "MULTIPLY"
            mul_st_rim = nt.nodes.new("ShaderNodeMath")
            mul_st_rim.operation = "MULTIPLY"
            nt.links.new(tc_st.outputs["Generated"], sep_st.inputs["Vector"])
            nt.links.new(sep_st.outputs["Z"], fade_st.inputs["Fac"])
            nt.links.new(ramp_fac.outputs["Color"], mul_st.inputs[0])
            nt.links.new(fade_st.outputs["Color"], mul_st.inputs[1])
            nt.links.new(mul_st.outputs["Value"], mix_glass.inputs["Fac"])
            nt.links.new(rim_mul.outputs["Value"], mul_st_rim.inputs[0])
            nt.links.new(fade_st.outputs["Color"], mul_st_rim.inputs[1])
            nt.links.new(mul_st_rim.outputs["Value"], rim_em.inputs["Strength"])

        nt.links.new(transp.outputs["BSDF"], mix_glass.inputs[1])
        nt.links.new(bsdf.outputs["BSDF"], mix_glass.inputs[2])
        nt.links.new(mix_glass.outputs["Shader"], add_rim.inputs[0])
        nt.links.new(rim_em.outputs["Emission"], add_rim.inputs[1])
        nt.links.new(add_rim.outputs["Shader"], out.inputs["Surface"])

        vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
        vol.inputs["Color"].default_value = (0.34, 0.05, 0.06, 1.0)
        vol.inputs["Density"].default_value = 0.90
        nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
        return m

    mats["cortex"] = make_anatomical_mat("Mat_AnatomicalCortex", is_stem=False)
    mats["stem"] = make_anatomical_mat("Mat_AnatomicalBrainstem", is_stem=True)

    # 2. Primary Trunks (hub -> hub): Bright near endpoints, rich amber mid-span, plus traveling impulse wave!
    def make_trunk_mat(name, c_mid, c_warm, c_end, base_strength):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")

        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

        ob = nt.nodes.new("ShaderNodeObjectInfo")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 8.0
        noise.inputs["Detail"].default_value = 2.0

        # Distance from nearest endpoint (u=0 or u=1) -> 1 at ends, 0 at center
        math_sub = nt.nodes.new("ShaderNodeMath")
        math_sub.operation = "SUBTRACT"
        math_sub.inputs[1].default_value = 0.5
        math_abs = nt.nodes.new("ShaderNodeMath")
        math_abs.operation = "ABSOLUTE"
        math_mul = nt.nodes.new("ShaderNodeMath")
        math_mul.operation = "MULTIPLY"
        math_mul.inputs[1].default_value = 2.0

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (*c_mid, 1.0)
        e_w = ramp.color_ramp.elements.new(0.68)
        e_w.color = (*c_warm, 1.0)
        ramp.color_ramp.elements[-1].position = 0.96
        ramp.color_ramp.elements[-1].color = (*c_end, 1.0)

        str_ramp = nt.nodes.new("ShaderNodeValToRGB")
        str_ramp.color_ramp.elements[0].position = 0.0
        str_ramp.color_ramp.elements[0].color = (0.55, 0.55, 0.55, 1.0)
        str_ramp.color_ramp.elements[-1].position = 0.96
        str_ramp.color_ramp.elements[-1].color = (2.15, 2.15, 2.15, 1.0)

        # Animated traveling impulse node (keyframed smoothly during animation preview)
        pulse_phase = nt.nodes.new("ShaderNodeValue")
        pulse_phase.name = "ImpulsePhase"
        pulse_phase.outputs[0].default_value = 0.25

        comb_w = nt.nodes.new("ShaderNodeCombineXYZ")
        add_u = nt.nodes.new("ShaderNodeMath")
        add_u.operation = "SUBTRACT"
        add_rand = nt.nodes.new("ShaderNodeMath")
        add_rand.operation = "MULTIPLY_ADD"
        add_rand.inputs[1].default_value = 0.65
        nt.links.new(ob.outputs["Random"], add_rand.inputs[0])
        nt.links.new(pulse_phase.outputs[0], add_rand.inputs[2])
        nt.links.new(sep.outputs["X"], add_u.inputs[0])
        nt.links.new(add_rand.outputs["Value"], add_u.inputs[1])
        nt.links.new(add_u.outputs["Value"], comb_w.inputs["X"])

        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "X"
        wave.inputs["Scale"].default_value = 1.65
        wave.inputs["Distortion"].default_value = 0.0
        nt.links.new(comb_w.outputs["Vector"], wave.inputs["Vector"])

        pkt_ramp = nt.nodes.new("ShaderNodeValToRGB")
        pkt_ramp.color_ramp.elements[0].position = 0.80
        pkt_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        pkt_ramp.color_ramp.elements[-1].position = 0.98
        pkt_ramp.color_ramp.elements[-1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(wave.outputs["Fac"], pkt_ramp.inputs["Fac"])

        pulse_boost = nt.nodes.new("ShaderNodeMath")
        pulse_boost.operation = "MULTIPLY_ADD"
        pulse_boost.inputs[1].default_value = 1.35
        pulse_boost.inputs[2].default_value = 0.82
        nt.links.new(pkt_ramp.outputs["Color"], pulse_boost.inputs[0])

        str_mult = nt.nodes.new("ShaderNodeMath")
        str_mult.operation = "MULTIPLY"
        str_mult.name = "StrengthScale"
        str_mult.inputs[1].default_value = base_strength

        noise_mix = nt.nodes.new("ShaderNodeMath")
        noise_mix.operation = "MULTIPLY_ADD"
        noise_mix.inputs[1].default_value = 0.35
        noise_mix.inputs[2].default_value = 0.80

        mul_a = nt.nodes.new("ShaderNodeMath")
        mul_a.operation = "MULTIPLY"
        mul_b = nt.nodes.new("ShaderNodeMath")
        mul_b.operation = "MULTIPLY"

        nt.links.new(sep.outputs["X"], math_sub.inputs[0])
        nt.links.new(math_sub.outputs["Value"], math_abs.inputs[0])
        nt.links.new(math_abs.outputs["Value"], math_mul.inputs[0])
        nt.links.new(math_mul.outputs["Value"], ramp.inputs["Fac"])
        nt.links.new(math_mul.outputs["Value"], str_ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
        nt.links.new(str_ramp.outputs["Color"], noise_mix.inputs[0])
        nt.links.new(noise.outputs["Fac"], mul_a.inputs[1])
        nt.links.new(noise_mix.outputs["Value"], str_mult.inputs[0])
        nt.links.new(str_mult.outputs["Value"], mul_a.inputs[0])
        nt.links.new(mul_a.outputs["Value"], mul_b.inputs[0])
        nt.links.new(pulse_boost.outputs["Value"], mul_b.inputs[1])
        nt.links.new(mul_b.outputs["Value"], em.inputs["Strength"])
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        return m

    # 3. Feather-Tipped Branches & Tertiary Filaments (UV.X -> alpha fade eliminates chopped needle ends!)
    def make_feather_fiber_mat(name, c_root, c_mid, c_tip, base_strength, both_ends=False):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        mix = nt.nodes.new("ShaderNodeMixShader")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        em = nt.nodes.new("ShaderNodeEmission")

        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

        col_ramp = nt.nodes.new("ShaderNodeValToRGB")
        alpha_ramp = nt.nodes.new("ShaderNodeValToRGB")

        if both_ends:
            # Tertiary microfibers & cerebellar arcs: soft bell fade at BOTH ends (u=0 and u=1 -> alpha 0)
            col_ramp.color_ramp.elements[0].position = 0.0
            col_ramp.color_ramp.elements[0].color = (*c_tip, 1.0)
            e_m = col_ramp.color_ramp.elements.new(0.50)
            e_m.color = (*c_root, 1.0)
            col_ramp.color_ramp.elements[-1].position = 1.0
            col_ramp.color_ramp.elements[-1].color = (*c_tip, 1.0)

            alpha_ramp.color_ramp.elements[0].position = 0.0
            alpha_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
            e_a1 = alpha_ramp.color_ramp.elements.new(0.22)
            e_a1.color = (0.90, 0.90, 0.90, 1.0)
            e_a2 = alpha_ramp.color_ramp.elements.new(0.78)
            e_a2.color = (0.90, 0.90, 0.90, 1.0)
            alpha_ramp.color_ramp.elements[-1].position = 1.0
            alpha_ramp.color_ramp.elements[-1].color = (0.0, 0.0, 0.0, 1.0)
        else:
            # Branching secondary fibers: bright root (u=0) -> deep amber mid -> invisible feather tip (u=1)
            col_ramp.color_ramp.elements[0].position = 0.0
            col_ramp.color_ramp.elements[0].color = (*c_root, 1.0)
            e_m = col_ramp.color_ramp.elements.new(0.45)
            e_m.color = (*c_mid, 1.0)
            col_ramp.color_ramp.elements[-1].position = 0.96
            col_ramp.color_ramp.elements[-1].color = (*c_tip, 1.0)

            alpha_ramp.color_ramp.elements[0].position = 0.0
            alpha_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
            e_a1 = alpha_ramp.color_ramp.elements.new(0.48)
            e_a1.color = (0.88, 0.88, 0.88, 1.0)
            alpha_ramp.color_ramp.elements[-1].position = 0.96
            alpha_ramp.color_ramp.elements[-1].color = (0.0, 0.0, 0.0, 1.0)

        str_scale = nt.nodes.new("ShaderNodeMath")
        str_scale.operation = "MULTIPLY"
        str_scale.name = "StrengthScale"
        str_scale.inputs[1].default_value = base_strength

        nt.links.new(sep.outputs["X"], col_ramp.inputs["Fac"])
        nt.links.new(sep.outputs["X"], alpha_ramp.inputs["Fac"])
        nt.links.new(col_ramp.outputs["Color"], em.inputs["Color"])
        nt.links.new(alpha_ramp.outputs["Color"], str_scale.inputs[0])
        nt.links.new(str_scale.outputs["Value"], em.inputs["Strength"])
        nt.links.new(alpha_ramp.outputs["Color"], mix.inputs["Fac"])
        nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
        nt.links.new(em.outputs["Emission"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        return m

    mats["primary_trunk"] = make_trunk_mat(
        "Mat_PrimaryTrunk",
        c_mid=(0.94, 0.30, 0.015),
        c_warm=(1.00, 0.54, 0.08),
        c_end=(1.00, 0.84, 0.46),
        base_strength=3.8,
    )
    mats["secondary_branch"] = make_feather_fiber_mat(
        "Mat_SecondaryBranch",
        c_root=(1.00, 0.66, 0.18),
        c_mid=(0.92, 0.34, 0.02),
        c_tip=(0.45, 0.12, 0.01),
        base_strength=2.9,
        both_ends=False,
    )
    mats["tertiary_micro"] = make_feather_fiber_mat(
        "Mat_TertiaryMicro",
        c_root=(0.92, 0.34, 0.02),
        c_mid=(0.74, 0.22, 0.015),
        c_tip=(0.35, 0.08, 0.01),
        base_strength=1.45,
        both_ends=True,
    )
    mats["cereb_stem_fiber"] = make_feather_fiber_mat(
        "Mat_CerebStemFiber",
        c_root=(1.00, 0.60, 0.12),
        c_mid=(0.90, 0.34, 0.02),
        c_tip=(0.42, 0.10, 0.01),
        base_strength=3.5,
        both_ends=True,
    )
    mats["stem_tip_fiber"] = make_feather_fiber_mat(
        "Mat_StemTipFiber",
        c_root=(1.00, 0.62, 0.12),
        c_mid=(0.88, 0.32, 0.02),
        c_tip=(0.24, 0.04, 0.005),
        base_strength=3.8,
        both_ends=False,
    )

    # 4. Synaptic Hubs: 3 Tiered Cores (Hero/Mid/Minor) + Sharp Exponential Warm Amber Halo
    for tier_key, core_col, core_str in (
        ("hub_core_hero", (1.0, 0.94, 0.76, 1.0), 62.0),
        ("hub_core_mid", (1.0, 0.88, 0.58, 1.0), 30.0),
        ("hub_core_minor", (1.0, 0.68, 0.24, 1.0), 12.0),
    ):
        mc = bpy.data.materials.new(f"Mat_{tier_key}")
        mc.use_nodes = True
        nt = mc.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.name = "HubCoreEmission"
        em.inputs["Color"].default_value = core_col
        em.inputs["Strength"].default_value = core_str
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        mats[tier_key] = mc

    m_hub_halo = bpy.data.materials.new("Mat_SynapticHalo")
    m_hub_halo.use_nodes = True
    nt = m_hub_halo.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = "HubHaloEmission"
    em.inputs["Color"].default_value = (1.0, 0.38, 0.02, 1.0)
    em.inputs["Strength"].default_value = 7.2
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.78
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 4.4  # Fast exponential Gaussian falloff (zero milky balls!)
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])
    nt.links.new(inv.outputs["Value"], pw.inputs[0])
    nt.links.new(pw.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    mats["hub_halo"] = m_hub_halo

    # 5. Restrained Amber Foreground Bokeh
    m_bokeh = bpy.data.materials.new("Mat_SoftBokeh")
    m_bokeh.use_nodes = True
    nt = m_bokeh.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_b = nt.nodes.new("ShaderNodeMixShader")
    tr_b = nt.nodes.new("ShaderNodeBsdfTransparent")
    em_b = nt.nodes.new("ShaderNodeEmission")
    em_b.inputs["Color"].default_value = (1.0, 0.50, 0.08, 1.0)
    em_b.inputs["Strength"].default_value = 1.65
    lw_b = nt.nodes.new("ShaderNodeLayerWeight")
    lw_b.inputs["Blend"].default_value = 0.78
    inv_b = nt.nodes.new("ShaderNodeMath")
    inv_b.operation = "SUBTRACT"
    inv_b.inputs[0].default_value = 1.0
    pw_b = nt.nodes.new("ShaderNodeMath")
    pw_b.operation = "POWER"
    pw_b.inputs[1].default_value = 3.2
    mul_b = nt.nodes.new("ShaderNodeMath")
    mul_b.operation = "MULTIPLY"
    mul_b.inputs[1].default_value = 0.36
    nt.links.new(lw_b.outputs["Facing"], inv_b.inputs[1])
    nt.links.new(inv_b.outputs["Value"], pw_b.inputs[0])
    nt.links.new(pw_b.outputs["Value"], mul_b.inputs[0])
    nt.links.new(mul_b.outputs["Value"], mix_b.inputs["Fac"])
    nt.links.new(tr_b.outputs["BSDF"], mix_b.inputs[1])
    nt.links.new(em_b.outputs["Emission"], mix_b.inputs[2])
    nt.links.new(mix_b.outputs["Shader"], out.inputs["Surface"])
    mats["bokeh"] = m_bokeh

    # 6. Multi-Depth Gold / Amber / Champagne Micro-Particles
    m_part = bpy.data.materials.new("Mat_GoldenParticles")
    m_part.use_nodes = True
    nt = m_part.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.85, 0.28, 0.015, 1.0)  # Saturated ember amber
    e_m = ramp.color_ramp.elements.new(0.62)
    e_m.color = (1.0, 0.56, 0.10, 1.0)                            # Metallic gold
    e_c = ramp.color_ramp.elements.new(0.88)
    e_c.color = (0.96, 0.88, 0.62, 1.0)                           # Champagne highlight
    ramp.color_ramp.elements[-1].position = 0.98
    ramp.color_ramp.elements[-1].color = (1.0, 0.94, 0.80, 1.0)   # Rare ivory pinpoint
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = "ParticleEmission"
    em.inputs["Strength"].default_value = 5.6
    nt.links.new(geom.outputs["Random Per Island"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    mats["particles"] = m_part

    # 7. Sweeping Silk Data Ribbons with Animated Traveling Energy Packets
    m_stream = bpy.data.materials.new("Mat_DataStreams")
    m_stream.use_nodes = True
    nt = m_stream.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = "StreamEmission"
    tc_s = nt.nodes.new("ShaderNodeTexCoord")
    sep_s = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc_s.outputs["UV"], sep_s.inputs["Vector"])
    ob = nt.nodes.new("ShaderNodeObjectInfo")

    fade_ramp = nt.nodes.new("ShaderNodeValToRGB")
    fade_ramp.color_ramp.elements[0].position = 0.0
    fade_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e_m1 = fade_ramp.color_ramp.elements.new(0.18)
    e_m1.color = (0.58, 0.58, 0.58, 1.0)
    e_m2 = fade_ramp.color_ramp.elements.new(0.80)
    e_m2.color = (0.48, 0.48, 0.48, 1.0)
    fade_ramp.color_ramp.elements[-1].position = 1.0
    fade_ramp.color_ramp.elements[-1].color = (0.0, 0.0, 0.0, 1.0)

    flow_phase = nt.nodes.new("ShaderNodeValue")
    flow_phase.name = "StreamPhase"
    flow_phase.outputs[0].default_value = 0.0

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 1.45
    wave.inputs["Distortion"].default_value = 0.25

    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    add_rand = nt.nodes.new("ShaderNodeMath")
    add_rand.operation = "MULTIPLY_ADD"
    add_rand.inputs[1].default_value = 0.75
    rand_shift = nt.nodes.new("ShaderNodeMath")
    rand_shift.operation = "MULTIPLY"
    rand_shift.inputs[1].default_value = 13.7  # Decouple packets cleanly per spline strand
    add_flow = nt.nodes.new("ShaderNodeMath")
    add_flow.operation = "SUBTRACT"

    nt.links.new(ob.outputs["Random"], rand_shift.inputs[0])
    nt.links.new(sep_s.outputs["X"], add_rand.inputs[0])
    nt.links.new(rand_shift.outputs["Value"], add_rand.inputs[2])
    nt.links.new(add_rand.outputs["Value"], add_flow.inputs[0])
    nt.links.new(flow_phase.outputs[0], add_flow.inputs[1])
    nt.links.new(add_flow.outputs["Value"], comb.inputs["X"])
    nt.links.new(comb.outputs["Vector"], wave.inputs["Vector"])

    pkt_ramp = nt.nodes.new("ShaderNodeValToRGB")
    pkt_ramp.color_ramp.elements[0].position = 0.89
    pkt_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    pkt_ramp.color_ramp.elements[-1].position = 0.992
    pkt_ramp.color_ramp.elements[-1].color = (1.0, 1.0, 1.0, 1.0)

    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    col_mix.inputs[6].default_value = (0.58, 0.14, 0.012, 1.0)
    col_mix.inputs[7].default_value = (1.0, 0.78, 0.34, 1.0)

    str_mix = nt.nodes.new("ShaderNodeMath")
    str_mix.operation = "MULTIPLY_ADD"
    str_mix.inputs[1].default_value = 5.8
    str_mix.inputs[2].default_value = 0.22

    alpha_mul = nt.nodes.new("ShaderNodeMath")
    alpha_mul.operation = "MULTIPLY"
    alpha_mul.inputs[1].default_value = 0.44

    nt.links.new(wave.outputs["Fac"], pkt_ramp.inputs["Fac"])
    nt.links.new(pkt_ramp.outputs["Color"], col_mix.inputs[0])
    nt.links.new(col_mix.outputs[2], em.inputs["Color"])
    nt.links.new(pkt_ramp.outputs["Color"], str_mix.inputs[0])
    nt.links.new(str_mix.outputs["Value"], em.inputs["Strength"])
    nt.links.new(sep_s.outputs["X"], fade_ramp.inputs["Fac"])
    nt.links.new(fade_ramp.outputs["Color"], alpha_mul.inputs[0])
    nt.links.new(alpha_mul.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    mats["streams"] = m_stream

    return mats


def extract_surface_flow(obj, depsgraph):
    """Extract vertex coords, normals, CorticalSulc, surface contour tangents (N x grad Sulc), adjacency & BVH."""
    ev = obj.evaluated_get(depsgraph)
    me = ev.to_mesh()
    n_v = len(me.vertices)
    coords = np.empty(n_v * 3, dtype=np.float64)
    normals = np.empty(n_v * 3, dtype=np.float64)
    me.vertices.foreach_get("co", coords)
    me.vertices.foreach_get("normal", normals)
    pts = coords.reshape(-1, 3).copy()
    nrms = normals.reshape(-1, 3).copy()

    sulc = np.ones(n_v, dtype=np.float64)
    if "CorticalSulc" in me.attributes:
        me.attributes["CorticalSulc"].data.foreach_get("value", sulc)

    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bvh = BVHTree.FromBMesh(bm)

    # Build vertex adjacency + discrete tangent gradient of CorticalSulc
    adj = [[] for _ in range(n_v)]
    grad_sulc = np.zeros((n_v, 3), dtype=np.float64)
    for v in bm.verts:
        vi = v.index
        p0 = pts[vi]
        s0 = sulc[vi]
        for e in v.link_edges:
            vj = e.other_vert(v).index
            diff = pts[vj] - p0
            dist = float(np.linalg.norm(diff))
            if dist > 1e-7:
                adj[vi].append((vj, dist))
                ds = sulc[vj] - s0
                grad_sulc[vi] += (diff / (dist * dist + 1e-6)) * ds

    bm.free()
    ev.to_mesh_clear()

    # Smooth tangent contour flow = N x grad(CorticalSulc)
    contour = np.cross(nrms, grad_sulc)
    c_len = np.linalg.norm(contour, axis=1, keepdims=True)
    # Where gradient vanishes (flat peak/basin), fall back gracefully to N x Z/X tangent
    fallback = np.cross(nrms, np.array([0.0, 0.35, 0.94]))
    f_len = np.linalg.norm(fallback, axis=1, keepdims=True)
    contour = np.where(c_len > 1e-5, contour / np.maximum(c_len, 1e-6), fallback / np.maximum(f_len, 1e-6))

    kd = KDTree(n_v)
    for idx, p in enumerate(pts):
        kd.insert(p, idx)
    kd.balance()

    return {
        "pts": pts,
        "nrms": nrms,
        "sulc": sulc,
        "adj": adj,
        "contour": contour,
        "bvh": bvh,
        "kd": kd,
    }


def snap_point_to_bvh(pt, bvhs, lift=0.0025):
    best_dist = 1e9
    best_loc = pt
    best_nrm = Vector((0.0, 0.0, 1.0))
    for bvh in bvhs:
        loc, nrm, _, dist = bvh.find_nearest(pt)
        if loc is not None and dist < best_dist:
            best_dist = dist
            best_loc = loc
            best_nrm = nrm
    return best_loc + best_nrm * lift, best_nrm


def geodesic_ridge_path(surf, p_start, p_end, lift=0.0028, max_iters=6500):
    """A* geodesic walk over cortical mesh biased toward gyral ridges & continuous folds (zero valley chords!)."""
    kd = surf["kd"]
    pts = surf["pts"]
    nrms = surf["nrms"]
    sulc = surf["sulc"]
    adj = surf["adj"]
    bvh = surf["bvh"]

    _, s_idx, _ = kd.find(p_start)
    _, g_idx, _ = kd.find(p_end)
    if s_idx == g_idx:
        return None

    g_pos = pts[g_idx]
    open_heap = [(float(np.linalg.norm(pts[s_idx] - g_pos)), 0.0, s_idx)]
    came_from = {}
    g_score = {s_idx: 0.0}
    closed = set()
    iters = 0
    found = False

    while open_heap and iters < max_iters:
        _, cur_g, u = heapq.heappop(open_heap)
        if u == g_idx:
            found = True
            break
        if u in closed:
            continue
        closed.add(u)
        iters += 1

        for v, edge_d in adj[u]:
            if v in closed:
                continue
            # Prefer elevated gyral ridges & gentle slopes rather than cutting through deep sulcal trenches
            ridge_w = 1.0 + 1.85 * ((1.0 - sulc[v]) ** 1.6)
            tentative = cur_g + edge_d * ridge_w
            if tentative < g_score.get(v, 1e12):
                g_score[v] = tentative
                came_from[v] = u
                h = float(np.linalg.norm(pts[v] - g_pos)) * 1.02
                heapq.heappush(open_heap, (tentative + h, tentative, v))

    if not found:
        return None

    raw_idx = [g_idx]
    cur = g_idx
    while cur in came_from:
        cur = came_from[cur]
        raw_idx.append(cur)
    raw_idx.reverse()

    if len(raw_idx) < 4:
        return None

    # Downsample to ~24-30 clean NURBS control points and Chaikin smooth + re-snap to cortical surface
    n_target = min(28, max(12, len(raw_idx) // 2))
    pick = np.linspace(0, len(raw_idx) - 1, n_target, dtype=int)
    ctrl = [Vector(pts[raw_idx[k]]) + Vector(nrms[raw_idx[k]]) * lift for k in pick]
    ctrl[0] = p_start.copy()
    ctrl[-1] = p_end.copy()

    for _ in range(2):
        sm = [ctrl[0]]
        for k in range(1, len(ctrl) - 1):
            avg = ctrl[k - 1] * 0.22 + ctrl[k] * 0.56 + ctrl[k + 1] * 0.22
            sn, _ = snap_point_to_bvh(avg, [bvh], lift=lift)
            sm.append(sn)
        sm.append(ctrl[-1])
        ctrl = sm

    return ctrl


def trace_contour_branch(surf, p_start, init_dir, n_steps, step_len, lift=0.0018, momentum=0.78, rng=None):
    """Smooth curvature-guided contour walk following N x grad(CorticalSulc) without jerky curls."""
    bvh = surf["bvh"]
    kd = surf["kd"]
    contour = surf["contour"]
    cur = p_start.copy()
    cur_dir = init_dir.normalized()
    pts = []
    dirs = []

    for _ in range(n_steps):
        snapped, n_loc = snap_point_to_bvh(cur, [bvh], lift=lift)
        pts.append(snapped)
        _, idx, _ = kd.find(snapped)
        flow = Vector(contour[idx])
        if flow.dot(cur_dir) < 0.0:
            flow = -flow
        # Project flow + momentum cleanly onto local tangent plane
        blended = cur_dir * momentum + flow * (1.0 - momentum)
        if rng is not None:
            blended += Vector(rng.normal(0.0, 0.055, 3))
        blended = blended - n_loc * blended.dot(n_loc)
        if blended.length < 1e-5:
            blended = cur_dir - n_loc * cur_dir.dot(n_loc)
        cur_dir = blended.normalized()
        dirs.append(cur_dir.copy())
        cur = snapped + cur_dir * step_len

    return pts, dirs


def add_poly_spline_batch(name, curves_pts_radii, mat, parent_obj, bevel_res=2):
    curve_data = bpy.data.curves.new(name=f"{name}_CurveData", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = 1.0
    curve_data.bevel_resolution = bevel_res
    curve_data.use_fill_caps = False

    for pts, radii in curves_pts_radii:
        if len(pts) < 2:
            continue
        sp = curve_data.splines.new(type="NURBS")
        sp.points.add(len(pts) - 1)
        for idx, (p, r) in enumerate(zip(pts, radii)):
            sp.points[idx].co = (p[0], p[1], p[2], 1.0)
            sp.points[idx].radius = r
        sp.use_endpoint_u = True
        sp.order_u = min(4, len(pts))

    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent_obj
    obj.data.materials.append(mat)
    return obj


def build_refined_scene():
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_R2))
    scene = bpy.context.scene
    depsgraph = bpy.context.evaluated_depsgraph_get()
    rng = np.random.default_rng(SEED)

    brain_root = bpy.data.objects["DATRONIX_AnatomicalBrain"]
    mats = build_materials()

    cortex_objs = [
        bpy.data.objects["CerebralHemisphere_Left"],
        bpy.data.objects["CerebralHemisphere_Right"],
        bpy.data.objects["Cerebellum_Left"],
        bpy.data.objects["Cerebellum_Right"],
    ]
    stem_obj = bpy.data.objects["Brainstem_Pons_Medulla"]
    for o in cortex_objs:
        o.data.materials.clear()
        o.data.materials.append(mats["cortex"])
    stem_obj.data.materials.clear()
    stem_obj.data.materials.append(mats["stem"])

    surf_hl = extract_surface_flow(cortex_objs[0], depsgraph)
    surf_hr = extract_surface_flow(cortex_objs[1], depsgraph)
    surf_cl = extract_surface_flow(cortex_objs[2], depsgraph)
    surf_cr = extract_surface_flow(cortex_objs[3], depsgraph)
    surf_st = extract_surface_flow(stem_obj, depsgraph)

    all_pts = np.vstack([surf_hl["pts"], surf_hr["pts"]])
    center_bl = (all_pts.min(axis=0) + all_pts.max(axis=0)) * 0.5

    # ------------------------------------------------------------------
    # LAYER 4: 50 Stratified Synaptic Hubs across Frontal / Parietal / Temporal / Occipital
    # ------------------------------------------------------------------
    hub_data = []  # (pos, nrm, tier_scale, zone, side_key, hub_tier_name)
    min_dist = 0.23

    def pick_hub_zone(surf, mask_cond, hero_cnt, mid_cnt, minor_cnt, zone, side_key):
        pts, nrms, sulc = surf["pts"], surf["nrms"], surf["sulc"]
        cand_mask = mask_cond & (sulc > 0.34) & (sulc < 0.80)
        cand_idx = np.where(cand_mask)[0]
        rng.shuffle(cand_idx)
        plan = [("hero", hero_cnt), ("mid", mid_cnt), ("minor", minor_cnt)]
        plan_list = []
        for t_n, c in plan:
            plan_list.extend([t_n] * c)
        p_i = 0
        for idx in cand_idx:
            if p_i >= len(plan_list):
                break
            p = Vector(pts[idx])
            if any((p - hp).length < min_dist for hp, _, _, _, _, _ in hub_data):
                continue
            t_name = plan_list[p_i]
            t_scale = float(
                rng.uniform(1.06, 1.28) if t_name == "hero"
                else (rng.uniform(0.76, 0.98) if t_name == "mid" else rng.uniform(0.48, 0.72))
            )
            hub_data.append((p + Vector(nrms[idx]) * 0.0045, Vector(nrms[idx]), t_scale, zone, side_key, t_name))
            p_i += 1

    # Stratified coverage of ALL lobes on camera-facing right hemisphere (Front=-Y, Rear=+Y, Crown=+Z)
    r_pts = surf_hr["pts"]
    pick_hub_zone(surf_hr, (r_pts[:, 0] > 0.10) & (r_pts[:, 1] < -0.22) & (r_pts[:, 2] > 0.02), 2, 2, 2, "prefrontal_upper", "R")
    pick_hub_zone(surf_hr, (r_pts[:, 0] > 0.12) & (r_pts[:, 1] < -0.26) & (r_pts[:, 2] <= 0.02), 1, 2, 1, "frontal_orbital", "R")
    pick_hub_zone(surf_hr, (r_pts[:, 0] > 0.16) & (r_pts[:, 1] >= -0.26) & (r_pts[:, 1] <= 0.34) & (r_pts[:, 2] > 0.06), 3, 2, 2, "parietal", "R")
    pick_hub_zone(surf_hr, (r_pts[:, 0] > 0.22) & (r_pts[:, 1] >= -0.42) & (r_pts[:, 1] <= 0.42) & (r_pts[:, 2] <= 0.06), 2, 3, 2, "temporal", "R")
    pick_hub_zone(surf_hr, (r_pts[:, 0] > 0.14) & (r_pts[:, 1] > 0.34), 2, 2, 2, "occipital", "R")

    l_pts = surf_hl["pts"]
    pick_hub_zone(surf_hl, (l_pts[:, 0] < -0.14), 2, 5, 5, "far", "L")
    pick_hub_zone(surf_cr, (surf_cr["pts"][:, 0] > 0.12), 1, 2, 2, "cereb", "CR")
    pick_hub_zone(surf_st, (surf_st["pts"][:, 2] > -0.52) & (surf_st["pts"][:, 2] < -0.18) & (surf_st["pts"][:, 0] > 0.02), 0, 2, 1, "stem", "ST")

    hub_group = bpy.data.objects.new("Layer4_SynapticHubs", None)
    bpy.context.collection.objects.link(hub_group)
    hub_group.parent = brain_root

    def make_ico_proto(mat_key):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0)
        proto = bpy.context.active_object.data
        proto.polygons.foreach_set("use_smooth", [True] * len(proto.polygons))
        bpy.data.objects.remove(bpy.context.active_object, do_unlink=True)
        proto.materials.append(mats[mat_key])
        return proto

    core_protos = {
        "hero": make_ico_proto("hub_core_hero"),
        "mid": make_ico_proto("hub_core_mid"),
        "minor": make_ico_proto("hub_core_minor"),
    }
    halo_proto = make_ico_proto("hub_halo")

    hub_lights = []
    for h_idx, (pos, nrm, tier, zone, _, t_name) in enumerate(hub_data):
        core_mult = 0.0024 if t_name == "hero" else (0.0018 if t_name == "mid" else 0.0014)
        r_core = core_mult * tier
        c_obj = bpy.data.objects.new(f"HubCore_{h_idx:02d}", core_protos[t_name])
        c_obj.location = pos
        c_obj.scale = (r_core, r_core, r_core)
        c_obj.parent = hub_group
        bpy.context.collection.objects.link(c_obj)

        halo_mult = 0.036 if t_name == "hero" else (0.024 if t_name == "mid" else 0.015)
        r_halo = halo_mult * tier
        h_obj = bpy.data.objects.new(f"HubHalo_{h_idx:02d}", halo_proto)
        h_obj.location = pos
        h_obj.scale = (r_halo, r_halo, r_halo)
        h_obj.parent = hub_group
        bpy.context.collection.objects.link(h_obj)

        # Subtle localized amber bounce onto adjacent folds (kept restrained so sulci stay obsidian!)
        if t_name == "hero" or (t_name == "mid" and h_idx % 2 == 0):
            lt_data = bpy.data.lights.new(f"HubBounceLight_{h_idx:02d}", type="POINT")
            lt_data.color = (1.0, 0.40, 0.04)
            e_base = (0.72 if t_name == "hero" else 0.38) * tier
            lt_data.energy = e_base
            lt_data.shadow_soft_size = 0.040
            lt_obj = bpy.data.objects.new(f"HubBounceLight_{h_idx:02d}", lt_data)
            lt_obj.location = pos + nrm * 0.022
            lt_obj.parent = hub_group
            bpy.context.collection.objects.link(lt_obj)
            hub_lights.append((lt_data, e_base))

    # ------------------------------------------------------------------
    # LAYER 2: Primary Geodesic Optical Pathways + Curved Deep Tracts
    # ------------------------------------------------------------------
    primary_splines = []
    branch_splines = []
    bifurcation_anchors = []  # (point, tangent, normal, surf)

    surf_map = {"R": surf_hr, "L": surf_hl, "CR": surf_cr, "CL": surf_cl, "ST": surf_st}
    seen_pairs = set()

    for i, (p_a, n_a, tier_a, z_a, s_a, t_a) in enumerate(hub_data):
        if s_a not in ("R", "L", "CR"):
            continue
        same_side = [
            ((p_a - hb[0]).length, j)
            for j, hb in enumerate(hub_data)
            if j != i and hb[4] == s_a
        ]
        same_side.sort()
        max_links = 4 if t_a == "hero" else 3
        linked = 0
        for d_len, j in same_side:
            if linked >= max_links:
                break
            if d_len > 0.92:
                continue
            pair = (min(i, j), max(i, j))
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)

            p_b = hub_data[j][0]
            surf_u = surf_map[s_a]
            pts = geodesic_ridge_path(surf_u, p_a, p_b, lift=0.0028)
            if pts is None:
                continue
            linked += 1
            n_p = len(pts)
            radii = []
            for k in range(n_p):
                u = k / max(n_p - 1, 1)
                end_flare = (math.cos(u * math.pi * 2.0) * 0.5 + 0.5) ** 1.8
                radii.append(0.00068 + end_flare * 0.00115 * tier_a)
            primary_splines.append((pts, radii))

            # Collect smooth bifurcation anchors along primary pathways
            if n_p >= 8:
                for mid_k in (n_p // 3, (2 * n_p) // 3):
                    t_vec = (pts[mid_k + 1] - pts[mid_k - 1]).normalized()
                    _, m_nrm = snap_point_to_bvh(pts[mid_k], [surf_u["bvh"]], lift=0.0)
                    bifurcation_anchors.append((pts[mid_k].copy(), t_vec, m_nrm, surf_u, 0.68))

    # Graceful arched horizontal corpus-callosum tracts deep inside glass core (zero straight vertical lines!)
    for h_idx, (p_h, _, tier_h, zone, s_key, t_name) in enumerate(hub_data):
        if s_key in ("R", "L") and (t_name == "hero" or h_idx % 4 == 0):
            pts, radii = [], []
            arc_top = Vector((0.0, p_h.y * 0.72, max(0.08, p_h.z * 0.85 + 0.16)))
            mid_far = Vector((-0.24 if s_key == "R" else 0.24, p_h.y * 0.65, max(-0.08, p_h.z * 0.68)))
            ctrl_1 = p_h.lerp(arc_top, 0.55) + Vector((0.0, 0.05 * math.sin(h_idx), 0.10))
            ctrl_2 = arc_top.lerp(mid_far, 0.55) + Vector((0.0, -0.04 * math.cos(h_idx), 0.08))
            for s in range(16):
                u = s / 15.0
                omt = 1.0 - u
                p_bez = (omt**3) * p_h + 3 * (omt**2) * u * ctrl_1 + 3 * omt * (u**2) * ctrl_2 + (u**3) * mid_far
                pts.append(p_bez)
                radii.append(0.0010 * (1.0 - u * 0.85) * tier_h)
            branch_splines.append((pts, radii))

    add_poly_spline_batch("Layer2_PrimaryOpticalFibers", primary_splines, mats["primary_trunk"], brain_root, bevel_res=2)

    # ------------------------------------------------------------------
    # LAYER 3A: Hierarchical Curvature-Aligned Bifurcating Secondary Branches
    # ------------------------------------------------------------------
    for p_h, n_h, tier_h, zone, s_key, t_name in hub_data:
        if s_key not in ("R", "L", "CR"):
            continue
        surf_u = surf_map[s_key]
        branches = 22 if t_name == "hero" else (13 if t_name == "mid" else 7)
        t1 = n_h.orthogonal().normalized()
        t2 = n_h.cross(t1).normalized()
        for b_k in range(branches):
            ang = (b_k / max(branches, 1)) * math.pi * 2.0 + float(rng.uniform(-0.16, 0.16))
            init_d = (t1 * math.cos(ang) + t2 * math.sin(ang)).normalized()
            n_st = int(rng.integers(14, 22))
            s_len = float(rng.uniform(0.017, 0.024))
            pts, dirs = trace_contour_branch(surf_u, p_h, init_d, n_st, s_len, lift=0.0020, momentum=0.82, rng=rng)
            base_r = float(rng.uniform(0.00055, 0.00095)) * tier_h
            radii = [base_r * ((1.0 - (k / max(len(pts) - 1, 1))) ** 1.15) for k in range(len(pts))]
            branch_splines.append((pts, radii))

            # Secondary sub-bifurcation at mid-span (clean acute split, zero abrupt cutoff)
            if t_name in ("hero", "mid") and len(pts) > 10 and b_k % 2 == 0:
                mk = len(pts) // 2
                _, m_nrm = snap_point_to_bvh(pts[mk], [surf_u["bvh"]], lift=0.0)
                side_s = dirs[mk].cross(m_nrm).normalized()
                if rng.random() < 0.5:
                    side_s = -side_s
                sub_dir = (dirs[mk] * 0.76 + side_s * 0.65).normalized()
                sub_pts, _ = trace_contour_branch(surf_u, pts[mk], sub_dir, 12, 0.017, lift=0.0017, momentum=0.84, rng=rng)
                sub_rad = [base_r * 0.62 * (1.0 - (k / max(len(sub_pts) - 1, 1))) for k in range(len(sub_pts))]
                branch_splines.append((sub_pts, sub_rad))

    for anchor_pt, t_vec, m_nrm, surf_u, scale_r in bifurcation_anchors:
        side_s = t_vec.cross(m_nrm).normalized()
        for sign in (-1.0, 1.0):
            if rng.random() < 0.35:
                continue
            b_dir = (t_vec * 0.72 + side_s * sign * 0.68).normalized()
            pts, _ = trace_contour_branch(surf_u, anchor_pt, b_dir, 14, 0.018, lift=0.0019, momentum=0.82, rng=rng)
            base_r = 0.00085 * scale_r
            radii = [base_r * (1.0 - (k / max(len(pts) - 1, 1))) for k in range(len(pts))]
            branch_splines.append((pts, radii))

    add_poly_spline_batch("Layer3A_SecondaryBranches", branch_splines, mats["secondary_branch"], brain_root, bevel_res=1)

    # ------------------------------------------------------------------
    # LAYER 3B: Tertiary Microfibers (~2,200 ultra-fine gyral silk threads)
    # ------------------------------------------------------------------
    tertiary_splines = []
    for surf_u, count_t in ((surf_hr, 1550), (surf_hl, 650)):
        # Regional cortical fold concentration (more active along gyral flanks/ridges, quieter in deep sulci)
        fold_cands = np.where((surf_u["sulc"] > 0.34) & (surf_u["sulc"] < 0.88))[0]
        rng.shuffle(fold_cands)
        for idx in fold_cands[:count_t]:
            p0 = Vector(surf_u["pts"][idx])
            flow0 = Vector(surf_u["contour"][idx])
            if rng.random() < 0.5:
                flow0 = -flow0
            pts, _ = trace_contour_branch(surf_u, p0, flow0, 11, 0.014, lift=0.0013, momentum=0.88, rng=rng)
            base_r = float(rng.uniform(0.00018, 0.00042))
            radii = [base_r * math.sin((k / max(len(pts) - 1, 1)) * math.pi) ** 0.7 for k in range(len(pts))]
            tertiary_splines.append((pts, radii))

    add_poly_spline_batch("Layer3B_TertiaryMicrofibers", tertiary_splines, mats["tertiary_micro"], brain_root, bevel_res=1)

    # ------------------------------------------------------------------
    # LAYER 6A: Organic Cerebellar Folia Contours & Connected Helical Brainstem Tracts
    # ------------------------------------------------------------------
    cereb_splines = []
    for surf_c in (surf_cl, surf_cr):
        # Trace actual curved cerebellar folia contours along N x grad(CorticalSulc)
        cands = np.where(surf_c["sulc"] > 0.40)[0]
        rng.shuffle(cands)
        for idx in cands[:260]:
            p0 = Vector(surf_c["pts"][idx])
            f0 = Vector(surf_c["contour"][idx])
            if rng.random() < 0.5:
                f0 = -f0
            pts, _ = trace_contour_branch(surf_c, p0, f0, 15, 0.016, lift=0.0018, momentum=0.86, rng=rng)
            base_r = float(rng.uniform(0.00032, 0.00095))
            radii = [base_r * (math.sin((k / max(len(pts) - 1, 1)) * math.pi) ** 0.65) for k in range(len(pts))]
            cereb_splines.append((pts, radii))

    # Pontocerebellar & corticopontine connecting tracts (smooth organic anatomical continuity)
    for pb in range(28):
        side_s = 1 if pb % 2 == 0 else -1
        t_pos = 0.44 + (pb // 2) * 0.024
        z_start = -1.03 + t_pos * 0.98
        p_pons = Vector((side_s * 0.04, -0.02, z_start))
        p_cer = Vector((side_s * 0.36, 0.38, z_start - 0.05 + 0.04 * math.sin(pb)))
        pts, radii = [], []
        for k in range(14):
            u = k / 13.0
            raw = p_pons.lerp(p_cer, u) + Vector((side_s * 0.065 * math.sin(u * math.pi), -0.055 * math.sin(u * math.pi), 0.02 * math.sin(u * math.pi * 2.0)))
            snapped, _ = snap_point_to_bvh(raw, [surf_st["bvh"], surf_cr["bvh"] if side_s > 0 else surf_cl["bvh"]], lift=0.0022)
            pts.append(snapped)
            radii.append(0.00095 * math.sin(u * math.pi) ** 0.55)
        cereb_splines.append((pts, radii))

    # Temporal-to-midbrain descending peduncle anchors
    for tp in range(16):
        side_s = 1 if tp % 2 == 0 else -1
        u_off = (tp // 2) / 7.0
        p_temp = Vector((side_s * (0.28 + 0.08 * math.sin(u_off * 3.0)), -0.10 + 0.14 * u_off, -0.26))
        p_stem = Vector((side_s * 0.07, -0.06 + 0.10 * u_off, -0.44 - 0.08 * u_off))
        pts, radii = [], []
        for k in range(12):
            u = k / 11.0
            raw = p_temp.lerp(p_stem, u) + Vector((0.0, -0.04 * math.sin(u * math.pi), -0.03 * math.sin(u * math.pi)))
            snapped, _ = snap_point_to_bvh(raw, [surf_hr["bvh"] if side_s > 0 else surf_hl["bvh"], surf_st["bvh"]], lift=0.0020)
            pts.append(snapped)
            radii.append(0.00085 * math.sin(u * math.pi) ** 0.55)
        cereb_splines.append((pts, radii))

    add_poly_spline_batch("Layer6A_CerebellumBrainstemFibers", cereb_splines, mats["cereb_stem_fiber"], brain_root, bevel_res=1)

    # Helical glowing brainstem cords seeded along pons/midbrain (prioritizing camera-facing anterolateral cords)
    stem_tip_splines = []
    pons_top_idx = np.where((surf_st["pts"][:, 2] > -0.44) & (surf_st["pts"][:, 2] < -0.26))[0]
    rng.shuffle(pons_top_idx)
    for b_i, v_idx in enumerate(pons_top_idx[:52]):
        p0 = Vector(surf_st["pts"][v_idx])
        pts, radii = [], []
        cur = p0.copy()
        tangent_z = Vector((0.0, 0.24, -1.0)).normalized()
        for s in range(22):
            t = s / 21.0
            if s < 16:
                snapped, n_loc = snap_point_to_bvh(cur, [surf_st["bvh"]], lift=0.0020)
                pts.append(snapped)
                swirl = n_loc.cross(Vector((0.0, 0.0, 1.0)))
                if swirl.length > 1e-4:
                    swirl.normalize()
                step_d = (tangent_z + swirl * (0.28 if b_i % 2 == 0 else -0.28)).normalized()
                step_d = (step_d - n_loc * step_d.dot(n_loc)).normalized()
                cur = snapped + step_d * 0.044
            else:
                flare = ((s - 15) / 6.0) ** 1.35
                last_p = pts[-1]
                spread_dir = Vector((last_p.x * 1.4 + float(rng.normal(0, 0.04)), (last_p.y + 0.18) * 1.2, -0.14)).normalized()
                pts.append(last_p + spread_dir * (0.042 * flare))
            r_base = 0.00055 + (0.00062 if (b_i % 3 == 0 or p0.x > 0.04) else 0.0)
            top_in = min(1.0, t / 0.10)
            radii.append(r_base * top_in * ((1.0 - t) ** 1.10))
        stem_tip_splines.append((pts, radii))

    add_poly_spline_batch("Layer6A_BrainstemHelicalTracts", stem_tip_splines, mats["stem_tip_fiber"], brain_root, bevel_res=1)

    # ------------------------------------------------------------------
    # LAYER 5: Non-Uniform Clustered Volumetric Micro-Particles (~20,500)
    # ------------------------------------------------------------------
    part_verts, part_faces = [], []
    octa_v = [(0, 0, 1), (1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, -1)]
    octa_f = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)]

    def append_sparkle(pos, radius):
        b = len(part_verts)
        for ox, oy, oz in octa_v:
            part_verts.append((pos.x + ox * radius, pos.y + oy * radius, pos.z + oz * radius))
        for f0, f1, f2 in octa_f:
            part_faces.append((b + f0, b + f1, b + f2))

    # 5A. ~8,800 sparkles clustering organically around Primary & Secondary optical fibers
    fiber_sample_pts = []
    for pts, _ in primary_splines:
        fiber_sample_pts.extend(pts[::2])
    for pts, _ in branch_splines[:280]:
        fiber_sample_pts.extend(pts[::3])
    if fiber_sample_pts:
        f_picks = rng.integers(0, len(fiber_sample_pts), size=8800)
        for fi in f_picks:
            off = Vector(rng.normal(0.0, 0.012, 3))
            append_sparkle(fiber_sample_pts[int(fi)] + off, float(rng.uniform(0.00050, 0.00120)))

    # 5B. ~4,400 sparkles densely swarming around synaptic hub convergence basins
    for pos, nrm, tier, _, _, _ in hub_data:
        n_hub_pts = int(105 * tier)
        for _ in range(n_hub_pts):
            dist_e = rng.exponential(0.048 * tier)
            vec_r = Vector(rng.normal(0.0, 1.0, 3))
            if vec_r.length > 1e-4:
                vec_r.normalize()
            p_c = pos + vec_r * min(dist_e, 0.16) + nrm * float(rng.uniform(-0.004, 0.009))
            append_sparkle(p_c, float(rng.uniform(0.00052, 0.00130)))

    # 5C. ~5,000 sparkles along elevated gyral ridges across frontal/parietal/occipital & cerebellum
    gyrus_r = surf_hr["pts"][surf_hr["sulc"] > 0.52]
    nrm_r = surf_hr["nrms"][surf_hr["sulc"] > 0.52]
    gyrus_c = surf_cr["pts"][surf_cr["sulc"] > 0.48]
    nrm_c = surf_cr["nrms"][surf_cr["sulc"] > 0.48]
    ridge_pool = np.vstack([gyrus_r, gyrus_c])
    ridge_nrm = np.vstack([nrm_r, nrm_c])
    r_picks = rng.choice(len(ridge_pool), size=min(5000, len(ridge_pool)), replace=False)
    for idx in r_picks:
        p = Vector(ridge_pool[idx]) + Vector(ridge_nrm[idx]) * float(rng.uniform(0.001, 0.007))
        append_sparkle(p, float(rng.uniform(0.00048, 0.00112)))

    # 5D. ~1,600 internal corona radiata tract grains & ~700 descending brainstem dissipation embers
    for _ in range(1600):
        u = rng.uniform(-1, 1)
        phi = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0.18, 0.78) ** 0.70
        v_s = math.sqrt(max(0.0, 1.0 - u * u))
        p = Vector((v_s * math.cos(phi) * 0.52 * rr, u * 0.86 * rr, v_s * math.sin(phi) * 0.48 * rr + 0.08))
        append_sparkle(p, float(rng.uniform(0.00062, 0.00135)))

    for _ in range(700):
        t = rng.uniform(0.15, 1.0)
        z_b = -0.25 - t * 1.02
        ap_b = -(-0.08 - t * 0.26)
        rad = 0.045 + 0.11 * max(0.0, t - 0.65)
        ang = rng.uniform(0, math.pi * 2)
        p = Vector((math.cos(ang) * rad, ap_b - math.sin(ang) * rad, z_b))
        append_sparkle(p, float(rng.uniform(0.00048, 0.00120)))

    part_mesh = bpy.data.meshes.new("Layer5_GoldenParticlesMesh")
    part_mesh.from_pydata(part_verts, [], part_faces)
    part_mesh.update()
    part_obj = bpy.data.objects.new("Layer5_VolumetricParticles", part_mesh)
    bpy.context.collection.objects.link(part_obj)
    part_obj.parent = brain_root
    part_obj.data.materials.append(mats["particles"])

    # Restrained foreground bokeh kept out of central brain & quiet left desktop typography area
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0)
    bokeh_proto = bpy.context.active_object.data
    bpy.data.objects.remove(bpy.context.active_object, do_unlink=True)
    bokeh_proto.materials.append(mats["bokeh"])
    bokeh_group = bpy.data.objects.new("Layer5_ForegroundBokeh", None)
    bpy.context.collection.objects.link(bokeh_group)
    bokeh_group.parent = brain_root
    for k in range(22):
        bk = bpy.data.objects.new(f"BokehOrb_{k:02d}", bokeh_proto)
        z_b = float(rng.choice([-1, 1]) * rng.uniform(0.85, 1.45))
        bk.location = (rng.uniform(2.1, 3.5), rng.uniform(-1.9, 2.2), z_b)
        r = float(rng.uniform(0.0020, 0.0038))
        bk.scale = (r, r, r)
        bk.parent = bokeh_group
        bpy.context.collection.objects.link(bk)

    # ------------------------------------------------------------------
    # LAYER 6B: Non-Uniform Silky Orbital Data Ribbons (organic flow, zero barcode stripes!)
    # ------------------------------------------------------------------
    stream_splines = []
    cubic_bundles = [
        # Signature upper-left sweeping orbital halo arcing clearly inside upper-left sky into frontal crown
        (Vector((0.06, -0.15, 1.16)), Vector((-0.55, -2.05, 1.12)), Vector((0.32, -1.95, -0.22)), Vector((0.46, -0.68, 0.08)), 6, 0.20),
        # Temporal underside graceful sweep fading cleanly before hero text margin
        (Vector((-0.26, -3.10, -1.15)), Vector((0.28, -2.05, -0.64)), Vector((0.52, -1.25, -0.26)), Vector((0.42, -0.45, -0.18)), 5, 0.15),
        # Occipital graceful upper S-ribbon flowing rightward
        (Vector((0.22, 0.62, 0.08)), Vector((0.42, 1.48, -0.16)), Vector((-0.24, 2.40, 0.44)), Vector((0.12, 3.55, 0.74)), 6, 0.20),
        # Lower cerebellar braided current curving downward-right
        (Vector((0.12, 0.35, -0.62)), Vector((0.26, 1.25, -0.88)), Vector((0.52, 2.22, -0.36)), Vector((0.12, 3.50, -0.90)), 5, 0.18),
    ]
    for p0, p1, p2, p3, n_strands, spread in cubic_bundles:
        for s_idx in range(n_strands):
            jit_z = float(rng.uniform(-0.5, 0.5)) * spread
            jit_p1 = Vector(rng.normal(0.0, 0.14, 3))
            jit_p2 = Vector(rng.normal(0.0, 0.12, 3))
            pts, radii = [], []
            for k in range(38):
                t = k / 37.0
                omt = 1.0 - t
                base_p = (omt**3) * p0 + 3 * (omt**2) * t * (p1 + jit_p1) + 3 * omt * (t**2) * (p2 + jit_p2) + (t**3) * p3
                braid = Vector((
                    math.sin(t * math.pi * 2.1 + s_idx * 1.4) * 0.045,
                    0.0,
                    jit_z + math.cos(t * math.pi * 1.7 + s_idx * 1.1) * 0.040,
                ))
                pts.append(base_p + braid)
                radii.append(0.00024 + 0.00032 * math.sin(t * math.pi))
            stream_splines.append((pts, radii))

    add_poly_spline_batch("Layer6B_DataStreams", stream_splines, mats["streams"], brain_root, bevel_res=1)

    # ------------------------------------------------------------------
    # ATMOSPHERIC WORLD & LOCALIZED IMPERIAL CRIMSON HALO
    # ------------------------------------------------------------------
    world = bpy.data.worlds.new("DatronixR2_1World")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.0036, 0.0007, 0.0012, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    bpy.ops.mesh.primitive_plane_add(size=18.0)
    bg_plane = bpy.context.active_object
    bg_plane.name = "CrimsonAtmosphericBackdrop"
    bg_plane.location = (-3.8, 0.55, 0.0)
    bg_plane.rotation_euler = Vector((4.85, -2.02, 0.40)).to_track_quat("Z", "Y").to_euler()
    m_bg = bpy.data.materials.new("Mat_CrimsonAtmosphere")
    m_bg.use_nodes = True
    bnt = m_bg.node_tree
    bnt.nodes.clear()
    bout = bnt.nodes.new("ShaderNodeOutputMaterial")
    bem = bnt.nodes.new("ShaderNodeEmission")
    bem.inputs["Strength"].default_value = 1.0
    btc = bnt.nodes.new("ShaderNodeTexCoord")
    bgrad = bnt.nodes.new("ShaderNodeTexGradient")
    bgrad.gradient_type = "QUADRATIC_SPHERE"
    bmap = bnt.nodes.new("ShaderNodeMapping")
    bmap.inputs["Scale"].default_value = (0.30, 0.36, 1.0)
    bramp = bnt.nodes.new("ShaderNodeValToRGB")
    bramp.color_ramp.elements[0].position = 0.0
    bramp.color_ramp.elements[0].color = (0.0036, 0.0007, 0.0012, 1.0)
    e_crim = bramp.color_ramp.elements.new(0.42)
    e_crim.color = (0.044, 0.0024, 0.0062, 1.0)
    bramp.color_ramp.elements[-1].position = 0.94
    bramp.color_ramp.elements[-1].color = (0.135, 0.007, 0.014, 1.0)
    bnt.links.new(btc.outputs["Object"], bmap.inputs["Vector"])
    bnt.links.new(bmap.outputs["Vector"], bgrad.inputs["Vector"])
    bnt.links.new(bgrad.outputs["Fac"], bramp.inputs["Fac"])
    bnt.links.new(bramp.outputs["Color"], bem.inputs["Color"])
    bnt.links.new(bem.outputs["Emission"], bout.inputs["Surface"])
    bg_plane.data.materials.append(m_bg)

    lights_spec = [
        ("KeyAmberRim", "AREA", (3.6, -2.7, 2.35), (1.0, 0.55, 0.14), 28.0, 3.0),
        ("LeftSculptFill", "AREA", (2.7, -3.5, -0.55), (0.82, 0.22, 0.14), 12.0, 3.2),
        ("ImperialCrimsonBack", "AREA", (-2.6, 0.3, 0.4), (0.608, 0.012, 0.042), 210.0, 4.4),
        ("TopCrownSpecular", "AREA", (0.7, 0.4, 3.5), (1.0, 0.72, 0.38), 18.0, 3.2),
        ("StemWarmCore", "POINT", (0.38, 0.02, -0.52), (1.0, 0.45, 0.08), 3.6, 0.25),
    ]
    light_objs = {}
    for l_name, l_type, loc, col, energy, size in lights_spec:
        ld = bpy.data.lights.new(l_name, type=l_type)
        ld.color = col
        ld.energy = energy
        if l_type == "AREA":
            ld.size = size
        else:
            ld.shadow_soft_size = size
        lo = bpy.data.objects.new(l_name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector(center_bl) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.collection.objects.link(lo)
        light_objs[l_name] = (ld, energy)

    setup_compositor(scene)
    cam_data = bpy.data.cameras.new("CinematicHeroCam")
    cam_data.lens = 54.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = 5.45
    cam_data.dof.aperture_fstop = 4.6
    cam_obj = bpy.data.objects.new("CinematicHeroCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    counts = {
        "hubs": len(hub_data),
        "primaryTrunks": len(primary_splines),
        "secondaryBranches": len(branch_splines),
        "tertiaryMicrofibers": len(tertiary_splines),
        "cerebStemSplines": len(cereb_splines) + len(stem_tip_splines),
        "dataStreams": len(stream_splines),
        "microParticles": len(part_faces) // 8,
        "bokehOrbs": 22,
    }
    BLEND_R2_1.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_R2_1))
    print("R2_1_MASTER_BUILT", json.dumps(counts), flush=True)
    return scene, cam_obj, center_bl, mats, hub_lights, light_objs, counts


def apply_mode(mode, scene, mats, hub_lights, light_objs):
    bloom = scene.compositing_node_group.nodes["BloomGlare"]
    streaks = scene.compositing_node_group.nodes["StarGlare"]

    def set_strength(mat_key, node_name, val):
        n = mats[mat_key].node_tree.nodes.get(node_name)
        if n and "Strength" in n.inputs:
            n.inputs["Strength"].default_value = val
        elif n and len(n.inputs) > 1:
            n.inputs[1].default_value = val

    def set_transp_mix(mat_key, low_val, high_val):
        r = mats[mat_key].node_tree.nodes.get("TransparencyMixRamp")
        if r:
            r.color_ramp.elements[0].color = (low_val, low_val, low_val, 1.0)
            r.color_ramp.elements[-1].color = (high_val, high_val, high_val, 1.0)

    em_layers = (
        "Layer4_SynapticHubs",
        "Layer2_PrimaryOpticalFibers",
        "Layer3A_SecondaryBranches",
        "Layer3B_TertiaryMicrofibers",
        "Layer6A_CerebellumBrainstemFibers",
        "Layer6A_BrainstemHelicalTracts",
        "Layer5_VolumetricParticles",
        "Layer5_ForegroundBokeh",
        "Layer6B_DataStreams",
    )

    def set_recursive_hide(o_name, hidden):
        obj = bpy.data.objects.get(o_name)
        if obj:
            obj.hide_render = hidden
            for ch in obj.children_recursive:
                ch.hide_render = hidden

    stem_fade_ramp = mats["stem"].node_tree.nodes.get("StemTipFadeRamp")

    if mode == "emission_disabled":
        for o_name in em_layers:
            set_recursive_hide(o_name, True)
        for lt, _ in hub_lights:
            lt.energy = 0.0
        if stem_fade_ramp:
            stem_fade_ramp.color_ramp.elements[0].color = (0.85, 0.85, 0.85, 1.0)
        set_strength("cortex", "RimGlowScale", 0.0)
        set_strength("stem", "RimGlowScale", 0.0)
        for l_name, (ld, base_e) in light_objs.items():
            if l_name == "StemWarmCore":
                ld.energy = 0.0
            else:
                ld.energy = base_e * (6.20 if l_name != "ImperialCrimsonBack" else 1.80)
        set_transp_mix("cortex", 0.90, 0.99)
        set_transp_mix("stem", 0.90, 0.99)
        scene.view_settings.exposure = 0.72
        bloom.inputs["Strength"].default_value = 0.0
        streaks.inputs["Strength"].default_value = 0.0
        return

    if stem_fade_ramp:
        stem_fade_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    for o_name in em_layers:
        set_recursive_hide(o_name, False)

    # Gate R2.1 Calibrated Hybrid Reference Look (deep obsidian-burgundy volume + rich golden optical web)
    set_transp_mix("cortex", 0.20, 0.68)
    set_transp_mix("stem", 0.14, 0.42)
    set_strength("cortex", "RimGlowScale", 0.34)
    set_strength("stem", "RimGlowScale", 0.24)
    set_strength("primary_trunk", "StrengthScale", 4.1)
    set_strength("secondary_branch", "StrengthScale", 3.1)
    set_strength("tertiary_micro", "StrengthScale", 1.75)
    set_strength("cereb_stem_fiber", "StrengthScale", 3.8)
    set_strength("stem_tip_fiber", "StrengthScale", 4.6)
    set_strength("hub_core_hero", "HubCoreEmission", 58.0)
    set_strength("hub_core_mid", "HubCoreEmission", 28.0)
    set_strength("hub_core_minor", "HubCoreEmission", 12.0)
    set_strength("hub_halo", "HubHaloEmission", 7.8)
    set_strength("particles", "ParticleEmission", 7.0)
    for lt, base_e in hub_lights:
        lt.energy = base_e * 1.20
    for _, (ld, base_e) in light_objs.items():
        ld.energy = base_e * 1.05
    scene.view_settings.exposure = -0.18
    bloom.inputs["Threshold"].default_value = 0.76
    bloom.inputs["Strength"].default_value = 0.66
    streaks.inputs["Threshold"].default_value = 4.2
    streaks.inputs["Strength"].default_value = 0.48


def aim_camera(cam_obj, pos, target, lens=54.0, focus_dist=None, fstop=4.6):
    cam_obj.location = pos
    direction = target - pos
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens
    cam_obj.data.dof.focus_distance = focus_dist if focus_dist else direction.length
    cam_obj.data.dof.aperture_fstop = fstop


def render_preview():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    scene, cam_obj, center_bl, mats, hub_lights, light_objs, _ = build_refined_scene()
    gpu_info = setup_cycles_optix(scene, samples=48, res_x=960, res_y=540)
    apply_mode("hybrid", scene, mats, hub_lights, light_objs)
    cx, cy, cz = center_bl
    aim_camera(cam_obj, Vector((5.15, -2.14, 0.36)), Vector((cx, cy + 0.02, cz - 0.14)), lens=54.0, fstop=4.6)

    t0 = time.time()
    out_p = OUT_DIR / "preview-r2-1-960x540.png"
    scene.render.filepath = str(out_p)
    bpy.ops.render.render(write_still=True)
    dt = round(time.time() - t0, 2)
    print("R2_1_PREVIEW_OK", json.dumps({"file": str(out_p), "seconds": dt, **gpu_info, "vram": query_nvidia_vram()}), flush=True)


def setup_preview_animation(scene, cam_obj, center_bl, mats, hub_lights):
    """5.0-second (120 frames @ 24fps) animation: impulses, staggered hub pulses, flowing streams & camera motion."""
    scene.frame_start = 1
    scene.frame_end = 120
    scene.render.fps = 24

    imp = mats["primary_trunk"].node_tree.nodes["ImpulsePhase"]
    imp.outputs[0].default_value = 0.0
    imp.outputs[0].keyframe_insert(data_path="default_value", frame=1)
    imp.outputs[0].default_value = 1.85
    imp.outputs[0].keyframe_insert(data_path="default_value", frame=120)

    sp = mats["streams"].node_tree.nodes["StreamPhase"]
    sp.outputs[0].default_value = 0.0
    sp.outputs[0].keyframe_insert(data_path="default_value", frame=1)
    sp.outputs[0].default_value = 2.40
    sp.outputs[0].keyframe_insert(data_path="default_value", frame=120)

    # Staggered synaptic firing across Hero / Mid / Minor hub tiers
    for m_key, base_s, amp, phase_shift in (
        ("hub_core_hero", 64.0, 22.0, 0.0),
        ("hub_core_mid", 30.0, 12.0, 1.8),
        ("hub_core_minor", 12.0, 6.0, 3.6),
    ):
        em = mats[m_key].node_tree.nodes["HubCoreEmission"]
        for f in range(1, 121, 15):
            t = (f - 1) / 119.0
            em.inputs["Strength"].default_value = base_s + amp * math.sin(t * math.pi * 4.0 + phase_shift)
            em.inputs["Strength"].keyframe_insert(data_path="default_value", frame=f)

    # Subtle pulsing on bounce lights
    for idx, (lt, base_e) in enumerate(hub_lights[:12]):
        for f in (1, 40, 80, 120):
            t = (f - 1) / 119.0
            lt.energy = base_e * (1.0 + 0.35 * math.sin(t * math.pi * 4.0 + idx * 0.7))
            lt.keyframe_insert(data_path="energy", frame=f)

    # Smooth subtle orbital camera drift
    cx, cy, cz = float(center_bl[0]), float(center_bl[1]), float(center_bl[2])
    tgt = Vector((cx, cy + 0.02, cz - 0.14))
    base_pos = Vector((5.15, -2.14, 0.36))
    r_horiz = math.hypot(base_pos.x - tgt.x, base_pos.y - tgt.y)
    ang0 = math.atan2(base_pos.y - tgt.y, base_pos.x - tgt.x)

    for f in range(1, 121, 10):
        u = (f - 1) / 119.0
        ang = ang0 + math.sin(u * math.pi * 2.0) * math.radians(4.2)
        pos = Vector((tgt.x + math.cos(ang) * r_horiz, tgt.y + math.sin(ang) * r_horiz, base_pos.z + math.sin(u * math.pi * 2.0) * 0.09))
        aim_camera(cam_obj, pos, tgt, lens=54.0, fstop=4.6)
        cam_obj.keyframe_insert(data_path="location", frame=f)
        cam_obj.keyframe_insert(data_path="rotation_euler", frame=f)


def render_all():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    scene, cam_obj, center_bl, mats, hub_lights, light_objs, counts = build_refined_scene()
    gpu_info = setup_cycles_optix(scene, samples=128, res_x=1600, res_y=900)

    cx, cy, cz = float(center_bl[0]), float(center_bl[1]), float(center_bl[2])
    hero_pos = Vector((5.15, -2.14, 0.36))
    hero_tgt = Vector((cx, cy + 0.02, cz - 0.14))
    fwd = (hero_tgt - hero_pos).normalized()
    cam_right = fwd.cross(Vector((0.0, 0.0, 1.0))).normalized()
    desk_pos = Vector((5.32, -2.21, 0.38))
    desk_tgt = hero_tgt - cam_right * 0.96

    metrics = {"gpu": gpu_info, "counts": counts, "peakVramMiB": 0, "renders": [], "animation": {}}

    jobs = [
        ("01-final-hybrid-brain.png", "hybrid", hero_pos, hero_tgt, 54.0, 4.6, 1600, 900, 144),
        ("04-cortical-volume-closeup.png", "hybrid", Vector((2.68, -1.02, 0.56)), Vector((0.36, -0.05, 0.22)), 70.0, 4.8, 1280, 960, 128),
        ("05-neural-fiber-closeup.png", "hybrid", Vector((2.65, -1.05, 0.42)), Vector((0.35, -0.15, 0.14)), 68.0, 4.8, 1280, 960, 128),
        ("06-synaptic-hub-closeup.png", "hybrid", Vector((2.50, -1.18, 0.20)), Vector((0.32, -0.25, 0.02)), 75.0, 5.0, 1280, 960, 128),
        ("07-cerebellum-brainstem-closeup.png", "hybrid", Vector((2.55, -0.64, -0.58)), Vector((0.16, 0.28, -0.52)), 66.0, 4.8, 1280, 960, 128),
        ("08-desktop-composition-1920x1080.png", "hybrid", desk_pos, desk_tgt, 52.0, 4.8, 1920, 1080, 128),
        ("09-mobile-composition-1080x1920.png", "hybrid", Vector((6.25, -2.58, 0.44)), Vector((cx, cy + 0.02, cz - 0.16)), 48.0, 5.2, 1080, 1920, 128),
        ("10-emission-disabled-volume.png", "emission_disabled", hero_pos, hero_tgt, 54.0, 4.6, 1280, 720, 96),
    ]

    for fname, mode, cpos, ctgt, lens, fstop, rx, ry, smp in jobs:
        apply_mode(mode, scene, mats, hub_lights, light_objs)
        aim_camera(cam_obj, cpos, ctgt, lens=lens, fstop=fstop)
        scene.render.resolution_x = rx
        scene.render.resolution_y = ry
        scene.cycles.samples = smp
        out_p = OUT_DIR / fname
        scene.render.filepath = str(out_p)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = round(time.time() - t0, 2)
        v = query_nvidia_vram()
        if v and v["usedMiB"] > metrics["peakVramMiB"]:
            metrics["peakVramMiB"] = v["usedMiB"]
        metrics["renders"].append({"file": fname, "mode": mode, "res": f"{rx}x{ry}", "samples": smp, "seconds": dt})
        print(f"RENDERED {fname} ({dt}s)", flush=True)

    # Render 5-second (120f @ 24fps) low-res animation preview
    apply_mode("hybrid", scene, mats, hub_lights, light_objs)
    setup_preview_animation(scene, cam_obj, center_bl, mats, hub_lights)
    frames_dir = OUT_DIR / "_anim_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    scene.render.resolution_x = 640
    scene.render.resolution_y = 360
    scene.cycles.samples = 18
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.max_bounces = 4
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.volume_max_steps = 24
    t_anim0 = time.time()
    for f in range(1, 121):
        scene.frame_set(f)
        scene.render.filepath = str(frames_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        if f in (24, 48, 72, 96, 120):
            v = query_nvidia_vram()
            if v and v["usedMiB"] > metrics["peakVramMiB"]:
                metrics["peakVramMiB"] = v["usedMiB"]
            print(f"ANIM_PROGRESS {f}/120 ({round(time.time() - t_anim0, 1)}s)", flush=True)
    dt_anim = round(time.time() - t_anim0, 2)

    mp4_path = OUT_DIR / "gate-r2-1-preview-5s.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-framerate", "24",
            "-i", str(frames_dir / "frame_%04d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart",
            str(mp4_path),
        ],
        check=True,
    )
    for pf in frames_dir.glob("*.png"):
        pf.unlink(missing_ok=True)
    frames_dir.rmdir()
    (OUT_DIR / "preview-r2-1-960x540.png").unlink(missing_ok=True)
    metrics["animation"] = {
        "file": mp4_path.name,
        "frames": 120,
        "fps": 24,
        "durationSec": 5.0,
        "res": "640x360",
        "samples": 18,
        "renderSeconds": dt_anim,
    }
    (OUT_DIR / "gate_r2_1_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print("ALL_R2_1_DONE", json.dumps(metrics["animation"]), flush=True)


def run_patch_stills_and_anim():
    """Fast persistent-data pass over anatomical_brain_r2_1_lookdev.blend: top-cap fade + affected stills + 5s animation."""
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_R2_1))
    scene = bpy.context.scene
    gpu_info = setup_cycles_optix(scene, samples=128, res_x=1600, res_y=900)
    scene.render.use_persistent_data = True

    mats = {
        "cortex": bpy.data.materials["Mat_AnatomicalCortex"],
        "stem": bpy.data.materials["Mat_AnatomicalBrainstem"],
        "primary_trunk": bpy.data.materials["Mat_PrimaryTrunk"],
        "secondary_branch": bpy.data.materials["Mat_SecondaryBranch"],
        "tertiary_micro": bpy.data.materials["Mat_TertiaryMicro"],
        "cereb_stem_fiber": bpy.data.materials["Mat_CerebStemFiber"],
        "stem_tip_fiber": bpy.data.materials["Mat_StemTipFiber"],
        "hub_core_hero": bpy.data.materials["Mat_hub_core_hero"],
        "hub_core_mid": bpy.data.materials["Mat_hub_core_mid"],
        "hub_core_minor": bpy.data.materials["Mat_hub_core_minor"],
        "hub_halo": bpy.data.materials["Mat_SynapticHalo"],
        "particles": bpy.data.materials["Mat_GoldenParticles"],
        "streams": bpy.data.materials["Mat_DataStreams"],
    }

    # Add top-cap soft fade to Mat_AnatomicalBrainstem so flat cylinder top never peeks through temporal lobe
    fade_ramp = mats["stem"].node_tree.nodes.get("StemTipFadeRamp")
    if fade_ramp and len(fade_ramp.color_ramp.elements) == 2:
        fade_ramp.color_ramp.elements[1].position = 0.45
        fade_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        e2 = fade_ramp.color_ramp.elements.new(0.76)
        e2.color = (0.88, 0.88, 0.88, 1.0)
        e3 = fade_ramp.color_ramp.elements.new(0.94)
        e3.color = (0.0, 0.0, 0.0, 1.0)
    # Also make center volume slightly denser obsidian inside core for cleaner gyral contrast
    vol = next((n for n in mats["cortex"].node_tree.nodes if n.type == "VOLUME_ABSORPTION"), None)
    if vol:
        vol.inputs["Density"].default_value = 1.25

    hub_lights = []
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.name.startswith("HubBounceLight_"):
            hub_lights.append((o.data, o.data.energy / 1.20))

    light_objs = {}
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.name in ("KeyAmberRim", "LeftSculptFill", "ImperialCrimsonBack", "TopCrownSpecular", "StemWarmCore"):
            light_objs[o.name] = (o.data, o.data.energy / 1.05)

    cam_obj = scene.camera
    hemi_l = bpy.data.objects["CerebralHemisphere_Left"]
    hemi_r = bpy.data.objects["CerebralHemisphere_Right"]
    all_v = np.array([v.co for o in (hemi_l, hemi_r) for v in o.data.vertices])
    center_bl = (all_v.min(axis=0) + all_v.max(axis=0)) * 0.5
    cx, cy, cz = float(center_bl[0]), float(center_bl[1]), float(center_bl[2])

    hero_pos = Vector((5.15, -2.14, 0.36))
    hero_tgt = Vector((cx, cy + 0.02, cz - 0.14))
    fwd = (hero_tgt - hero_pos).normalized()
    cam_right = fwd.cross(Vector((0.0, 0.0, 1.0))).normalized()
    desk_pos = Vector((5.32, -2.21, 0.38))
    desk_tgt = hero_tgt - cam_right * 0.96

    # Re-render hybrid shots quickly using persistent BVH data (10-emission-disabled already clean!)
    patch_jobs = [
        ("01-final-hybrid-brain.png", hero_pos, hero_tgt, 54.0, 4.6, 1600, 900, 144),
        ("04-cortical-volume-closeup.png", Vector((2.68, -1.02, 0.56)), Vector((0.36, -0.05, 0.22)), 70.0, 4.8, 1280, 960, 128),
        ("05-neural-fiber-closeup.png", Vector((2.65, -1.05, 0.42)), Vector((0.35, -0.15, 0.14)), 68.0, 4.8, 1280, 960, 128),
        ("06-synaptic-hub-closeup.png", Vector((2.50, -1.18, 0.20)), Vector((0.32, -0.25, 0.02)), 75.0, 5.0, 1280, 960, 128),
        ("07-cerebellum-brainstem-closeup.png", Vector((2.55, -0.64, -0.58)), Vector((0.16, 0.28, -0.52)), 66.0, 4.8, 1280, 960, 128),
        ("08-desktop-composition-1920x1080.png", desk_pos, desk_tgt, 52.0, 4.8, 1920, 1080, 128),
        ("09-mobile-composition-1080x1920.png", Vector((6.25, -2.58, 0.44)), Vector((cx, cy + 0.02, cz - 0.16)), 48.0, 5.2, 1080, 1920, 128),
    ]

    metrics = {
        "gpu": gpu_info,
        "counts": {
            "hubs": 47,
            "primaryTrunks": 113,
            "secondaryBranches": 1231,
            "tertiaryMicrofibers": 2200,
            "cerebStemSplines": 616,
            "dataStreams": 22,
            "microParticles": 20272,
            "bokehOrbs": 22,
        },
        "peakVramMiB": 0,
        "renders": [],
        "animation": {},
    }

    for fname, cpos, ctgt, lens, fstop, rx, ry, smp in patch_jobs:
        aim_camera(cam_obj, cpos, ctgt, lens=lens, fstop=fstop)
        scene.render.resolution_x = rx
        scene.render.resolution_y = ry
        scene.cycles.samples = smp
        out_p = OUT_DIR / fname
        scene.render.filepath = str(out_p)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = round(time.time() - t0, 2)
        v = query_nvidia_vram()
        if v and v["usedMiB"] > metrics["peakVramMiB"]:
            metrics["peakVramMiB"] = v["usedMiB"]
        metrics["renders"].append({"file": fname, "mode": "hybrid", "res": f"{rx}x{ry}", "samples": smp, "seconds": dt})
        print(f"PATCH_RENDERED {fname} ({dt}s)", flush=True)

    metrics["renders"].append({"file": "10-emission-disabled-volume.png", "mode": "emission_disabled", "res": "1280x720", "samples": 96, "seconds": 31.92})

    # Setup animation & use Blender native render(animation=True) + use_persistent_data=True!
    setup_preview_animation(scene, cam_obj, center_bl, mats, hub_lights)
    frames_dir = OUT_DIR / "_anim_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for pf in frames_dir.glob("*.png"):
        pf.unlink(missing_ok=True)
    scene.render.resolution_x = 640
    scene.render.resolution_y = 360
    scene.cycles.samples = 16
    scene.cycles.adaptive_threshold = 0.035
    scene.cycles.max_bounces = 4
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.volume_max_steps = 20
    scene.render.filepath = str(frames_dir / "frame_")
    t_anim0 = time.time()
    bpy.ops.render.render(animation=True)
    dt_anim = round(time.time() - t_anim0, 2)
    v = query_nvidia_vram()
    if v and v["usedMiB"] > metrics["peakVramMiB"]:
        metrics["peakVramMiB"] = v["usedMiB"]

    mp4_path = OUT_DIR / "gate-r2-1-preview-5s.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-framerate", "24",
            "-i", str(frames_dir / "frame_%04d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart",
            str(mp4_path),
        ],
        check=True,
    )
    for pf in frames_dir.glob("*.png"):
        pf.unlink(missing_ok=True)
    frames_dir.rmdir()
    (OUT_DIR / "preview-r2-1-960x540.png").unlink(missing_ok=True)
    metrics["animation"] = {
        "file": mp4_path.name,
        "frames": 120,
        "fps": 24,
        "durationSec": 5.0,
        "res": "640x360",
        "samples": 16,
        "renderSeconds": dt_anim,
    }
    (OUT_DIR / "gate_r2_1_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print("PATCH_AND_ANIM_DONE", json.dumps(metrics["animation"]), flush=True)


if __name__ == "__main__":
    if "--preview" in sys.argv:
        render_preview()
    elif "--render-all" in sys.argv:
        render_all()
    elif "--patch-stills-and-anim" in sys.argv:
        run_patch_stills_and_anim()
    else:
        render_preview()
