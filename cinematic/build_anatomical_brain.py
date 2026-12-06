"""
DATRONIX '27 — Clean-Room Anatomical Brain Reconstructor (Gate R1)

Authorship: 100% Original DATRONIX '27 Clean-Room Blender Python Sculpt (MIT License)
Deterministic Seed: 27022027 (Zero third-party scans, FreeSurfer data, or ShareAlike meshes)

Builds a 5-part watertight anatomical brain sculpt inside Blender 5.3.0:
  1-2. Left & Right Cerebral Hemispheres (lobe-sculpted + anisotropic Reaction-Diffusion cortical labyrinth + primary sulci)
  3-4. Left & Right Cerebellar Hemispheres + Vermis cleft (ovoid tentorial fit + concentric horizontal folia pleats)
  5.   Tapered Brainstem (midbrain crura, anterior ventral pons bulge, striated medulla oblongata taper)

Exports:
  - High-resolution anatomical clay blend: cinematic/assets/anatomical_brain_r1.blend (git-ignored or optional artifact? wait — let's save .blend + metadata under cinematic/)
  - Optional 6-view Gate R1 Workbench/Cycles Clay review suite when invoked with --render-r1 <out_dir>
"""

import json
import math
import os
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Vector

SEED = 27022027


def clamp(x, lo, hi):
    return np.minimum(np.maximum(x, lo), hi)


