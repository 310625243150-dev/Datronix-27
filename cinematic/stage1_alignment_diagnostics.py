"""
DATRONIX '27 — Gate B1.1 Stage 1: Brain-Only Alignment, IoU & Landmark Diagnostics

Reproduces the original Gate B1 full-scene centroid metric alongside isolated brain-only
segmentation masks (Blender master geometry vs runtime exported Three.js GLB LODs) and
shared 3D anatomical landmarks + synaptic hubs projected into both Desktop (960x540)
and Mobile (540x960) viewports.
"""

import argparse
import json
import math
from pathlib import Path

import numpy as np

# Lazy-import bpy inside blender mode & PIL inside analyze mode so one script works cleanly in both runtimes

ROOT = Path(__file__).resolve().parent.parent
WORK_B1 = ROOT / "cinematic" / ".renders" / "awakening" / "gate-b1"
WORK_B1_1 = ROOT / "cinematic" / ".renders" / "awakening" / "gate-b1-1"
DIAG_DIR = WORK_B1_1 / "stage1_diag"
REV_DIR = ROOT / "reviews" / "awakening" / "gate-b1-1"
GATE_B1_REV = ROOT / "reviews" / "awakening" / "gate-b1"
SCRATCH_WEBGL = Path(r"C:\Users\Nirubanraaj\.gemini\antigravity\brain\ff7d1619-a7fd-4b7b-aa05-0cb2ae7b9946\scratch\stage1_webgl")

GLB_HIGH = ROOT / "public" / "assets" / "brain" / "brain-high.glb"
GLB_MOBILE = ROOT / "public" / "assets" / "brain" / "brain-mobile.glb"
META_R3 = ROOT / "public" / "assets" / "brain" / "neural-network-r3.meta.json"

ANATOMY_NAMES = (
    "CerebralHemisphere_Left",
    "CerebralHemisphere_Right",
    "Cerebellum_Left",
    "Cerebellum_Right",
    "Brainstem_Pons_Medulla",
)


def compute_old_threshold_metrics(img_path: Path, thresh: int = 42):
    from PIL import Image
    arr = np.asarray(Image.open(img_path).convert("RGB"), dtype=np.int16)
    mask = arr.max(axis=2) > thresh
    ys, xs = np.where(mask)
    h, w = mask.shape
    if len(xs) == 0:
        return None
    x0, x1 = float(np.percentile(xs, 3)), float(np.percentile(xs, 97))
    y0, y1 = float(np.percentile(ys, 3)), float(np.percentile(ys, 97))
    return {
        "pixelCountAbove42": int(len(xs)),
        "pixelFraction": round(float(len(xs) / (w * h)), 4),
        "centroidNorm": [round(float(xs.mean() / w), 4), round(float(ys.mean() / h), 4)],
        "bboxNorm": [round(x0 / w, 4), round(y0 / h, 4), round(x1 / w, 4), round(y1 / h, 4)],
        "meanRgb": [round(float(arr[:, :, c].mean()), 2) for c in range(3)],
    }


def make_pure_mask_material():
    import bpy
    m = bpy.data.materials.get("Mat_Stage1WhiteMask") or bpy.data.materials.new("Mat_Stage1WhiteMask")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def make_black_world(scene):
    import bpy
    w = bpy.data.worlds.new("Stage1BlackWorld")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def setup_mask_render(scene, res_x, res_y):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 4
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.render.use_motion_blur = False
    scene.use_nodes = False
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    make_black_world(scene)


def render_blender_brain_mask(blend_path: Path, out_png: Path, res_x: int, res_y: int):
    import bpy
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    scene = bpy.context.scene
    scene.frame_set(180)
    mask_mat = make_pure_mask_material()

    # Keep ONLY core anatomical geometry visible; clear animation keyframes on non-anatomy objects before hiding!
    for obj in bpy.data.objects:
        if obj.name in ANATOMY_NAMES:
            obj.animation_data_clear()
            obj.hide_render = False
            obj.data.materials.clear()
            obj.data.materials.append(mask_mat)
        elif obj.type in ("CAMERA", "EMPTY"):
            pass
        else:
            obj.animation_data_clear()
            obj.hide_render = True

    setup_mask_render(scene, res_x, res_y)
    scene.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)

    # Extract shared world-space anatomical landmarks from actual master meshes
    cam_obj = bpy.data.objects["CinematicHeroCam"]
    landmarks_bl = extract_master_landmarks(scene, cam_obj, res_x, res_y)
    return landmarks_bl


