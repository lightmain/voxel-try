"""Self-contained Cycles studio for V5.1-motorbike, matching V2-ultra / V5.1 lighting."""
from math import cos, radians, sin
from pathlib import Path

import bpy
from mathutils import Vector

from forge import group, material, mesh

# (azimuth_deg from -Y toward +X, elevation_deg, ortho_scale_cm, target_cm)
# Note: in Blender ortho cameras, ortho_scale is the LONGER dimension of the image.
VIEWS = {
    'Front':       (  0.0,  1.0, 158.0, (0.0,   0.0, 68.0)),
    'Side':        ( 90.0,  1.0, 232.0, (0.0,   0.0, 68.0)),
    'Back':        (180.0,  1.0, 158.0, (0.0,   0.0, 68.0)),
    'Overhead':    ( 42.0, 28.0, 224.0, (0.0,   2.0, 66.0)),
    'RearIso':     (140.0, 24.0, 220.0, (0.0,   8.0, 66.0)),
    'CloseFront':  ( 28.0, 10.0,  96.0, (0.0, -56.0, 88.0)),
    'CloseEngine': ( 80.0,  8.0,  98.0, (8.0,   2.0, 50.0)),
    'CloseRear':   (148.0, 14.0, 104.0, (0.0,  76.0, 74.0)),
}


def finishes():
    """Subtle procedural micro-grain roughness/bump matching V2-ultra."""
    matte = {'coal', 'rubber', 'sidewall', 'black'}
    skip = {'lamp', 'amber', 'tail', 'windshield', 'mirror'}
    for mat in bpy.data.materials:
        if not mat.node_tree or not mat.users or mat.name in skip:
            continue
        nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
        bs = nodes.get('Principled BSDF')
        if not bs or bs.inputs['Normal'].is_linked or bs.inputs['Emission Strength'].default_value:
            continue
        if bs.inputs['Base Color'].is_linked or bs.inputs['Roughness'].is_linked:
            continue
        soft = mat.name in matte
        geo = nodes.new('ShaderNodeTexCoord')
        grain = nodes.new('ShaderNodeTexNoise')
        grain.inputs['Scale'].default_value = 7.5 if soft else 4.5
        grain.inputs['Detail'].default_value = 2.0
        link(geo.outputs['Object'], grain.inputs['Vector'])
        bump = nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.22 if soft else 0.14
        bump.inputs['Distance'].default_value = 0.018 if soft else 0.010
        link(grain.outputs['Fac'], bump.inputs['Height'])
        link(bump.outputs['Normal'], bs.inputs['Normal'])
        shift = nodes.new('ShaderNodeMapRange')
        rough = bs.inputs['Roughness'].default_value
        shift.inputs['To Min'].default_value = max(0.0, rough - 0.09)
        shift.inputs['To Max'].default_value = min(1.0, rough + 0.10)
        link(grain.outputs['Fac'], shift.inputs['Value'])
        link(shift.outputs[0], bs.inputs['Roughness'])


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = 'V5.1-motorbike | Source'
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 0.01
    sc.unit_settings.length_unit = 'CENTIMETERS'
    bpy.context.preferences.filepaths.save_version = 0
    sc.render.engine = 'CYCLES'
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.cycles.samples = 36
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 6
    sc.cycles.transparent_max_bounces = 6
    sc.cycles.sample_clamp_indirect = 3.5
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.resolution_x, sc.render.resolution_y = 1440, 1080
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


def camera(name, azimuth, elevation, ortho_scale, target, dist=540.0):
    cams = group('Studio | Cameras')
    data = bpy.data.cameras.new(name)
    data.type = 'ORTHO'
    data.ortho_scale = ortho_scale
    data.clip_end = 6000.0
    ob = bpy.data.objects.new(name, data)
    cams.objects.link(ob)
    a, b = radians(azimuth), radians(elevation)
    ob.location = Vector(target) + dist * Vector((cos(b) * sin(a), -cos(b) * cos(a), sin(b)))
    aim(ob, target)
    return ob


