"""Stage 3: V5.1 rigid-part segmentation, joint caps, and armature binding (static rest pose).

Mirrors `src/v5/parts.py` (V5.1 route 1):
1. Loads the unified integer-grid static voxels `V5.1-motorbike.npz`.
2. Partitions voxels in voxel space into 9 articulated rigid segments.
3. Adds internal overlapping cylindrical/spherical joint caps (`cap=True`) at
   axles, steering stem, swingarm pivot, and kickstand pivot so rotating any
   rigid segment in Pose Mode never exposes a hollow hole. Original voxels
   follow caps and win at coincident coordinates inside the same segment.
4. Builds armature `V5.1 | Motorbike` with `root` + 9 segment bones, parents
   per-segment culled quad meshes (`Voxel | <bone>`) via `parent_type='BONE'`
   at rest pose (frame 1 only, static model).
5. Exports `V5.1-motorbike-parts.npz` (matching `assets/v5/V5.1-parts.npz` schema)
   and `V5.1-motorbike-parts.blend`, reopens, and verifies rigid orthonormal
   transforms both at rest and under a temporary in-memory pose sanity test.
"""
from importlib.util import module_from_spec, spec_from_file_location
from math import radians
import os
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Matrix, Vector
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / 'build/v5/motorbike'
VOX_NPZ = OUT / 'V5.1-motorbike.npz'
VOX_BLEND = OUT / 'V5.1-motorbike.blend'
OUT_NPZ = OUT / 'V5.1-motorbike-parts.npz'
OUT_BLEND = OUT / 'V5.1-motorbike-parts.blend'

_spec = spec_from_file_location('v2_build', ROOT / 'src/v2/build.py')
v2 = module_from_spec(_spec)
_spec.loader.exec_module(v2)

sys.path.insert(0, str(HERE))
from specs import (
    AXLE_Z, CELL_CM, FORK_X, FRONT_Y, KICK_FOOT, KICK_PIVOT, PANNIER_CENTER_YZ,
    PANNIER_X, REAR_Y, SCALE, STEER_HEAD, STEER_TAIL, SWING_PIVOT, SWING_X,
    TOP_CASE_CENTER, TOP_CASE_SIZE,
)

# Mapping from numbered voxel part prefix -> rigid segment bone name
PART_TO_BONE = {
    1:  'front_wheel',
    2:  'rear_wheel',
    3:  'chassis',
    4:  'chassis',
    5:  'chassis',
    6:  'swingarm',
    7:  'chassis',
    8:  'kickstand',
    9:  'chassis',
    10: 'chassis',
    11: 'chassis',
    12: 'chassis',
    13: 'steering',
    14: 'steering',
    15: 'steering',
    16: 'steering',
    17: 'steering',
    18: 'top_case',
    19: 'pannier.L',
    20: 'pannier.R',
}


def cm_to_vox(pt):
    return (pt[0] * SCALE, pt[1] * SCALE, pt[2] * SCALE - 0.5)


def partition(parts, part_ids):
    table = [PART_TO_BONE[int(p[:2])] for p in parts]
    return np.array([table[i] for i in part_ids], dtype='U16')


def _cyl_cap(a_cm, b_cm, r_cm):
    """Integer voxel coordinates inside a cylinder from a_cm to b_cm (in voxel space)."""
    a = np.array(cm_to_vox(a_cm), dtype=np.float64)
    b = np.array(cm_to_vox(b_cm), dtype=np.float64)
    r = r_cm * SCALE
    ab = b - a
    length = np.linalg.norm(ab)
    u = ab / length
    lo = np.floor(np.minimum(a, b) - r - 1).astype(int)
    hi = np.ceil(np.maximum(a, b) + r + 1).astype(int)
    grid = np.indices(hi - lo + 1).reshape(3, -1).T + lo
    rel = grid - a
    proj = rel @ u
    perp = rel - np.outer(proj, u)
    dist2 = np.sum(perp * perp, axis=1)
    keep = (proj >= 0.0) & (proj <= length) & (dist2 <= r * r)
    return grid[keep].astype(np.int32)


def _sphere_cap(c_cm, r_cm):
    c = np.array(cm_to_vox(c_cm), dtype=np.float64)
    r = r_cm * SCALE
    rad = int(np.ceil(r))
    p = np.indices((2 * rad + 1,) * 3).reshape(3, -1).T - rad + np.rint(c).astype(int)
    keep = np.sum((p - c) ** 2, axis=1) <= r * r
    return p[keep].astype(np.int32)


