"""
DATRONIX '27 — Blender Cycles Scene Builder
Builds the reproducible fibre-optic neural brain, flowing currents, crimson aura,
camera rig, and 5-act 7.5s animation curves directly from cinematic/scene-manifest.json.
"""

import json
import math
from pathlib import Path

import bpy
from mathutils import Euler, Vector

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = Path(__file__).resolve().parent / "scene-manifest.json"


def three_to_blender(vec3):
    x, y, z = vec3
    return Vector((x, -z, y))


def load_manifest():
    with open(MANIFEST_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def configure_cycles(scene, width, height, samples=64):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 8

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.25

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.1


def build_materials(manifest):
    pal = manifest["palette"]

    # 1. Invisible internal obsidian depth occluder (no visible biological membrane)
    occ_mat = bpy.data.materials.new("ObsidianOccluder")
    occ_mat.use_nodes = True
    nt = occ_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    holdout = nt.nodes.new("ShaderNodeBsdfPrincipled")
    holdout.inputs["Base Color"].default_value = (*pal["obsidianBlack"]["linearRgb"], 1.0)
    holdout.inputs["Roughness"].default_value = 1.0
    holdout.inputs["Specular IOR Level"].default_value = 0.0
    nt.links.new(holdout.outputs["BSDF"], out.inputs["Surface"])

    # 2. Primary glowing golden neural filament shader
    prim_mat = bpy.data.materials.new("PrimaryNeuralFilament")
    prim_mat.use_nodes = True
    nt = prim_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*pal["metallicGold"]["linearRgb"], 1.0)
    emit.inputs["Strength"].default_value = 4.2
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])

    # 3. Secondary fine golden filament shader
    sec_mat = bpy.data.materials.new("SecondaryNeuralFilament")
    sec_mat.use_nodes = True
    nt = sec_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*pal["metallicGold"]["linearRgb"], 1.0)
    emit.inputs["Strength"].default_value = 1.65
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])

    # 4. Champagne-gold synaptic hub shader
    hub_mat = bpy.data.materials.new("ChampagneSynapticHub")
    hub_mat.use_nodes = True
    nt = hub_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*pal["champagneGold"]["linearRgb"], 1.0)
    emit.inputs["Strength"].default_value = 8.5
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])

    return occ_mat, prim_mat, sec_mat, hub_mat


