"""Build the editable cel portraits, reopen them and render with Cycles."""
from math import sin, cos, pi
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT/'build/v5/cel'
sys.path[:0] = [str(HERE),str(HERE.parent/'bust'),str(HERE.parent)]
from build import studio,view,accelerate
from geom import group,xyz,rgba
from portrait import Head
import copper,indigo,gaze,costume,comms,ink

ANGLES = dict(front=(0,1),three=(32,3),profile=(-90,0),left=(-32,3),back=(157,7))
LOOK = xyz((0,0,403))
SPAN = 366
VERSIONS = ['V5.1-withface-cel','V5.1-withface-anime-cel']


def setup(title):
    sc = studio(title)
    for lamp in list(bpy.data.lights):
        bpy.data.lights.remove(lamp,do_unlink=True)
    sc.cycles.samples = 32
    sc.cycles.preview_samples = 8
    sc.cycles.max_bounces = 1
    sc.cycles.use_denoising = sc.cycles.use_preview_denoising = False
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.transparent_max_bounces = 64
    sc.render.filter_size = 1.30
    sc.render.dither_intensity = 0
    sc.world.node_tree.nodes['Background.001'].inputs[0].default_value = rgba('EBEFF5')
    return sc


def compose(sc,pair=False):
    view(sc,0 if pair else 19,2,SPAN*2 if pair else SPAN,LOOK)
    sc.render.resolution_x = 2400 if pair else 1200
    sc.render.resolution_y = 1200
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space = area.spaces.active
            space.shading.light = 'FLAT'
            space.shading.show_backface_culling = True
            space.shading.background_type = 'VIEWPORT'
            space.shading.background_color = rgba('EBEFF5')[:3]
            space.shading.type = 'MATERIAL'
            space.shading.use_scene_world = True
            space.shading.use_scene_world_render = True
            space.region_3d.view_distance = 555 if pair else 419
            space.region_3d.view_rotation = sc.camera.rotation_euler.to_quaternion()
            space.region_3d.view_location = LOOK
            space.region_3d.view_perspective = 'ORTHO'
            space.clip_end = 5000


def verify(sc,number):
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sh = area.spaces.active.shading
            print('Viewport',sh.type,sh.show_backface_culling,sh.light,flush=True)
    graph = bpy.context.evaluated_depsgraph_get()
    counts = [0,0,0]
    for obj in sc.objects:
        if obj.type!='MESH':
            continue
        m = obj.evaluated_get(graph).data
        assert len(m.polygons) and m.color_attributes.active_color, obj.name
        pts = np.empty(3*len(m.vertices),'f')
        m.vertices.foreach_get('co',pts)
        assert np.isfinite(pts).all(), obj.name
        idx = np.empty(len(m.polygons),'i')
        m.polygons.foreach_get('material_index',idx)
        assert idx.min()>=0 and idx.max()<len(m.materials), obj.name
        counts[0] += 1
        counts[1] += len(m.vertices)
        counts[2] += len(m.polygons)
    for start,n in [('Iris |',2),('Sleeve',2),('Face |',1),('Comms | Ceramic',1)]:
        assert sum(o.name.startswith(start) for o in sc.objects)==n*number, start
    assert not bpy.data.libraries
    assert not any(i.source=='FILE' and i.users and not i.packed_file for i in bpy.data.images)
    print('Verified',sc.name,'objects, vertices, polygons',counts,flush=True)


def reopen(sc,name,pair=False):
    compose(sc,pair)
    path = OUT/(name+'.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    verify(sc,2 if pair else 1)
    if '--cpu' not in sys.argv:
        accelerate(sc)
    sc.render.use_persistent_data = True
    return sc


def single(blue):
    title = VERSIONS[blue]
    sc = setup(title)
    hair = group('03 | Hair')
    (indigo if blue else copper).build()
    bpy.context.view_layer.update()
    head = Head(blue)
    head.build(hair.objects)
    gaze.build(head)
    radio = group('04 | Communications')
    comms.build(blue)
    for part in radio.objects:
        part.location += Vector((2,3,-4))
    group('05 | Uniform')
    costume.build(blue)
    bpy.context.view_layer.update()
    ink.style(sc,blue)
    return reopen(sc,title)


def comparison():
    sc = setup('Cel | Side by side')
    for name,dx in zip(VERSIONS,(-169,169)):
        parent = group(name)
        root = bpy.data.objects.new(name,None)
        parent.objects.link(root)
        root.empty_display_size = 15
        root.location.x = dx
        with bpy.data.libraries.load(str(OUT/(name+'.blend')),link=False) as (source,target):
            target.collections = [n for n in source.collections if n[:2].isnumeric()]
        assert len(target.collections)==5
        for coll in target.collections:
            parent.children.link(coll)
            for ob in coll.objects:
                ob.parent = root
    sc = reopen(sc,'compare',True)
    sc.cycles.samples = 10
    sc.render.resolution_percentage = 48
    sc.render.filepath = str(OUT/'joint-check.png')
    bpy.ops.render.render(write_still=True)


def render(sc,name,angle,res,samples,span=SPAN,centre=LOOK):
    view(sc,*angle,span,centre)
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.cycles.samples = samples
    sc.render.filepath = str(OUT/(name+'.png'))
    print('Rendering',name,flush=True)
    bpy.ops.render.render(write_still=True)


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    draft = '--draft' in sys.argv
    for i,tag in enumerate(['red','blue']):
        sc = single(bool(i))
        for key,angle in ANGLES.items():
            if draft and key=='back':
                continue
            render(sc,tag+'-'+key,angle,700 if draft else 1200,8 if draft else 32)
        if '--orbit' in sys.argv:
            (OUT/'frames').mkdir(exist_ok=True)
            for frame in range(120):
                t = 2*pi*frame/120
                render(sc,f'frames/{tag}-{frame:03}',(93*sin(t),2.4*cos(t)),560,12)
    comparison()


if __name__=='__main__':
    main()