def extract_master_landmarks(scene, cam_obj, res_x, res_y):
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view

    depsgraph = bpy.context.evaluated_depsgraph_get()
    all_pts = []
    part_pts = {}
    for nm in ANATOMY_NAMES:
        ob = bpy.data.objects.get(nm)
        if not ob:
            continue
        ev = ob.evaluated_get(depsgraph)
        me = ev.to_mesh()
        mw = ob.matrix_world
        pts = np.array([list(mw @ v.co) for v in me.vertices], dtype=np.float64)
        ev.to_mesh_clear()
        part_pts[nm] = pts
        all_pts.append(pts)
    all_v = np.vstack(all_pts)

    # 3D anatomical extremities in Blender world coords:
    # Look direction faces roughly along +Y_bl / -X_bl; let's inspect Frontal/Posterior via Three.js space
    # Three.js = (bl.x, bl.z, -bl.y) -> Wait: Frontal cortex points toward +Z_three or -Y_bl/+X_bl;
    # Define geometric extrema directly from world vertices deterministically!
    # In master sculpt: Anterior(Frontal) = -Y_bl? Let's label unambiguously by Blender world axes:
    # Y_bl negative = Anterior/Frontal? Wait let's check min/max along each axis and anatomical part!
    cereb_pts = np.vstack([part_pts["Cerebellum_Left"], part_pts["Cerebellum_Right"]])
    stem_pts = part_pts["Brainstem_Pons_Medulla"]
    hemi_pts = np.vstack([part_pts["CerebralHemisphere_Left"], part_pts["CerebralHemisphere_Right"]])

    idx_ant = int(np.argmin(hemi_pts[:, 1]))
    idx_post = int(np.argmax(hemi_pts[:, 1]))
    idx_sup = int(np.argmax(hemi_pts[:, 2]))
    idx_inf = int(np.argmin(hemi_pts[:, 2]))
    idx_left = int(np.argmin(hemi_pts[:, 0]))
    idx_right = int(np.argmax(hemi_pts[:, 0]))

    cereb_center = cereb_pts.mean(axis=0)
    stem_top = stem_pts[int(np.argmax(stem_pts[:, 2]))]
    stem_tip = stem_pts[int(np.argmin(stem_pts[:, 2]))]

    raw_landmarks = [
        ("Frontal / Anterior Pole (-Y_bl)", hemi_pts[idx_ant]),
        ("Occipital / Posterior Pole (+Y_bl)", hemi_pts[idx_post]),
        ("Superior Cortical Crown (+Z_bl)", hemi_pts[idx_sup]),
        ("Inferior Cortical Base (-Z_bl)", hemi_pts[idx_inf]),
        ("Left Lateral Extent (-X_bl)", hemi_pts[idx_left]),
        ("Right Lateral Extent (+X_bl)", hemi_pts[idx_right]),
        ("Cerebellum Centroid", cereb_center),
        ("Brainstem Superior Attach", stem_top),
        ("Brainstem Inferior Tip", stem_tip),
    ]

    # Add 4 major Hero synaptic hubs directly from Layer4 HubCore objects
    for hid in ("HubCore_00", "HubCore_01", "HubCore_06", "HubCore_11"):
        ho = bpy.data.objects.get(hid)
        if ho:
            raw_landmarks.append((f"Synaptic {hid}", np.array(ho.matrix_world.translation)))

    out = []
    for label, p_bl in raw_landmarks:
        co_cam = world_to_camera_view(scene, cam_obj, Vector(p_bl))
        # world_to_camera_view: x [0..1] left->right, y [0..1] bottom->top -> convert y to top-down [0..1]
        u = float(co_cam.x)
        v = float(1.0 - co_cam.y)
        p_three = [float(p_bl[0]), float(p_bl[2]), float(-p_bl[1])]
        out.append({
            "label": label,
            "blWorld": [round(float(x), 5) for x in p_bl],
            "threeLocal": [round(float(x), 5) for x in p_three],
            "blenderNorm": [round(u, 5), round(v, 5)],
            "blenderPx": [round(u * res_x, 2), round(v * res_y, 2)],
        })
    return out


