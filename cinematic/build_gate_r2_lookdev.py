"""
DATRONIX '27 — Gate R2 Six-Layer Cinematic Look-Dev & Blender Cycles RTX 5050 OptiX Pipeline (Calibrated)

Builds all 6 reference-driven cinematic layers over cinematic/.renders/anatomical_brain_r2.blend
calibrated directly against cinematic/references/neural-brain-target.png:
  - Layer 1: Sculpted dark obsidian/burgundy translucent volume with subtle satin gyral amber Fresnel sheen
  - Layer 2: Sleek, tapered, branching amber-gold optical fibers strictly BVH-snapped along folds + deep tracts
  - Layer 3: Dense ~1,650 hair-thin secondary cortical microstructure & hub dendritic clusters
  - Layer 4: 46 concentrated pinhole ivory-champagne synaptic cores + soft amber radial glow & micro bounce lights
  - Layer 5: 6,000+ fine golden surface/core micro-dust + smooth round foreground bokeh spheres
  - Layer 6: Cerebellar folia filaments, descending brainstem optical bundles & sweeping thin orbital data currents
"""

import json
import math
import os
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parent.parent
BLEND_R2 = ROOT / "cinematic" / ".renders" / "anatomical_brain_r2.blend"
OUT_DIR = ROOT / "reviews" / "reference-driven-brain" / "gate-r2"
TARGET_REF = ROOT / "cinematic" / "references" / "neural-brain-target.png"
SEED = 27022027


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def setup_cycles_optix(scene, samples=48, res_x=960, res_y=540):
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
    scene.cycles.transparent_max_bounces = 10
    scene.cycles.volume_bounces = 1
    scene.cycles.volume_step_rate = 1.5
    scene.cycles.volume_max_steps = 64
    scene.cycles.sample_clamp_direct = 16.0
    scene.cycles.sample_clamp_indirect = 7.0

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    # AgX Baseline calibrated for deep golden-amber saturation without whitewash
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.22
    scene.view_settings.gamma = 1.0
    return {"device": device_name, "backend": backend}


def setup_compositor(scene):
    scene.use_nodes = True
    nt = bpy.data.node_groups.new("DatronixR2Compositor", "CompositorNodeTree")
    scene.compositing_node_group = nt
    nt.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = nt.nodes.new("CompositorNodeRLayers")

    bloom = nt.nodes.new("CompositorNodeGlare")
    bloom.name = "BloomGlare"
    bloom.inputs["Type"].default_value = "Bloom"
    bloom.inputs["Quality"].default_value = "High"
    bloom.inputs["Threshold"].default_value = 0.85
    bloom.inputs["Size"].default_value = 0.68
    bloom.inputs["Strength"].default_value = 0.52
    bloom.inputs["Tint"].default_value = (1.0, 0.58, 0.14, 1.0)

    # Subtle optical diffraction streaks strictly on intense ivory hub cores
    streaks = nt.nodes.new("CompositorNodeGlare")
    streaks.name = "StarGlare"
    streaks.inputs["Type"].default_value = "Streaks"
    streaks.inputs["Quality"].default_value = "High"
    streaks.inputs["Threshold"].default_value = 7.5
    streaks.inputs["Strength"].default_value = 0.22
    streaks.inputs["Streaks"].default_value = 6
    streaks.inputs["Streaks Angle"].default_value = math.radians(15.0)
    streaks.inputs["Fade"].default_value = 0.87
    streaks.inputs["Tint"].default_value = (1.0, 0.72, 0.28, 1.0)

    out_node = nt.nodes.new("NodeGroupOutput")
    nt.links.new(rl.outputs["Image"], bloom.inputs["Image"])
    nt.links.new(bloom.outputs["Image"], streaks.inputs["Image"])
    nt.links.new(streaks.outputs["Image"], out_node.inputs["Image"])
    return nt, bloom, streaks