def joint_caps(parts, mats):
    """Internal overlapping axle/stem/pivot plugs buried strictly inside joints."""
    def part_idx(prefix):
        for i, name in enumerate(parts):
            if name.startswith(prefix):
                return i
        raise KeyError(prefix)

    specs = [
        # Front axle shaft buried inside front wheel hub & fork clamps
        ('front_wheel', '01 ', 'steel', _cyl_cap((-FORK_X, FRONT_Y, AXLE_Z), (FORK_X, FRONT_Y, AXLE_Z), 2.3)),
        # Rear axle shaft buried inside rear wheel hub & swingarm axle blocks
        ('rear_wheel',  '02 ', 'steel', _cyl_cap((-SWING_X, REAR_Y, AXLE_Z), (SWING_X, REAR_Y, AXLE_Z), 2.3)),
        # Swingarm pivot barrel buried inside frame pivot bosses
        ('swingarm',    '06 ', 'gun',   _cyl_cap((-(SWING_X + 1.5), SWING_PIVOT[1], SWING_PIVOT[2]),
                                                 (SWING_X + 1.5, SWING_PIVOT[1], SWING_PIVOT[2]), 2.5)),
        # Steering stem pin buried inside frame head tube
        ('steering',    '13 ', 'steel', _cyl_cap((0.0, STEER_HEAD[1] - 6.0, 80.5),
                                                 (0.0, STEER_HEAD[1] + 2.0, 101.0), 2.4)),
        # Kickstand pivot knuckle buried inside frame kickstand lug
        ('kickstand',   '08 ', 'gun',   _sphere_cap(KICK_PIVOT, 2.2)),
    ]
    for bone_name, prefix, mat_name, pts in specs:
        yield bone_name, pts, part_idx(prefix), mats.index(mat_name)


def templates():
    with np.load(VOX_NPZ) as d:
        xyz = d['xyz'].astype(np.int32)
        part = d['part'].astype(np.int32)
        material = d['material'].astype(np.int32)
        metadata = {k: d[k] for k in ('parts', 'materials', 'palette')}
    parts_list = metadata['parts'].tolist()
    mats_list = metadata['materials'].tolist()
    names = partition(parts_list, part)
    chunks = []
    for bone_name, pts, p_id, m_id in joint_caps(parts_list, mats_list):
        if len(pts) == 0:
            continue
        chunks.append((
            pts,
            np.full(len(pts), p_id, dtype=np.int32),
            np.full(len(pts), m_id, dtype=np.int32),
            np.full(len(pts), bone_name, dtype='U16'),
            np.ones(len(pts), dtype=bool),
        ))
    # Originals follow caps so originals always win at coincident positions.
    chunks.append((xyz, part, material, names, np.zeros(len(part), dtype=bool)))
    xyz, part, material, names, cap = (np.concatenate(a) for a in zip(*chunks))
    bones, index = np.unique(names, return_inverse=True)
    return dict(
        **metadata,
        xyz=xyz,
        part=part,
        material=material,
        cap=cap,
        bones=bones,
        bone=index.astype(np.int32),
    )


