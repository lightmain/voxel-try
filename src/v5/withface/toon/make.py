"""Generate, reopen and test two independently posed EEVEE portrait scenes."""
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
OUT=ROOT/'build/v5/toon'
sys.path[:0]=[str(HERE),str(HERE.parent/'cel'),str(HERE.parent/'bust'),str(HERE.parent)]
from build import studio,view
from geom import group,xyz
from anatomy import Actor
import optics,lighting,controls
import copper,indigo,costume,comms

TITLES=['V5.1-withface-toon','V5.1-withface-anime-toon']
ANGLES=dict(front=(0,1),three=(32,3),profile=(-90,1),left=(-32,3),back=(157,7))
CENTER=xyz((0,0,403))
SPAN=368


def setup(title):
    sc=studio(title)
    for lamp in list(bpy.data.lights):
        bpy.data.lights.remove(lamp,do_unlink=True)
    lighting.stage(sc)
    sc.frame_start,sc.frame_end=1,120
    sc.render.fps,sc.render.fps_base=20,1
    return sc


def compose(sc,pair):
    view(sc,0,1,2*SPAN if pair else SPAN,CENTER)
    sc.render.resolution_x=2400 if pair else 1200
    sc.render.resolution_y=1200
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.shading.type='MATERIAL'
            space.shading.use_scene_lights=space.shading.use_scene_world=True
            space.overlay.show_overlays=True
            space.overlay.show_floor=space.overlay.show_axis_x=space.overlay.show_axis_y=False
            space.overlay.show_relationship_lines=False
            space.overlay.show_extras=False
            space.overlay.show_cursor=False
            space.region_3d.view_distance=571 if pair else 419
            space.region_3d.view_rotation=sc.camera.rotation_euler.to_quaternion()
            space.region_3d.view_location=CENTER
            space.region_3d.view_perspective='ORTHO'
            space.clip_end=5000
    for ob in sc.objects:
        if ob.type in ('EMPTY','CAMERA','ARMATURE'):
            ob.hide_set(True)
    sc.frame_set(1)


def verify(sc,pair):
    count=2 if pair else 1
    faces=[o for o in sc.objects if o.name.startswith('Face |')]
    rigs=[o for o in sc.objects if o.type=='ARMATURE']
    assert len(rigs)==len(faces)==count
    assert not bpy.data.libraries
    assert not any(i.source=='FILE' and i.users and not i.packed_file for i in bpy.data.images)
    meshes=[o for o in sc.objects if o.type=='MESH']
    graph=bpy.context.evaluated_depsgraph_get()
    for obj in meshes:
        me=obj.evaluated_get(graph).data
        assert len(me.polygons)>0 and len(me.materials)>0, obj.name
        verts=np.empty(len(me.vertices)*3,'f')
        me.vertices.foreach_get('co',verts)
        assert np.isfinite(verts).all(), obj.name
        idx=np.empty(len(me.polygons),'i')
        me.polygons.foreach_get('material_index',idx)
        assert idx.min()>=0 and idx.max()<len(me.materials)
        if 'Cheek normals' in obj.modifiers or 'Crown normals' in obj.modifiers:
            assert me.has_custom_normals, obj.name
        keys=obj.data.shape_keys
        if keys:
            assert obj.parent in rigs
            assert len(keys.key_blocks)-1==len(keys.animation_data.drivers), obj.name
            for drv in keys.animation_data.drivers:
                assert drv.driver.is_valid,drv.data_path
                assert all(v.targets[0].id==obj.parent for v in drv.driver.variables)
    for face in faces:
        assert all(len(f.vertices)==4 for f in face.data.polygons)
        print('Quad cage',face.name,len(face.data.vertices),len(face.data.polygons),flush=True)
    def state():
        return np.concatenate([np.array(o.matrix_world).ravel() for o in faces]+[
            np.array([k.value for k in o.data.shape_keys.key_blocks])
            for o in meshes if o.data.shape_keys])
    start=state()
    for f in (12,24,35,65,93,121):
        sc.frame_set(f)
        for face in faces:
            keys=face.data.shape_keys.key_blocks
            blue=face.parent.name.startswith('Indigo')
            if f==(35 if blue else 12):
                assert keys['Blink.L'].value>.995 and keys['Blink.R'].value>.995
            if f==(65 if blue else 24):
                assert keys['Open'].value>.7
            if f==24:
                assert abs(face.matrix_world[0][1])>.2
        if f==121:
            assert np.allclose(state(),start,atol=1.e-4)
    sc.frame_set(1)
    print('Verified',sc.name,len(meshes),'meshes',len(rigs),'rigs',sc.render.engine,flush=True)


def save(sc,name,pair=False):
    compose(sc,pair)
    path=OUT/(name+'.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    sc=bpy.context.scene
    bpy.context.view_layer.update()
    verify(sc,pair)
    return sc


def single(blue):
    sc=setup(TITLES[blue])
    hair=group('03 | Hair')
    (indigo if blue else copper).build()
    bpy.context.view_layer.update()
    actor=Actor(blue)
    actor.build(hair.objects)
    optics.build(actor)
    radio=group('04 | Communications')
    comms.build(blue)
    for part in radio.objects:
        part.location+=Vector((2,3,-4))
    group('05 | Uniform')
    costume.build(blue)
    controls.build(sc,blue)
    lighting.style(sc,blue)
    return save(sc,TITLES[blue])


def pair():
    sc=setup('Toon | Conversation')
    for title,dx in zip(TITLES,(-166,166)):
        parent=group(title)
        root=bpy.data.objects.new(title,None)
        parent.objects.link(root)
        root.empty_display_size=15
        root.location.x=dx
        with bpy.data.libraries.load(str(OUT/(title+'.blend')),link=False) as (source,target):
            target.collections=[n for n in source.collections if n[:2].isnumeric()]
        assert len(target.collections)==6
        for coll in target.collections:
            parent.children.link(coll)
            for ob in coll.objects:
                if not ob.parent:
                    ob.parent=root
    return save(sc,'compare',True)


def still(sc,name,angle,res,pair=False,samples=20):
    view(sc,*angle,SPAN*(2 if pair else 1),CENTER)
    sc.render.resolution_x=res*(2 if pair else 1)
    sc.render.resolution_y=res
    sc.eevee.taa_render_samples=samples
    sc.render.filepath=str(OUT/(name+'.png'))
    print('Rendering',name,flush=True)
    bpy.ops.render.render(write_still=True)


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    draft='--draft' in sys.argv
    if '--frames-only' not in sys.argv:
        for i,tag in enumerate(['red','blue']):
            sc=single(bool(i))
            for key,angle in ANGLES.items():
                if draft and key in ('back','left'):
                    continue
                still(sc,tag+'-'+key,angle,690 if draft else 1200,samples=8 if draft else 32)
        sc=pair()
        for frame in ([1,12,24,35,65,93] if draft else [1,24,65]):
            sc.frame_set(frame)
            still(sc,f'test-{frame}',(0,1),540,True,8)
    if '--motion' in sys.argv or '--frames-only' in sys.argv:
        (OUT/'frames').mkdir(exist_ok=True)
        bpy.ops.wm.open_mainfile(filepath=str(OUT/'compare.blend'))
        sc=bpy.context.scene
        sc.eevee.taa_render_samples=12
        sc.render.resolution_x,sc.render.resolution_y=1280,640
        sc.render.filepath=str(OUT/'frames/take-###')
        bpy.ops.render.render(animation=True)


if __name__=='__main__':
    main()
