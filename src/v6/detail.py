"""Render matching close-ups of the actual animated meshes in Blender."""
from pathlib import Path
import os
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src/v2/ultra'))
import studio

VIEWS = [
    # name, frame, azimuth, elevation, vertical span, target (voxel units)
    ('helmet', 5, 46, 21, 40, (2, -6, 136)),
    ('sleeve', 6, 56, 10, 46, (22, 1, 101)),
    ('knee', 5, 23, 6, 41, (10, -13, 44)),
    ('trousers', 1, 149, 7, 50, (-7, 8, 57)),
    ('calf', 10, 118, 9, 38, (10, 9, 34)),
]


def render(clip, output):
    output.mkdir(exist_ok=True,parents=True)
    os.chdir(output)
    bpy.ops.wm.open_mainfile(filepath=str(clip))
    studio.accelerate()
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 640,800
    sc.render.resolution_percentage = 100
    sc.render.use_persistent_data = True
    sc.cycles.samples = 32
    sc.cycles.max_bounces = 4
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    for name,frame,az,el,height,target in VIEWS:
        sc.frame_set(frame)
        sc.camera = studio.camera('Detail '+name,az,el,height,target)
        sc.render.filepath = str(output/(name+'.png'))
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    out = ROOT/'build/v6/details'
    if '--after' not in sys.argv:
        render(ROOT/'assets/v5/V5.1-parts.blend',out/'before')
    if '--before' not in sys.argv:
        render(ROOT/'build/v6/V6.1-parts.blend',out/'after')