def build_armature(scene):
    arm = bpy.data.armatures.new('Motorbike skeleton')
    rig = bpy.data.objects.new('V5.1 | Motorbike', arm)
    scene.collection.objects.link(rig)
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    arm.display_type = 'STICK'
    rig.show_in_front = True
    bpy.ops.object.mode_set(mode='EDIT')

    def bone(name, head_cm, tail_cm, parent=None, deform=True):
        b = arm.edit_bones.new(name)
        b.head = Vector(cm_to_vox(head_cm))
        b.tail = Vector(cm_to_vox(tail_cm))
        if parent:
            b.parent = arm.edit_bones[parent]
            b.use_connect = False
        b.use_deform = deform
        return b

    # Bone local +Y runs head -> tail; aligned with each joint's primary rotation axis!
    bone('root',        (0.0, 0.0, 0.0),          (0.0, 20.0, 0.0),          None,       deform=False)
    bone('chassis',     (0.0, 0.0, 48.0),         (0.0, 0.0, 76.0),          'root')
    bone('steering',    STEER_HEAD,               STEER_TAIL,                'chassis')  # local Y = steering rake axis
    bone('front_wheel', (0.0, FRONT_Y, AXLE_Z),   (14.0, FRONT_Y, AXLE_Z),   'steering') # local Y = axle (+X)
    bone('swingarm',    SWING_PIVOT,              (14.0, SWING_PIVOT[1], SWING_PIVOT[2]), 'chassis')
    bone('rear_wheel',  (0.0, REAR_Y, AXLE_Z),    (14.0, REAR_Y, AXLE_Z),    'swingarm') # local Y = axle (+X)
    bone('kickstand',   KICK_PIVOT,               (KICK_FOOT[0], KICK_FOOT[1], 4.0), 'chassis')
    tc = TOP_CASE_CENTER
    th = TOP_CASE_SIZE[2]
    bone('top_case',    (tc[0], tc[1], tc[2] - th * 0.5), (tc[0], tc[1], tc[2] + th * 0.5), 'chassis')
    py, pz = PANNIER_CENTER_YZ
    bone('pannier.L',   (PANNIER_X - 7.5, py, pz), (PANNIER_X + 7.5, py, pz), 'chassis')
    bone('pannier.R',   (-(PANNIER_X - 7.5), py, pz), (-(PANNIER_X + 7.5), py, pz), 'chassis')

    bpy.ops.object.mode_set(mode='OBJECT')
    for b in arm.bones:
        b.color.palette = (
            'THEME04' if b.name.endswith('.L')
            else 'THEME03' if b.name.endswith('.R')
            else 'THEME09'
        )
    return rig


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    os.chdir(OUT)
    bpy.ops.wm.open_mainfile(filepath=str(VOX_BLEND))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = 'V5.1-motorbike | Rigid voxel parts'
    scene.frame_start = 1
    scene.frame_end = 1
    scene.render.fps = 24
    scene.frame_set(1)

    # Remove the unified-grid part meshes; keep Studio & all materials
    old_col = bpy.data.collections.get('V5.1-motorbike | Voxels')
    if old_col:
        for ob in list(old_col.all_objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.collections.remove(old_col)

    model = bpy.data.collections.new('V5.1-motorbike | Articulated voxels')
    scene.collection.children.link(model)
    rig = build_armature(scene)
    scene.collection.objects.unlink(rig)
    model.objects.link(rig)

    data = templates()
    mats_list = data['materials'].tolist()
    bones_list = data['bones'].tolist()

    scratch = bpy.data.scenes.new('Segment')
    objects = []
    for i, name in enumerate(bones_list):
        take = data['bone'] == i
        # Originals follow caps in the array and win at coincident coordinates.
        cells = {
            tuple(p): (0, c)
            for p, c in zip(data['xyz'][take].tolist(), data['material'][take].tolist())
        }
        v2.surface(scratch, cells, ['Voxel | ' + name], mats_list)
        (obj,) = scratch.objects
        scratch.collection.objects.unlink(obj)
        model.objects.link(obj)
        b = rig.data.bones[name]
        obj.parent = rig
        obj.parent_type = 'BONE'
        obj.parent_bone = name
        obj.matrix_parent_inverse = (
            rig.matrix_world @ b.matrix_local @ Matrix.Translation((0.0, b.length, 0.0))
        ).inverted()
        objects.append(obj)
        n_orig = int(np.count_nonzero(take & (~data['cap'])))
        n_cap = int(np.count_nonzero(take & data['cap']))
        print(f'  Segment {name:<14}: {n_orig:>6,} voxels + {n_cap:>4,} cap voxels -> {len(cells):>6,} unique', flush=True)
    bpy.data.scenes.remove(scratch)

    bpy.context.view_layer.update()
    rig.select_set(False)

    # Static rest-pose single-frame export matching assets/v5/V5.1-parts.npz schema
    matrices = np.array([[np.array(obj.matrix_world, dtype=np.float32) for obj in objects]], dtype=np.float32)
    joints = np.array(
        [[(rig.matrix_world @ rig.pose.bones[obj.parent_bone].head)[:] for obj in objects]],
        dtype=np.float64,
    )
    assert np.allclose(matrices[0], np.eye(4)[None, :, :], atol=1e-4), 'Rest matrices should be identity'

    np.savez_compressed(
        OUT_NPZ,
        **data,
        matrices=matrices,
        joints=joints,
        cell_cm=CELL_CM,
        fps=24,
    )
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND), compress=True)

    # Reopen and verify exact rest pose + in-memory rigid articulation test
    bpy.ops.wm.open_mainfile(filepath=str(OUT_BLEND))
    scene = bpy.context.scene
    rig = scene.objects['V5.1 | Motorbike']
    assert scene.frame_end == 1 and rig.animation_data is None
    for name, expected in zip(bones_list, matrices[0]):
        obj = scene.objects['Voxel | ' + name]
        assert obj.parent == rig and obj.parent_type == 'BONE' and obj.parent_bone == name
        assert np.allclose(obj.matrix_world, expected, atol=1e-4)

    # Apply temporary test articulation in Pose Mode (NOT saved!)
    test_rots = {
        'steering': Euler((0.0, radians(22.0), 0.0)),
        'front_wheel': Euler((0.0, radians(45.0), 0.0)),
        'swingarm': Euler((0.0, radians(5.0), 0.0)),
        'rear_wheel': Euler((0.0, radians(-30.0), 0.0)),
        'kickstand': Euler((radians(35.0), 0.0, 0.0)),
    }
    for bname, rot in test_rots.items():
        pb = rig.pose.bones[bname]
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = rot
    bpy.context.view_layer.update()
    for name in bones_list:
        m = np.array(scene.objects['Voxel | ' + name].matrix_world)
        assert np.allclose(m[:3, :3].T @ m[:3, :3], np.eye(3), atol=1e-5), f'Non-orthonormal {name}'
    # Confirm front wheel moved with steering + chassis stayed at identity
    assert np.allclose(scene.objects['Voxel | chassis'].matrix_world, np.eye(4), atol=1e-4)
    assert not np.allclose(scene.objects['Voxel | front_wheel'].matrix_world, np.eye(4), atol=1e-2)
    print(f'Verified V5.1-motorbike-parts.blend & .npz ({len(bones_list)} rigid segments, articulation OK)!', flush=True)


if __name__ == '__main__':
    main()
