"""Build and re-open each Blender deliverable in a separate background process."""
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import rest, OUT, TITLE, ANIME, stills, render
import studio, walk, integer


def check(data):
    xyz = data['xyz'].astype('i')
    part = data['part']
    assert part.max() < len(data['parts']) and data['material'].max()<len(data['materials'])
    assert data['xyz'].dtype.kind=='i' and part.min()==0 and data['material'].min()>=0
    shape = xyz.max(0)-xyz.min(0)+3
    points = np.ravel_multi_index((xyz-xyz.min(0)+1).T,shape)
    assert (np.diff(points)>0).all()
    assert np.array_equal(integer.connect(points,part.astype('i'),shape,len(data['parts'])),part)


def save(sc,suffix):
    path = OUT/(TITLE+suffix+'.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    return bpy.context.scene


def transforms(sc,d):
    rig = sc.objects['Walk']
    names = d['bones'].tolist()
    objects = [sc.objects[n] for n in names]
    matrices,joints = [],[]
    for i,obj in enumerate(objects):
        assert obj.parent_bone==names[i] and obj.parent==rig
        indices = np.empty(len(obj.data.polygons),dtype='i')
        obj.data.polygons.foreach_get('material_index',indices)
        assert indices.min()>=0 and indices.max()<len(obj.data.materials)
    feet = {i:d['xyz'][d['bone']==i] for i,n in enumerate(names) if n.startswith('foot')}
    for f in range(walk.LENGTH+1):
        sc.frame_set(f+1)
        m = np.array([np.array(o.matrix_world) for o in objects])
        r = m[:,:3,:3]
        assert np.allclose(r.transpose(0,2,1) @ r,np.eye(3),atol=2e-5)
        assert np.allclose(np.linalg.det(r),1,atol=2e-5)
        bottoms = [(p @ m[i,2,:3]).min()+m[i,2,3]-.5*abs(m[i,2,:3]).sum() for i,p in feet.items()]
        assert abs(min(bottoms)+.5)<.002, (f,bottoms)
        matrices.append(m)
        joints.append([tuple(rig.pose.bones[n].head) for n in names])
    assert np.allclose(matrices[0],matrices[-1],atol=2e-4)
    sc.frame_set(1)
    return np.array(matrices[:-1]),np.array(joints[:-1])


def assemble(sc,d,mats,rig=None):
    group = bpy.data.collections.new('Field specialist')
    sc.collection.children.link(group)
    for i,name in enumerate(d['parts'].tolist()):
        take = d['part']==i
        obj = studio.surface(group,name,d['xyz'][take],d['material'][take],mats)
        if rig:
            walk.bind(obj,rig,name)


def build():
    raw = rest()
    check(raw)
    sc = studio.studio(TITLE+' | Rest')
    assemble(sc,raw,studio.materials(raw,anime=ANIME))
    sc = save(sc,'-rest')
    if '--preview' in sys.argv:
        stills(sc)
    d = walk.liners(raw)
    sc = studio.studio(TITLE+' | Walk')
    rig = walk.skeleton(sc)
    assemble(sc,d,studio.materials(d,blink=True,anime=ANIME),rig)
    walk.animate(sc,rig,d)
    matrices,joints = transforms(sc,d)
    sc = save(sc,'-parts')
    verified,_ = transforms(sc,d)
    assert np.allclose(verified,matrices,atol=2e-4)
    np.savez_compressed(OUT/'parts.npz',**d,matrices=matrices,joints=joints,cell_cm=180/304,fps=24)
    print('Verified loop, rigid transforms and ground contact',TITLE,len(d['xyz']),flush=True)
    if '--test' in sys.argv:
        studio.accelerate(sc)
        for f,az in [(1,28),(7,-70),(13,0),(19,90),(25,42),(33,-17)]:
            sc.frame_set(f)
            render(sc,OUT/f'test{f}.png',(580,900),(az,6,332,(0,0,150)))


def grid_scene():
    integer.bake(OUT)
    with np.load(OUT/'walk.npz') as data:
        d = dict(data)
    sc = studio.studio(TITLE+' | Integer grid')
    mats = studio.materials(d,anime=ANIME)
    sc.frame_end = int(d['fps'])
    objects = []
    for f in range(1,sc.frame_end+1):
        sl = slice(*d['offsets'][f-1:f+1])
        # Mesh objects for the same frame keep contact faces between the parts.
        group = bpy.data.collections.new(f'Frame {f:02}')
        sc.collection.children.link(group)
        frame = []
        for i,name in enumerate(d['parts'].tolist()):
            take = d['part'][sl]==i
            obj = studio.surface(group,f'{f:02} | '+name,d['xyz'][sl][take],d['material'][sl][take],mats)
            for t in sorted({1,max(1,f-1),f,f+1}):
                obj.hide_render = obj.hide_viewport = t!=f
                obj.keyframe_insert('hide_render',frame=t)
                obj.keyframe_insert('hide_viewport',frame=t)
            frame.append(obj.name)
        objects.append(frame)
    sc.frame_set(1)
    sc = save(sc,'-walk')
    for f,names in enumerate(objects,1):
        sc.frame_set(f)
        visible = [o for o in sc.objects if o.type=='MESH' and o.name!='Paper' and not o.hide_render]
        assert sorted(o.name for o in visible)==sorted(names) and all(not o.hide_viewport for o in visible)
    print('Verified all integer playback frames',flush=True)


if __name__=='__main__':
    if '--grid' in sys.argv:
        grid_scene()
    else:
        build()
