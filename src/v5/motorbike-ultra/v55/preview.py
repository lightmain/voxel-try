"""Render the 32-cell revision, leaving the saved rigs and cameras untouched."""
from math import tau
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from refine import OUT, TARGET, SOURCE, ride
from build import studio
from preview_motion import movie
from render import sheet


def open_scene(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    studio.accelerate()
    scene = bpy.context.scene
    scene.frame_set(1)
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = True
    return scene


def orbit():
    scene = open_scene(TARGET)
    scene.camera = studio.camera('Orbit', 42, 14, 254/ride.CELL, (0, 0, 84/ride.CELL-.5))
    pivot = bpy.data.objects.new('Camera pivot', None)
    scene.collection.objects.link(pivot)
    scene.camera.parent = pivot
    period = scene.frame_end
    scene.frame_end = 2 * period
    for frame, angle in [(1, 0), (scene.frame_end+1, tau)]:
        pivot.rotation_euler.z = angle
        pivot.keyframe_insert('rotation_euler', index=2, frame=frame)
    for curve in ride.motion.curves(pivot):
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'
    for obj in scene.objects:
        if obj.type == 'ARMATURE' and obj.animation_data and obj.animation_data.action:
            for curve in ride.motion.curves(obj):
                if len(curve.keyframe_points) > 1 and not any(m.type == 'CYCLES' for m in curve.modifiers):
                    assert tuple(curve.range()) == (1, period+1)
                    curve.modifiers.new('CYCLES')
                    curve.update()
            obj.animation_data.action.update_tag()
            obj.update_tag()

    # Check that the second lap repeats the same rider and vehicle movement.
    objects = [o for o in scene.objects if o.type == 'MESH' and o.name != 'Ground']
    def pose(frame):
        scene.frame_set(frame)
        return np.asarray([np.asarray(o.matrix_world) for o in objects])
    for i in range(1, period+1):
        np.testing.assert_allclose(pose(i), pose(i+period), rtol=0, atol=1e-4)
    scene.frame_set(1)
    scene.cycles.samples = 10
    scene.cycles.max_bounces, scene.cycles.glossy_bounces = 3, 2
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1152, 1040
    movie(scene, OUT/'orbit.mp4')


def stills():
    for label, path in [('before', str(SOURCE)+'-greedy.blend'), ('after', TARGET)]:
        scene = open_scene(path)
        studio.render(OUT/f'{label}.png', 'Overhead', 1080, 1080, 32)
        if label == 'after':
            views = []
            for view, width in [('Front', 736), ('Side', 1404), ('Back', 736)]:
                views.append(OUT/f'{view}.png')
                studio.render(views[-1], view, width, 1080, 32)
            sheet(views+[OUT/'after.png'], OUT/'views.png')
        studio.camera('Helmet', 48, 15, 78, (0, -2, 116))
        studio.render(OUT/f'helmet-{label}.png', 'Helmet', 960, 800, 32)
        for obj in scene.objects:
            if obj.name.startswith('Rider | ') and obj.type == 'MESH':
                obj.hide_render = True
        studio.camera('Engine', 79, 9, 84, (8, -17, 66))
        studio.render(OUT/f'engine-{label}.png', 'Engine', 960, 800, 32)
        studio.camera('Cases', 124, 14, 98, (9, 56, 67))
        studio.render(OUT/f'cases-{label}.png', 'Cases', 960, 800, 32)
        if label == 'after':
            studio.camera('Flank', 90, 2, 248/ride.CELL, (0, 0, 69/ride.CELL-.5))
            studio.render(OUT/'bike.png', 'Flank', 1600, 1080, 32)
    sheet([OUT/'before.png', OUT/'after.png'], OUT/'compare.png')
    for detail in ('helmet', 'engine', 'cases'):
        sheet([OUT/f'{detail}-{label}.png' for label in ('before', 'after')], OUT/f'{detail}.png')


if __name__ == '__main__':
    if '--video' in sys.argv:
        orbit()
    else:
        stills()
