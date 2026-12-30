"""Build the V7.2 precision flat-shaded low-poly character, verify manifold & flat
shading, export .blend/.glb, and render four-view + closeups + side-by-side
reference comparison against assets/reference/person.webp.

Run via Blender in background mode:
    blender --background --factory-startup --python-exit-code 1 --python src/v7/build.py [-- --preview]
"""
from math import cos, radians, sin
import os
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'build/v7'
sys.path.insert(0, str(HERE))

import arms
import backpack
import boots
import head
import legs
import poly
import torso

VIEWS = {
    'Front':         (0,    0.5, 200, (0, 0, 90)),
    'Side':          (90,   0.5, 200, (0, 2, 90)),
    'Back':          (180,  0.5, 200, (0, 0, 90)),
    'Overhead':      (42,  35.0, 184, (0, 0, 90)),
    'CloseupHead':   (24,   6.0,  42, (0, -1, 163)),
    'CloseupTorso':  (0,    2.0,  68, (0, -2, 122)),
    'CloseupBack':   (180,  2.0,  68, (0,  6, 124)),
    'CloseupLegs':   (28,   8.0,  96, (0,  0,  46)),
    'Full':          (28,   7.0, 202, (0, 0, 90)),
}


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = 'V7 | LowPoly'
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 0.01
    sc.unit_settings.length_unit = 'CENTIMETERS'
    bpy.context.preferences.filepaths.save_version = 0
    sc.render.engine = 'CYCLES'
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.cycles.samples = 32
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.sample_clamp_indirect = 3.0
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    return sc


def accelerate():
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for backend in ('OPTIX', 'CUDA', 'METAL', 'HIP'):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
        except (TypeError, RuntimeError):
            continue
        if any(d.type == backend for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == backend
            bpy.context.scene.cycles.device = 'GPU'
            if backend == 'OPTIX':
                bpy.context.scene.cycles.denoiser = 'OPTIX'
            break


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def setup_studio(sc):
    sc.world = bpy.data.worlds.new('V7 | Daylight')
    bg = sc.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.86, 0.88, 1.0, 1.0)
    bg.inputs['Strength'].default_value = 0.30

    studio_col = bpy.data.collections.new('Studio')
    sc.collection.children.link(studio_col)

    def area(name, loc, size, watts, color, target=(0, 0, 102)):
        light = bpy.data.lights.new(name, 'AREA')
        light.energy = watts * 0.72
        light.shape = 'RECTANGLE'
        light.size, light.size_y = size
        light.color = color
        ob = bpy.data.objects.new(name, light)
        studio_col.objects.link(ob)
        ob.location = loc
        aim(ob, target)

    area('Key',       (-145, -180, 305), (105, 110), 1120000, (1.0, 0.92, 0.84))
    area('Sky',       ( 185, -120, 210), (100, 195),  380000, (0.80, 0.86, 1.0))
    area('Rim',       (  75,  148, 265), (110, 112), 1200000, (1.0, 0.90, 0.78))
    area('Bounce',    (-160,  140, 130), ( 96, 165),  360000, (0.80, 0.87, 1.0))
    area('FrontFill', ( -20, -210, 132), (170,  26),  110000, (1.0, 0.94, 0.87))

    # Shadow catcher ground
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in [(-5000, -5000, -0.02), (5000, -5000, -0.02),
                                    (5000, 5000, -0.02), (-5000, 5000, -0.02)]]
    bm.faces.new(vs)
    gdata = bpy.data.meshes.new('Ground')
    bm.to_mesh(gdata)
    bm.free()
    gdata.materials.append(poly.material('StudioPaper', 'ede8e6', 0.0, 0.85))
    ground = bpy.data.objects.new('Ground', gdata)
    ground.is_shadow_catcher = True
    studio_col.objects.link(ground)

    # Subtle fog glow on lamps + crisp off-white paper backdrop matching person.webp
    sc.render.film_transparent = True
    comp = sc.compositing_node_group = bpy.data.node_groups.new('V7 | Print', 'CompositorNodeTree')
    comp.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    r_layers = comp.nodes.new('CompositorNodeRLayers')
    r_layers.location = (-600, 0)
    glow = comp.nodes.new('CompositorNodeGlare')
    glow.location = (-340, 0)
    glow.inputs['Type'].default_value = 'Fog Glow'
    glow.inputs['Threshold'].default_value = 2.6
    glow.inputs['Size'].default_value = 0.36
    glow.inputs['Strength'].default_value = 0.76
    over = comp.nodes.new('CompositorNodeAlphaOver')
    over.location = (-80, 0)
    over.inputs['Background'].default_value = (2.75, 2.54, 2.62, 1.0)
    out_node = comp.nodes.new('NodeGroupOutput')
    out_node.location = (160, 0)
    comp.links.new(r_layers.outputs[0], glow.inputs[0])
    comp.links.new(glow.outputs[0], over.inputs['Foreground'])
    comp.links.new(over.outputs[0], out_node.inputs[0])

    for name, (az, el, h, target) in VIEWS.items():
        cdata = bpy.data.cameras.new(name)
        cdata.type = 'ORTHO'
        cdata.ortho_scale = h
        cdata.clip_end = 5000
        cam = bpy.data.objects.new(name, cdata)
        studio_col.objects.link(cam)
        a, b = radians(az), radians(el)
        cam.location = Vector(target) + 440.0 * Vector((cos(b) * sin(a), -cos(b) * cos(a), sin(b)))
        aim(cam, target)
    sc.camera = bpy.data.objects['Full']

    for ob in studio_col.objects:
        ob.hide_set(True)