def render_webgl_glb_brain_mask(glb_path: Path, out_png: Path, landmarks: list, three_cfg: dict, res_x: int, res_y: int):
    import bpy
    from mathutils import Euler, Matrix, Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=str(glb_path))

    # GLTF importer converts Three.js Y-up into Blender Z-up automatically!
    # Apply exact NeuralBrainScene.tsx world transform inside Blender Z-up space:
    # Three.js group has rotation Euler('XYZ', pitchRad, yawRad, 0), scale S, position (bx, by, 0).
    # Create an empty representing Three.js brainGroup in Blender space.
    #Wait: instead of guessing gltf importer node rotation, transform all imported vertices cleanly via Three.js matrix!
    bx = three_cfg["bx"]
    by = three_cfg["by"]
    cam_z = three_cfg["camZ"]
    scale = three_cfg["scale"]
    yaw = three_cfg["yawRad"]
    pitch = three_cfg["pitchRad"]

    # Build exact 4x4 Three.js projection + modelview for landmarks AND verify against camera in Blender
    rot_m = Euler((pitch, yaw, 0.0), "XYZ").to_matrix().to_4x4()
    scale_m = Matrix.Scale(scale, 4)
    trans_m = Matrix.Translation(Vector((bx, by, 0.0)))
    three_model_m = trans_m @ rot_m @ scale_m

    fov_rad = math.radians(42.0)
    aspect = res_x / float(res_y)
    f = 1.0 / math.tan(fov_rad / 2.0)
    near, far = 0.05, 100.0
    proj_m = Matrix((
        (f / aspect, 0.0, 0.0, 0.0),
        (0.0, f, 0.0, 0.0),
        (0.0, 0.0, -(far + near) / (far - near), -(2.0 * far * near) / (far - near)),
        (0.0, 0.0, -1.0, 0.0),
    ))
    # Camera at (0, 0, cam_z) looking toward (0, 0, 0) -> view matrix is translate(0, 0, -cam_z)
    view_m = Matrix.Translation(Vector((0.0, 0.0, -cam_z)))
    mvp = proj_m @ view_m @ three_model_m

    def project_three_local(pt3):
        v4 = mvp @ Vector((pt3[0], pt3[1], pt3[2], 1.0))
        ndc_x = v4.x / v4.w
        ndc_y = v4.y / v4.w
        u = 0.5 + 0.5 * ndc_x
        v = 0.5 - 0.5 * ndc_y
        return u, v

    # Move all imported GLTF mesh vertices to match exact Three.js MVP into Blender camera looking down -Y at origin
    # Equivalently, put Blender camera at (0, -cam_z, 0) rotated 90deg X, lens = 31.261mm, and map Three(x,y,z)->Bl(x,-z,y)!
    mask_mat = make_pure_mask_material()
    for obj in list(bpy.data.objects):
        if obj.type == "MESH":
            # World matrix after gltf import puts vertex in Three.js-converted Blender coords; undo to recover raw GLTF Y-up
            # Actually gltf import stores raw GLTF coords under a parent wrapper Rotation X=+90deg!
            # So in Blender world coordinates AFTER gltf import: mw @ v.co == Vector(x_t, -z_t, y_t)!
            me = obj.data
            mw = obj.matrix_world.copy()
            obj.parent = None
            obj.matrix_world = Matrix.Identity(4)
            for v in me.vertices:
                # Recover Three.js local coordinates: bl_imported = (x_t, -z_t, y_t) -> three_local = (bl.x, bl.z, -bl.y)
                b_imp = mw @ v.co
                p_three = Vector((b_imp.x, b_imp.z, -b_imp.y))
                p_three_world = three_model_m @ p_three
                v.co = Vector((p_three_world.x, -p_three_world.z, p_three_world.y))
            me.update()
            obj.data.materials.clear()
            obj.data.materials.append(mask_mat)

    cam_data = bpy.data.cameras.new("WebGLRefCam")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 24.0
    cam_data.lens = 24.0 / (2.0 * math.tan(fov_rad / 2.0))
    cam_data.clip_start = near
    cam_data.clip_end = far
    cam_obj = bpy.data.objects.new("WebGLRefCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector((0.0, -cam_z, 0.0))
    cam_obj.rotation_euler = Euler((math.pi / 2.0, 0.0, 0.0), "XYZ")
    scene.camera = cam_obj

    setup_mask_render(scene, res_x, res_y)
    scene.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)

    # Project shared landmarks using exact Three.js MVP math
    diag_px = math.hypot(res_x, res_y)
    lm_results = []
    sq_err_sum = 0.0
    for lm in landmarks:
        u_gl, v_gl = project_three_local(lm["threeLocal"])
        px_gl_x, px_gl_y = u_gl * res_x, v_gl * res_y
        u_bl, v_bl = lm["blenderNorm"]
        px_bl_x, px_bl_y = lm["blenderPx"]
        du, dv = u_gl - u_bl, v_gl - v_bl
        dpx = math.hypot(px_gl_x - px_bl_x, px_gl_y - px_bl_y)
        sq_err_sum += dpx * dpx
        lm_results.append({
            **lm,
            "webglNorm": [round(u_gl, 5), round(v_gl, 5)],
            "webglPx": [round(px_gl_x, 2), round(px_gl_y, 2)],
            "deltaNorm": [round(du, 5), round(dv, 5)],
            "distPx": round(dpx, 2),
        })
    rms_px = math.sqrt(sq_err_sum / max(len(lm_results), 1))
    return lm_results, round(rms_px, 3), round(100.0 * rms_px / diag_px, 4)


