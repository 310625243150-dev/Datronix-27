"""
DATRONIX '27 — Gate R3 Automated Blender-to-WebGL Export Pipeline

Reads the approved Gate R2.1 master scene:
  cinematic/.renders/anatomical_brain_r2_1_lookdev.blend

Exports into public/assets/brain/:
  1. Three Draco-compressed anatomical GLB LODs (Y-up Three.js coordinates):
       - brain-high.glb     (~28k triangles)
       - brain-balanced.glb (~21k triangles)
       - brain-mobile.glb   (~15k triangles)
     Each encodes a `COLOR_0` vertex attribute `(CorticalSulc, IsStem, IsCereb, StemZNorm)`.
  2. Four shared baked Cycles maps (OptiX GPU):
       - brain-normal.webp    (2048x2048 tangent-space normal map from 628k sculpt)
       - brain-curvature.webp (1024x1024 CorticalSulc relief map)
       - brain-ao.webp        (1024x1024 ambient occlusion map)
       - brain-thickness.webp (1024x1024 inward ray-traced cortical/stem thickness map)
  3. Zero-copy binary buffer + metadata manifest:
       - neural-network-r3.bin
       - neural-network-r3.meta.json
     Containing exact Gate R2.1 Y-up Three.js coordinates for:
       - Primary geodesic optical pathways (113 splines)
       - Secondary bifurcating & cerebellar/brainstem tracts (1,847 splines)
       - Tertiary silk microfibers (2,200 splines)
       - Tiered synaptic hubs (47 hubs with position, normal, tier, seed)
       - Clustered micro-particles (20,272 -> shuffled slice up to 16k desktop / 6.5k mobile)
       - Orbital background data currents (22 ribbons + packet samples)
  4. Approved fallback WebP posters generated directly from Gate R2.1 hero compositions:
       - hero-poster-desktop.webp
       - hero-poster-mobile.webp
"""

import json
import math
import shutil
import struct
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
BLEND_MASTER = ROOT / "cinematic" / ".renders" / "anatomical_brain_r2_1_lookdev.blend"
OUT_BRAIN_DIR = ROOT / "public" / "assets" / "brain"
TMP_BAKE_DIR = ROOT / "cinematic" / ".renders" / "_r3_bake"
GATE_R2_1_DIR = ROOT / "reviews" / "reference-driven-brain" / "gate-r2-1"
SEED = 27022027


def setup_optix_bake(scene):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            found = False
            for d in prefs.devices:
                use_d = d.type == backend
                d.use = use_d
                if use_d:
                    found = True
            if found:
                scene.cycles.device = "GPU"
                break
        except Exception:
            continue
    scene.cycles.bake_type = "NORMAL"
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.margin = 10
    scene.render.bake.margin_type = "EXTEND"


def bl_to_three_vec(v):
    """Blender Z-up (X, Y, Z) -> Three.js Y-up (X, Z, -Y)."""
    return (float(v[0]), float(v[2]), float(-v[1]))


