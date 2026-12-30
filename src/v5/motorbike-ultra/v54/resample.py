"""Revoxelize the Ultra vehicle and rider at game scale, keeping the riding rig."""
import argparse
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from build import ROOT, NAME, CELL, OUT, save
from finishes import rider_finish
from surface_nodes import edge_distances
from ride import RIG, PREFIX
import grid
import motion
import bike_sampling
import rider_sampling
import checks

TEMPLATE = ROOT / f'assets/v5/motorbike-ultra/{NAME}-ride-materials.blend'
DIRECTORY = OUT / 'v54'
TILE_CM = 50.


def volume(level):
    cell_cm = TILE_CM/level
    groups = {}
    for name, segment in bike_sampling.sample(cell_cm).items():
        groups['Bike / '+name] = {p: ('Bike / '+part, mat, cap)
                                  for p, (part, mat, cap) in segment.items()}
    for name, segment in rider_sampling.sample(cell_cm).items():
        cells = {}
        for p, (part, material, cap) in segment.items():
            # The boot trim thresholds are specified in the old standing grid.
            z = round((p[2]+.5)*cell_cm/CELL-.5)
            color = material.split(' / ')[0]
            role = rider_finish(int(part[:2]), color, z)
            cells[p] = ('Rider / '+part, f'Rider / {role} / {color}', cap)
        groups['Rider / '+name] = cells

    with np.load(TEMPLATE.with_suffix('.npz')) as reference:
        bones = reference['bones'].tolist()
        known = set(reference['materials'].tolist())
    assert set(bones) == groups.keys()
    labels = {v for seg in groups.values() for v in seg.values()}
    parts = sorted({p for p, _, _ in labels})
    materials = sorted({m for _, m, _ in labels})
    assert set(materials) <= known, set(materials)-known
    ids = {part:i for i,part in enumerate(parts)}
    mids = {mat:i for i,mat in enumerate(materials)}
    rows = np.array([(*p, b, ids[part], mids[mat], cap) for b,name in enumerate(bones)
                     for p, (part, mat, cap) in sorted(groups[name].items())], dtype=np.int32)
    return dict(xyz=rows[:, :3], bone=rows[:, 3], part=rows[:, 4], material=rows[:, 5],
                cap=rows[:, 6].astype(bool), parts=np.array(parts), materials=np.array(materials),
                bones=np.array(bones), cell_cm=cell_cm, tile_cm=TILE_CM, voxels_per_tile=level)


def basis(cell_cm):
    """Map the new lattice to the unchanged V5.1 rig, fixing the ground plane."""
    ratio = cell_cm/CELL
    return Matrix.Translation((0, 0, .5*(ratio-1))) @ Matrix.Scale(ratio, 4)


def segments(data):
    for i, bone in enumerate(data['bones'].tolist()):
        assembly, name = bone.split(' / ')
        obj = bpy.context.scene.objects[name if assembly == 'Bike' else PREFIX+name]
        take = data['bone'] == i
        yield obj, data['xyz'][take], data['material'][take]


def replace_mesh(obj, xyz, ids, names):
    """Use V2's exact unit-square surface routine on one rigid segment at a time."""
    local, slot = np.unique(ids, return_inverse=True)
    cells = {tuple(p):(0,m) for p,m in zip(xyz.tolist(), slot.tolist())}
    scratch = bpy.data.scenes.new('V5.4 surface')
    grid.v2.surface(scratch, cells, ['Segment'], [names[i] for i in local])
    temp = scratch.objects[0]
    mesh = temp.data
    old = obj.data
    obj.data = mesh
    bpy.data.objects.remove(temp, do_unlink=True)
    bpy.data.scenes.remove(scratch)
    mesh.name = 'V5.4 | '+obj.name
    if not old.users:
        bpy.data.meshes.remove(old)
    edge_distances(mesh, cells)
    uv = mesh.uv_layers.new(name='Cell')
    uv.uv.foreach_set('vector', np.tile(np.array([0,0,1,0,1,1,0,1],'f'), len(mesh.polygons)))