def smoothstep(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def three_to_blender_np(pts):
    """Convert (N, 3) array from Three.js Y-up (+Z anterior, +X right) to Blender Z-up [x, -z, y]."""
    out = np.empty_like(pts)
    out[:, 0] = pts[:, 0]
    out[:, 1] = -pts[:, 2]
    out[:, 2] = pts[:, 1]
    return out


def three_to_blender_vec(v):
    return Vector((v[0], -v[2], v[1]))


def build_icosphere_np(subdivisions):
    """Deterministic unit geodesic icosphere generator with precomputed vertex neighbor adjacency."""
    phi = (1.0 + math.sqrt(5.0)) / 2.0
    verts = [
        [-1, phi, 0], [1, phi, 0], [-1, -phi, 0], [1, -phi, 0],
        [0, -1, phi], [0, 1, phi], [0, -1, -phi], [0, 1, -phi],
        [phi, 0, -1], [phi, 0, 1], [-phi, 0, -1], [-phi, 0, 1],
    ]
    verts = [[x / math.hypot(x, y, z), y / math.hypot(x, y, z), z / math.hypot(x, y, z)] for x, y, z in verts]

    faces = [
        [0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11],
        [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
        [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9],
        [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1],
    ]

    for _ in range(subdivisions):
        mid_cache = {}
        next_faces = []

        def get_mid(a, b):
            key = (a, b) if a < b else (b, a)
            if key in mid_cache:
                return mid_cache[key]
            va = verts[a]
            vb = verts[b]
            mx = (va[0] + vb[0]) * 0.5
            my = (va[1] + vb[1]) * 0.5
            mz = (va[2] + vb[2]) * 0.5
            ml = math.hypot(mx, my, mz) or 1.0
            idx = len(verts)
            verts.append([mx / ml, my / ml, mz / ml])
            mid_cache[key] = idx
            return idx

        for f0, f1, f2 in faces:
            a = get_mid(f0, f1)
            b = get_mid(f1, f2)
            c = get_mid(f2, f0)
            next_faces.extend([[f0, a, c], [f1, b, a], [f2, c, b], [a, b, c]])
        faces = next_faces

    verts_np = np.array(verts, dtype=np.float64)
    faces_np = np.array(faces, dtype=np.int32)

    # Build padded fixed-degree neighbor table (max degree 6 on geodesic icosphere)
    n_v = len(verts_np)
    nbr_sets = [set() for _ in range(n_v)]
    for f0, f1, f2 in faces:
        nbr_sets[f0].add(f1); nbr_sets[f0].add(f2)
        nbr_sets[f1].add(f0); nbr_sets[f1].add(f2)
        nbr_sets[f2].add(f0); nbr_sets[f2].add(f1)

    nbr_idx = np.zeros((n_v, 6), dtype=np.int32)
    nbr_deg = np.zeros(n_v, dtype=np.float64)
    for i, s in enumerate(nbr_sets):
        lst = list(s)
        deg = len(lst)
        nbr_deg[i] = float(deg)
        for j in range(6):
            nbr_idx[i, j] = lst[j] if j < deg else lst[0]

    return verts_np, faces_np, nbr_idx, nbr_deg


def graph_diffuse(field, nbr_idx, deg_mask, nbr_deg, passes):
    out = field.copy()
    for _ in range(passes):
        nbr_mean = np.sum(out[nbr_idx] * deg_mask, axis=1) / nbr_deg
        out = 0.45 * out + 0.55 * nbr_mean
    return out


def solve_cortical_turing_labyrinth(verts_np, nbr_idx, nbr_deg, side, landmark_inhib):
    """
    Solve anisotropic region-varied Activation-Inhibition Turing PDE across subdiv-6 hemisphere.
    Combines multi-scale directional regional sweeps (frontal/parietal/temporal/occipital) with
    domain-sheared Turing dynamics to form elongated, irregular branching gyri rather than
    isotropic honeycomb circles.
    """
    n_v = len(verts_np)
    sx, sy, sz = verts_np[:, 0], verts_np[:, 1], verts_np[:, 2]

    rng = np.random.default_rng(SEED + (101 if side > 0 else 203))
    asym = 0.53 if side > 0 else -0.71

    # Region-specific directional waves break circular honeycomb isotropy across lobes
    frontal_w = smoothstep(0.10, 0.85, sz)
    parietal_w = smoothstep(0.05, 0.88, sy) * smoothstep(0.45, -0.35, sz)
    temporal_w = smoothstep(0.14, 0.75, np.abs(sx)) * smoothstep(0.16, -0.68, sy) * np.exp(-((sz - 0.02) / 0.55) ** 2)
    occipital_w = smoothstep(-0.20, -0.92, sz)

    # Smooth region-specific serpentine sweeps (zero checkerboard sin*cos dimple grids!)
    warp1 = 0.24 * np.sin(sy * 4.6 + sz * 3.9 + asym) + 0.14 * np.cos(sz * 6.2 - sx * 4.8)
    warp2 = 0.24 * np.cos(sx * 4.4 - sy * 4.7 - asym) + 0.14 * np.sin(sy * 5.9 + sz * 4.3)

    frontal_bias = np.sin((sy * 12.2 - sx * 6.4 + warp1 * 5.2) + asym * 0.4) * frontal_w
    parietal_bias = np.cos((sz * 8.6 - sy * 5.0 + warp2 * 4.8) - asym * 0.5) * parietal_w
    temporal_bias = np.sin((sy * 1.0 - sz * 0.25 + warp1 * 0.28) * 16.5 + asym * 0.5) * temporal_w
    occipital_bias = np.sin((sy * 9.2 + sx * 5.4 + warp2 * 4.6) + asym * 0.8) * occipital_w

    regional_guide = 0.48 * frontal_bias + 0.36 * parietal_bias + 0.44 * temporal_bias + 0.36 * occipital_bias

    deg_mask = np.ones((n_v, 6), dtype=np.float64)
    deg_mask[nbr_deg < 5.5, 5] = 0.0

    # Seed regional sweep direction ONCE at t=0 (never force standing wave every iteration!)
    raw_noise = rng.normal(0.0, 1.0, n_v)
    raw_noise -= raw_noise.mean()
    state_coarse = graph_diffuse(raw_noise, nbr_idx, deg_mask, nbr_deg, passes=5) + regional_guide * 0.38

    # Pure organic Turing relaxation with gentle temporal streak bias only (zero frontal standing-wave pits!)
    for _ in range(18):
        s_rng = graph_diffuse(state_coarse, nbr_idx, deg_mask, nbr_deg, passes=3)
        l_rng = graph_diffuse(state_coarse, nbr_idx, deg_mask, nbr_deg, passes=12)
        state_coarse = np.tanh(2.50 * (s_rng - 1.000 * l_rng) + temporal_bias * 0.35 - landmark_inhib * 0.78)

    smooth_f = graph_diffuse(state_coarse, nbr_idx, deg_mask, nbr_deg, passes=3)

    norm = clamp((smooth_f + 0.86) / 1.72, 0.0, 1.0)
    crown = smoothstep(0.10, 0.86, norm)
    return np.sin(crown * (math.pi * 0.5)) ** 0.65


def sculpt_cerebral_hemisphere(verts_np, nbr_idx, nbr_deg, side):
    """
    Sculpt one cerebral hemisphere (side = -1 Left, +1 Right) in Three.js Y-up coords (+Z anterior).
    Matched directly to neural-brain-target.png silhouette, lobes, Sylvian fissure & proportions.
    """
    sx, sy, sz = verts_np[:, 0], verts_np[:, 1], verts_np[:, 2]
    asym_z = 0.024 if side > 0 else -0.018
    asym_x = 0.014 if side > 0 else -0.010

    # 1. Core anatomical envelope (~0.70 hemisphere width x ~1.28 height x ~2.08 A-P length)
    x = sx * 0.70
    y = sy * 0.62
    z = sz * 1.04 + asym_z

    # 2. Clean interhemispheric longitudinal sagittal fissure
    medial = -sx if side > 0 else sx
    flat_w = smoothstep(-0.14, 0.68, medial)
    x = x * (1.0 - 0.90 * flat_w)
    # Curved corpus callosum medial recess & clean gap along sagittal apex
    dorsal_chamfer = smoothstep(-0.15, 0.85, sy) * smoothstep(0.0, 0.48, np.abs(sx))
    x += side * (0.028 + 0.026 * (1.0 - dorsal_chamfer)) + asym_x * (1.0 - flat_w)

    # Subtle slight anterior & occipital midline widening chamfer so pole clefts read cleanly
    pole_cleft = smoothstep(0.55, 1.0, np.abs(sz)) * smoothstep(-0.2, 0.7, medial)
    x += side * 0.032 * pole_cleft

    # 3. Domed Frontal Lobe (+Z): fuller rounded frontal pole matching neural-brain-target.png
    frontal_mask = smoothstep(0.08, 1.0, sz)
    x *= 1.0 - 0.14 * (frontal_mask ** 1.55)
    y -= 0.06 * (frontal_mask ** 1.35)
    orbital = smoothstep(0.16, 0.94, sz) * smoothstep(-0.14, -0.96, sy)
    y += 0.15 * orbital  # Gentle anatomical orbital arch without pinching forehead

    # 4. Prominent Parietal & Pre-Central Crown Arch (matches tall rounded dorsal contour)
    parietal = smoothstep(-0.05, 0.95, sy) * np.exp(-((sz + 0.08) / 0.80) ** 2)
    y += 0.11 * parietal
    x *= 1.0 + 0.08 * smoothstep(-0.30, 0.45, sy) * np.exp(-((sz + 0.15) / 0.74) ** 2)

    # 5. Rounded Occipital Lobe (-Z) & Smooth Sub-Occipital Tentorial Vault above Cerebellum
    occ_mask = smoothstep(-0.18, -1.0, sz)
    x *= 1.0 - 0.25 * (occ_mask ** 1.35)
    y += 0.06 * occ_mask
    tentorium = smoothstep(-0.08, -0.95, sz) * smoothstep(0.04, -0.95, sy)
    y += 0.30 * tentorium  # Carves arched tentorial shelf cleanly over cerebellum

    # 6. Full Elongated Temporal Lobe thumb below Sylvian Fissure
    lat_mask = smoothstep(0.14, 0.78, np.abs(sx))
    temp_z = np.exp(-((sz - 0.04) / 0.50) ** 2)
    temp_y = smoothstep(0.14, -0.68, sy)
    temporal = lat_mask * temp_z * temp_y
    x += side * 0.14 * temporal
    y -= 0.17 * temporal
    z += 0.20 * temporal
    ventral_in = smoothstep(-0.28, -0.90, sy) * smoothstep(0.45, -0.45, sz)
    x *= 1.0 - 0.18 * ventral_in

    # 7. Organic Meandering Sylvian (Lateral) Fissure dividing operculum & temporal lobe
    sylvian_wave = 0.032 * np.sin(sz * 8.8 + (0.6 if side > 0 else -0.4)) + 0.016 * np.cos(sz * 17.5)
    sylvian_y = -0.09 + 0.26 * smoothstep(0.42, -0.42, sz) + sylvian_wave
    sylvian_groove = (
        lat_mask
        * np.exp(-((sy - sylvian_y) / 0.056) ** 2)
        * smoothstep(-0.46, -0.10, sz)
        * smoothstep(0.54, 0.18, sz)
    )
    x -= side * 0.085 * sylvian_groove
    y += 0.012 * sylvian_groove

    # 8. Primary Anatomical Sulci Landmarks (subtle meandering central sulcus, crisp Sylvian cleft)
    central_z = 0.05 + 0.22 * clamp(y, -0.1, 0.75) + 0.055 * np.sin(y * 8.5)
    central_sulcus = (
        np.exp(-((sz - central_z) / 0.032) ** 2)
        * smoothstep(-0.02, 0.68, sy)
        * smoothstep(0.08, 0.46, np.abs(sx))
    )

    sts_y = sylvian_y - 0.17 + 0.02 * np.cos(sz * 9.0)
    sts_groove = (
        lat_mask
        * np.exp(-((sy - sts_y) / 0.036) ** 2)
        * smoothstep(-0.48, -0.05, sz)
        * smoothstep(0.52, 0.14, sz)
    )

    # 9. Solve Activation-Inhibition Turing cortical labyrinth guided organically by anatomical fissures
    landmark_cleft = clamp(sylvian_groove * 0.70 + central_sulcus * 0.26 + sts_groove * 0.30, 0.0, 1.0)
    gyrus_dome = solve_cortical_turing_labyrinth(verts_np, nbr_idx, nbr_deg, side, landmark_inhib=landmark_cleft)

    sulc_height = clamp(gyrus_dome * (1.0 - landmark_cleft * 0.48), 0.0, 1.0)

    # Radial outward fold displacement cleanly damped on flat midline/tentorial walls
    wall_calm = (1.0 - smoothstep(-0.05, 0.52, medial) * 0.85) * (1.0 - tentorium * 0.55)
    out_x = x - side * 0.34
    out_y = y
    out_z = z
    r_len = np.sqrt(out_x * out_x + out_y * out_y + out_z * out_z) + 1e-6

    # Plump bulbous gyral tubes (+0.022) & smooth deep recessed sulci (-0.044)
    disp = (0.022 - (1.0 - sulc_height) * 0.066) * wall_calm
    x += (out_x / r_len) * disp
    y += (out_y / r_len) * disp
    z += (out_z / r_len) * disp

    pts = np.stack([x, y, z], axis=1)
    return three_to_blender_np(pts), sulc_height


def sculpt_cerebellar_lobe(verts_np, side):
    """
    Sculpt plump ovoid cerebellar hemisphere with organic primary/horizontal lobular fissures
    and varying folia curvature matching neural-brain-target.png.
    """
    sx, sy, sz = verts_np[:, 0], verts_np[:, 1], verts_np[:, 2]
    asym = 0.35 if side > 0 else -0.28

    x = sx * 0.35 + side * 0.25
    y = sy * 0.24 - 0.39
    z = sz * 0.39 - 0.51
    y -= sz * 0.08

    dorsal = smoothstep(0.10, 0.95, sy)
    y -= 0.05 * dorsal

    medial = -sx if side > 0 else sx
    x *= 1.0 - 0.18 * smoothstep(0.15, 0.92, medial)
    hilum = smoothstep(0.25, 0.95, sz) * smoothstep(0.40, 0.95, medial)
    z -= 0.08 * hilum

    # Organic lobular divisions (primary & horizontal cerebellar fissures)
    primary_fissure = np.exp(-(((sy - 0.32) - sz * 0.18 + 0.05 * np.sin(sx * 4.2 + asym)) / 0.11) ** 2)
    horiz_fissure = np.exp(-(((sy + 0.14) - sz * 0.12 - 0.04 * np.cos(sx * 5.0)) / 0.10) ** 2)
    lobular_cleft = clamp(primary_fissure * 0.90 + horiz_fissure * 0.80, 0.0, 1.0)

    # Varying arched folia curvature & multi-harmonic modulation (reduces mechanical parallelism)
    folia_warp = 0.085 * np.sin(sx * 4.4 + sz * 3.1 + asym) + 0.045 * np.cos(sy * 6.8 - sx * 5.2)
    folia_coord = sy * 1.0 - sz * 0.20 + folia_warp
    folia_base = 0.5 + 0.5 * np.cos(folia_coord * math.pi * 15.5)
    folia_sub = 0.5 + 0.5 * np.cos((folia_coord * 1.38 + 0.12 * np.sin(sz * 6.0)) * math.pi * 19.0)
    folia = clamp(0.68 * folia_base + 0.32 * folia_sub, 0.0, 1.0)
    folia_rib = clamp((folia ** 0.62) * (1.0 - lobular_cleft * 0.72), 0.0, 1.0)

    notch = -0.0105 * (1.0 - folia_rib) + 0.003 * folia_rib
    x += sx * notch
    y += sy * notch * 0.8
    z += sz * notch

    pts = np.stack([x, y, z], axis=1)
    return three_to_blender_np(pts), folia_rib


def build_brainstem_mesh():
    """
    Build sculpted anatomical Brainstem featuring:
    - Midbrain cerebral peduncles entering thalamic core
    - Prominent anterior ventral Pons belly (with pontine contour & ponto-medullary sulcus)
    - Subtly S-curved tapered Medulla Oblongata with pyramidal tract flutes
    """
    rings = 72
    segs = 48
    verts = []
    faces = []

    for j in range(rings + 1):
        t = j / rings  # 0 = tapered medulla tip, 1 = upper midbrain crura
        y = -1.04 + t * 1.00
        # Subtle anatomical S-curvature along sagittal plane
        z_curve = 0.032 * math.sin(t * math.pi * 1.35 - 0.35)
        z_center = -0.32 + t * 0.25 + z_curve

        tip_chamfer = 0.86 + 0.14 * math.sin(min(1.0, t / 0.06) * (math.pi * 0.5))
        # Prominent Pons belly shifted cleanly to t=0.55 so it reads distinctly below temporal border
        pons = math.exp(-((t - 0.55) / 0.135) ** 2)
        ponto_medullary = math.exp(-((t - 0.38) / 0.055) ** 2) * 0.022
        medulla = math.exp(-((t - 0.26) / 0.14) ** 2) * 0.026
        top_flare = smoothstep(0.76, 1.0, t) * 0.092
        r_base = max(0.03, (0.062 + t * 0.064 + medulla + pons * 0.088 + top_flare - ponto_medullary) * tip_chamfer)

        z_pons_bulge = pons * 0.142
        x_scale = 1.08 + pons * 0.18 + smoothstep(0.76, 1.0, t) * 0.30

        for i in range(segs):
            ang = (i / segs) * math.pi * 2.0
            ca = math.cos(ang)
            sa = math.sin(ang)

            anterior_w = max(0.0, sa)
            median_groove = math.exp(-(ca / 0.18) ** 2) * (0.011 + pons * 0.015) * smoothstep(0.06, 0.88, t)
            pyramids = (math.sin(ca * math.pi * 4.0) ** 2) * 0.007 * smoothstep(0.05, 0.85, t) * (1.0 - pons * 0.45)
            pontine_fibers = 0.004 * math.sin(t * math.pi * 30.0) * pons * anterior_w
            r_local = max(0.006, r_base - median_groove + pyramids + pontine_fibers)

            vx = ca * r_local * x_scale
            vz = z_center + sa * r_local + z_pons_bulge * (anterior_w ** 1.12)
            vy = y
            verts.append([vx, -vz, vy])

    bot_center_idx = len(verts)
    verts.append([0.0, -(-0.32 + 0.032 * math.sin(-0.35)), -1.04])
    top_center_idx = len(verts)
    verts.append([0.0, -(-0.07), -0.04])

    for j in range(rings):
        for i in range(segs):
            inext = (i + 1) % segs
            a = j * segs + i
            b = j * segs + inext
            c = (j + 1) * segs + inext
            d = (j + 1) * segs + i
            faces.append([a, b, c, d])

    for i in range(segs):
        inext = (i + 1) % segs
        faces.append([bot_center_idx, inext, i])
        t_off = rings * segs
        faces.append([top_center_idx, t_off + i, t_off + inext])

    mesh = bpy.data.meshes.new("BrainstemMesh")
    mesh.from_pydata(verts, [], faces)
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    return mesh


def create_mesh_object(name, verts_bl, faces, parent_empty, sulc_values=None, subdiv_levels=1):
    mesh = bpy.data.meshes.new(f"{name}Mesh")
    mesh.from_pydata(verts_bl.tolist(), [], faces.tolist())
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()

    if sulc_values is not None:
        attr = mesh.attributes.new(name="CorticalSulc", type="FLOAT", domain="POINT")
        attr.data.foreach_set("value", sulc_values.astype(np.float32).tolist())

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent_empty

    if subdiv_levels > 0:
        sub = obj.modifiers.new(name="AnatomicalSubdiv", type="SUBSURF")
        sub.levels = subdiv_levels
        sub.render_levels = subdiv_levels
        sub.boundary_smooth = "PRESERVE_CORNERS"

        smooth = obj.modifiers.new(name="OrganicPolish", type="SMOOTH")
        smooth.factor = 0.35
        smooth.iterations = 2

    return obj


def build_anatomical_brain():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    brain_root = bpy.data.objects.new("DATRONIX_AnatomicalBrain", None)
    bpy.context.collection.objects.link(brain_root)

    # Order 6 geodesic = 40,962 verts/hemi -> Regional Activation-Inhibition labyrinth -> Subsurf 1 -> ~163,842 quads/hemi
    hemi_verts, hemi_faces, hemi_nbr, hemi_deg = build_icosphere_np(6)
    cereb_verts, cereb_faces, _, _ = build_icosphere_np(5)

    left_bl, left_sulc = sculpt_cerebral_hemisphere(hemi_verts, hemi_nbr, hemi_deg, side=-1)
    right_bl, right_sulc = sculpt_cerebral_hemisphere(hemi_verts, hemi_nbr, hemi_deg, side=1)
    cereb_l_bl, cereb_l_sulc = sculpt_cerebellar_lobe(cereb_verts, side=-1)
    cereb_r_bl, cereb_r_sulc = sculpt_cerebellar_lobe(cereb_verts, side=1)

    create_mesh_object("CerebralHemisphere_Left", left_bl, hemi_faces, brain_root, left_sulc, subdiv_levels=1)
    create_mesh_object("CerebralHemisphere_Right", right_bl, hemi_faces, brain_root, right_sulc, subdiv_levels=1)
    create_mesh_object("Cerebellum_Left", cereb_l_bl, cereb_faces, brain_root, cereb_l_sulc, subdiv_levels=1)
    create_mesh_object("Cerebellum_Right", cereb_r_bl, cereb_faces, brain_root, cereb_r_sulc, subdiv_levels=1)

    stem_mesh = build_brainstem_mesh()
    stem_obj = bpy.data.objects.new("Brainstem_Pons_Medulla", stem_mesh)
    bpy.context.collection.objects.link(stem_obj)
    stem_obj.parent = brain_root
    sub_stem = stem_obj.modifiers.new("StemSubdiv", type="SUBSURF")
    sub_stem.levels = 1
    sub_stem.render_levels = 1

    bpy.context.view_layer.update()

    # Center bounding box cleanly in Z/Y and apply evaluated vertex stats
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_verts = 0
    total_polys = 0
    min_pt = np.array([1e9, 1e9, 1e9])
    max_pt = np.array([-1e9, -1e9, -1e9])

    for obj in brain_root.children:
        ev = obj.evaluated_get(depsgraph)
        me = ev.to_mesh()
        total_verts += len(me.vertices)
        total_polys += len(me.polygons)
        coords = np.empty(len(me.vertices) * 3, dtype=np.float64)
        me.vertices.foreach_get("co", coords)
        pts = coords.reshape(-1, 3)
        min_pt = np.minimum(min_pt, pts.min(axis=0))
        max_pt = np.maximum(max_pt, pts.max(axis=0))
        ev.to_mesh_clear()

    center_bl = (min_pt + max_pt) * 0.5
    extent = max_pt - min_pt
    stats = {
        "evaluatedVertices": int(total_verts),
        "evaluatedPolygons": int(total_polys),
        "boundingBoxBlender": {
            "width_X": round(float(extent[0]), 4),
            "length_AP_Y": round(float(extent[1]), 4),
            "height_Z": round(float(extent[2]), 4),
        },
        "parts": [obj.name for obj in brain_root.children],
    }
    print("GATE_R1_ANATOMICAL_STATS", json.dumps(stats), flush=True)
    return scene, brain_root, center_bl, stats


def render_gate_r1_clay_suite(out_dir_str):
    out_dir = Path(out_dir_str)
    out_dir.mkdir(parents=True, exist_ok=True)
    scene, brain_root, center_bl, stats = build_anatomical_brain()

    # Use Blender Workbench with STUDIO lighting + BOTH cavity curvature for razor-crisp anatomical review
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "Default"
    scene.display.shading.color_type = "SINGLE"
    scene.display.shading.single_color = (0.74, 0.67, 0.60)
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.cavity_ridge_factor = 0.65
    scene.display.shading.cavity_valley_factor = 0.95
    scene.display.shading.curvature_ridge_factor = 0.45
    scene.display.shading.curvature_valley_factor = 0.75
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.world = bpy.data.worlds.new("ClayWorld")

    cam_data = bpy.data.cameras.new("ClayCam")
    cam_data.lens = 52.0  # Portrait telephoto lens matching neural-brain-target.png compression
    cam_obj = bpy.data.objects.new("ClayCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    cx, cy, cz = float(center_bl[0]), float(center_bl[1]), float(center_bl[2])

    # Three.js coords -> three_to_blender_vec: +Z is frontal, +X is right lateral
    views = [
        ("01-r1-frontal-clay.png", three_to_blender_vec([0.0, 0.02, 5.2]), Vector((cx, cy, cz)), 52.0),
        # +X camera looks at left-facing lateral aspect: frontal (+Z) on LEFT, occipital/cerebellum (-Z) on RIGHT
        ("02-r1-lateral-clay.png", three_to_blender_vec([5.4, -0.05, 0.0]), Vector((cx, cy, cz)), 52.0),
        # Reference-matched ~22-deg three-quarter lateral perspective (frontal left + slightly turned forward)
        ("03-r1-three-quarter-clay.png", three_to_blender_vec([4.95, 0.42, 2.05]), Vector((cx, cy + 0.04, cz - 0.04)), 52.0),
        ("04-r1-rear-clay.png", three_to_blender_vec([0.0, 0.04, -5.2]), Vector((cx, cy, cz)), 52.0),
        # Close-up of dorsolateral frontal-parietal-temporal cortical folds & Sylvian fissure
        ("05-r1-cortical-folds-closeup.png", three_to_blender_vec([3.15, 0.35, 1.35]), Vector((cx + 0.25, -0.18, cz + 0.14)), 68.0),
        # Close-up of cerebellum folia + occipital tentorium + tapered brainstem (pons & medulla)
        ("06-r1-cerebellum-brainstem-closeup.png", three_to_blender_vec([2.85, -0.52, 0.72]), Vector((cx + 0.10, 0.34, cz - 0.48)), 68.0),
    ]

    for fname, cam_pos, target, lens in views:
        cam_data.lens = lens
        cam_obj.location = cam_pos
        direction = target - cam_pos
        cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(out_dir / fname)
        bpy.ops.render.render(write_still=True)

    # Save master high-res anatomical clay scene (.blend) inside gitignored .renders/ for Gate R2 look-dev reuse
    renders_dir = Path(__file__).resolve().parent / ".renders"
    renders_dir.mkdir(parents=True, exist_ok=True)
    blend_path = renders_dir / "anatomical_brain_r1.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    stats_path = Path(__file__).resolve().parent / "anatomical_brain_r1_stats.json"
    stats_path.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print("GATE_R1_CLAY_RENDERS_DONE", str(out_dir), flush=True)


def render_refined_r2_clay(out_file_str):
    out_file = Path(out_file_str)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    scene, brain_root, center_bl, stats = build_anatomical_brain()

    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "Default"
    scene.display.shading.color_type = "SINGLE"
    scene.display.shading.single_color = (0.74, 0.67, 0.60)
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.cavity_ridge_factor = 0.65
    scene.display.shading.cavity_valley_factor = 0.95
    scene.display.shading.curvature_ridge_factor = 0.45
    scene.display.shading.curvature_valley_factor = 0.75
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.world = bpy.data.worlds.new("ClayWorld")

    cam_data = bpy.data.cameras.new("ClayCam")
    cam_data.lens = 54.0
    cam_obj = bpy.data.objects.new("ClayCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    cx, cy, cz = float(center_bl[0]), float(center_bl[1]), float(center_bl[2])
    cam_pos = three_to_blender_vec([4.95, 0.42, 2.05])
    target = Vector((cx, cy + 0.04, cz - 0.04))
    cam_obj.location = cam_pos
    cam_obj.rotation_euler = (target - cam_pos).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(out_file)
    bpy.ops.render.render(write_still=True)

    renders_dir = Path(__file__).resolve().parent / ".renders"
    renders_dir.mkdir(parents=True, exist_ok=True)
    blend_path = renders_dir / "anatomical_brain_r2.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    stats_path = Path(__file__).resolve().parent / "anatomical_brain_r1_stats.json"
    stats_path.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print("GATE_R2_REFINED_CLAY_DONE", str(out_file), flush=True)


if __name__ == "__main__":
    if "--render-r2-clay" in sys.argv:
        idx = sys.argv.index("--render-r2-clay")
        target_file = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else r"d:\Datronix-27\reviews\reference-driven-brain\gate-r2\01-refined-anatomy-clay.png"
        render_refined_r2_clay(target_file)
    elif "--render-r1" in sys.argv:
        idx = sys.argv.index("--render-r1")
        target_dir = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else r"d:\Datronix-27\reviews\reference-driven-brain"
        render_gate_r1_clay_suite(target_dir)
    else:
        build_anatomical_brain()