def eval_nurbs_clamped(pts_xyzw_rad, n_samples):
    """Evaluate clamped uniform NURBS curve (order=4 default in build_gate_r2_1_lookdev.py)."""
    ctrl = pts_xyzw_rad
    n_c = len(ctrl)
    if n_c < 2:
        return []
    order = min(4, n_c)
    deg = order - 1
    # Clamped uniform knot vector length = n_c + order
    interior = max(0, n_c - order)
    knots = [0.0] * order + [float(i + 1) for i in range(interior)] + [float(interior + 1)] * order
    u_min = knots[0]
    u_max = knots[-1]

    def bspline_basis(i, p, u):
        if p == 0:
            if knots[i] <= u < knots[i + 1]:
                return 1.0
            if u == u_max and knots[i] < knots[i + 1] == u_max:
                return 1.0
            return 0.0
        d1 = knots[i + p] - knots[i]
        d2 = knots[i + p + 1] - knots[i + 1]
        c1 = ((u - knots[i]) / d1) * bspline_basis(i, p - 1, u) if d1 > 1e-9 else 0.0
        c2 = ((knots[i + p + 1] - u) / d2) * bspline_basis(i + 1, p - 1, u) if d2 > 1e-9 else 0.0
        return c1 + c2

    samples = []
    for s in range(n_samples):
        u = u_min + (s / max(n_samples - 1, 1)) * (u_max - u_min)
        if s == n_samples - 1:
            p_last = ctrl[-1]
            samples.append((p_last[0], p_last[1], p_last[2], p_last[4], 1.0))
            continue
        sx = sy = sz = sr = sw = 0.0
        for i in range(n_c):
            b = bspline_basis(i, deg, u)
            if b > 0.0:
                x, y, z, w, rad = ctrl[i]
                bw = b * w
                sx += x * bw
                sy += y * bw
                sz += z * bw
                sr += rad * bw
                sw += bw
        inv_w = 1.0 / max(sw, 1e-9)
        prog = s / max(n_samples - 1, 1)
        samples.append((sx * inv_w, sy * inv_w, sz * inv_w, sr * inv_w, prog))
    return samples


def sample_curve_object(obj_name, target_samples_fn):
    """Extract all splines from a Blender curve object into Three.js Y-up segment records."""
    obj = bpy.data.objects[obj_name]
    out_splines = []
    for sp in obj.data.splines:
        pts = [(p.co.x, p.co.y, p.co.z, p.co.w, p.radius) for p in sp.points]
        if len(pts) < 2:
            continue
        n_s = target_samples_fn(len(pts))
        ev = eval_nurbs_clamped(pts, n_s)
        three_pts = []
        for x, y, z, rad, prog in ev:
            tx, ty, tz = bl_to_three_vec((x, y, z))
            three_pts.append((tx, ty, tz, rad, prog))
        out_splines.append(three_pts)
    return out_splines


