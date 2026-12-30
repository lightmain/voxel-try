"""
Blender 4.3 Build, Armature Skinning, Freestyle Ink Outline, Render & Export Script
for Exoplanet Pioneer v2 (Fixed Single-Scale Hybrid Voxel, VOX = 0.010 m).

Usage:
  blender --background --python build_blender.py -- [--fast] [--no-export] [--no-outline] [--samples 48] [--views front,iso_front]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import numpy as np

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--fast", action="store_true", help="Lower resolution & fewer samples for iteration")
    p.add_argument("--no-export", action="store_true", help="Skip exporting .glb/.obj")
    p.add_argument("--no-outline", action="store_true", help="Disable Freestyle ink outlines")
    p.add_argument("--samples", type=int, default=48)
    p.add_argument("--gpu", action="store_true", help="Use Cycles GPU instead of default CPU")
    p.add_argument("--views", type=str, default="", help="Comma-separated subset of view names")
    p.add_argument("--suffix", type=str, default="", help="Optional suffix appended to render filenames")
    p.add_argument("--also-raw", action="store_true", help="Also render raw no-outline front & iso_front views")
    return p.parse_args(argv)


def srgb_to_linear(c: float) -> float:
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def rgb_to_linear_rgba(rgb):
    return (
        srgb_to_linear(rgb[0] / 255.0),
        srgb_to_linear(rgb[1] / 255.0),
        srgb_to_linear(rgb[2] / 255.0),
        1.0,
    )


def create_materials(palette_meta: dict, voxel_size: float) -> dict[int, bpy.types.Material]:
    mats: dict[int, bpy.types.Material] = {}
    for k_str, info in palette_meta.items():
        mid = int(k_str)
        name = f"mat_{mid:02d}_{info['name']}"
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (460, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (120, 0)

        rgba = rgb_to_linear_rgba(info["rgb"])
        bsdf.inputs["Metallic"].default_value = float(info["metallic"])
        bsdf.inputs["Roughness"].default_value = float(info["roughness"])
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = float(info.get("coat", 0.0))
            bsdf.inputs["Coat Roughness"].default_value = 0.08

        em_strength = float(info.get("emission", 0.0))
        if em_strength > 0.0:
            bsdf.inputs["Base Color"].default_value = rgba
            bsdf.inputs["Emission Color"].default_value = rgba
            bsdf.inputs["Emission Strength"].default_value = em_strength
        else:
            rgb_node = nt.nodes.new("ShaderNodeRGB")
            rgb_node.location = (-380, 160)
            rgb_node.outputs[0].default_value = rgba

            vcol = nt.nodes.new("ShaderNodeVertexColor")
            vcol.location = (-380, -40)
            vcol.layer_name = "Col"

            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.location = (-140, 120)
            # Factor=1.0 ensures Blender 4.3 glTF exporter exports COLOR_0 cleanly!
            mix.inputs["Factor"].default_value = 1.0
            nt.links.new(rgb_node.outputs[0], mix.inputs["A"])
            nt.links.new(vcol.outputs["Color"], mix.inputs["B"])
            nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

        # Subtle micro-bevel for crisp Cycles highlights on voxel & 45-deg edges
        bevel = nt.nodes.new("ShaderNodeBevel")
        bevel.location = (-140, -180)
        bevel.samples = 3
        bevel.inputs["Radius"].default_value = voxel_size * 0.065
        nt.links.new(bevel.outputs["Normal"], bsdf.inputs["Normal"])

        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        mat.diffuse_color = rgba
        mats[mid] = mat
    return mats


def build_armature(bones_meta: list[dict], voxel_size: float, col: bpy.types.Collection):
    arm_data = bpy.data.armatures.new("ExoplanetPioneer_Rig")
    arm_data.display_type = "STICK"
    arm_obj = bpy.data.objects.new("ExoplanetPioneer_Rig", arm_data)
    col.objects.link(arm_obj)

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    ebones = arm_data.edit_bones

    created = {}
    for bm in bones_meta:
        eb = ebones.new(bm["name"])
        eb.head = Vector(bm["head"]) * voxel_size
        eb.tail = Vector(bm["tail"]) * voxel_size
        eb.roll = 0.0
        eb.use_deform = True
        created[bm["name"]] = eb

    for bm in bones_meta:
        if bm["parent"] is not None:
            created[bm["name"]].parent = created[bm["parent"]]
            created[bm["name"]].use_connect = False

    # Record each bone's rest 3x3 world rotation before leaving edit mode
    rest_rot = {name: eb.matrix.to_3x3().copy() for name, eb in created.items()}
    rest_head = {name: eb.head.copy() for name, eb in created.items()}

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj, rest_rot, rest_head


def apply_pose(arm_obj, bones_meta: list[dict], rest_rot: dict[str, Matrix]) -> None:
    """
    Apply each bone's pose_rot_deg in clean parent-aligned world-parallel XYZ axes.
    Automatically levels Boot_R / Boot_L strictly flat to Z = 0 while preserving yaw!
    """
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")

    cum_rot: dict[str, Matrix] = {}
    for bm in bones_meta:
        name = bm["name"]
        parent = bm["parent"]
        p_cum = cum_rot[parent] if parent is not None else Matrix.Identity(3)

        rx, ry, rz = (math.radians(a) for a in bm["pose_rot_deg"])
        r_delta = Euler((rx, ry, rz), "XYZ").to_matrix()

        # Keep boots 100% mathematically flat on the ground plane (canceling thigh/shin cross-coupling!)
        if name in ("Boot_R", "Boot_L"):
            r_target = Euler((0.0, 0.0, rz), "XYZ").to_matrix()
            r_delta = p_cum.transposed() @ r_target

        cum_rot[name] = p_cum @ r_delta

        # Convert parent-aligned delta rotation into Blender PoseBone local basis rotation:
        # M_basis = R_rest^T @ R_delta @ R_rest
        rr = rest_rot[name]
        r_basis = rr.transposed() @ r_delta @ rr
        pb = arm_obj.pose.bones[name]
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = r_basis.to_quaternion()

    bpy.ops.object.mode_set(mode="OBJECT")


def build_part_object(
    pmeta: dict,
    npz,
    materials: dict[int, bpy.types.Material],
    arm_obj: bpy.types.Object,
    rest_head: dict[str, Vector],
) -> bpy.types.Object:
    prefix = pmeta["prefix"]
    name = pmeta["name"]
    verts = npz[f"{prefix}_verts"]
    loop_verts = npz[f"{prefix}_loop_verts"]
    poly_starts = npz[f"{prefix}_poly_starts"]
    poly_totals = npz[f"{prefix}_poly_totals"]
    poly_mats = npz[f"{prefix}_poly_mats"]
    loop_ao = npz[f"{prefix}_loop_ao"]
    seam_edges = npz[f"{prefix}_seam_edges"]

    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(verts))
    mesh.vertices.foreach_set("co", verts.ravel())
    mesh.loops.add(len(loop_verts))
    mesh.loops.foreach_set("vertex_index", loop_verts.ravel())
    mesh.polygons.add(len(poly_mats))
    mesh.polygons.foreach_set("loop_start", poly_starts.ravel())
    mesh.polygons.foreach_set("loop_total", poly_totals.ravel())
    mesh.polygons.foreach_set("use_smooth", np.zeros(len(poly_mats), dtype=bool))

    unique_mats = np.unique(poly_mats)
    remap = np.zeros(256, dtype=np.int32)
    for slot_idx, mid in enumerate(unique_mats):
        mesh.materials.append(materials[int(mid)])
        remap[int(mid)] = slot_idx
    mesh.polygons.foreach_set("material_index", remap[poly_mats])

    # CORNER-domain AO vertex color "Col"
    col_attr = mesh.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
    rgba = np.ones((len(loop_ao), 4), dtype=np.float32)
    rgba[:, 0] = loop_ao
    rgba[:, 1] = loop_ao
    rgba[:, 2] = loop_ao
    col_attr.data.foreach_set("color", rgba.ravel())
    mesh.color_attributes.active_color = col_attr
    mesh.color_attributes.render_color_index = 0

    mesh.update(calc_edges=True)

    # Mark semantic color-group seam edges for Freestyle (Blender 4.x attribute API!)
    if len(seam_edges) > 0 and len(mesh.edges) > 0:
        seam_set = {(int(a), int(b)) for a, b in seam_edges}
        edge_marks = np.zeros(len(mesh.edges), dtype=bool)
        ev = np.empty(len(mesh.edges) * 2, dtype=np.int32)
        mesh.edges.foreach_get("vertices", ev)
        ev = ev.reshape(-1, 2)
        for ei in range(len(ev)):
            a, b = int(ev[ei, 0]), int(ev[ei, 1])
            ek = (a, b) if a < b else (b, a)
            if ek in seam_set:
                edge_marks[ei] = True
        fs_attr = mesh.attributes.get("freestyle_edge")
        if fs_attr is None:
            fs_attr = mesh.attributes.new(name="freestyle_edge", type="BOOLEAN", domain="EDGE")
        fs_attr.data.foreach_set("value", edge_marks)

    mesh.validate(verbose=False)

    obj = bpy.data.objects.new(name, mesh)
    # Place cleanly at parent bone rest head + local offset, local rotation in world-aligned XYZ
    bhead = rest_head[pmeta["bone"]]
    obj.location = bhead + Vector(pmeta["loc"])
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in pmeta["rot_deg"]), "XYZ")

    # Assign bone vertex groups for Armature deformation
    for bname in pmeta["weight_bones"]:
        vg = obj.vertex_groups.new(name=bname)
        warr = npz[f"{prefix}_w_{bname}"]
        nz_idx = np.nonzero(warr > 1e-4)[0]
        for vi in nz_idx:
            vg.add([int(vi)], float(warr[vi]), "REPLACE")

    # Parent to armature & add Dual Quaternion Armature modifier (preserves joint voxel volume!)
    obj.parent = arm_obj
    mod = obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm_obj
    mod.use_vertex_groups = True
    mod.use_deform_preserve_volume = True

    return obj


def ground_character(arm_obj, boot_objs: list[bpy.types.Object]) -> float:
    """Shift Root bone pose Z so lowest posed boot tread sits strictly at Z = 0.000 m."""
    deps = bpy.context.evaluated_depsgraph_get()
    min_z = 1e9
    for o in boot_objs:
        eo = o.evaluated_get(deps)
        me = eo.to_mesh()
        mw = eo.matrix_world
        for v in me.vertices:
            wz = (mw @ v.co).z
            if wz < min_z:
                min_z = wz
        eo.to_mesh_clear()
    if abs(min_z) < 1.0:
        bpy.context.view_layer.objects.active = arm_obj
        bpy.ops.object.mode_set(mode="POSE")
        pb = arm_obj.pose.bones["Root"]
        # Root bone local +Y points along world +Z (head=(0,0,0), tail=(0,0,0.16))
        pb.location = Vector((0.0, -min_z, 0.0))
        bpy.ops.object.mode_set(mode="OBJECT")
    return min_z


def configure_freestyle(scene: bpy.types.Scene, char_col: bpy.types.Collection, enabled: bool) -> None:
    scene.render.use_freestyle = enabled
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = 1.0
    if not enabled:
        return

    vl = scene.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.mode = "EDITOR"
    # Interior face angle threshold: 180° = flat, 135° = 45° slope, 90° = cube corner.
    # 130° catches 90° structural corners cleanly without turning 45° bevels noisy.
    fs.crease_angle = math.radians(130.0)
    fs.use_culling = True
    fs.use_smoothness = False
    fs.use_material_boundaries = False
    while len(fs.linesets) > 0:
        fs.linesets.remove(fs.linesets[0])

    def add_lineset(name, thickness, alpha, rgb_srgb, *, ext=False, sil=False, contour=False, border=False, crease=False, mark=False):
        ls = fs.linesets.new(name)
        ls.show_render = True
        ls.select_by_visibility = True
        ls.visibility = "VISIBLE"
        ls.select_by_edge_types = True
        ls.edge_type_combination = "OR"
        ls.edge_type_negation = "INCLUSIVE"
        ls.select_by_collection = True
        ls.collection = char_col
        ls.collection_negation = "INCLUSIVE"
        ls.select_external_contour = ext
        ls.select_silhouette = sil
        ls.select_contour = contour
        ls.select_border = border
        ls.select_crease = crease
        ls.select_edge_mark = mark
        ls.select_suggestive_contour = False
        ls.select_ridge_valley = False
        ls.select_material_boundary = False
        st = bpy.data.linestyles.new(f"Style_{name}")
        st.color = tuple(srgb_to_linear(c / 255.0) for c in rgb_srgb)
        st.alpha = alpha
        st.thickness = thickness
        st.caps = "ROUND"
        st.chaining = "PLAIN"
        st.use_same_object = not ext
        ls.linestyle = st

    # Ordered bottom-to-top so bold outer contour always sits cleanly over delicate internal creases!
    # 1) Delicate same-color 90-deg voxel step crease (sculpts helmet dome & armor tiers cleanly)
    add_lineset("Subtle_Crease",   thickness=0.58, alpha=0.28, rgb_srgb=(44, 36, 28), crease=True)
    # 2) Crisp semantic color-group seam (yellow vs white, visor vs frame, pouch flap, buckle vs strap)
    add_lineset("Major_Seams",     thickness=1.15, alpha=0.82, rgb_srgb=(36, 28, 22), mark=True)
    # 3) Strong overlapping 3D part boundary (filter, strap, pouch, arm, knee pad, boot strap, finger)
    add_lineset("Part_Silhouette", thickness=1.55, alpha=0.92, rgb_srgb=(28, 22, 17), sil=True, contour=True, border=True)
    # 4) Bold warm-espresso outer silhouette contour (matches person.webp bold ink border!)
    add_lineset("Outer_Contour",   thickness=2.45, alpha=1.00, rgb_srgb=(22, 18, 14), ext=True)


def configure_render(scene: bpy.types.Scene, samples: int, use_gpu: bool) -> None:
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transparent_max_bounces = 4

    device_set = "CPU"
    if use_gpu:
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            for backend in ("CUDA", "OPTIX"):
                try:
                    prefs.compute_device_type = backend
                    prefs.get_devices()
                    gpus = [d for d in prefs.devices if d.type == backend]
                    if gpus:
                        for d in prefs.devices:
                            d.use = d.type == backend
                        scene.cycles.device = "GPU"
                        device_set = f"GPU ({backend}: {gpus[0].name})"
                        break
                except Exception:
                    continue
        except Exception:
            pass
    if device_set == "CPU":
        scene.cycles.device = "CPU"
    print(f"Render engine: CYCLES on {device_set}, samples={samples}")

    try:
        scene.view_settings.view_transform = "Khronos PBR Neutral"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = -0.18
    except Exception:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = -0.20
    scene.view_settings.gamma = 1.0

    # Gentle warm glow/bloom compositor node for headlamp & backpack power core
    scene.use_nodes = True
    ct = scene.node_tree
    ct.nodes.clear()
    rl = ct.nodes.new("CompositorNodeRLayers")
    rl.location = (-300, 0)
    glare = ct.nodes.new("CompositorNodeGlare")
    glare.location = (0, 0)
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 1.35
    glare.size = 6
    glare.mix = -0.30
    comp = ct.nodes.new("CompositorNodeComposite")
    comp.location = (300, 0)
    ct.links.new(rl.outputs["Image"], glare.inputs["Image"])
    ct.links.new(glare.outputs["Image"], comp.inputs["Image"])


def setup_studio(scene: bpy.types.Scene) -> bpy.types.Collection:
    studio_col = bpy.data.collections.new("Studio")
    scene.collection.children.link(studio_col)

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = rgb_to_linear_rgba((232, 226, 214))
    bg_cam.inputs["Strength"].default_value = 1.15

    bg_env = nt.nodes.new("ShaderNodeBackground")
    bg_env.inputs["Color"].default_value = rgb_to_linear_rgba((240, 236, 228))
    bg_env.inputs["Strength"].default_value = 0.72

    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg_env.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    # Soft shadow-catcher floor plane at Z = 0
    bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    floor.is_shadow_catcher = True
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    studio_col.objects.link(floor)
    fmat = bpy.data.materials.new("mat_studio_floor")
    fmat.use_nodes = True
    fmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = rgb_to_linear_rgba((226, 221, 209))
    fmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.92
    floor.data.materials.append(fmat)

    def add_area_light(name, loc, target, energy, size, color_rgb):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.size = size
        ldata.color = rgb_to_linear_rgba(color_rgb)[:3]
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = loc
        lobj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        studio_col.objects.link(lobj)

    center = (0.0, 0.0, 0.92)
    add_area_light("Key_Light", (-2.6, -3.2, 3.3), center, energy=265.0, size=1.7, color_rgb=(255, 248, 236))
    add_area_light("Fill_Light", (2.8, -2.5, 1.8), center, energy=105.0, size=3.4, color_rgb=(230, 240, 255))
    add_area_light("Rim_Light", (1.6, 3.2, 2.9), center, energy=175.0, size=1.9, color_rgb=(255, 251, 242))
    add_area_light("Back_Fill", (-1.8, 3.4, 1.5), center, energy=130.0, size=3.0, color_rgb=(248, 244, 238))
    return studio_col


def make_camera(name, col, loc, target, ortho_scale=2.04):
    cdata = bpy.data.cameras.new(name)
    cdata.type = "ORTHO"
    cdata.ortho_scale = ortho_scale
    cdata.clip_start = 0.05
    cdata.clip_end = 100.0
    cobj = bpy.data.objects.new(name, cdata)
    cobj.location = loc
    cobj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(cobj)
    return cobj


def main():
    args = parse_args()
    script_dir = os.path.dirname(os.path.abspath(__file__))
    npz = np.load(os.path.join(script_dir, "scene_data.npz"))
    with open(os.path.join(script_dir, "scene_meta.json"), "r", encoding="utf-8") as f:
        meta = json.load(f)
    voxel_size = float(meta["voxel_size"])
    render_dir = os.path.join(script_dir, "renders")
    os.makedirs(render_dir, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    for mod in ("cycles", "io_scene_gltf2"):
        try:
            bpy.ops.preferences.addon_enable(module=mod)
        except Exception:
            pass
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    char_col = bpy.data.collections.new("ExoplanetPioneer")
    scene.collection.children.link(char_col)

    materials = create_materials(meta["palette"], voxel_size)
    arm_obj, rest_rot, rest_head = build_armature(meta["bones"], voxel_size, char_col)

    part_objs = []
    boot_objs = []
    for pmeta in meta["parts"]:
        obj = build_part_object(pmeta, npz, materials, arm_obj, rest_head)
        char_col.objects.link(obj)
        part_objs.append(obj)
        if pmeta["name"] in ("Boot_R", "Boot_L"):
            boot_objs.append(obj)

    apply_pose(arm_obj, meta["bones"], rest_rot)
    shift = ground_character(arm_obj, boot_objs)
    print(f"Built {len(part_objs)} parts on 22-bone Dual-Quaternion Armature; grounded Z shift = {-shift:+.5f} m")

    # Compute exact posed world bounding box
    deps = bpy.context.evaluated_depsgraph_get()
    bmin = Vector((1e9, 1e9, 1e9))
    bmax = Vector((-1e9, -1e9, -1e9))
    for o in part_objs:
        eo = o.evaluated_get(deps)
        me = eo.to_mesh()
        mw = eo.matrix_world
        for v in me.vertices:
            wp = mw @ v.co
            bmin.x = min(bmin.x, wp.x); bmin.y = min(bmin.y, wp.y); bmin.z = min(bmin.z, wp.z)
            bmax.x = max(bmax.x, wp.x); bmax.y = max(bmax.y, wp.y); bmax.z = max(bmax.z, wp.z)
        eo.to_mesh_clear()
    print(
        f"Posed world bbox (m): X=[{bmin.x:.4f}..{bmax.x:.4f}] ({bmax.x-bmin.x:.3f}m), "
        f"Y=[{bmin.y:.4f}..{bmax.y:.4f}] ({bmax.y-bmin.y:.3f}m), "
        f"Z=[{bmin.z:.4f}..{bmax.z:.4f}] ({bmax.z-bmin.z:.3f}m)"
    )

    # Export clean .glb (rigged & posed!) and .obj (posed mesh!)
    if not args.no_export:
        bpy.ops.object.select_all(action="DESELECT")
        arm_obj.select_set(True)
        for o in part_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = arm_obj

        glb_path = os.path.join(script_dir, "exoplanet_pioneer.glb")
        bpy.ops.export_scene.gltf(
            filepath=glb_path,
            export_format="GLB",
            use_selection=True,
            export_apply=False,
            export_skins=True,
            export_all_influences=False,
            export_rest_position_armature=False,
            export_animations=False,
            export_materials="EXPORT",
            export_vertex_color="MATERIAL",
            export_normals=True,
            export_yup=True,
        )
        print(f"Exported rigged GLB: {glb_path}")

        # Export posed static OBJ (apply modifiers during export)
        bpy.ops.object.select_all(action="DESELECT")
        for o in part_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = part_objs[0]
        obj_path = os.path.join(script_dir, "exoplanet_pioneer.obj")
        bpy.ops.wm.obj_export(
            filepath=obj_path,
            export_selected_objects=True,
            apply_modifiers=True,
            export_materials=True,
            export_colors=True,
            export_normals=True,
            path_mode="RELATIVE",
            forward_axis="NEGATIVE_Z",
            up_axis="Y",
        )
        print(f"Exported posed OBJ: {obj_path}")

    studio_col = setup_studio(scene)
    samples = 24 if args.fast else args.samples
    configure_render(scene, samples=samples, use_gpu=args.gpu)
    configure_freestyle(scene, char_col, enabled=(not args.no_outline))

    mid_z = 0.5 * (bmin.z + bmax.z)
    cams = {
        "front":         make_camera("Cam_Front",         studio_col, (0.0, -5.0, mid_z), (0.0, 0.0, mid_z), ortho_scale=2.04),
        "side_right":    make_camera("Cam_Side_Right",    studio_col, (-5.0, 0.0, mid_z), (0.0, 0.0, mid_z), ortho_scale=2.04),
        "side_left":     make_camera("Cam_Side_Left",     studio_col, (5.0, 0.0, mid_z),  (0.0, 0.0, mid_z), ortho_scale=2.04),
        "back":          make_camera("Cam_Back",          studio_col, (0.0, 5.0, mid_z),  (0.0, 0.0, mid_z), ortho_scale=2.04),
        "iso_front":     make_camera("Cam_Iso_Front",     studio_col, (3.2, -3.6, 2.55),  (0.0, 0.0, 0.88),  ortho_scale=2.12),
        "iso_back":      make_camera("Cam_Iso_Back",      studio_col, (-3.2, 3.6, 2.40),  (0.0, 0.0, 0.88),  ortho_scale=2.12),
        "closeup_head":  make_camera("Cam_Closeup_Head",  studio_col, (0.65, -2.5, 1.72), (0.0, 0.0, 1.56),  ortho_scale=0.58),
        "closeup_torso": make_camera("Cam_Closeup_Torso", studio_col, (0.0, -3.0, 1.15),  (0.0, 0.0, 1.12),  ortho_scale=0.88),
        "closeup_back":  make_camera("Cam_Closeup_Back",  studio_col, (0.0, 3.0, 1.18),   (0.0, 0.0, 1.15),  ortho_scale=0.88),
        "closeup_boots": make_camera("Cam_Closeup_Boots", studio_col, (1.4, -2.2, 0.45),  (0.0, 0.0, 0.16),  ortho_scale=0.68),
    }
    scene.camera = cams["iso_front"]

    blend_path = os.path.join(script_dir, "exoplanet_pioneer.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved: {blend_path}")

    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    if args.fast:
        render_plan = [
            ("front", 540, 960),
            ("side_right", 540, 960),
            ("back", 540, 960),
            ("iso_front", 580, 960),
            ("closeup_head", 640, 640),
            ("closeup_back", 640, 640),
            ("closeup_boots", 640, 480),
        ]
    else:
        render_plan = [
            ("front", 800, 1400),
            ("side_right", 800, 1400),
            ("side_left", 800, 1400),
            ("back", 800, 1400),
            ("iso_front", 880, 1400),
            ("iso_back", 880, 1400),
            ("closeup_head", 960, 960),
            ("closeup_torso", 960, 960),
            ("closeup_back", 960, 960),
            ("closeup_boots", 960, 720),
        ]

    want = {v.strip() for v in args.views.split(",") if v.strip()} if args.views else None
    for cname, rw, rh in render_plan:
        if want is not None and cname not in want:
            continue
        scene.camera = cams[cname]
        scene.render.resolution_x = rw
        scene.render.resolution_y = rh
        scene.render.resolution_percentage = 100
        if scene.render.use_freestyle:
            # Keep ink weight crisp on both previews and close-ups (never collapses below ~0.95 px!)
            scene.render.line_thickness = max(0.95, rh / 1000.0)
        out_png = os.path.join(render_dir, f"{cname}{args.suffix}.png")
        scene.render.filepath = out_png
        bpy.ops.render.render(write_still=True)
        print(f"Rendered: {out_png}")

    if args.also_raw and not args.no_outline:
        scene.render.use_freestyle = False
        scene.view_layers[0].use_freestyle = False
        for cname, rw, rh in (("front", 800, 1400), ("iso_front", 880, 1400)):
            scene.camera = cams[cname]
            scene.render.resolution_x = rw
            scene.render.resolution_y = rh
            out_png = os.path.join(render_dir, f"{cname}_raw_pbr.png")
            scene.render.filepath = out_png
            bpy.ops.render.render(write_still=True)
            print(f"Rendered: {out_png}")


if __name__ == "__main__":
    main()
