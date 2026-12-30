"""Build and verify the 32-cell hand-edited rider and motorcycle in Blender."""
import argparse
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'v54')]
import bike
import luggage
import rider
import greedy
import resample as ride

SOURCE = greedy.SOURCE / 'V5.4-motorbike-ultra-32'
STEM = 'V5.5-motorbike-ultra-32'
OUT = ride.OUT / 'v55'
TARGET = OUT / (STEM+'.blend')
DATA = OUT / (STEM+'.npz')


def apply_edits(data):
    """Edit in each owner's rest space. Preserve independent joint liners."""
    assert data['voxels_per_tile'] == 32 and data['cell_cm'] == 1.5625
    assert list(data['bones'][:2]) == ['Bike / chassis', 'Bike / steering']
    assert data['parts'][29] == 'Bike / 12 Tank'
    assert data['materials'][51] == 'Bike / paint / yellow'
    body = ~data['cap']
    records = np.column_stack([data[k] for k in ('xyz', 'bone', 'part', 'material', 'cap')])
    rows = records[~body].tolist()
    names = data['bones'].tolist()
    for owner, patches in [('Bike', [bike, luggage]), ('Rider', [rider])]:
        select = body & np.array([s.startswith(owner+' / ') for s in names])[data['bone']]
        cells = {(x,y,z):(b,p,m) for x,y,z,b,p,m,_ in records[select].tolist()}
        assert len(cells) == select.sum()
        for patch in patches:
            before = cells.copy()
            patch.refine(cells)
            common = before.keys() & cells.keys()
            assert all(before[q][:2] == cells[q][:2] for q in common)
            print(patch.__name__, 'added', len(cells)-len(common),
                  'removed', len(before)-len(common), 'repainted',
                  sum(before[q][2] != cells[q][2] for q in common), flush=True)
        rows.extend((*q, *value, 0) for q, value in cells.items())
    out = np.asarray(sorted(rows, key=lambda r:(r[3], *r[:3])), dtype='i4')
    assert len(np.unique(out[:, :4], axis=0)) == len(out)
    data.update(xyz=out[:, :3], bone=out[:, 3], part=out[:, 4], material=out[:, 5],
                cap=out[:, 6].astype(bool))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    OUT.mkdir(parents=True, exist_ok=True)
    with np.load(str(SOURCE)+'.npz') as src:
        expected = dict(src)
    original_cavities = ride.checks.cavities(expected)
    apply_edits(expected)
    assert ride.checks.cavities(expected) == original_cavities
    if not args.check_only:
        bpy.ops.wm.open_mainfile(filepath=str(SOURCE)+'.blend')
        scene = bpy.context.scene
        scene.frame_set(1)
        names = expected['materials'].tolist()
        tires = {}
        for obj, xyz, ids in ride.segments(expected):
            ride.replace_mesh(obj, xyz, ids, names)
            if obj.name in ride.motion.WHEELS:
                tires[obj.name] = xyz.astype(float)
        ride.checks.check_grid(expected, ride.segments)
        # The tread silhouette has changed. Retain the original angular
        # tracks and recompute the suspension and chassis support heights.
        rig = scene.objects[ride.motion.RIG]
        rig.animation_data_clear()
        for bone in rig.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        ride.motion.animate(rig)
        ride.motion.contact(scene, rig, tires)
        expected.update(ride.animation(expected))
        scene.name = STEM+'-cells'
        ride.save(OUT/(scene.name+'.blend'))
        greedy.merge_scene(expected, TARGET)
        np.savez_compressed(DATA, **expected)
    else:
        bpy.ops.wm.open_mainfile(filepath=str(TARGET))
        expected.update(ride.animation(expected))
    with np.load(DATA) as saved:
        assert set(saved.files) == set(expected)
        for key in saved.files:
            assert np.array_equal(saved[key], expected[key]), key
        greedy.verify_scene(dict(saved), TARGET)


if __name__ == '__main__':
    main()