def compare_binary_masks(bl_mask_png: Path, gl_mask_png: Path, res_x: int, res_y: int):
    from PIL import Image
    a_bl = np.asarray(Image.open(bl_mask_png).convert("L"), dtype=np.uint8) > 127
    a_gl = np.asarray(Image.open(gl_mask_png).convert("L"), dtype=np.uint8) > 127

    ys_b, xs_b = np.where(a_bl)
    ys_g, xs_g = np.where(a_gl)

    c_bl = [float(xs_b.mean() / res_x), float(ys_b.mean() / res_y)]
    c_gl = [float(xs_g.mean() / res_x), float(ys_g.mean() / res_y)]
    bb_bl = [float(xs_b.min() / res_x), float(ys_b.min() / res_y), float(xs_b.max() / res_x), float(ys_b.max() / res_y)]
    bb_gl = [float(xs_g.min() / res_x), float(ys_g.min() / res_y), float(xs_g.max() / res_x), float(ys_g.max() / res_y)]

    w_bl, h_bl = bb_bl[2] - bb_bl[0], bb_bl[3] - bb_bl[1]
    w_gl, h_gl = bb_gl[2] - bb_gl[0], bb_gl[3] - bb_gl[1]

    inter = int(np.logical_and(a_bl, a_gl).sum())
    union = int(np.logical_or(a_bl, a_gl).sum())
    iou = inter / float(max(union, 1))

    return {
        "blenderBrainCentroidNorm": [round(c_bl[0], 5), round(c_bl[1], 5)],
        "webglBrainCentroidNorm": [round(c_gl[0], 5), round(c_gl[1], 5)],
        "centroidDeltaNorm": [round(abs(c_bl[0] - c_gl[0]), 5), round(abs(c_bl[1] - c_gl[1]), 5)],
        "centroidDeltaPct": [round(abs(c_bl[0] - c_gl[0]) * 100.0, 3), round(abs(c_bl[1] - c_gl[1]) * 100.0, 3)],
        "blenderBboxNorm": [round(v, 4) for v in bb_bl],
        "webglBboxNorm": [round(v, 4) for v in bb_gl],
        "blenderWidthHeightNorm": [round(w_bl, 4), round(h_bl, 4)],
        "webglWidthHeightNorm": [round(w_gl, 4), round(h_gl, 4)],
        "widthHeightDiffPct": [round(abs(w_bl - w_gl) / w_gl * 100.0, 3), round(abs(h_bl - h_gl) / h_gl * 100.0, 3)],
        "silhouetteIoU": round(iou, 5),
        "blenderMaskAreaPx": int(a_bl.sum()),
        "webglMaskAreaPx": int(a_gl.sum()),
    }, a_bl, a_gl


