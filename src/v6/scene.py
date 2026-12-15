"""Replace the V5.1 segment meshes without rebinding or baking the animation."""
import argparse
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
import sys

import bpy
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'assets/v5/V5.1-parts.blend'
spec = spec_from_file_location('v2', ROOT / 'src/v2/build.py')
v2 = module_from_spec(spec)
spec.loader.exec_module(v2)


def volumes(data):
    """V5.1 allows overlapping joint caps. The outer garment always wins."""
    xyz, cap = data['xyz'], data['cap']
    assert xyz.dtype.kind == 'i' and cap.dtype.kind == 'b'
    assert len(np.unique(xyz[~cap], axis=0)) == np.count_nonzero(~cap)
    for key, table in [('bone','bones'), ('part','parts'), ('material','materials')]:
        labels = data[key]
        assert labels.shape == (len(xyz),) and labels.dtype.kind in 'iu'
        assert 0 <= labels.min() <= labels.max() < len(data[table])
    result = {}
    for index, name in enumerate(data['bones'].tolist()):
        selected = data['bone'] == index
        ordered = np.r_[np.flatnonzero(selected & cap), np.flatnonzero(selected & ~cap)]
        cells = {tuple(p): (0, c) for p, c in zip(xyz[ordered].tolist(),
                                                 data['material'][ordered].tolist())}
        assert v2.components(cells) == [len(cells)], name
        result[name] = cells
    return result


def check_motion(scene, data):
    rig = scene.objects['V4 | Worker']
    names = data['bones'].tolist()
    objects = [scene.objects['Voxel | ' + name] for name in names]
    assert len(objects) == 18 and scene.frame_start == 1
    assert scene.frame_end == scene.render.fps == int(data['fps']) == 24
    assert np.isclose(scene.unit_settings.scale_length * 100, data['cell_cm'])
    for name, obj in zip(names, objects):
        assert obj.parent == rig and obj.parent_type == 'BONE' and obj.parent_bone == name
    for frame in range(1, scene.frame_end + 2):
        scene.frame_set(frame)
        index = (frame - 1) % scene.frame_end
        matrices = np.array([np.array(o.matrix_world) for o in objects])
        joints = [(rig.matrix_world @ rig.pose.bones[name].head)[:] for name in names]
        assert np.allclose(matrices, data['matrices'][index], atol=1e-4, rtol=0), frame
        assert np.allclose(joints, data['joints'][index], atol=1e-4, rtol=0), frame
    scene.frame_set(1)


def verify_surface(scene, segments, materials):
    count = 0
    for name, cells in segments.items():
        mesh = scene.objects['Voxel | ' + name].data
        assert [m.name for m in mesh.materials] == materials
        expected = {(p, d): color for p, (_, color) in cells.items()
                    for d, q in zip(v2.dirs, v2.neighbors(p)) if q not in cells}
        for face in mesh.polygons:
            point = tuple(face.center - .5 * face.normal)
            assert len(face.vertices) == 4 and face.area == 1
            assert expected.pop((point, tuple(face.normal))) == face.material_index
        assert not expected, name
        count += len(mesh.polygons)
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, default=Path('build/v6'))
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    folder = ROOT / args.directory
    target = folder / 'V6.1-parts.blend'
    with np.load(folder / 'V6.1-parts.npz') as archive:
        data = dict(archive)
    segments = volumes(data)
    materials = data['materials'].tolist()
    os.chdir(folder)
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    check_motion(scene, data)
    scene.name = 'V6.1 | Rigid voxel parts'
    bpy.data.collections['V5.1 | Articulated voxels'].name = 'V6.1 | Articulated voxels'
    # v2.surface clears meshes in its input scene. Only pass a scratch scene.
    scratch = bpy.data.scenes.new('Segment')
    for name, cells in segments.items():
        obj = scene.objects['Voxel | ' + name]
        old = obj.data
        assert old.users == 1 and [m.name for m in old.materials] == materials
        v2.surface(scratch, cells, ['Replacement'], materials)
        temporary, = scratch.objects
        obj.data = temporary.data
        bpy.data.objects.remove(temporary, do_unlink=True)
        bpy.data.meshes.remove(old)
        obj.data.name = obj.name
    bpy.data.scenes.remove(scratch)
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(target))
    check_motion(bpy.context.scene, data)
    quads = verify_surface(bpy.context.scene, segments, materials)
    print('Verified', len(segments), 'rigid segments,', quads, 'quads, 24 poses and loop')


if __name__ == '__main__':
    main()