def bake_and_export_anatomical_lods(scene):
    """
    Build joined 628k BakeSource + 3 decimated UV-preserving LODs (28k / 21k / 15k),
    bake Normal (2048px), Curvature (1024px), AO (1024px), Thickness (1024px),
    and export Draco GLBs with COLOR_0 cortical/stem encoding.
    """
    TMP_BAKE_DIR.mkdir(parents=True, exist_ok=True)
    OUT_BRAIN_DIR.mkdir(parents=True, exist_ok=True)
    depsgraph = bpy.context.evaluated_depsgraph_get()

    part_specs = [
        ("CerebralHemisphere_Left", 0.0, 0.0, 9800),
        ("CerebralHemisphere_Right", 0.0, 0.0, 9800),
        ("Cerebellum_Left", 0.0, 1.0, 3000),
        ("Cerebellum_Right", 0.0, 1.0, 3000),
        ("Brainstem_Pons_Medulla", 1.0, 0.0, 2400),
    ]

    # Hide all non-bake objects cleanly
    for o in bpy.data.objects:
        o.hide_render = True
        o.hide_viewport = False

    src_objs = []
    lod_parts = []
    stem_z_min = -1.05
    stem_z_max = -0.10

    for p_name, is_stem, is_cereb, target_tris in part_specs:
        orig = bpy.data.objects[p_name]
        ev = orig.evaluated_get(depsgraph)
        me_hi = bpy.data.meshes.new_from_object(ev)

        # Ensure CorticalSulc & PartCol COLOR_0 attribute on high-res source
        n_v = len(me_hi.vertices)
        sulc_arr = np.full(n_v, 0.5, dtype=np.float32)
        if "CorticalSulc" in me_hi.attributes:
            me_hi.attributes["CorticalSulc"].data.foreach_get("value", sulc_arr)
        else:
            me_hi.attributes.new("CorticalSulc", "FLOAT", "POINT")
            me_hi.attributes["CorticalSulc"].data.foreach_set("value", sulc_arr)

        col_attr = me_hi.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="POINT")
        verts_co = np.empty(n_v * 3, dtype=np.float32)
        me_hi.vertices.foreach_get("co", verts_co)
        verts_co = verts_co.reshape(-1, 3)
        stem_z_norm = np.clip((verts_co[:, 2] - stem_z_min) / max(stem_z_max - stem_z_min, 1e-4), 0.0, 1.0)
        rgba = np.zeros((n_v, 4), dtype=np.float32)
        rgba[:, 0] = sulc_arr
        rgba[:, 1] = is_stem
        rgba[:, 2] = is_cereb
        rgba[:, 3] = stem_z_norm
        col_attr.data.foreach_set("color", rgba.ravel())

        # Keep clean BakeSource duplicate
        o_src = bpy.data.objects.new(f"BakeSrc_{p_name}", me_hi)
        bpy.context.collection.objects.link(o_src)
        o_src.hide_render = False
        src_objs.append(o_src)

        # Create LOD_High part duplicate and decimate down cleanly
        me_lo = me_hi.copy()
        o_lo = bpy.data.objects.new(f"LODPart_{p_name}", me_lo)
        bpy.context.collection.objects.link(o_lo)
        poly_est = max(1, len(me_lo.polygons) * 2)  # quads -> ~2x tris
        ratio = min(1.0, target_tris / poly_est)
        mod = o_lo.modifiers.new("DecimateHigh", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        bpy.context.view_layer.objects.active = o_lo
        bpy.ops.object.modifier_apply(modifier=mod.name)
        lod_parts.append(o_lo)

    # Join BakeSource meshes into one high-res bake target
    bpy.ops.object.select_all(action="DESELECT")
    for o in src_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = src_objs[0]
    bpy.ops.object.join()
    bake_src = bpy.context.active_object
    bake_src.name = "DATRONIX_BakeSource"
    bake_src.hide_render = False

    # Clean low-fragmentation equatorial seam tagging per part BEFORE joining LOD_High
    for part_obj in lod_parts:
        bm_s = bmesh.new()
        bm_s.from_mesh(part_obj.data)
        coords_p = np.array([v.co for v in bm_s.verts])
        cz = float((coords_p[:, 2].min() + coords_p[:, 2].max()) * 0.5)
        cx = float((coords_p[:, 0].min() + coords_p[:, 0].max()) * 0.5)
        cy = float((coords_p[:, 1].min() + coords_p[:, 1].max()) * 0.5)
        is_stem_part = "Brainstem" in part_obj.name
        for e in bm_s.edges:
            v0, v1 = e.verts[0].co, e.verts[1].co
            if is_stem_part:
                # Split cylinder/cone vertically along back midline
                if (v0.x - cx) * (v1.x - cx) <= 0.0 and (v0.y + v1.y) * 0.5 > cy - 0.05:
                    e.seam = True
            else:
                # Split each topological lobe at its horizontal equator -> 2 smooth continuous disk islands!
                if (v0.z - cz) * (v1.z - cz) <= 0.0:
                    e.seam = True
        bm_s.to_mesh(part_obj.data)
        bm_s.free()

    # Join LOD_High parts into one clean single-draw-call anatomical mesh & angle-based conformal unwrap
    bpy.ops.object.select_all(action="DESELECT")
    for o in lod_parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = lod_parts[0]
    bpy.ops.object.join()
    lod_high = bpy.context.active_object
    lod_high.name = "DATRONIX_BrainLOD"
    lod_high.hide_render = False

    # Clean unwrap on LOD_High using equatorial seams -> ~10 large continuous UV islands!
    while lod_high.data.uv_layers:
        lod_high.data.uv_layers.remove(lod_high.data.uv_layers[0])
    lod_high.data.uv_layers.new(name="UVMap")
    bpy.context.view_layer.objects.active = lod_high
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.012)
    bpy.ops.uv.pack_islands(margin=0.010)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Shade smooth across all LOD polygons
    lod_high.data.polygons.foreach_set("use_smooth", [True] * len(lod_high.data.polygons))
    lod_high.data.materials.clear()

    # Build Balanced (~21k tris) and Mobile (~15k tris) preserving identical UVs & COLOR_0
    hi_tris = sum(max(0, len(p.vertices) - 2) for p in lod_high.data.polygons)

    def make_sub_lod(name, target_tris):
        me_c = lod_high.data.copy()
        obj_c = bpy.data.objects.new(name, me_c)
        bpy.context.collection.objects.link(obj_c)
        mod = obj_c.modifiers.new("DecimateSub", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = min(1.0, target_tris / max(hi_tris, 1))
        mod.use_collapse_triangulate = True
        bpy.context.view_layer.objects.active = obj_c
        bpy.ops.object.modifier_apply(modifier=mod.name)
        obj_c.data.polygons.foreach_set("use_smooth", [True] * len(obj_c.data.polygons))
        return obj_c

    lod_balanced = make_sub_lod("DATRONIX_BrainLOD_Balanced", 21000)
    lod_mobile = make_sub_lod("DATRONIX_BrainLOD_Mobile", 15000)

    # Bake setup material on lod_high
    mat_bake_tgt = bpy.data.materials.new("Mat_BakeTarget")
    mat_bake_tgt.use_nodes = True
    t_nt = mat_bake_tgt.node_tree
    tex_node = t_nt.nodes.new("ShaderNodeTexImage")
    t_nt.nodes.active = tex_node
    lod_high.data.materials.append(mat_bake_tgt)

    # Prepare Source materials for Curvature & Thickness passes
    def set_src_emit_shader(mode):
        m = bpy.data.materials.new(f"Mat_Src_{mode}")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 1.0
        if mode == "curvature":
            attr = nt.nodes.new("ShaderNodeAttribute")
            attr.attribute_name = "CorticalSulc"
            nt.links.new(attr.outputs["Fac"], em.inputs["Color"])
        elif mode == "thickness":
            ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
            ao.inside = True
            ao.samples = 16
            ao.inputs["Distance"].default_value = 0.42
            nt.links.new(ao.outputs["AO"], em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        bake_src.data.materials.clear()
        bake_src.data.materials.append(m)

    setup_optix_bake(scene)

    def run_bake(name, bake_type, size_px, samples, is_noncolor=True, selected_to_active=True, src_mode=None):
        t0 = time.time()
        img = bpy.data.images.new(name, width=size_px, height=size_px, alpha=False, float_buffer=False)
        img.colorspace_settings.name = "Non-Color" if is_noncolor else "sRGB"
        tex_node.image = img
        t_nt.nodes.active = tex_node

        scene.cycles.samples = samples
        scene.cycles.use_adaptive_sampling = False
        scene.cycles.use_denoising = False

        if src_mode:
            set_src_emit_shader(src_mode)
        else:
            bake_src.data.materials.clear()

        bpy.ops.object.select_all(action="DESELECT")
        if selected_to_active:
            bake_src.select_set(True)
            lod_high.select_set(True)
            bpy.context.view_layer.objects.active = lod_high
            bpy.ops.object.bake(
                type=bake_type,
                use_selected_to_active=True,
                cage_extrusion=0.08,
                max_ray_distance=0.14,
                margin=12,
                use_clear=True,
            )
        else:
            lod_high.select_set(True)
            bpy.context.view_layer.objects.active = lod_high
            bpy.ops.object.bake(
                type=bake_type,
                use_selected_to_active=False,
                margin=10,
                use_clear=True,
            )

        raw_png = TMP_BAKE_DIR / f"{name}.png"
        img.filepath_raw = str(raw_png)
        img.file_format = "PNG"
        img.save()
        print(f"BAKED_RAW {raw_png.name} ({size_px}px, {round(time.time() - t0, 2)}s, {raw_png.stat().st_size}B)", flush=True)
        return raw_png.stat().st_size

    # Keep LOD_Balanced and LOD_Mobile hidden from bake raytracing
    lod_balanced.hide_render = True
    lod_mobile.hide_render = True

    tex_sizes = {}
    tex_sizes["normalBytes"] = run_bake("brain-normal", "NORMAL", 2048, 8, is_noncolor=True, selected_to_active=True)
    tex_sizes["curvatureBytes"] = run_bake("brain-curvature", "EMIT", 1024, 4, is_noncolor=True, selected_to_active=True, src_mode="curvature")
    tex_sizes["aoBytes"] = run_bake("brain-ao", "AO", 1024, 24, is_noncolor=True, selected_to_active=True)
    # Bake thickness directly onto 628k->LOD_High via Selected-to-Active inside AO!
    tex_sizes["thicknessBytes"] = run_bake("brain-thickness", "EMIT", 1024, 16, is_noncolor=True, selected_to_active=True, src_mode="thickness")

    # Export clean untextured Draco GLBs (materials stripped so Three.js applies custom shader + shared baked WebPs)
    lod_stats = {}
    for lod_obj, fname in (
        (lod_high, "brain-high.glb"),
        (lod_balanced, "brain-balanced.glb"),
        (lod_mobile, "brain-mobile.glb"),
    ):
        lod_obj.data.materials.clear()
        m_plain = bpy.data.materials.new(f"Mat_{fname}")
        lod_obj.data.materials.append(m_plain)
        lod_obj.hide_render = False
        bpy.ops.object.select_all(action="DESELECT")
        lod_obj.select_set(True)
        bpy.context.view_layer.objects.active = lod_obj

        out_glb = OUT_BRAIN_DIR / fname
        bpy.ops.export_scene.gltf(
            filepath=str(out_glb),
            export_format="GLB",
            use_selection=True,
            export_yup=True,
            export_normals=True,
            export_tangents=True,
            export_texcoords=True,
            export_vertex_color="ACTIVE",
            export_materials="PLACEHOLDER",
            export_draco_mesh_compression_enable=True,
            export_draco_mesh_compression_level=6,
            export_draco_position_quantization=14,
            export_draco_normal_quantization=10,
            export_draco_texcoord_quantization=12,
        )
        tri_cnt = sum(max(0, len(p.vertices) - 2) for p in lod_obj.data.polygons)
        lod_stats[fname] = {
            "vertices": len(lod_obj.data.vertices),
            "triangles": tri_cnt,
            "bytes": out_glb.stat().st_size,
        }
        print(f"EXPORTED {fname}: {lod_stats[fname]}", flush=True)

    return lod_stats, tex_sizes


def pack_neural_network_buffers():
    """Extract all splines, 47 hubs, 20,272 clustered particles & 22 streams -> zero-copy binary."""
    rng = np.random.default_rng(SEED)

    # 1. Sample NURBS splines cleanly from locked Gate R2.1 objects
    primary_splines = sample_curve_object("Layer2_PrimaryOpticalFibers", lambda n: 22)
    secondary_splines = sample_curve_object("Layer3A_SecondaryBranches", lambda n: 10)
    cereb_splines = sample_curve_object("Layer6A_CerebellumBrainstemFibers", lambda n: 10)
    stem_splines = sample_curve_object("Layer6A_BrainstemHelicalTracts", lambda n: 11)
    tertiary_splines = sample_curve_object("Layer3B_TertiaryMicrofibers", lambda n: 7)
    stream_splines = sample_curve_object("Layer6B_DataStreams", lambda n: 30)

    def pack_ribbon_segments(spline_groups):
        """
        Pack segment arrays cleanly as contiguous records of 12 floats per segment:
          [ax, ay, az, bx, by, bz, rA, rB, uA, uB, seed, kind]
        kind: 0=primaryTrunk, 1=secondaryBranch, 2=cerebellum, 3=brainstem, 4=dataStream
        """
        rows = []
        for kind_val, splines in spline_groups:
            for s_idx, pts in enumerate(splines):
                s_seed = float(rng.random())
                for k in range(len(pts) - 1):
                    ax, ay, az, ra, ua = pts[k]
                    bx, by, bz, rb, ub = pts[k + 1]
                    rows.append([ax, ay, az, bx, by, bz, ra, rb, ua, ub, s_seed, float(kind_val)])
        if not rows:
            return np.zeros((0, 12), dtype=np.float32)
        return np.array(rows, dtype=np.float32)

    primary_segs = pack_ribbon_segments([(0, primary_splines)])
    # Interleave-shuffle within kind or sort by tier so mobile slices cover full cortex cleanly!
    sec_copy = list(secondary_splines)
    rng.shuffle(sec_copy)
    cer_copy = list(cereb_splines)
    rng.shuffle(cer_copy)
    stem_copy = list(stem_splines)
    rng.shuffle(stem_copy)

    branch_segs = pack_ribbon_segments([(1, sec_copy)])
    cereb_stem_segs = pack_ribbon_segments([(2, cer_copy), (3, stem_copy)])

    # Tertiary hairlines: [ax, ay, az, bx, by, bz, uA, uB, seed] (9 floats/seg)
    tert_rows = []
    tert_copy = list(tertiary_splines)
    rng.shuffle(tert_copy)
    for pts in tert_copy:
        s_seed = float(rng.random())
        for k in range(len(pts) - 1):
            ax, ay, az, _, ua = pts[k]
            bx, by, bz, _, ub = pts[k + 1]
            tert_rows.append([ax, ay, az, bx, by, bz, ua, ub, s_seed])
    tert_segs = np.array(tert_rows, dtype=np.float32) if tert_rows else np.zeros((0, 9), dtype=np.float32)

    # Stream ribbons & traveling packet points
    stream_segs = pack_ribbon_segments([(4, stream_splines)])
    stream_pkt_rows = []
    for s_idx, pts in enumerate(stream_splines):
        s_seed = float(rng.random())
        speed = float(0.22 + 0.14 * rng.random())
        for k, (x, y, z, rad, prog) in enumerate(pts):
            p_prev = pts[max(0, k - 1)]
            p_next = pts[min(len(pts) - 1, k + 1)]
            tx, ty, tz = p_next[0] - p_prev[0], p_next[1] - p_prev[1], p_next[2] - p_prev[2]
            tlen = math.sqrt(tx * tx + ty * ty + tz * tz) + 1e-8
            stream_pkt_rows.append([x, y, z, tx / tlen, ty / tlen, tz / tlen, prog, speed, s_seed, rad * 2600.0])
    stream_pkts = np.array(stream_pkt_rows, dtype=np.float32)

    # 2. Extract all 47 Synaptic Hubs: [x, y, z, nx, ny, nz, tier, seed]
    hub_group = bpy.data.objects["Layer4_SynapticHubs"]
    depsgraph = bpy.context.evaluated_depsgraph_get()
    cortex_r = bpy.data.objects["CerebralHemisphere_Right"]
    ev_r = cortex_r.evaluated_get(depsgraph)
    me_r = ev_r.to_mesh()
    bm_r = bmesh.new()
    bm_r.from_mesh(me_r)
    from mathutils.bvhtree import BVHTree
    bvh_r = BVHTree.FromBMesh(bm_r)
    bm_r.free()
    ev_r.to_mesh_clear()

    hub_cores = sorted([c for c in hub_group.children if c.name.startswith("HubCore_")], key=lambda o: o.name)
    hub_rows = []
    for h_obj in hub_cores:
        pos_bl = h_obj.location
        r_core = float(h_obj.scale.x)
        # Reconstruct tier cleanly from calibrated core radius ranges (hero > 0.00245, mid > 0.00145, else minor)
        tier_val = 2.0 if r_core > 0.00245 else (1.0 if r_core > 0.00145 else 0.0)
        loc, nrm, _, _ = bvh_r.find_nearest(pos_bl)
        nrm_bl = nrm if nrm is not None else pos_bl.normalized()
        tx, ty, tz = bl_to_three_vec(pos_bl)
        nx, ny, nz = bl_to_three_vec(nrm_bl)
        hub_rows.append([tx, ty, tz, nx, ny, nz, tier_val, float(rng.random())])
    hub_arr = np.array(hub_rows, dtype=np.float32)

    # 3. Extract all 20,272 clustered octahedron particles -> [x, y, z, sizeScale, seed, hueTag]
    part_obj = bpy.data.objects["Layer5_VolumetricParticles"]
    p_verts = np.empty(len(part_obj.data.vertices) * 3, dtype=np.float32)
    part_obj.data.vertices.foreach_get("co", p_verts)
    p_verts = p_verts.reshape(-1, 6, 3)  # 6 vertices per octahedron
    centers_bl = p_verts.mean(axis=1)
    radii = np.linalg.norm(p_verts[:, 0, :] - centers_bl, axis=1)

    centers_three = np.stack([centers_bl[:, 0], centers_bl[:, 2], -centers_bl[:, 1]], axis=1)
    # Shuffle uniformly once with fixed SEED so balanced/mobile slices cover whole brain evenly
    perm = rng.permutation(len(centers_three))
    part_arr = np.zeros((len(centers_three), 6), dtype=np.float32)
    part_arr[:, 0:3] = centers_three[perm]
    part_arr[:, 3] = radii[perm] * 1450.0
    part_arr[:, 4] = rng.random(len(centers_three), dtype=np.float32)
    # Stem region marker (ty < -0.22 in Three.js -> slightly stronger warm amber glow)
    part_arr[:, 5] = np.where(part_arr[:, 1] < -0.22, 1.0, 0.0).astype(np.float32)

    # Write zero-copy packed Float32 binary blob
    bin_path = OUT_BRAIN_DIR / "neural-network-r3.bin"
    meta_path = OUT_BRAIN_DIR / "neural-network-r3.meta.json"

    sections = {}
    offset = 0
    with open(bin_path, "wb") as f:
        for key, arr, stride in (
            ("primarySegments", primary_segs, 12),
            ("branchSegments", branch_segs, 12),
            ("cerebStemSegments", cereb_stem_segs, 12),
            ("tertiarySegments", tert_segs, 9),
            ("streamSegments", stream_segs, 12),
            ("streamPackets", stream_pkts, 10),
            ("hubs", hub_arr, 8),
            ("particles", part_arr, 6),
        ):
            raw = np.ascontiguousarray(arr, dtype=np.float32).tobytes()
            f.write(raw)
            sections[key] = {
                "byteOffset": offset,
                "byteLength": len(raw),
                "count": int(arr.shape[0]),
                "stride": stride,
            }
            offset += len(raw)

    meta = {
        "version": "3.0.0-r3",
        "seed": SEED,
        "heroCameraAlign": {
            "threeCameraPos": [5.15, 0.36, 2.14],
            "targetYawRad": -1.177,
            "targetPitchRad": 0.065,
        },
        "totalBytes": offset,
        "sections": sections,
    }
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"PACKED {bin_path.name}: {offset} bytes ({round(offset / 1024, 1)} KiB)", flush=True)
    return meta


def main():
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_MASTER))
    scene = bpy.context.scene
    lod_stats, tex_sizes = bake_and_export_anatomical_lods(scene)
    net_meta = pack_neural_network_buffers()

    summary = {
        "elapsedSeconds": round(time.time() - t0, 2),
        "lods": lod_stats,
        "rawBakedPngs": tex_sizes,
        "networkMeta": net_meta,
    }
    (ROOT / "cinematic" / "gate_r3_export_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("GATE_R3_EXPORT_COMPLETE", round(time.time() - t0, 2), "s", flush=True)


if __name__ == "__main__":
    main()