def build_materials():
    mats = {}

    # 1. Layer 1: Dark Sculpted Obsidian-Burgundy Volume (silky satin, ZERO wet plastic reflections!)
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
        lw.inputs["Blend"].default_value = 0.35

        # Rich dark crimson-obsidian internal glass transmission
        transp.inputs["Color"].default_value = (0.34, 0.11, 0.08, 1.0) if not is_stem else (0.28, 0.09, 0.07, 1.0)

        attr = nt.nodes.new("ShaderNodeAttribute")
        attr.attribute_name = "CorticalSulc"

        ramp_col = nt.nodes.new("ShaderNodeValToRGB")
        ramp_col.color_ramp.elements[0].position = 0.15
        ramp_col.color_ramp.elements[0].color = (0.006, 0.002, 0.003, 1.0)  # Near-obsidian deep sulcus
        e1 = ramp_col.color_ramp.elements.new(0.55)
        e1.color = (0.028, 0.006, 0.011, 1.0)  # Deep Burgundy fold slope
        ramp_col.color_ramp.elements[-1].position = 0.92
        ramp_col.color_ramp.elements[-1].color = (0.068, 0.014, 0.018, 1.0)  # Burgundy-obsidian crown ridge

        ramp_rough = nt.nodes.new("ShaderNodeValToRGB")
        ramp_rough.color_ramp.elements[0].position = 0.15
        ramp_rough.color_ramp.elements[0].color = (0.64, 0.64, 0.64, 1.0)
        ramp_rough.color_ramp.elements[-1].position = 0.90
        ramp_rough.color_ramp.elements[-1].color = (0.36, 0.36, 0.36, 1.0)  # Satin finish (not wet plastic!)

        bsdf.inputs["Base Color"].default_value = (0.045, 0.010, 0.015, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.14
        bsdf.inputs["IOR"].default_value = 1.42
        bsdf.inputs["Coat Weight"].default_value = 0.18
        bsdf.inputs["Coat Roughness"].default_value = 0.32
        bsdf.inputs["Specular IOR Level"].default_value = 0.45
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.16
            bsdf.inputs["Subsurface Scale"].default_value = 0.06

        if not is_stem:
            nt.links.new(attr.outputs["Fac"], ramp_col.inputs["Fac"])
            nt.links.new(ramp_col.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(attr.outputs["Fac"], ramp_rough.inputs["Fac"])
            nt.links.new(ramp_rough.outputs["Color"], bsdf.inputs["Roughness"])
        else:
            bsdf.inputs["Roughness"].default_value = 0.38

        # Subtle warm amber edge Fresnel along convex gyri (calibrated to 0 when emission disabled)
        rim_lw = nt.nodes.new("ShaderNodeLayerWeight")
        rim_lw.inputs["Blend"].default_value = 0.34
        rim_pow = nt.nodes.new("ShaderNodeMath")
        rim_pow.operation = "POWER"
        rim_pow.inputs[1].default_value = 3.2
        rim_mul = nt.nodes.new("ShaderNodeMath")
        rim_mul.operation = "MULTIPLY"
        rim_mul.name = "RimGlowScale"
        rim_mul.inputs[1].default_value = 0.68
        if not is_stem:
            sulc_mask = nt.nodes.new("ShaderNodeMath")
            sulc_mask.operation = "MULTIPLY"
            nt.links.new(rim_lw.outputs["Fresnel"], rim_pow.inputs[0])
            nt.links.new(rim_pow.outputs["Value"], sulc_mask.inputs[0])
            nt.links.new(attr.outputs["Fac"], sulc_mask.inputs[1])
            nt.links.new(sulc_mask.outputs["Value"], rim_mul.inputs[0])
        else:
            nt.links.new(rim_lw.outputs["Fresnel"], rim_pow.inputs[0])
            nt.links.new(rim_pow.outputs["Value"], rim_mul.inputs[0])

        rim_em.inputs["Color"].default_value = (1.00, 0.44, 0.05, 1.0)
        ramp_fac = nt.nodes.new("ShaderNodeValToRGB")
        ramp_fac.color_ramp.elements[0].position = 0.0
        ramp_fac.color_ramp.elements[0].color = (0.46, 0.46, 0.46, 1.0) if not is_stem else (0.20, 0.20, 0.20, 1.0)
        ramp_fac.color_ramp.elements[-1].position = 0.72
        ramp_fac.color_ramp.elements[-1].color = (0.92, 0.92, 0.92, 1.0) if not is_stem else (0.62, 0.62, 0.62, 1.0)
        ramp_fac.name = "TransparencyMixRamp"
        nt.links.new(lw.outputs["Facing"], ramp_fac.inputs["Fac"])

        if not is_stem:
            nt.links.new(ramp_fac.outputs["Color"], mix_glass.inputs["Fac"])
            nt.links.new(rim_mul.outputs["Value"], rim_em.inputs["Strength"])
        else:
            # Smoothly fade BOTH brainstem sheath AND rim emission into dark crimson depth at tip
            tc_st = nt.nodes.new("ShaderNodeTexCoord")
            sep_st = nt.nodes.new("ShaderNodeSeparateXYZ")
            fade_st = nt.nodes.new("ShaderNodeValToRGB")
            fade_st.name = "StemTipFadeRamp"
            fade_st.color_ramp.elements[0].position = 0.08
            fade_st.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
            fade_st.color_ramp.elements[-1].position = 0.42
            fade_st.color_ramp.elements[-1].color = (1.0, 1.0, 1.0, 1.0)
            mul_st = nt.nodes.new("ShaderNodeMath")
            mul_st.operation = "MULTIPLY"
            mul_st.name = "StemTipFadeMul"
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
        vol.inputs["Color"].default_value = (0.28, 0.05, 0.07, 1.0)
        vol.inputs["Density"].default_value = 0.95
        nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
        return m

    mats["cortex"] = make_anatomical_mat("Mat_AnatomicalCortex", is_stem=False)
    mats["stem"] = make_anatomical_mat("Mat_AnatomicalBrainstem", is_stem=True)

    # Fiber Emissive Shaders — Saturated Amber Gold (#D4AF37 -> #FFB347 -> Champagne near junctions)
    def make_fiber_mat(name, c_mid, c_warm, c_end, base_strength):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.name = "MainEmission"

        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 11.0
        noise.inputs["Detail"].default_value = 3.0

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
        e_w = ramp.color_ramp.elements.new(0.74)
        e_w.color = (*c_warm, 1.0)
        ramp.color_ramp.elements[-1].position = 0.97
        ramp.color_ramp.elements[-1].color = (*c_end, 1.0)

        str_ramp = nt.nodes.new("ShaderNodeValToRGB")
        str_ramp.color_ramp.elements[0].position = 0.0
        str_ramp.color_ramp.elements[0].color = (0.58, 0.58, 0.58, 1.0)
        str_ramp.color_ramp.elements[-1].position = 0.97
        str_ramp.color_ramp.elements[-1].color = (1.95, 1.95, 1.95, 1.0)

        str_mult = nt.nodes.new("ShaderNodeMath")
        str_mult.operation = "MULTIPLY"
        str_mult.name = "StrengthScale"
        str_mult.inputs[1].default_value = base_strength

        noise_mix = nt.nodes.new("ShaderNodeMath")
        noise_mix.operation = "MULTIPLY_ADD"
        noise_mix.inputs[1].default_value = 0.45
        noise_mix.inputs[2].default_value = 0.72

        final_str = nt.nodes.new("ShaderNodeMath")
        final_str.operation = "MULTIPLY"

        nt.links.new(sep.outputs["X"], math_sub.inputs[0])
        nt.links.new(math_sub.outputs["Value"], math_abs.inputs[0])
        nt.links.new(math_abs.outputs["Value"], math_mul.inputs[0])
        nt.links.new(math_mul.outputs["Value"], ramp.inputs["Fac"])
        nt.links.new(math_mul.outputs["Value"], str_ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
        nt.links.new(str_ramp.outputs["Color"], noise_mix.inputs[0])
        nt.links.new(noise.outputs["Fac"], final_str.inputs[1])
        nt.links.new(noise_mix.outputs["Value"], str_mult.inputs[0])
        nt.links.new(str_mult.outputs["Value"], final_str.inputs[0])
        nt.links.new(final_str.outputs["Value"], em.inputs["Strength"])
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        return m

    mats["primary_fiber"] = make_fiber_mat(
        "Mat_PrimaryFiber",
        c_mid=(0.88, 0.34, 0.02),     # Saturated fiery amber along main path
        c_warm=(1.00, 0.54, 0.08),    # Bright metallic gold shoulder
        c_end=(1.00, 0.84, 0.46),     # Warm champagne junction entry (not overly white)
        base_strength=4.2,
    )
    mats["secondary_fiber"] = make_fiber_mat(
        "Mat_SecondaryMicro",
        c_mid=(0.74, 0.25, 0.015),    # Rich antique amber micro-webbing
        c_warm=(0.98, 0.48, 0.07),
        c_end=(1.00, 0.68, 0.22),
        base_strength=2.5,
    )
    mats["cereb_stem_fiber"] = make_fiber_mat(
        "Mat_CerebStemFiber",
        c_mid=(0.88, 0.36, 0.025),
        c_warm=(1.00, 0.56, 0.10),
        c_end=(1.00, 0.80, 0.42),
        base_strength=3.2,
    )

    # Layer 4: Pinhole Ivory Hub Core + Rich Warm Amber Gaussian Halo
    m_hub_core = bpy.data.materials.new("Mat_SynapticCore")
    m_hub_core.use_nodes = True
    nt = m_hub_core.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = "HubCoreEmission"
    em.inputs["Color"].default_value = (1.0, 0.88, 0.58, 1.0)
    em.inputs["Strength"].default_value = 36.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    mats["hub_core"] = m_hub_core

    m_hub_halo = bpy.data.materials.new("Mat_SynapticHalo")
    m_hub_halo.use_nodes = True
    nt = m_hub_halo.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = "HubHaloEmission"
    em.inputs["Color"].default_value = (1.0, 0.42, 0.03, 1.0)
    em.inputs["Strength"].default_value = 6.2
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.72
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 3.2
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])
    nt.links.new(inv.outputs["Value"], pw.inputs[0])
    nt.links.new(pw.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    mats["hub_halo"] = m_hub_halo

    # Soft translucent radial-faded foreground bokeh material (never hard white ping-pong balls!)
    m_bokeh = bpy.data.materials.new("Mat_SoftBokeh")
    m_bokeh.use_nodes = True
    nt = m_bokeh.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_b = nt.nodes.new("ShaderNodeMixShader")
    tr_b = nt.nodes.new("ShaderNodeBsdfTransparent")
    em_b = nt.nodes.new("ShaderNodeEmission")
    em_b.inputs["Color"].default_value = (1.0, 0.56, 0.12, 1.0)
    em_b.inputs["Strength"].default_value = 1.8
    lw_b = nt.nodes.new("ShaderNodeLayerWeight")
    lw_b.inputs["Blend"].default_value = 0.75
    inv_b = nt.nodes.new("ShaderNodeMath")
    inv_b.operation = "SUBTRACT"
    inv_b.inputs[0].default_value = 1.0
    pw_b = nt.nodes.new("ShaderNodeMath")
    pw_b.operation = "POWER"
    pw_b.inputs[1].default_value = 2.8
    mul_b = nt.nodes.new("ShaderNodeMath")
    mul_b.operation = "MULTIPLY"
    mul_b.inputs[1].default_value = 0.45
    nt.links.new(lw_b.outputs["Facing"], inv_b.inputs[1])
    nt.links.new(inv_b.outputs["Value"], pw_b.inputs[0])
    nt.links.new(pw_b.outputs["Value"], mul_b.inputs[0])
    nt.links.new(mul_b.outputs["Value"], mix_b.inputs["Fac"])
    nt.links.new(tr_b.outputs["BSDF"], mix_b.inputs[1])
    nt.links.new(em_b.outputs["Emission"], mix_b.inputs[2])
    nt.links.new(mix_b.outputs["Shader"], out.inputs["Surface"])
    mats["bokeh"] = m_bokeh

    # Layer 5: Multi-depth Golden Micro-Sparkles
    m_part = bpy.data.materials.new("Mat_GoldenParticles")
    m_part.use_nodes = True
    nt = m_part.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.78, 0.30, 0.02, 1.0)
    e_m = ramp.color_ramp.elements.new(0.75)
    e_m.color = (1.0, 0.58, 0.12, 1.0)
    ramp.color_ramp.elements[-1].position = 0.96
    ramp.color_ramp.elements[-1].color = (1.0, 0.88, 0.60, 1.0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = "ParticleEmission"
    em.inputs["Strength"].default_value = 4.8
    nt.links.new(geom.outputs["Random Per Island"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    mats["particles"] = m_part

    # Layer 6: Delicate Sweeping Orbital Data Streams (Translucent Amber threads + glowing packet pulses)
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
    fade_ramp.color_ramp.elements[0].color = (0.02, 0.02, 0.02, 1.0)
    e_mid1 = fade_ramp.color_ramp.elements.new(0.28)
    e_mid1.color = (0.55, 0.55, 0.55, 1.0)
    e_mid2 = fade_ramp.color_ramp.elements.new(0.72)
    e_mid2.color = (0.55, 0.55, 0.55, 1.0)
    fade_ramp.color_ramp.elements[-1].position = 1.0
    fade_ramp.color_ramp.elements[-1].color = (0.01, 0.01, 0.01, 1.0)

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 1.85
    wave.inputs["Distortion"].default_value = 0.9
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    add_rand = nt.nodes.new("ShaderNodeMath")
    add_rand.operation = "MULTIPLY_ADD"
    add_rand.inputs[1].default_value = 1.35
    nt.links.new(sep_s.outputs["X"], add_rand.inputs[0])
    nt.links.new(ob.outputs["Random"], add_rand.inputs[2])
    nt.links.new(add_rand.outputs["Value"], comb.inputs["X"])
    nt.links.new(comb.outputs["Vector"], wave.inputs["Vector"])

    pkt_ramp = nt.nodes.new("ShaderNodeValToRGB")
    pkt_ramp.color_ramp.elements[0].position = 0.88
    pkt_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    pkt_ramp.color_ramp.elements[-1].position = 0.985
    pkt_ramp.color_ramp.elements[-1].color = (1.0, 1.0, 1.0, 1.0)

    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    col_mix.inputs[6].default_value = (0.58, 0.16, 0.015, 1.0)  # Whisper dark amber thread
    col_mix.inputs[7].default_value = (1.0, 0.78, 0.36, 1.0)    # Sparse bright data packet

    str_mix = nt.nodes.new("ShaderNodeMath")
    str_mix.operation = "MULTIPLY_ADD"
    str_mix.inputs[1].default_value = 5.4
    str_mix.inputs[2].default_value = 0.28

    alpha_mul = nt.nodes.new("ShaderNodeMath")
    alpha_mul.operation = "MULTIPLY"
    alpha_mul.inputs[1].default_value = 0.45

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


def sample_surface_data(obj, depsgraph):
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
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    ev.to_mesh_clear()
    return pts, nrms, sulc, bvh


def snap_point_to_bvh(pt, bvhs, lift=0.003):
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


def build_six_layer_scene():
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

    hemi_l_pts, hemi_l_nrm, hemi_l_sulc, bvh_hl = sample_surface_data(cortex_objs[0], depsgraph)
    hemi_r_pts, hemi_r_nrm, hemi_r_sulc, bvh_hr = sample_surface_data(cortex_objs[1], depsgraph)
    cer_l_pts, cer_l_nrm, _, bvh_cl = sample_surface_data(cortex_objs[2], depsgraph)
    cer_r_pts, cer_r_nrm, _, bvh_cr = sample_surface_data(cortex_objs[3], depsgraph)
    stem_pts, stem_nrm, _, bvh_stem = sample_surface_data(stem_obj, depsgraph)

    hemi_bvhs = [bvh_hl, bvh_hr]
    cer_bvhs = [bvh_cl, bvh_cr]
    all_pts = np.vstack([hemi_l_pts, hemi_r_pts])
    center_bl = (all_pts.min(axis=0) + all_pts.max(axis=0)) * 0.5

    # ------------------------------------------------------------------
    # LAYER 4: 46 Synaptic Convergence Hubs (Tiny ivory cores + Gaussian amber halos)
    # ------------------------------------------------------------------
    hub_data = []
    min_dist = 0.27

    def pick_hubs(pts, nrms, sulc, target_count, bias_front=False, zone="cortex"):
        picked = 0
        cand_mask = (sulc > 0.22) & (sulc < 0.72) & (np.abs(pts[:, 0]) > 0.14)
        cand_idx = np.where(cand_mask)[0]
        rng.shuffle(cand_idx)
        for idx in cand_idx:
            if picked >= target_count:
                break
            p = Vector(pts[idx])
            if bias_front and p.x < 0.16:
                continue
            if any((p - hp).length < min_dist for hp, _, _, _ in hub_data):
                continue
            tier = float(rng.uniform(0.70, 1.30) if bias_front else rng.uniform(0.50, 0.95))
            hub_data.append((p + Vector(nrms[idx]) * 0.005, Vector(nrms[idx]), tier, zone))
            picked += 1

    pick_hubs(hemi_r_pts, hemi_r_nrm, hemi_r_sulc, 24, bias_front=True, zone="near")
    pick_hubs(hemi_l_pts, hemi_l_nrm, hemi_l_sulc, 14, bias_front=False, zone="far")

    cer_cands = np.where(cer_r_pts[:, 0] > 0.12)[0]
    rng.shuffle(cer_cands)
    for idx in cer_cands:
        if sum(1 for _, _, _, z in hub_data if z == "cereb") >= 5:
            break
        p = Vector(cer_r_pts[idx])
        if any((p - hp).length < 0.22 for hp, _, _, _ in hub_data):
            continue
        hub_data.append((p + Vector(cer_r_nrm[idx]) * 0.005, Vector(cer_r_nrm[idx]), 0.80, "cereb"))

    stem_top = np.where((stem_pts[:, 2] > -0.58) & (stem_pts[:, 2] < -0.22) & (stem_pts[:, 0] > 0.02))[0]
    rng.shuffle(stem_top)
    for idx in stem_top[:3]:
        p = Vector(stem_pts[idx])
        hub_data.append((p + Vector(stem_nrm[idx]) * 0.005, Vector(stem_nrm[idx]), 0.85, "stem"))

    hub_group = bpy.data.objects.new("Layer4_SynapticHubs", None)
    bpy.context.collection.objects.link(hub_group)
    hub_group.parent = brain_root

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0)
    core_proto = bpy.context.active_object.data
    core_proto.polygons.foreach_set("use_smooth", [True] * len(core_proto.polygons))
    bpy.data.objects.remove(bpy.context.active_object, do_unlink=True)
    core_proto.materials.append(mats["hub_core"])

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0)
    halo_proto = bpy.context.active_object.data
    halo_proto.polygons.foreach_set("use_smooth", [True] * len(halo_proto.polygons))
    bpy.data.objects.remove(bpy.context.active_object, do_unlink=True)
    halo_proto.materials.append(mats["hub_halo"])

    hub_lights = []
    for h_idx, (pos, nrm, tier, zone) in enumerate(hub_data):
        # Concentrated pinhole ivory core (optical star diffraction comes naturally from Streaks + Bloom!)
        r_core = 0.0034 * tier
        c_obj = bpy.data.objects.new(f"HubCore_{h_idx:02d}", core_proto)
        c_obj.location = pos
        c_obj.scale = (r_core, r_core, r_core)
        c_obj.parent = hub_group
        bpy.context.collection.objects.link(c_obj)

        # Warm amber aura halo
        r_halo = 0.034 * tier
        h_obj = bpy.data.objects.new(f"HubHalo_{h_idx:02d}", halo_proto)
        h_obj.location = pos
        h_obj.scale = (r_halo, r_halo, r_halo)
        h_obj.parent = hub_group
        bpy.context.collection.objects.link(h_obj)

        # Real localized amber point bounce lights on 24 major junctions illuminating neighboring gyri
        if h_idx % 2 == 0 or tier > 1.0:
            lt_data = bpy.data.lights.new(f"HubBounceLight_{h_idx:02d}", type="POINT")
            lt_data.color = (1.0, 0.48, 0.07)
            lt_data.energy = 1.65 * tier
            lt_data.shadow_soft_size = 0.045
            lt_obj = bpy.data.objects.new(f"HubBounceLight_{h_idx:02d}", lt_data)
            lt_obj.location = pos + nrm * 0.024
            lt_obj.parent = hub_group
            bpy.context.collection.objects.link(lt_obj)
            hub_lights.append((lt_data, 1.65 * tier))

    # ------------------------------------------------------------------
    # LAYER 2: Sleek, Surface-Hugging Tapered Optical Fibers (32-point smooth BVH snap)
    # ------------------------------------------------------------------
    primary_splines = []
    hub_positions = [h[0] for h in hub_data]

    for i, (p_a, n_a, tier_a, z_a) in enumerate(hub_data):
        dists = [((p_a - p_b).length, j) for j, p_b in enumerate(hub_positions) if j > i]
        dists.sort()
        for d_len, j in dists[:3]:
            if d_len > 0.88:
                continue
            p_b = hub_positions[j]
            bvhs_use = cer_bvhs if (z_a == "cereb" and hub_data[j][3] == "cereb") else hemi_bvhs
            steps = 28
            pts, radii = [], []
            arc_jit = Vector(rng.normal(0, 0.032, 3))
            for s in range(steps + 1):
                t = s / steps
                raw = p_a.lerp(p_b, t) + arc_jit * math.sin(t * math.pi)
                snapped, _ = snap_point_to_bvh(raw, bvhs_use, lift=0.0028)
                pts.append(snapped)
                end_taper = (math.cos(t * math.pi * 2.0) * 0.5 + 0.5) ** 1.6
                radii.append(0.0011 + end_taper * 0.0026 * tier_a)
            primary_splines.append((pts, radii))

            if (i + j) % 2 == 0 and len(pts) > 12:
                mid_pt = pts[len(pts) // 2]
                tangent = (pts[len(pts) // 2 + 1] - pts[len(pts) // 2 - 1]).normalized()
                _, mid_nrm = snap_point_to_bvh(mid_pt, bvhs_use, lift=0.0)
                side_dir = (tangent.cross(mid_nrm)).normalized()
                if rng.random() < 0.5:
                    side_dir = -side_dir
                b_pts, b_rad = [], []
                cur = mid_pt.copy()
                cur_dir = (tangent * 0.5 + side_dir * 0.85).normalized()
                for bs in range(12):
                    bt = bs / 11.0
                    snapped, n_loc = snap_point_to_bvh(cur, bvhs_use, lift=0.0025)
                    b_pts.append(snapped)
                    b_rad.append(0.0020 * (1.0 - bt * 0.72))
                    cur_dir = (cur_dir + Vector(rng.normal(0, 0.20, 3))).normalized()
                    cur_dir = (cur_dir - n_loc * cur_dir.dot(n_loc)).normalized()
                    cur = snapped + cur_dir * 0.026
                primary_splines.append((b_pts, b_rad))

    core_center = Vector((0.0, 0.05, -0.05))
    for h_idx, (p_h, _, tier_h, zone) in enumerate(hub_data):
        if h_idx % 2 == 0 and zone in ("near", "far"):
            pts, radii = [], []
            ctrl_mid = core_center.lerp(p_h, 0.5) + Vector((0, 0, 0.14))
            for s in range(12):
                t = s / 11.0
                omt = 1.0 - t
                p_bez = (omt * omt) * core_center + (2 * omt * t) * ctrl_mid + (t * t) * p_h
                pts.append(p_bez)
                radii.append(0.0011 + 0.0018 * (t ** 1.4))
            primary_splines.append((pts, radii))

    add_poly_spline_batch("Layer2_PrimaryOpticalFibers", primary_splines, mats["primary_fiber"], brain_root, bevel_res=2)

    # ------------------------------------------------------------------
    # LAYER 3: Dense Delicate Hair-Thin Secondary Microstructure (~1,450 curves)
    # ------------------------------------------------------------------
    secondary_splines = []
    for p_h, n_h, tier_h, zone in hub_data:
        bvhs_use = cer_bvhs if zone == "cereb" else hemi_bvhs
        branches = int(16 * tier_h) if zone != "stem" else 5
        for _ in range(branches):
            t1 = n_h.orthogonal().normalized()
            t2 = n_h.cross(t1).normalized()
            ang = float(rng.uniform(0, math.pi * 2))
            dir_v = (t1 * math.cos(ang) + t2 * math.sin(ang)).normalized()
            cur = p_h.copy()
            s_pts, s_rad = [], []
            steps = int(rng.integers(9, 16))
            base_r = float(rng.uniform(0.00048, 0.00095))
            for bs in range(steps):
                bt = bs / max(steps - 1, 1)
                snapped, n_loc = snap_point_to_bvh(cur, bvhs_use, lift=0.0018)
                s_pts.append(snapped)
                s_rad.append(base_r * (1.0 - bt * 0.55))
                dir_v = (dir_v + Vector(rng.normal(0, 0.26, 3))).normalized()
                dir_v = (dir_v - n_loc * dir_v.dot(n_loc)).normalized()
                cur = snapped + dir_v * float(rng.uniform(0.020, 0.032))
            secondary_splines.append((s_pts, s_rad))

    # Fine cortical fold weave across near hemisphere gyri/sulci + far hemisphere
    ridge_idx = np.where((hemi_r_sulc > 0.30) & (hemi_r_pts[:, 0] > 0.04))[0]
    rng.shuffle(ridge_idx)
    for idx in ridge_idx[:580]:
        cur = Vector(hemi_r_pts[idx])
        n_loc = Vector(hemi_r_nrm[idx])
        t1 = n_loc.orthogonal().normalized()
        ang = float(rng.uniform(0, math.pi * 2))
        dir_v = (t1 * math.cos(ang) + n_loc.cross(t1) * math.sin(ang)).normalized()
        s_pts, s_rad = [], []
        base_r = float(rng.uniform(0.00042, 0.00085))
        for bs in range(11):
            snapped, n_loc = snap_point_to_bvh(cur, hemi_bvhs, lift=0.0016)
            s_pts.append(snapped)
            s_rad.append(base_r * (0.35 + 0.65 * math.sin((bs / 10.0) * math.pi)))
            dir_v = (dir_v + Vector(rng.normal(0, 0.24, 3))).normalized()
            dir_v = (dir_v - n_loc * dir_v.dot(n_loc)).normalized()
            cur = snapped + dir_v * 0.024
        secondary_splines.append((s_pts, s_rad))

    add_poly_spline_batch("Layer3_SecondaryMicroFibers", secondary_splines, mats["secondary_fiber"], brain_root, bevel_res=1)

    # ------------------------------------------------------------------
    # LAYER 6A: Cerebellar Folia & Descending Pons-Medulla Optical Tracts
    # ------------------------------------------------------------------
    cereb_stem_splines = []
    for bvh_c, side_sign in ((bvh_cl, -1), (bvh_cr, 1)):
        for f in range(56):
            z_lev = -0.62 + (f / 55.0) * 0.46
            pts, radii = [], []
            for a in range(20):
                ang = -math.pi * 0.72 + (a / 19.0) * math.pi * 1.44
                raw_p = Vector((
                    side_sign * 0.24 + math.sin(ang) * 0.34,
                    0.51 - math.cos(ang) * 0.38,
                    z_lev + 0.045 * math.sin(ang * 2.0 + f),
                ))
                snapped, _ = snap_point_to_bvh(raw_p, [bvh_c], lift=0.0022)
                pts.append(snapped)
                radii.append(0.00055 + (0.00075 if f % 4 == 0 else 0.0))
            cereb_stem_splines.append((pts, radii))

    for b_i in range(34):
        ang = (b_i / 34.0) * math.pi * 2.0
        pts, radii = [], []
        for s in range(20):
            t = s / 19.0
            y_bl_z = -1.03 + t * 0.98
            y_bl_ap = -(-0.32 + t * 0.25 + 0.032 * math.sin(t * math.pi * 1.35 - 0.35))
            probe = Vector((math.cos(ang) * 0.45, y_bl_ap - math.sin(ang) * 0.45, y_bl_z))
            snapped, _ = snap_point_to_bvh(probe, [bvh_stem], lift=0.0020)
            pts.append(snapped)
            radii.append((0.00045 + (0.00055 if b_i % 3 == 0 else 0.0)) * (0.25 + 0.75 * math.sqrt(t)))
        cereb_stem_splines.append((pts, radii))

    for pb in range(18):
        side_s = 1 if pb % 2 == 0 else -1
        t_pos = 0.48 + (pb // 2) * 0.028
        z_start = -1.03 + t_pos * 0.98
        p_pons = Vector((side_s * 0.05, 0.02, z_start))
        p_cer = Vector((side_s * 0.34, 0.36, z_start - 0.04))
        pts, radii = [], []
        for k in range(12):
            u = k / 11.0
            raw = p_pons.lerp(p_cer, u) + Vector((side_s * 0.06 * math.sin(u * math.pi), -0.05 * math.sin(u * math.pi), 0))
            snapped, _ = snap_point_to_bvh(raw, [bvh_stem, bvh_cr if side_s > 0 else bvh_cl], lift=0.0024)
            pts.append(snapped)
            radii.append(0.0010 * (0.6 + 0.4 * math.sin(u * math.pi)))
        cereb_stem_splines.append((pts, radii))

    add_poly_spline_batch("Layer6A_CerebellumBrainstemFibers", cereb_stem_splines, mats["cereb_stem_fiber"], brain_root, bevel_res=1)

    # ------------------------------------------------------------------
    # LAYER 5: Volumetric Multi-Depth Golden Particle Sparkle + Round Bokeh Orbs
    # ------------------------------------------------------------------
    part_verts, part_faces = [], []
    # Smooth octahedron micro-speck (no large dorito triangles!)
    octa_v = [(0, 0, 1), (1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, -1)]
    octa_f = [
        (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1),
        (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4),
    ]

    def append_sparkle(pos, radius):
        b = len(part_verts)
        for ox, oy, oz in octa_v:
            part_verts.append((pos.x + ox * radius, pos.y + oy * radius, pos.z + oz * radius))
        for f0, f1, f2 in octa_f:
            part_faces.append((b + f0, b + f1, b + f2))

    # 11,500 fine golden micro-dust points across cortical gyri & sulci
    surf_pool = np.vstack([hemi_r_pts, hemi_l_pts[::2], cer_r_pts[::2], stem_pts[::2]])
    surf_nrm = np.vstack([hemi_r_nrm, hemi_l_nrm[::2], cer_r_nrm[::2], stem_nrm[::2]])
    s_pick = rng.choice(len(surf_pool), size=11500, replace=False)
    for idx in s_pick:
        p = Vector(surf_pool[idx]) + Vector(surf_nrm[idx]) * float(rng.uniform(0.001, 0.006))
        append_sparkle(p, float(rng.uniform(0.0008, 0.0017)))

    # 2,400 interior volumetric light grains
    for _ in range(2400):
        u = rng.uniform(-1, 1)
        phi = rng.uniform(0, 2 * math.pi)
        rr = (rng.uniform(0.16, 0.92)) ** 0.55
        v_s = math.sqrt(max(0.0, 1.0 - u * u))
        p = Vector((
            v_s * math.cos(phi) * 0.60 * rr,
            u * 0.92 * rr,
            v_s * math.sin(phi) * 0.54 * rr + 0.04,
        ))
        append_sparkle(p, float(rng.uniform(0.0010, 0.0022)))

    # 240 sparse ambient particles
    for _ in range(240):
        p = Vector((rng.uniform(-2.6, 2.6), rng.uniform(-3.6, 3.6), rng.uniform(-2.1, 2.1)))
        append_sparkle(p, float(rng.uniform(0.0010, 0.0020)))

    part_mesh = bpy.data.meshes.new("Layer5_GoldenParticlesMesh")
    part_mesh.from_pydata(part_verts, [], part_faces)
    part_mesh.update()
    part_obj = bpy.data.objects.new("Layer5_VolumetricParticles", part_mesh)
    bpy.context.collection.objects.link(part_obj)
    part_obj.parent = brain_root
    part_obj.data.materials.append(mats["particles"])

    # Soft warm amber Fresnel-translucent bokeh orbs kept well outside central brain silhouette
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0)
    bokeh_proto = bpy.context.active_object.data
    bpy.data.objects.remove(bpy.context.active_object, do_unlink=True)
    bokeh_proto.materials.append(mats["bokeh"])
    bokeh_group = bpy.data.objects.new("Layer5_ForegroundBokeh", None)
    bpy.context.collection.objects.link(bokeh_group)
    bokeh_group.parent = brain_root
    for k in range(28):
        bk = bpy.data.objects.new(f"BokehOrb_{k:02d}", bokeh_proto)
        z_b = float(rng.choice([-1, 1]) * rng.uniform(0.72, 1.35))
        bk.location = (rng.uniform(2.0, 3.6), rng.uniform(-2.4, 2.4), z_b)
        r = float(rng.uniform(0.0022, 0.0044))
        bk.scale = (r, r, r)
        bk.parent = bokeh_group
        bpy.context.collection.objects.link(bk)

    # ------------------------------------------------------------------
    # LAYER 6B: Gracefully Sweeping Curved Orbital Data Streams
    # ------------------------------------------------------------------
    stream_splines = []
    cubic_bundles = [
        # Broad sweeping orbital halo arcing above left cranial sky down into frontal pole (matches target!)
        (Vector((0.10, 0.10, 1.45)), Vector((-0.55, -2.55, 1.65)), Vector((0.40, -2.55, -0.35)), Vector((0.45, -0.68, 0.05)), 6, 0.18),
        # Lower-left sweeping curve rising cleanly up into temporal-frontal underside
        (Vector((-0.25, -3.20, -1.25)), Vector((0.30, -2.15, -0.72)), Vector((0.55, -1.30, -0.30)), Vector((0.42, -0.45, -0.18)), 5, 0.14),
        # Subtle middle-left horizon ribbons feeding orbital pole
        (Vector((0.05, -3.35, 0.16)), Vector((0.35, -2.25, -0.04)), Vector((0.52, -1.35, 0.10)), Vector((0.42, -0.62, 0.14)), 4, 0.10),
        # Sweeping right S-curve exiting occipital lobe upward-right
        (Vector((0.25, 0.60, 0.05)), Vector((0.45, 1.50, -0.18)), Vector((-0.25, 2.45, 0.48)), Vector((0.15, 3.55, 0.78)), 5, 0.18),
        # Lower-right sweeping S-curve braiding gracefully under cerebellum
        (Vector((0.12, 0.35, -0.65)), Vector((0.25, 1.25, -0.92)), Vector((0.55, 2.25, -0.32)), Vector((0.10, 3.50, -0.92)), 5, 0.16),
    ]
    for p0, p1, p2, p3, n_strands, spread in cubic_bundles:
        for s_idx in range(n_strands):
            off = (s_idx / max(n_strands - 1, 1) - 0.5) * spread
            pts, radii = [], []
            for k in range(36):
                t = k / 35.0
                omt = 1.0 - t
                base_p = (omt**3) * p0 + 3 * (omt**2) * t * p1 + 3 * omt * (t**2) * p2 + (t**3) * p3
                braid = Vector((
                    math.sin(t * math.pi * 2.2 + s_idx) * 0.05,
                    0.0,
                    off + math.cos(t * math.pi * 1.8 + s_idx * 0.9) * 0.045,
                ))
                pts.append(base_p + braid)
                # Ultra-delicate hair-thin strands matching target reference!
                radii.append(0.00055 + 0.00055 * math.sin(t * math.pi))
            stream_splines.append((pts, radii))

    add_poly_spline_batch("Layer6B_DataStreams", stream_splines, mats["streams"], brain_root, bevel_res=1)

    # ------------------------------------------------------------------
    # ATMOSPHERIC WORLD & LOCALIZED IMPERIAL CRIMSON BACKDROP
    # ------------------------------------------------------------------
    world = bpy.data.worlds.new("DatronixR2World")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.0045, 0.0010, 0.0016, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    # Localized Dark Imperial Crimson Back-Glow Plane (large soft #9B1B30 -> #241015 radial halo!)
    bpy.ops.mesh.primitive_plane_add(size=18.0)
    bg_plane = bpy.context.active_object
    bg_plane.name = "CrimsonAtmosphericBackdrop"
    bg_plane.location = (-3.8, 0.6, 0.0)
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
    bmap.inputs["Scale"].default_value = (0.28, 0.36, 1.0)
    bramp = bnt.nodes.new("ShaderNodeValToRGB")
    bramp.color_ramp.elements[0].position = 0.0
    bramp.color_ramp.elements[0].color = (0.0042, 0.0008, 0.0014, 1.0)  # Obsidian margin
    e_crim = bramp.color_ramp.elements.new(0.45)
    e_crim.color = (0.042, 0.0025, 0.006, 1.0)  # Deep Burgundy-Crimson Aura
    bramp.color_ramp.elements[-1].position = 0.94
    bramp.color_ramp.elements[-1].color = (0.115, 0.006, 0.012, 1.0)  # Subtle Imperial Crimson glow center
    bnt.links.new(btc.outputs["Object"], bmap.inputs["Vector"])
    bnt.links.new(bmap.outputs["Vector"], bgrad.inputs["Vector"])
    bnt.links.new(bgrad.outputs["Fac"], bramp.inputs["Fac"])
    bnt.links.new(bramp.outputs["Color"], bem.inputs["Color"])
    bnt.links.new(bem.outputs["Emission"], bout.inputs["Surface"])
    bg_plane.data.materials.append(m_bg)

    lights_spec = [
        ("KeyAmberRim", "AREA", (3.6, -2.8, 2.4), (1.0, 0.65, 0.22), 95.0, 3.2),
        ("LeftSculptFill", "AREA", (2.8, -3.6, -0.6), (0.85, 0.30, 0.18), 38.0, 3.2),
        ("ImperialCrimsonBack", "AREA", (-2.6, 0.3, 0.4), (0.608, 0.012, 0.042), 210.0, 4.2),
        ("TopCrownSpecular", "AREA", (0.8, 0.4, 3.6), (1.0, 0.80, 0.50), 48.0, 3.4),
    ]
    light_objs = {}
    for l_name, l_type, loc, col, energy, size in lights_spec:
        ld = bpy.data.lights.new(l_name, type=l_type)
        ld.color = col
        ld.energy = energy
        ld.size = size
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

    lookdev_blend = ROOT / "cinematic" / ".renders" / "anatomical_brain_r2_lookdev.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(lookdev_blend))
    print("LOOKDEV_MASTER_BUILT", str(lookdev_blend), flush=True)
    return scene, cam_obj, center_bl, mats, hub_lights, light_objs


def apply_variant(variant, scene, mats, hub_lights, light_objs):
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
        "Layer3_SecondaryMicroFibers",
        "Layer6A_CerebellumBrainstemFibers",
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

    if variant == "emission_disabled":
        for o_name in em_layers:
            set_recursive_hide(o_name, True)
        for lt, _ in hub_lights:
            lt.energy = 0.0
        if stem_fade_ramp:
            stem_fade_ramp.color_ramp.elements[0].color = (0.85, 0.85, 0.85, 1.0)
        set_strength("cortex", "RimGlowScale", 0.0)
        set_strength("stem", "RimGlowScale", 0.0)
        for l_name, (ld, base_e) in light_objs.items():
            ld.energy = base_e * (2.65 if l_name != "ImperialCrimsonBack" else 1.85)
        set_transp_mix("cortex", 0.86, 0.99)
        set_transp_mix("stem", 0.88, 0.99)
        scene.view_settings.exposure = 0.65
        bloom.inputs["Strength"].default_value = 0.0
        streaks.inputs["Strength"].default_value = 0.0
        return

    if stem_fade_ramp:
        stem_fade_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    for o_name in em_layers:
        set_recursive_hide(o_name, False)

    if variant == "A":
        # Variant A: Sculpted Intelligence — stronger anatomical relief, restrained gold emission
        set_transp_mix("cortex", 0.66, 0.96)
        set_transp_mix("stem", 0.70, 0.96)
        set_strength("cortex", "RimGlowScale", 0.32)
        set_strength("stem", "RimGlowScale", 0.25)
        set_strength("primary_fiber", "StrengthScale", 2.6)
        set_strength("secondary_fiber", "StrengthScale", 1.3)
        set_strength("cereb_stem_fiber", "StrengthScale", 2.3)
        set_strength("hub_core", "HubCoreEmission", 22.0)
        set_strength("hub_halo", "HubHaloEmission", 3.0)
        set_strength("particles", "ParticleEmission", 3.0)
        for lt, base_e in hub_lights:
            lt.energy = base_e * 0.75
        for l_name, (ld, base_e) in light_objs.items():
            ld.energy = base_e * (1.55 if l_name != "ImperialCrimsonBack" else 0.95)
        scene.view_settings.exposure = -0.18
        bloom.inputs["Threshold"].default_value = 1.45
        bloom.inputs["Strength"].default_value = 0.28
        streaks.inputs["Strength"].default_value = 0.14

    elif variant == "B":
        # Variant B: Hybrid Neural Intelligence (Preferred Balanced Target Reference)
        set_transp_mix("cortex", 0.44, 0.92)
        set_transp_mix("stem", 0.16, 0.58)
        set_strength("cortex", "RimGlowScale", 1.15)
        set_strength("stem", "RimGlowScale", 0.10)
        set_strength("primary_fiber", "StrengthScale", 4.6)
        set_strength("secondary_fiber", "StrengthScale", 2.9)
        set_strength("cereb_stem_fiber", "StrengthScale", 3.6)
        set_strength("hub_core", "HubCoreEmission", 38.0)
        set_strength("hub_halo", "HubHaloEmission", 6.8)
        set_strength("particles", "ParticleEmission", 6.2)
        for lt, base_e in hub_lights:
            lt.energy = base_e * 1.25
        for l_name, (ld, base_e) in light_objs.items():
            ld.energy = base_e * 1.05
        scene.view_settings.exposure = -0.14
        bloom.inputs["Threshold"].default_value = 0.72
        bloom.inputs["Strength"].default_value = 0.62
        streaks.inputs["Strength"].default_value = 0.24

    elif variant == "C":
        # Variant C: Luminous Intelligence — brighter radiant fiber/hub aura while retaining fold clarity
        set_transp_mix("cortex", 0.38, 0.88)
        set_transp_mix("stem", 0.18, 0.58)
        set_strength("cortex", "RimGlowScale", 1.55)
        set_strength("stem", "RimGlowScale", 0.16)
        set_strength("primary_fiber", "StrengthScale", 6.6)
        set_strength("secondary_fiber", "StrengthScale", 4.0)
        set_strength("cereb_stem_fiber", "StrengthScale", 5.4)
        set_strength("hub_core", "HubCoreEmission", 52.0)
        set_strength("hub_halo", "HubHaloEmission", 8.8)
        set_strength("particles", "ParticleEmission", 8.4)
        for lt, base_e in hub_lights:
            lt.energy = base_e * 1.60
        for l_name, (ld, base_e) in light_objs.items():
            ld.energy = base_e * 0.95
        scene.view_settings.exposure = -0.16
        bloom.inputs["Threshold"].default_value = 0.62
        bloom.inputs["Strength"].default_value = 0.76
        streaks.inputs["Strength"].default_value = 0.34


def aim_camera(cam_obj, pos, target, lens=54.0, focus_dist=None, fstop=4.6):
    cam_obj.location = pos
    direction = target - pos
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens
    cam_obj.data.dof.focus_distance = focus_dist if focus_dist else direction.length
    cam_obj.data.dof.aperture_fstop = fstop


def render_preview_variant_b():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    scene, cam_obj, center_bl, mats, hub_lights, light_objs = build_six_layer_scene()
    gpu_info = setup_cycles_optix(scene, samples=48, res_x=960, res_y=540)
    apply_variant("B", scene, mats, hub_lights, light_objs)
    cx, cy, cz = center_bl
    aim_camera(cam_obj, Vector((5.15, -2.14, 0.36)), Vector((cx, cy + 0.02, cz - 0.14)), lens=54.0, fstop=4.6)

    t0 = time.time()
    out_p = OUT_DIR / "preview-variant-b-960x540.png"
    scene.render.filepath = str(out_p)
    bpy.ops.render.render(write_still=True)
    dt = round(time.time() - t0, 2)
    print("GATE_R2_PREVIEW_OK", json.dumps({"file": str(out_p), "seconds": dt, "samples": 48, **gpu_info}), flush=True)


def render_full_gate_r2_suite():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    scene, cam_obj, center_bl, mats, hub_lights, light_objs = build_six_layer_scene()

    gpu_info = setup_cycles_optix(scene, samples=128, res_x=1280, res_y=720)
    cx, cy, cz = float(center_bl[0]), float(center_bl[1]), float(center_bl[2])
    hero_pos = Vector((5.15, -2.14, 0.36))
    hero_tgt = Vector((cx, cy + 0.02, cz - 0.14))

    # Compute exact camera horizontal right vector so Desktop places brain cleanly on right half (~74% hero height)
    fwd = (hero_tgt - hero_pos).normalized()
    cam_right = fwd.cross(Vector((0.0, 0.0, 1.0))).normalized()
    desk_pos = Vector((5.32, -2.21, 0.38))
    desk_tgt = hero_tgt - cam_right * 0.96

    metrics = {"gpu": gpu_info, "renders": []}

    jobs = [
        ("02-variant-a-sculpted-intelligence.png", "A", hero_pos, hero_tgt, 54.0, 4.6, 1280, 720, 128),
        ("03-variant-b-hybrid-intelligence.png", "B", hero_pos, hero_tgt, 54.0, 4.6, 1280, 720, 128),
        ("04-variant-c-luminous-intelligence.png", "C", hero_pos, hero_tgt, 54.0, 4.6, 1280, 720, 128),
        ("12-emission-disabled-anatomical-volume.png", "emission_disabled", hero_pos, hero_tgt, 54.0, 4.6, 1280, 720, 96),
        ("06-neural-fibers-closeup.png", "B", Vector((2.65, -1.05, 0.48)), Vector((0.35, -0.15, 0.16)), 68.0, 4.8, 1280, 960, 128),
        ("07-synaptic-hubs-closeup.png", "B", Vector((2.50, -1.18, 0.20)), Vector((0.32, -0.25, 0.02)), 75.0, 5.0, 1280, 960, 128),
        ("08-cerebellum-brainstem-closeup.png", "B", Vector((2.55, -0.64, -0.58)), Vector((0.16, 0.28, -0.52)), 66.0, 4.8, 1280, 960, 128),
        ("09-desktop-composition-1920x1080.png", "B", desk_pos, desk_tgt, 52.0, 4.8, 1920, 1080, 128),
        ("10-mobile-composition-1080x1920.png", "B", Vector((6.25, -2.58, 0.44)), Vector((cx, cy + 0.02, cz - 0.16)), 48.0, 5.2, 1080, 1920, 128),
    ]

    for fname, var, cpos, ctgt, lens, fstop, rx, ry, smp in jobs:
        apply_variant(var, scene, mats, hub_lights, light_objs)
        aim_camera(cam_obj, cpos, ctgt, lens=lens, fstop=fstop)
        scene.render.resolution_x = rx
        scene.render.resolution_y = ry
        scene.cycles.samples = smp
        out_p = OUT_DIR / fname
        scene.render.filepath = str(out_p)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = round(time.time() - t0, 2)
        metrics["renders"].append({"file": fname, "variant": var, "res": f"{rx}x{ry}", "samples": smp, "seconds": dt})
        print(f"RENDERED {fname} ({dt}s)", flush=True)

    (OUT_DIR / "gate_r2_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print("ALL_R2_CYCLES_RENDERS_DONE", flush=True)


if __name__ == "__main__":
    if "--preview-b" in sys.argv:
        render_preview_variant_b()
    elif "--render-all" in sys.argv:
        render_full_gate_r2_suite()
    else:
        render_preview_variant_b()