def build_curve_from_segments(name, flat_positions, bevel_radius, material, parent):
    curve_data = bpy.data.curves.new(name=name, type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = bevel_radius
    curve_data.bevel_resolution = 2

    seg_count = len(flat_positions) // 6
    for i in range(seg_count):
        base = i * 6
        p0 = three_to_blender(flat_positions[base : base + 3])
        p1 = three_to_blender(flat_positions[base + 3 : base + 6])
        spline = curve_data.splines.new("POLY")
        spline.points.add(1)
        spline.points[0].co = (p0.x, p0.y, p0.z, 1.0)
        spline.points[1].co = (p1.x, p1.y, p1.z, 1.0)

    obj = bpy.data.objects.new(name, curve_data)
    obj.data.materials.append(material)
    obj.parent = parent
    bpy.context.collection.objects.link(obj)
    return obj


def build_scene(target="desktop", samples=64):
    manifest = load_manifest()
    reset_scene()
    scene = bpy.context.scene

    comp = manifest["heroComposition"][target]
    width, height = comp["resolution"]
    configure_cycles(scene, width, height, samples=samples)

    # Obsidian World background
    world = bpy.data.worlds.new("DatronixObsidianWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*manifest["palette"]["obsidianBlack"]["linearRgb"], 1.0)
    bg.inputs["Strength"].default_value = 1.0

    with open(ROOT / manifest["brainAsset"]["sourceJson"], "r", encoding="utf-8") as fh:
        brain_data = json.load(fh)
    with open(ROOT / manifest["brainAsset"]["occlusionShellJson"], "r", encoding="utf-8") as fh:
        shell_data = json.load(fh)

    occ_mat, prim_mat, sec_mat, hub_mat = build_materials(manifest)

    # Brain root container matched to Three.js manifest transform
    brain_root = bpy.data.objects.new("NeuralBrainRoot", None)
    bpy.context.collection.objects.link(brain_root)
    brain_cfg = comp["brain"]
    brain_root.location = three_to_blender(brain_cfg["positionThree"])
    rx, ry, rz = brain_cfg["eulerRadThree"]
    # Convert Three.js Y-up Euler -> Blender Z-up
    brain_root.rotation_euler = Euler((rx, -rz, ry), "XYZ")
    brain_root.scale = (brain_cfg["scale"], brain_cfg["scale"], brain_cfg["scale"])

    # Internal invisible depth occluder mesh
    raw_pos = brain_data["positions"]
    verts = [
        three_to_blender(raw_pos[i * 3 : i * 3 + 3])
        for i in range(brain_data["vertexCount"])
    ]
    faces_flat = shell_data["faces"]
    faces = [
        (faces_flat[i], faces_flat[i + 1], faces_flat[i + 2])
        for i in range(0, len(faces_flat), 3)
    ]
    occ_mesh = bpy.data.meshes.new("CorticalOccluderMesh")
    occ_mesh.from_pydata(verts, [], faces)
    occ_obj = bpy.data.objects.new("CorticalOccluder", occ_mesh)
    occ_obj.data.materials.append(occ_mat)
    occ_obj.parent = brain_root
    bpy.context.collection.objects.link(occ_obj)

    # Luminous fibre-optic filaments
    build_curve_from_segments(
        "PrimaryNeuralFilaments",
        brain_data["primaryPositions"],
        0.0055,
        prim_mat,
        brain_root,
    )
    build_curve_from_segments(
        "SecondaryNeuralFilaments",
        brain_data["secondaryPositions"],
        0.0025,
        sec_mat,
        brain_root,
    )
    if brain_data.get("interiorLinePositions"):
        build_curve_from_segments(
            "InteriorOpticalTracts",
            brain_data["interiorLinePositions"],
            0.0032,
            sec_mat,
            brain_root,
        )

    # Synaptic hubs & sampled interior volumetric nodes via lightweight icosphere instances
    hub_mesh = bpy.data.meshes.new("SynapticHubMesh")
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.016)
    proto = bpy.context.active_object
    hub_mesh = proto.data
    bpy.data.objects.remove(proto, do_unlink=True)
    hub_mesh.materials.append(hub_mat)

    hub_pos = brain_data["hubPositions"]
    for i in range(brain_data["hubCount"]):
        loc = three_to_blender(hub_pos[i * 3 : i * 3 + 3])
        h_obj = bpy.data.objects.new(f"SynapticHub_{i:03d}", hub_mesh)
        h_obj.location = loc
        h_obj.parent = brain_root
        bpy.context.collection.objects.link(h_obj)

    interior_pos = brain_data.get("interiorParticlePos", [])
    if interior_pos:
        interior_mesh = bpy.data.meshes.new("VolumetricCoreNodeMesh")
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.009)
        iproto = bpy.context.active_object
        interior_mesh = iproto.data
        bpy.data.objects.remove(iproto, do_unlink=True)
        interior_mesh.materials.append(prim_mat)
        for i in range(0, min(len(interior_pos) // 3, 2200), 2):
            loc = three_to_blender(interior_pos[i * 3 : i * 3 + 3])
            n_obj = bpy.data.objects.new(f"CoreNode_{i:04d}", interior_mesh)
            n_obj.location = loc
            n_obj.parent = brain_root
            bpy.context.collection.objects.link(n_obj)

    # Restrained Crimson Atmospheric Area Light behind brain
    crimson_light_data = bpy.data.lights.new("CrimsonAuraLight", type="AREA")
    crimson_light_data.energy = 140.0
    crimson_light_data.color = manifest["palette"]["imperialCrimson"]["linearRgb"]
    crimson_light_data.size = 4.5
    crimson_light = bpy.data.objects.new("CrimsonAuraLight", crimson_light_data)
    crimson_light.location = three_to_blender(
        [brain_cfg["positionThree"][0], brain_cfg["positionThree"][1], -2.2]
    )
    bpy.context.collection.objects.link(crimson_light)

    # Matched Camera
    cam_cfg = comp["cameraThree"]
    cam_data = bpy.data.cameras.new("CinematicCamera")
    cam_data.lens = cam_cfg["focalLengthMm"]
    cam_data.sensor_width = cam_cfg["sensorWidthMm"]
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = 6.45
    cam_data.dof.aperture_fstop = 4.0

    cam_obj = bpy.data.objects.new("CinematicCamera", cam_data)
    cam_obj.location = three_to_blender(cam_cfg["position"])
    target_pt = three_to_blender(cam_cfg["lookAt"])
    direction = target_pt - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    return scene, brain_root, cam_obj


if __name__ == "__main__":
    build_scene("desktop", samples=64)
