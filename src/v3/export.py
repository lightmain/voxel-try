"""Create editable Blender displays and full integer occupancy archives."""
from collections import deque
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'src/v2'))
import build
from paint_ai import paint, islands

out=root/'build/v3/fit'
build.out=out
names=['seed','splat','voxels']


def owners(xyz):
    # Reuse anatomical boundaries only. All visible colour comes from the fit.
    tags=paint('mv',xyz)
    parts=sorted({r for r,_ in tags.values()})
    ids={}
    for i,name in enumerate(parts):
        main=islands(p for p,(r,_) in tags.items() if r==name)[0]
        ids.update(dict.fromkeys(main,i))
    queue=deque(sorted(ids))
    while queue:
        p=queue.popleft()
        for q in build.neighbors(p):
            if q in tags and q not in ids:
                ids[q]=ids[p]
                queue.append(q)
    assert len(ids)==len(xyz) and len(islands(ids))==1
    for i in range(len(parts)):
        assert len(islands(p for p,k in ids.items() if k==i))==1
    return parts, np.array([ids[tuple(p)] for p in xyz],dtype=np.int32)


def export(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    build.studio(scene)
    with np.load(out/f'{name}_final.npz') as data:
        xyz=data['xyz'].astype(np.int32)
        rgb=data['rgb'].clip(0,1)
    assert np.isfinite(rgb).all() and np.ptp(xyz[:,2])==151
    parts,part=owners(xyz)
    # Preserve the full per-cell colour array. Display it as face-corner colour.
    linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    rgba=np.column_stack([linear,np.ones(len(rgb))]).astype('f')
    mat=bpy.data.materials.new('Reference RGB')
    tree=mat.node_tree
    node=tree.nodes.new('ShaderNodeVertexColor')
    node.layer_name='Albedo'
    node.location=(-500,220)
    bsdf=tree.nodes['Principled BSDF']
    tree.links.new(node.outputs['Color'],bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value=.82
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.shading.color_type='VERTEX'
    points=list(map(tuple,xyz.tolist()))
    idx={p:i for i,p in enumerate(points)}
    cells={p:(int(part[i]),0) for i,p in enumerate(points)}
    np.savez_compressed(out/f'{name}.npz',xyz=xyz,part=part,parts=parts,
                        material=np.zeros(len(xyz),dtype=np.int32),materials=[mat.name],
                        rgb=rgb)
    build.surface(scene,cells,parts,[mat.name])
    for n in parts:
        mesh=scene.objects[n].data
        attr=mesh.color_attributes.new(name='Albedo',type='FLOAT_COLOR',domain='CORNER')
        which=[idx[tuple(f.center-.5*f.normal)] for f in mesh.polygons]
        attr.data.foreach_set('color',np.repeat(rgba[which],4,axis=0).ravel())
        mesh.color_attributes.active_color=attr
    file=str(out/f'{name}.blend')
    bpy.ops.wm.save_as_mainfile(filepath=file,compress=True)
    bpy.ops.wm.open_mainfile(filepath=file)
    build.verify(out/f'{name}.npz')
    scene=bpy.context.scene
    for n in parts:
        mesh=scene.objects[n].data
        which=[idx[tuple(f.center-.5*f.normal)] for f in mesh.polygons]
        buf=np.empty(len(which)*16,dtype='f')
        mesh.color_attributes['Albedo'].data.foreach_get('color',buf)
        assert np.allclose(buf.reshape(-1,4,4),rgba[which,None])
    print('verified',name,len(xyz),len(parts),flush=True)
    build.preview(name,360,6)


def compare():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    build.studio(scene)
    scene.camera.data.ortho_scale=236
    build.aim(scene.camera,(0,-500,150))
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.color_type='VERTEX'
            sp.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_distance=335
    for dx,name in zip((-76,0,76),names):
        collection=bpy.data.collections.new(name)
        scene.collection.children.link(collection)
        with bpy.data.libraries.load(str(out/f'{name}.blend')) as (source,target):
            target.objects=[n for n in source.objects if n not in ('Camera','Key','Fill','Rim')]
        for obj in target.objects:
            collection.objects.link(obj)
            obj.location.x=dx
            obj.name=name+' | '+obj.name
    file=str(out/'compare.blend')
    bpy.ops.wm.save_as_mainfile(filepath=file,compress=True)
    bpy.ops.wm.open_mainfile(filepath=file)
    scene=bpy.context.scene
    assert all(len(scene.collection.children[n].objects)==9 for n in names)
    scene.cycles.samples=8
    scene.render.film_transparent=True
    for name,angle,z,w,h,scale in [('compare',0,75,1536,1104,236),('detail',.42,116,1740,640,231)]:
        for obj in scene.objects:
            if obj.type=='MESH':
                obj.rotation_euler.z=angle
        scene.camera.location=(0,-500,z+70)
        scene.camera.rotation_euler=Vector((0,500,-70)).to_track_quat('-Z','Y').to_euler()
        scene.camera.data.ortho_scale=scale
        scene.render.resolution_x,scene.render.resolution_y=w,h
        scene.render.filepath=str(out/f'{name}.png')
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    for name in names:
        export(name)
    compare()