def setup():
    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new('Daylight')
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.86, 0.88, 1.0, 1.0)
    bg.inputs['Strength'].default_value = 0.28

    lights = group('Studio | Softboxes')

    def area(name, loc, size, watts, color, target=(0, 0, 68)):
        light = bpy.data.lights.new(name, 'AREA')
        light.energy = watts * 0.78
        light.shape = 'RECTANGLE'
        light.size, light.size_y = size
        light.color = color
        ob = bpy.data.objects.new(name, light)
        lights.objects.link(ob)
        ob.location = loc
        aim(ob, target)

    # Broad balanced softboxes framing the ~210 cm long motorcycle
    area('Key',        ( 220, -210, 320), (160, 160), 1240000, (1.00, 0.93, 0.85))
    area('Sky',        (-210, -140, 240), (160, 220),  440000, (0.80, 0.86, 1.00))
    area('Edge',       (-140,  220, 290), (160, 160), 1120000, (1.00, 0.91, 0.80))
    area('Bounce',     ( 240,  190, 150), (140, 200),  390000, (0.82, 0.88, 1.00))
    area('FrontStrip', (   0, -270, 125), (220,  36),  135000, (1.00, 0.95, 0.88))
    area('BackStrip',  (   0,  270, 125), (220,  36),  125000, (1.00, 0.95, 0.90))

    group('Studio | Ground')
    floor = mesh(
        'Ground',
        [(-15000, -15000, -0.04), (15000, -15000, -0.04),
         (15000, 15000, -0.04), (-15000, 15000, -0.04)],
        [(0, 1, 2, 3)],
        material('Studio paper', 'f0ece4', 0.0, 0.85),
        False,
    )
    floor.is_shadow_catcher = True

    sc.render.film_transparent = True
    comp = sc.compositing_node_group = bpy.data.node_groups.new('V5.1-motorbike | Print', 'CompositorNodeTree')
    comp.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    r_layers = comp.nodes.new('CompositorNodeRLayers')
    r_layers.location = (-720, 0)
    glow = comp.nodes.new('CompositorNodeGlare')
    glow.location = (-440, 0)
    glow.inputs['Type'].default_value = 'Fog Glow'
    glow.inputs['Threshold'].default_value = 2.0
    glow.inputs['Size'].default_value = 0.34
    glow.inputs['Strength'].default_value = 0.56
    over = comp.nodes.new('CompositorNodeAlphaOver')
    over.location = (-100, 0)
    # Warm off-white paper tone matching the reference sheet under AgX
    over.inputs['Background'].default_value = (2.42, 2.34, 2.16, 1.0)
    out_node = comp.nodes.new('NodeGroupOutput')
    out_node.location = (160, 0)
    comp.links.new(r_layers.outputs[0], glow.inputs[0])
    comp.links.new(glow.outputs[0], over.inputs['Foreground'])
    comp.links.new(over.outputs[0], out_node.inputs[0])

    for name, params in VIEWS.items():
        camera(name, *params)
    sc.camera = bpy.data.objects['Overhead']

    for col in bpy.data.collections:
        if col.name.startswith('Studio |'):
            for ob in col.objects:
                ob.hide_set(True)

    for screen in bpy.data.screens:
        for area_ui in screen.areas:
            if area_ui.type == 'VIEW_3D':
                space = area_ui.spaces.active
                space.clip_end = 6000.0
                space.shading.color_type = 'MATERIAL'
                space.shading.light = 'STUDIO'
                space.shading.type = 'SOLID'
                space.shading.show_cavity = True
                space.shading.cavity_type = 'WORLD'
                space.shading.curvature_ridge_factor = 0.6
                space.overlay.show_floor = False
                space.overlay.show_axis_x = False
                space.overlay.show_axis_y = False
                space.overlay.show_cursor = False
                space.overlay.show_relationship_lines = False
                space.overlay.show_extras = False
                rv = space.region_3d
                rv.view_distance = 320.0
                rv.view_location = (0.0, 0.0, 68.0)
                rv.view_rotation = sc.camera.rotation_euler.to_quaternion()
                rv.view_perspective = 'ORTHO'


def render(path, view, w, h, samples=28):
    sc = bpy.context.scene
    sc.camera = bpy.data.objects[view]
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.cycles.samples = samples
    sc.render.filepath = str(Path(path).resolve())
    bpy.ops.render.render(write_still=True)