def build_scene(data, stem):
    bpy.ops.wm.open_mainfile(filepath=str(TEMPLATE))
    scene = bpy.context.scene
    scene.frame_set(1)
    scene.name = stem
    scene.render.filepath = '//frames/'+stem+'-'
    for key in ('tile_cm', 'cell_cm', 'voxels_per_tile'):
        scene[key] = data[key]
    names = data['materials'].tolist()
    data['palette'] = np.array([bpy.data.materials[n].diffuse_color[:] for n in names])
    to_rig = basis(data['cell_cm'])
    tires = {}
    for obj, xyz, ids in segments(data):
        assert np.allclose(obj.matrix_basis, np.eye(4))
        replace_mesh(obj, xyz, ids, names)
        obj.matrix_basis = to_rig
        if obj.name in motion.WHEELS:
            tires[obj.name] = xyz.astype(float)
    # The rider rig is a child of the chassis mesh. Cancel its new object
    # scale once here, keeping all armature lengths and keyed poses in cm.
    rider = scene.objects[RIG]
    assert rider.parent == scene.objects['chassis']
    rider.matrix_parent_inverse = to_rig.inverted() @ rider.matrix_parent_inverse
    rig = scene.objects[motion.RIG]
    rig.animation_data_clear()
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    motion.animate(rig)
    motion.contact(scene, rig, tires)
    scene.frame_set(1)
    save(DIRECTORY/(stem+'.blend'))


def animation(data):
    scene = bpy.context.scene
    objects = [obj for obj, _, _ in segments(data)]
    to_cells = basis(data['cell_cm']).inverted()
    rig = scene.objects[motion.RIG]
    assert (scene.frame_start, scene.frame_end, scene.render.fps) == (1, 144, 24)
    frames, heads, angles = [], [], []
    for frame in range(1, scene.frame_end+2):
        scene.frame_set(frame)
        frames.append([np.array(to_cells @ obj.matrix_world) for obj in objects])
        heads.append([(to_cells @ obj.parent.matrix_world @
                       obj.parent.pose.bones[obj.parent_bone].head)[:] for obj in objects])
        angles.append([rig.pose.bones[n].rotation_euler.y
                       for n in (*motion.WHEELS, 'steering', 'root')])
    scene.frame_set(1)
    frames, heads = np.array(frames), np.array(heads)
    assert np.allclose(frames[-1], frames[0], atol=1e-4)
    assert np.allclose(heads[-1], heads[0], atol=1e-4)
    rot = frames[:, :, :3, :3]
    assert np.allclose(rot.swapaxes(-1, -2) @ rot, np.eye(3), atol=1e-5)
    assert np.allclose(np.linalg.det(rot), 1., atol=1e-5)
    deg = np.degrees(angles)
    assert np.allclose(np.diff(deg[:,:2], axis=0), 5., atol=1e-4)
    assert np.allclose(deg[:,2:].max(0), (16., 14.), atol=1e-4)
    assert np.allclose(deg[:,2:].min(0), (-16., -14.), atol=1e-4)
    return dict(matrices=frames[:-1], joints=heads[:-1], fps=scene.render.fps)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--levels', nargs='+', type=int, choices=(64,32,16), default=(32,16))
    parser.add_argument('--check-only', action='store_true', help='Verify an existing build')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    DIRECTORY.mkdir(exist_ok=True, parents=True)
    for level in args.levels:
        stem = f'V5.4-motorbike-ultra-{level}'
        path = DIRECTORY/(stem+'.npz')
        if not args.check_only:
            data = volume(level)
            build_scene(data, stem)
            data.update(animation(data))
            np.savez_compressed(path, **data)
        else:
            bpy.ops.wm.open_mainfile(filepath=str(path.with_suffix('.blend')))
        with np.load(path) as saved:
            data = dict(saved)
        assert data['voxels_per_tile'] == level
        for key, actual in animation(data).items():
            assert np.allclose(data[key], actual, atol=1e-5, rtol=0), key
        checks.check_grid(data, segments)
        checks.check_motion(data, TEMPLATE, np.array(basis(data['cell_cm'])))
        print('Verified', stem, flush=True)


if __name__ == '__main__':
    main()
