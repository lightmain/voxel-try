"""Read-back checks for the game-scale rigged volumes."""
import bpy
import numpy as np

from build import CELL
import grid
import motion


def cavities(data):
    """Count sealed air cells and incident unit faces within each moving segment."""
    counts = {}
    for i, name in enumerate(data['bones'].tolist()):
        points = data['xyz'][data['bone'] == i]
        points = points - points.min(axis=0) + 1
        solid = np.zeros(points.max(axis=0)+2, dtype=bool)
        solid[tuple(points.T)] = True
        # Seed the exterior with every air cell that has a straight path out.
        # The one-cell border is always exterior, so all neighbours are in bounds.
        inside = np.ones_like(solid)
        for axis in range(3):
            inside &= np.logical_or.accumulate(solid, axis)
            inside &= np.flip(np.logical_or.accumulate(np.flip(solid, axis), axis), axis)
        # Follow turns in open passages until no more air can reach the exterior.
        while True:
            air = np.nonzero(inside & ~solid)
            sealed = np.ones(len(air[0]), dtype=bool)
            faces = 0
            for axis in range(3):
                for step in (-1, 1):
                    adjacent = list(air)
                    adjacent[axis] = air[axis] + step
                    sealed &= inside[tuple(adjacent)]
                    faces += np.count_nonzero(solid[tuple(adjacent)])
            if sealed.all():
                if len(sealed):
                    counts[name] = (len(sealed), faces)
                break
            inside[tuple(a[~sealed] for a in air)] = False
    return counts


def check_grid(data, segments):
    xyz, bones = data['xyz'], data['bones'].tolist()
    assert xyz.dtype.kind == 'i' and xyz.shape[1] == 3
    assert data['cell_cm'] * data['voxels_per_tile'] == data['tile_cm'] == 50
    assert data['matrices'].shape == (144, 28, 4, 4) and data['joints'].shape == (144, 28, 3)
    assert data['fps'] == 24
    for field in ('bone', 'part', 'material'):
        values = data[field]
        assert values.dtype.kind == 'i' and values.shape == (len(xyz),)
        assert np.array_equal(np.unique(values), np.arange(len(data[field+'s'])))
    for owner in ('Bike', 'Rider'):
        # Different rest volumes have their own coordinate systems. Only a
        # joint lining on another moving segment may coincide with the body.
        mask = np.array([n.startswith(owner+' / ') for n in bones])[data['bone']]
        match = np.array([p.startswith(owner+' / ') for p in data['parts']])
        assert np.array_equal(match[data['part']], mask)
        match = np.array([m.startswith(owner+' / ') for m in data['materials']])
        assert np.array_equal(match[data['material']], mask)
        body = xyz[mask & ~data['cap']]
        extent = np.ptp(body, axis=0)+1
        assert len(set(map(tuple, body.tolist()))) == len(body)
        assert len(grid.islands(map(tuple, body.tolist()))) == 1
        assert body[:,2].min() == 0
        target = 210. if owner == 'Bike' else 180.
        measured = extent[1 if owner == 'Bike' else 2] * data['cell_cm']
        assert abs(measured-target) <= data['cell_cm']
        print(owner, 'body', len(body), 'incl. liners', int(mask.sum()),
              'extent (voxels / cm)', extent, extent*data['cell_cm'])
    for i, part in enumerate(data['parts']):
        original = (data['part'] == i) & ~data['cap']
        assert len(grid.islands(map(tuple, xyz[original].tolist()))) == 1, part

    names = data['materials'].tolist()
    assert np.allclose([bpy.data.materials[n].diffuse_color[:] for n in names], data['palette'])
    faces = 0
    for obj, points, ids in segments(data):
        mesh = obj.data
        assert obj.parent_type == 'BONE' and obj.parent_bone == obj.name.split(' | ')[-1]
        cells = dict(zip(map(tuple, points.tolist()), ids.tolist()))
        assert len(points) == len(cells) and len(grid.islands(cells)) == 1, obj.name
        slots = [names.index(mat.name) for mat in mesh.materials]
        expected = {(p, d): m for p,m in cells.items()
                    for d,q in zip(grid.v2.dirs,grid.v2.neighbors(p)) if q not in cells}
        for face in mesh.polygons:
            assert len(face.vertices) == 4 and face.area == 1.
            key = (tuple(face.center-.5*face.normal), tuple(face.normal))
            assert expected.pop(key) == slots[face.material_index]
        assert not expected
        faces += len(mesh.polygons)
    print('Verified', len(xyz), 'voxel records,', faces, 'faces,',
          len(names), 'materials,', len(data['parts']), 'parts')


def check_motion(data, reference, to_rig):
    """Check each pose against the unmodified ride in the chassis frame."""
    names = data['bones'].tolist()
    cm = data['cell_cm']
    transforms = data['matrices']
    with np.load(reference.with_suffix('.npz')) as source:
        assert names == source['bones'].tolist()
        initial = source['matrices']
        original = np.linalg.inv(initial[:, :1]) @ initial
    assert names[0] == 'Bike / chassis'
    physical = to_rig @ transforms @ np.linalg.inv(to_rig)
    relative = np.linalg.inv(physical[:, :1]) @ physical
    error = 0.
    for index, name in enumerate(names):
        pts = data['xyz'][data['bone']==index]
        vertical = transforms[:, index, 2]
        # Reduce in blocks instead of retaining 144 heights per voxel.
        lowest = np.full(len(vertical), np.inf)
        for start in range(0, len(pts), 16384):
            block = pts[start:start+16384] @ vertical[:, :3].T
            lowest = np.minimum(lowest, block.min(0))
        low = lowest + vertical[:, 3] - .5*np.abs(vertical[:,:3]).sum(1)
        if name.split(' / ')[1] in motion.WHEELS:
            error = max(error, np.max(np.abs(low+.5)))
            assert np.allclose(relative[:,index,:3,:3], original[:,index,:3,:3], atol=1e-5)
        else:
            assert low.min() > -.5, name
            assert np.allclose(relative[:,index], original[:,index], atol=2e-4, rtol=0), name
    assert error < 1e-4
    assert np.isclose(float(bpy.context.scene.unit_settings.scale_length)*100, CELL)
    print('Maximum wheel contact error (cm):', round(error*cm, 7))
    for suffix in ('.L', '.R'):
        hand = names.index('Rider / hand'+suffix)
        steer = names.index('Bike / steering')
        palm = data['xyz'][data['bone']==hand]
        grips = [m.startswith('Bike / grip / ') for m in data['materials']]
        grip = data['xyz'][(data['bone']==steer) & np.array(grips)[data['material']]]
        relative_hand = np.linalg.inv(transforms[:,steer]) @ transforms[:,hand]
        assert np.allclose(relative_hand, relative_hand[:1], atol=2e-4, rtol=0)
        local = palm @ relative_hand[0,:3,:3].T + relative_hand[0,:3,3]
        # A centre separation below one cube edge implies contact even under
        # arbitrary rotations, since the two inscribed spheres overlap.
        distance = np.linalg.norm(local[:,None]-grip[None,:], axis=-1).min()
        assert distance <= 1., (suffix, distance)
        print('Hand', suffix, 'nearest grip centre (cells)', round(distance, 4))