def draw_mask_overlay_panel(bl_mask, gl_mask, full_bl_png: Path, full_gl_png: Path, out_png: Path, res_x: int, res_y: int, metrics: dict, title: str):
    from PIL import Image, ImageDraw
    # Panel 1: Mask Overlap (Gold=Intersection, Cyan=Blender-only, Magenta=WebGL-only)
    ov = np.zeros((res_y, res_x, 3), dtype=np.uint8)
    ov[:, :] = (13, 8, 9)
    both = np.logical_and(bl_mask, gl_mask)
    only_b = np.logical_and(bl_mask, ~gl_mask)
    only_g = np.logical_and(gl_mask, ~bl_mask)
    ov[both] = (232, 198, 110)
    ov[only_b] = (60, 210, 240)
    ov[only_g] = (240, 72, 140)
    im_ov = Image.fromarray(ov)

    # Panel 2: Live WebGL with bright green outline of Blender silhouette mask overlaid!
    im_gl = Image.open(full_gl_png).convert("RGB").resize((res_x, res_y), Image.Resampling.LANCZOS)
    arr_gl = np.asarray(im_gl, dtype=np.uint8).copy()
    edge_b = np.logical_xor(bl_mask, np.roll(bl_mask, 1, axis=0)) | np.logical_xor(bl_mask, np.roll(bl_mask, 1, axis=1))
    arr_gl[edge_b] = (70, 255, 130)
    im_gl_edge = Image.fromarray(arr_gl)

    # Panel 3: Gate B1 Blender render with green outline of WebGL GLB mask overlaid!
    im_bl = Image.open(full_bl_png).convert("RGB").resize((res_x, res_y), Image.Resampling.LANCZOS)
    arr_bl = np.asarray(im_bl, dtype=np.uint8).copy()
    edge_g = np.logical_xor(gl_mask, np.roll(gl_mask, 1, axis=0)) | np.logical_xor(gl_mask, np.roll(gl_mask, 1, axis=1))
    arr_bl[edge_g] = (255, 120, 200)
    im_bl_edge = Image.fromarray(arr_bl)

    cw, ch = (640, 360) if res_x > res_y else (360, 640)
    canvas = Image.new("RGB", (cw * 3, ch + 68), (13, 8, 9))
    canvas.paste(im_ov.resize((cw, ch), Image.Resampling.NEAREST), (0, 68))
    canvas.paste(im_gl_edge.resize((cw, ch), Image.Resampling.LANCZOS), (cw, 68))
    canvas.paste(im_bl_edge.resize((cw, ch), Image.Resampling.LANCZOS), (cw * 2, 68))

    d = ImageDraw.Draw(canvas)
    d.text((14, 10), f"{title} | Brain-Only IoU={metrics['silhouetteIoU']:.4f} | Centroid Delta={metrics['centroidDeltaPct']}%", fill=(245, 230, 184))
    d.text((14, 34), "Mask Overlap (Gold=Match, Cyan=Blender, Magenta=WebGL)", fill=(212, 175, 55))
    d.text((cw + 14, 34), "Live 02a1fc8 WebGL + Blender Silhouette Contour (Green)", fill=(120, 255, 160))
    d.text((cw * 2 + 14, 34), "Gate B1 Blender F180 + WebGL GLB Silhouette (Magenta)", fill=(255, 140, 210))
    canvas.save(out_png)


