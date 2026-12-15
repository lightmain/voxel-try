"""Bind the static V2-ultra voxel volumes to the V4.2 walking armature.

Blender creates the editable rigid animation and exports one rest volume per
moving segment and its rigid transforms for the integer-grid experiments.
"""
from pathlib import Path
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'build/v5'
TARGET = OUT/'free/V5.1-parts.blend'
sys.path.insert(0, str(ROOT/'src/v4'))
import voxels


def partition(xyz, part):
    """Split sleeves, trousers and boots at the rest skeleton's joints."""
    x, _, z = xyz.T
    names = np.full(len(x), '', dtype='U16')
    names[part <= 4] = 'head'
    names[(part >= 5) & (part <= 7)] = 'chest'
    names[part == 8] = 'pelvis'
    names[(part == 9) | (part == 10)] = 'pack'
    for i, side in enumerate(('.L', '.R')):
        sleeve = part == 11+2*i
        names[sleeve & (z >= 96)] = 'upper_arm'+side
        names[sleeve & (z < 96)] = 'forearm'+side
        names[part == 12+2*i] = 'hand'+side
        trousers = (part == 15) & ((x > 0) if i == 0 else (x <= 0))
        names[trousers & (z >= 78)] = 'pelvis'
        names[(trousers & (z < 78) & (z >= 46)) | (part == 16+i)] = 'thigh'+side
        boot = part == 21-i
        names[(trousers & (z < 46)) | (boot & (z >= 16))] = 'shin'+side
        names[part == 18+i] = 'kneepad'+side
        names[boot & (z < 16)] = 'foot'+side
    assert np.all(names != '')
    return names


def joint_caps(mats):
    # Fixed overlapping interiors, like the rounded ends of toy limbs. Each
    # segment carries these cells unchanged. The grid export resolves overlaps.
    for i, side in enumerate(('.L', '.R')):
        s = 1-2*i
        for name, part, mat, center, radius in [
            ('pelvis', 15, 'cloth', (s*7, 0, 78), (7.3, 8.2, 6)),
            ('thigh'+side, 15, 'cloth', (s*10, 0, 46), (6.5, 6.1, 6.7)),
            ('kneepad'+side, 18+i, 'coal', (s*10, -4.8, 46), (4.7, 4.1, 6.4)),
            ('shin'+side, 21-i, 'coal', (s*10.5, 3, 15), (5, 5.6, 6)),
            ('upper_arm'+side, 11+2*i, 'canvas', (s*19, 2, 96), (4.7, 4.3, 4.6)),
            ('forearm'+side, 11+2*i, 'coal', (s*23, -1, 79), (3.1, 3, 3)),
            ('chest', 5, 'cloth', (s*12, 0, 114), (4.5, 4.8, 6)),
        ]:
            r = np.ceil(radius).astype(int)
            p = np.indices(2*r+1).reshape(3,-1).T - r + np.rint(center).astype(int)
            p = p[np.sum(((p-center)/radius)**2, axis=1) <= 1]
            yield name, p, part, mats.index(mat)


def templates():
    with np.load(ROOT/'assets/v2/ultra/worker.npz') as d:
        xyz, part, material = (d[k] for k in ('xyz','part','material'))
        metadata = {k:d[k] for k in ('parts','materials','palette')}
    names = partition(xyz,part)
    chunks = []
    for bone, p, label, color in joint_caps(metadata['materials'].tolist()):
        chunks.append((p, np.full(len(p),label,'i'), np.full(len(p),color,'i'),
                       np.full(len(p),bone,'U16'), np.ones(len(p),bool)))
    chunks.append((xyz,part,material,names,np.zeros(len(part),bool)))
    xyz,part,material,names,cap = (np.concatenate(a) for a in zip(*chunks))
    bones, index = np.unique(names,return_inverse=True)
    return dict(**metadata, xyz=xyz,part=part,material=material,cap=cap,
                bones=bones,bone=index.astype('i'))


