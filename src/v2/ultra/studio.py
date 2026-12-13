"""Self-contained studio for the V2-ultra mesh. No external texture files."""
from pathlib import Path

import bpy
from mathutils import Vector
from math import radians, sin, cos
from forge import group, mesh, material

# Azimuth from front, elevation, height of frame in cm, camera target.
VIEWS = {
    'Front': (0, 2.0, 200, (0, 0, 90)),
    'Side': (90, 2.0, 200, (0, 1, 90)),
    'Back': (180, 2.0, 200, (0, 0, 90)),
    'Overhead': (40, 36, 184, (0, 0, 90)),
    'Portrait': (32, 9, 100, (0, -2, 137)),
    'Pack': (145, 15, 103, (0, 6, 130)),
    'Full': (28, 7, 202, (0, 0, 90)),
}


def finishes():
    """Fine-grained cast paint and fabric, mapped in local centimetres."""
    textile = {'cloth', 'coal', 'web', 'seam', 'leather', 'gold', 'canvas', 'tape'}
    for mat in bpy.data.materials:
        if not mat.node_tree or not mat.users:
            continue
        nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
        bs = nodes.get('Principled BSDF')
        if not bs or bs.inputs['Normal'].is_linked or bs.inputs['Emission Strength'].default_value:
            continue
        if bs.inputs['Base Color'].is_linked or bs.inputs['Roughness'].is_linked:
            continue
        soft = mat.name in textile
        if soft:
            bs.inputs['Sheen Weight'].default_value = .05
            bs.inputs['Sheen Roughness'].default_value = .65
        geo = nodes.new('ShaderNodeTexCoord')
        geo.location = (-1050, -100)
        grain = nodes.new('ShaderNodeTexNoise')
        grain.location = (-800, -80)
        grain.inputs['Scale'].default_value = 9.0 if soft else 5.0
        grain.inputs['Detail'].default_value = 2.0
        link(geo.outputs['Object'], grain.inputs['Vector'])
        bump = nodes.new('ShaderNodeBump')
        bump.location = (-300, -270)
        bump.inputs['Strength'].default_value = .33 if soft else .21
        bump.inputs['Distance'].default_value = .024 if soft else .011
        link(grain.outputs['Fac'], bump.inputs['Height'])
        link(bump.outputs['Normal'], bs.inputs['Normal'])
        shift = nodes.new('ShaderNodeMapRange')
        shift.location = (-520, 140)
        rough = bs.inputs['Roughness'].default_value
        shift.inputs['To Min'].default_value = max(0, rough-.11)
        shift.inputs['To Max'].default_value = min(1, rough+.12)
        link(grain.outputs['Fac'], shift.inputs['Value'])
        link(shift.outputs[0], bs.inputs['Roughness'])


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = 'V2-ultra'
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = .01
    sc.unit_settings.length_unit = 'CENTIMETERS'
    bpy.context.preferences.filepaths.save_version = 0
    sc.render.engine = 'CYCLES'
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 5
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 3
    sc.cycles.sample_clamp_indirect = 3
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1620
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
            break


def aim(obj, target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()


def camera(name, azimuth, elevation, height, target):
    cams = group('Studio | Cameras')
    data = bpy.data.cameras.new(name)
    data.type = 'ORTHO'
    data.ortho_scale = height
    data.clip_end = 5000
    ob = bpy.data.objects.new(name, data)
    cams.objects.link(ob)
    a, b = radians(azimuth), radians(elevation)
    ob.location = Vector(target) + 440*Vector((cos(b)*sin(a), -cos(b)*cos(a), sin(b)))
    aim(ob, target)
    return ob


def setup():
    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new('Daylight')
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (.83, .85, 1, 1)
    bg.inputs['Strength'].default_value = .24
    lights = group('Studio | Softboxes')
    def area(name, loc, size, watts, color, target=(0,0,105)):
        light = bpy.data.lights.new(name, 'AREA')
        light.energy = watts*.73
        light.shape = 'RECTANGLE'
        light.size, light.size_y = size
        light.color = color
        ob = bpy.data.objects.new(name, light)
        lights.objects.link(ob)
        ob.location = loc
        aim(ob, target)
    area('Key', (-138,-178,310), (108,112), 1070000, (1,.91,.83))
    area('Sky', (179,-120,210), (102,198), 350000, (.79,.85,1))
    area('Edge', (70,140,264), (110,112), 1240000, (1,.89,.77))
    area('Bounce', (-160,140,130), (96,165), 343000, (.79,.86,1))
    area('Soft strip', (-23,-198,132), (170,24), 96000, (1,.94,.86))
    group('Studio | Ground')
    # A shadow catcher keeps the neutral paper background even at grazing angles.
    floor = mesh('Ground', [(-15000,-15000,-.04), (15000,-15000,-.04),
                           (15000,15000,-.04), (-15000,15000,-.04)], [(0,1,2,3)],
                 material('Studio paper', 'ede8e6', 0, .85), False)
    floor.is_shadow_catcher = True
    sc.render.film_transparent = True
    comp = sc.compositing_node_group = bpy.data.node_groups.new('V2-ultra | Print', 'CompositorNodeTree')
    comp.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    render = comp.nodes.new('CompositorNodeRLayers')
    render.location = (-720, 0)
    glow = comp.nodes.new('CompositorNodeGlare')
    glow.location = (-440,0)
    glow.inputs['Type'].default_value = 'Fog Glow'
    glow.inputs['Threshold'].default_value = 2.8
    glow.inputs['Size'].default_value = .36
    glow.inputs['Strength'].default_value = .76
    over = comp.nodes.new('CompositorNodeAlphaOver')
    over.location = (-100,0)
    over.inputs['Background'].default_value = (2.75,2.54,2.62,1.)
    out = comp.nodes.new('NodeGroupOutput')
    out.location = (150,0)
    comp.links.new(render.outputs[0], glow.inputs[0])
    comp.links.new(glow.outputs[0], over.inputs['Foreground'])
    comp.links.new(over.outputs[0], out.inputs[0])
    for name, params in VIEWS.items():
        camera(name,*params)
    sc.camera = bpy.data.objects['Full']
    for col in bpy.data.collections:
        if col.name.startswith('Studio |'):
            for ob in col.objects:
                ob.hide_set(True)
    for screen in bpy.data.screens:
        for area_ui in screen.areas:
            if area_ui.type == 'VIEW_3D':
                space = area_ui.spaces.active
                space.clip_end = 5000
                space.shading.color_type = 'MATERIAL'
                space.shading.light = 'STUDIO'
                space.shading.type = 'SOLID'
                space.shading.show_cavity = True
                space.shading.cavity_type = 'WORLD'
                space.shading.curvature_ridge_factor = .6
                space.overlay.show_overlays = True
                space.overlay.show_floor = False
                space.overlay.show_axis_x = False
                space.overlay.show_axis_y = False
                space.overlay.show_cursor = False
                space.overlay.show_relationship_lines = False
                space.overlay.show_extras = False
                rv = space.region_3d
                rv.view_distance = 300
                rv.view_location = (0,0,90)
                rv.view_rotation = sc.camera.rotation_euler.to_quaternion()
                rv.view_perspective = 'ORTHO'


def render(path, view, w, h, samples=32):
    sc = bpy.context.scene
    sc.camera = bpy.data.objects[view]
    sc.render.resolution_x, sc.render.resolution_y = w,h
    sc.cycles.samples = samples
    sc.render.filepath = str(Path(path).resolve())
    bpy.ops.render.render(write_still=True)
