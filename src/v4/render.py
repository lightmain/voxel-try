"""Render synchronised front three-quarter and side views of one walk cycle."""
import os
import sys
from pathlib import Path
import bpy

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'v2/ultra'))
sys.path.insert(0,str(here))
import studio
from motion import STRIDE

out = here.parents[1]/'build/v4'
custom = '--clip' in sys.argv
voxels = '--voxels' in sys.argv or custom
if custom:
    clip = here.parents[1]/sys.argv[sys.argv.index('--clip')+1]
    out = clip.parent
elif voxels:
    out = out/'voxels'
preview = out/'preview' if voxels else out
if '--preview-dir' in sys.argv:
    preview = here.parents[1]/sys.argv[sys.argv.index('--preview-dir')+1]
frames = preview/'frames'
frames.mkdir(parents=True,exist_ok=True)
os.chdir(preview)
if not custom:
    clip = out/('V4.3-walk.blend' if voxels else 'V4.2-walk.blend')
    if voxels and '--baseline' in sys.argv:
        clip = here.parents[1]/'assets/v4/V4.3-walk.blend'
bpy.ops.wm.open_mainfile(filepath=str(clip))
scene = bpy.context.scene
scale = .01/scene.unit_settings.scale_length if voxels else 1
floor = -.5 if voxels else 0
studio.accelerate()


def reference_marks():
    # A moving ground reference for the tracking shot. Only in the preview.
    mat = bpy.data.materials.new('Pace marks')
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (.29,.28,.31,1)
    shader.inputs['Emission Color'].default_value = (.31,.28,.29,1)
    shader.inputs['Emission Strength'].default_value = 1.1
    vertices, faces = [],[]
    for i in range(-48,49):
        for s in (-1,1):
            x = s*25
            y = i*STRIDE/12
            w = s*(8 if i%6==0 else 3.5)
            n = len(vertices)
            vertices.extend([((x+u)*scale,(y+v)*scale,floor) for u,v in [(0,-1),(w,-1),(w,1),(0,1)]])
            faces.append(tuple(range(n,n+4)))
    data = bpy.data.meshes.new('Floor scale')
    data.from_pydata(vertices,[],faces)
    data.materials.append(mat)
    ticks = bpy.data.objects.new('Floor scale',data)
    scene.collection.objects.link(ticks)
    ticks.visible_shadow = False
    ticks.location.y = 0
    ticks.keyframe_insert('location',index=1,frame=1)
    ticks.location.y = STRIDE*scale
    ticks.keyframe_insert('location',index=1,frame=scene.render.fps+1)
    for curve in ticks.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'


if '--views' not in sys.argv:
    reference_marks()
scene.render.use_persistent_data = True
scene.render.resolution_x,scene.render.resolution_y = 600,960
scene.cycles.samples = 12
if voxels and scene.cycles.device=='GPU' and bpy.context.preferences.addons['cycles'].preferences.compute_device_type=='OPTIX':
    scene.cycles.denoiser = 'OPTIX'
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = .09
scene.cycles.max_bounces = 3
scene.cycles.diffuse_bounces = 1
scene.cycles.glossy_bounces = 2
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'


def render_views():
    scene.frame_set(1)
    scene.render.resolution_x,scene.render.resolution_y = 440,640
    for name in ('Front','Side','Back','Overhead'):
        scene.camera = bpy.data.objects[name]
        if name == 'Overhead':
            scene.camera.data.ortho_scale *= 1.2  # Extended heel strike.
        scene.render.filepath = str(preview/(name+'.png'))
        bpy.ops.render.render(write_still=True)


def render_walk(tag,az,el):
    scene.camera = studio.camera('Walk '+tag,az,el,199*scale,(0,-1.75*scale,88*scale+floor))
    if '--test' in sys.argv:
        scene.cycles.samples = 6
        for f in (1,7):
            scene.frame_set(f)
            scene.render.filepath = str(out/f'test_{tag}{f}.png')
            bpy.ops.render.render(write_still=True)
    else:
        scene.render.filepath = str(frames/(tag+'##'))
        bpy.ops.render.render(animation=True)


if '--views' in sys.argv:
    render_views()
else:
    render_walk('a',32,8)
    render_walk('b',90,7)