def main():
    TARGET.parent.mkdir(parents=True,exist_ok=True)
    os.chdir(TARGET.parent)
    scene = voxels.source()
    rig = bpy.data.objects['V4 | Worker']
    data = templates()
    model = bpy.data.collections['V2-ultra']
    for ob in list(model.all_objects):
        bpy.data.objects.remove(ob,do_unlink=True)
    for col in list(model.children):
        bpy.data.collections.remove(col)
    model.name = 'V5.1 | Articulated voxels'
    scene.name = 'V5.1 | Rigid voxel parts'
    scene.unit_settings.scale_length = .01/voxels.scale
    for o in scene.objects:
        if o != rig:
            o.location = o.location*voxels.scale - Vector((0,0,.5))
            if o.type == 'LIGHT':
                o.data.energy *= voxels.scale**2
                o.data.size *= voxels.scale
                o.data.size_y *= voxels.scale
            elif o.type == 'CAMERA':
                o.data.ortho_scale *= voxels.scale
    scratch = bpy.data.scenes.new('Segment')
    scene.frame_set(1)
    objects = []
    for i, name in enumerate(data['bones'].tolist()):
        take = data['bone'] == i
        cells = {tuple(p):(0,c) for p,c in zip(data['xyz'][take].tolist(),
                                                data['material'][take].tolist())}
        # Originals follow caps in the array and win at coincident positions.
        voxels.ultra.v2.surface(scratch,cells,['Voxel | '+name],data['materials'].tolist())
        obj, = scratch.objects
        scratch.collection.objects.unlink(obj)
        model.objects.link(obj)
        b = rig.data.bones[name]
        obj.parent = rig
        obj.parent_type = 'BONE'
        obj.parent_bone = name
        obj.matrix_parent_inverse = (rig.matrix_world @ b.matrix_local @
                                     Matrix.Translation((0,b.length,0))).inverted()
        objects.append(obj)
    bpy.data.scenes.remove(scratch)
    scene.frame_set(1)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active.region_3d
            view.view_location = (0,0,74)
            view.view_distance = 242
    rig.select_set(False)
    # Measure the support of the actual rotated cubes at heel strike and
    # toe-off. A corner can be lower than the original rounded mesh tread.
    for f in range(1,26):
        scene.frame_set(f)
        for i,obj in enumerate(objects):
            if not obj.parent_bone.startswith('foot'):
                continue
            phase = (f-1+(12 if obj.parent_bone.endswith('R') else 0))%24
            obj.location = (0,0,0)
            bpy.context.view_layer.update()
            transform = np.array(obj.matrix_world)
            z = transform[2,:3]
            bottom = (data['xyz'][data['bone']==i] @ z).min()+transform[2,3]-.5*np.abs(z).sum()
            target = -.5 if phase <= 14 else max(-.5,bottom)
            obj.location = Vector(z)*(target-bottom)
            obj.keyframe_insert('location',frame=f)
    matrices, joints = [], []
    for f in range(1,26):
        scene.frame_set(f)
        matrices.append([np.array(obj.matrix_world) for obj in objects])
        joints.append([(rig.matrix_world @ rig.pose.bones[obj.parent_bone].head)[:]
                       for obj in objects])
    assert np.allclose(matrices[0], matrices[-1], atol=1e-4)
    np.savez_compressed(OUT/'parts.npz', **data, matrices=matrices[:-1], joints=joints[:-1],
                        cell_cm=1/voxels.scale, fps=24)
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(TARGET),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(TARGET))
    scene = bpy.context.scene
    for f,expected in enumerate(matrices,1):
        scene.frame_set(f)
        for name,m in zip(data['bones'].tolist(),expected):
            obj = scene.objects['Voxel | '+name]
            assert obj.parent_bone == name
            assert np.allclose(obj.matrix_world,m,atol=1e-4)
            assert np.allclose(m[:3,:3].T @ m[:3,:3],np.eye(3),atol=1e-5)
    print('Verified rigid matrices and loop for',len(data['bones']),'segments')


if __name__ == '__main__':
    main()