def draw_landmark_comparison(desk_lms, mob_lms, bl_desk_png: Path, gl_desk_png: Path, bl_mob_png: Path, gl_mob_png: Path, out_png: Path):
    from PIL import Image, ImageDraw
    # 2x2 Grid: Top = Desktop (Blender | WebGL), Bottom = Mobile (Blender | WebGL)
    dw, dh = 640, 360
    mw, mh = 360, 640
    im = Image.new("RGB", (dw * 2 + 40, dh + mh + 110), (13, 8, 9))
    d = ImageDraw.Draw(im)
    d.text((16, 12), "STAGE 1 ANATOMICAL LANDMARK REGISTRATION (Cyan=Blender Master Sculpt | Gold=WebGL Runtime Matrix)", fill=(245, 230, 184))

    def stamp(bg_path, lms, x0, y0, pw, ph, key_px, col, rw, rh, label):
        bg = Image.open(bg_path).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
        im.paste(bg, (x0, y0))
        d.text((x0 + 8, y0 - 20), label, fill=col)
        sx, sy = pw / float(rw), ph / float(rh)
        for idx, lm in enumerate(lms):
            px, py = x0 + lm[key_px][0] * sx, y0 + lm[key_px][1] * sy
            d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=col, outline=(0, 0, 0))
            d.text((px + 6, py - 6), f"L{idx+1}", fill=col)

    stamp(bl_desk_png, desk_lms, 16, 56, dw, dh, "blenderPx", (70, 230, 255), 960, 540, "DESKTOP 16:9 - BLENDER F180")
    stamp(gl_desk_png, desk_lms, dw + 24, 56, dw, dh, "webglPx", (255, 215, 90), 960, 540, "DESKTOP 16:9 - LIVE 02a1fc8 WEBGL")

    stamp(bl_mob_png, mob_lms, 16, dh + 92, mw, mh, "blenderPx", (70, 230, 255), 540, 960, "MOBILE 9:16 - BLENDER F180")
    stamp(gl_mob_png, mob_lms, mw + 40, dh + 92, mw, mh, "webglPx", (255, 215, 90), 540, 960, "MOBILE 9:16 - LIVE 02a1fc8 WEBGL")

    # Legend on bottom right
    lx, ly = mw * 2 + 80, dh + 92
    d.text((lx, ly), "SHARED ANATOMICAL LANDMARKS:", fill=(245, 230, 184))
    for idx, lm in enumerate(desk_lms):
        d.text((lx, ly + 26 + idx * 20), f"L{idx+1}: {lm['label']}  |  D={lm['distPx']}px", fill=(212, 175, 55))
    im.save(out_png)


def run_blender_stage():
    DIAG_DIR.mkdir(parents=True, exist_ok=True)
    bl_desk_mask_p = DIAG_DIR / "bl_desk_mask.png"
    bl_mob_mask_p = DIAG_DIR / "bl_mob_mask.png"
    lms_bl_d = render_blender_brain_mask(WORK_B1 / "awakening_gate_b1_desktop.blend", bl_desk_mask_p, 960, 540)
    lms_bl_m = render_blender_brain_mask(WORK_B1 / "awakening_gate_b1_mobile.blend", bl_mob_mask_p, 540, 960)

    gl_desk_mask_p = DIAG_DIR / "gl_desk_mask.png"
    gl_mob_mask_p = DIAG_DIR / "gl_mob_mask.png"

    desk_three = {"bx": 1.84869, "by": 0.22, "camZ": 6.45, "scale": 2.04701, "yawRad": -1.177, "pitchRad": -0.045}
    vis_h_m = math.tan(math.radians(42.0) / 2.0) * 6.95
    vis_w_m = vis_h_m * (540.0 / 960.0)
    scale_m = min((vis_w_m * 2 * 0.93) / 2.16, (vis_h_m * 2 * 0.42) / 1.79)
    mob_three = {"bx": 0.05, "by": -0.04, "camZ": 6.95, "scale": scale_m, "yawRad": -1.177, "pitchRad": -0.045}

    lms_d_cmp, rms_d_px, rms_d_pct = render_webgl_glb_brain_mask(GLB_HIGH, gl_desk_mask_p, lms_bl_d, desk_three, 960, 540)
    lms_m_cmp, rms_m_px, rms_m_pct = render_webgl_glb_brain_mask(GLB_MOBILE, gl_mob_mask_p, lms_bl_m, mob_three, 540, 960)

    raw_lm = {
        "desktop": {"landmarks": lms_d_cmp, "rmsPx": rms_d_px, "rmsDiagPct": rms_d_pct},
        "mobile": {"landmarks": lms_m_cmp, "rmsPx": rms_m_px, "rmsDiagPct": rms_m_pct},
    }
    (DIAG_DIR / "landmarks_raw.json").write_text(json.dumps(raw_lm, indent=2), encoding="utf-8")
    print("STAGE1_BLENDER_MASKS_DONE")