def verify_character(root_col):
    objs = [o for o in root_col.all_objects if o.type == 'MESH']
    total_polys = 0
    total_tris = 0
    total_verts = 0
    z_min, z_max = 1e9, -1e9
    non_manifold = []

    bpy.context.view_layer.update()
    for obj in objs:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        total_verts += len(bm.verts)
        total_polys += len(bm.faces)
        total_tris += sum(max(1, len(f.verts) - 2) for f in bm.faces)
        zs = [v.co.z for v in bm.verts]
        z_min = min(z_min, min(zs))
        z_max = max(z_max, max(zs))
        if not all(e.is_manifold for e in bm.edges):
            non_manifold.append(obj.name)
        assert all(not f.smooth for f in bm.faces), f'Smooth face found in {obj.name}'
        bm.free()

    print(f'V7 LowPoly stats: {len(objs)} meshes, {total_verts} verts, '
          f'{total_polys} polys, {total_tris} tris, z=[{z_min:.2f}, {z_max:.2f}] cm')
    assert not non_manifold, f'Non-manifold objects: {non_manifold}'
    assert abs(z_min) < 0.05, f'Expected feet at z=0, got {z_min:.2f}'
    assert 178.0 <= z_max <= 182.0, f'Expected height ~180 cm, got {z_max:.2f}'


def _render_to(sc, cam_name, path, w, h, samples=24):
    sc.camera = bpy.data.objects[cam_name]
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.cycles.samples = samples
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def render_previews(sc):
    accelerate()
    w, h = 480, 960
    sheet = np.empty((h, 4 * w, 3), dtype=np.float32)

    for i, name in enumerate(('Front', 'Side', 'Back', 'Overhead')):
        path = OUT / f'{name.lower()}.png'
        _render_to(sc, name, path, w, h, samples=20)
        im = bpy.data.images.load(str(path), check_existing=False)
        px = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(px)
        sheet[:, i * w:(i + 1) * w] = px.reshape(h, w, 4)[:, :, :3]
        bpy.data.images.remove(im)

    rgba = np.ones((h, 4 * w, 4), dtype=np.float32)
    rgba[:, :, :3] = sheet
    out_im = bpy.data.images.new('V7_views', 4 * w, h, alpha=False)
    out_im.pixels.foreach_set(rgba.ravel())
    out_im.filepath_raw = str(OUT / 'views.png')
    out_im.file_format = 'PNG'
    out_im.save()
    bpy.data.images.remove(out_im)

    # Focused inspection closeups
    _render_to(sc, 'CloseupHead',  OUT / 'closeup_head.png',  720, 720, samples=28)
    _render_to(sc, 'CloseupTorso', OUT / 'closeup_torso.png', 720, 780, samples=24)
    _render_to(sc, 'CloseupBack',  OUT / 'closeup_back.png',  720, 780, samples=24)
    _render_to(sc, 'CloseupLegs',  OUT / 'closeup_legs.png',  720, 840, samples=24)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    os.chdir(OUT)
    sc = reset_scene()
    root_col, _ = poly.init_root('V7 | LowPoly')

    head.build()
    torso.build()
    backpack.build()
    arms.build()
    legs.build()
    boots.build()

    verify_character(root_col)
    setup_studio(sc)

    blend_path = OUT / 'V7-lowpoly.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), compress=True)

    # Export clean GLB (character only)
    for ob in bpy.data.objects:
        ob.select_set(False)
    for ob in root_col.all_objects:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT / 'V7-lowpoly.glb'),
        use_selection=True,
        export_format='GLB',
        export_apply=True,
    )
    print('Exported:', blend_path, 'and V7-lowpoly.glb')

    if '--preview' in sys.argv:
        render_previews(sc)


if __name__ == '__main__':
    main()