def run_analyze_stage():
    REV_DIR.mkdir(parents=True, exist_ok=True)
    raw_lm = json.loads((DIAG_DIR / "landmarks_raw.json").read_text(encoding="utf-8"))

    old_d_bl = compute_old_threshold_metrics(GATE_B1_REV / "05-revelation-desktop.png")
    old_d_gl = compute_old_threshold_metrics(SCRATCH_WEBGL / "desk_1920x1080_rawcanvas.png")
    old_m_bl = compute_old_threshold_metrics(GATE_B1_REV / "06-revelation-mobile.png")
    old_m_gl = compute_old_threshold_metrics(SCRATCH_WEBGL / "mob_540x960_rawcanvas.png")

    bl_desk_mask_p = DIAG_DIR / "bl_desk_mask.png"
    bl_mob_mask_p = DIAG_DIR / "bl_mob_mask.png"
    gl_desk_mask_p = DIAG_DIR / "gl_desk_mask.png"
    gl_mob_mask_p = DIAG_DIR / "gl_mob_mask.png"

    metrics_d, mask_bl_d, mask_gl_d = compare_binary_masks(bl_desk_mask_p, gl_desk_mask_p, 960, 540)
    metrics_m, mask_bl_m, mask_gl_m = compare_binary_masks(bl_mob_mask_p, gl_mob_mask_p, 540, 960)

    metrics_d["landmarkRmsPx"] = raw_lm["desktop"]["rmsPx"]
    metrics_d["landmarkRmsDiagPct"] = raw_lm["desktop"]["rmsDiagPct"]
    metrics_m["landmarkRmsPx"] = raw_lm["mobile"]["rmsPx"]
    metrics_m["landmarkRmsDiagPct"] = raw_lm["mobile"]["rmsDiagPct"]

    draw_mask_overlay_panel(
        mask_bl_d, mask_gl_d,
        GATE_B1_REV / "05-revelation-desktop.png",
        SCRATCH_WEBGL / "desk_1920x1080_rawcanvas.png",
        REV_DIR / "02-desktop-brain-mask-alignment.png",
        960, 540, metrics_d, "DESKTOP 16:9",
    )
    draw_mask_overlay_panel(
        mask_bl_m, mask_gl_m,
        GATE_B1_REV / "06-revelation-mobile.png",
        SCRATCH_WEBGL / "mob_540x960_rawcanvas.png",
        REV_DIR / "03-mobile-brain-mask-alignment.png",
        540, 960, metrics_m, "MOBILE 9:16",
    )
    draw_landmark_comparison(
        raw_lm["desktop"]["landmarks"], raw_lm["mobile"]["landmarks"],
        GATE_B1_REV / "05-revelation-desktop.png",
        SCRATCH_WEBGL / "desk_1920x1080_rawcanvas.png",
        GATE_B1_REV / "06-revelation-mobile.png",
        SCRATCH_WEBGL / "mob_540x960_rawcanvas.png",
        REV_DIR / "04-anatomical-landmark-comparison.png",
    )

    payload = {
        "stage": "Stage 1 Anatomical Alignment Diagnostics",
        "gateB1LegacyFullSceneThresholdMetrics": {
            "method": "compute_bright_bbox_and_centroid(arr.max(axis=2) > 42 across full RGB frame including background world & environmental streams)",
            "desktop": {"blender": old_d_bl, "webgl": old_d_gl},
            "mobile": {"blender": old_m_bl, "webgl": old_m_gl},
        },
        "isolatedBrainOnlyMetrics": {
            "desktop": metrics_d,
            "mobile": metrics_m,
        },
        "landmarks": {
            "desktop": raw_lm["desktop"]["landmarks"],
            "mobile": raw_lm["mobile"]["landmarks"],
        },
    }
    (REV_DIR / "05-alignment-metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("STAGE1_DIAG_DONE", json.dumps({"desktop": metrics_d, "mobile": metrics_m}))


def main():
    import sys
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=("blender", "analyze"), required=True)
    args = p.parse_args(argv)
    if args.mode == "blender":
        run_blender_stage()
    else:
        run_analyze_stage()


if __name__ == "__main__":
    main()
