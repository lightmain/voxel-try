"""V5.1 integer-grid bake for the 304-cell specialist, using NumPy only."""
import numpy as np


PELVIS = np.array([0, 0, (1395.625 - 803) / 3.75])
FRAMES = 24
TORSO = ('head', 'pack', 'chest', 'pelvis')
PRIORITY = dict(pelvis=2, thigh=3, shin=3, upper_arm=4, forearm=4, chest=5,
                foot=6, kneepad=7, pack=8, hand=9, head=10)


def pitch(xyz, pivot, degrees):
    # The three integer shears from v5/grid.py. Each one is reversible.
    p = xyz.copy()
    y, z = p[:, 1], p[:, 2]
    angle = np.deg2rad(degrees)
    k = np.tan(angle/2)
    y -= np.rint(k * (z-pivot[2])).astype('i')
    z += np.rint(np.sin(angle) * (y-pivot[1])).astype('i')
    y -= np.rint(k * (z-pivot[2])).astype('i')
    return p


def poses(data):
    names = data['bones'].tolist()
    sway = np.rint(data['joints'][:FRAMES, names.index('pelvis')] - PELVIS).astype('i')
    blocks = []
    for i, name in enumerate(names):
        ids = np.flatnonzero(data['bone'] == i)
        points = data['xyz'][ids].astype('i')
        if name in TORSO:
            # Fixed lean up to the shoulders. The face and the hard-shell
            # pack translate without any shearing, as in the V5.1 templates.
            points[:, 1] -= (5 if name == 'pack' else
                             np.clip((points[:, 2]-165+7)//14, 0, 5))
        pivot = np.rint(points[~data['cap'][ids]].mean(axis=0))
        blocks.append((ids, points, pivot, {0: points}))
    for f in range(FRAMES):
        frame = np.empty_like(data['xyz'], dtype='i')
        for name, (ids, points, pivot, cache), matrix in zip(names, blocks, data['matrices'][f]):
            if name in TORSO:
                frame[ids] = points + sway[f]
                continue
            degrees = np.rad2deg(np.arctan2(matrix[2, 1], matrix[2, 2]))
            # Whole glove and tablet move together. No rotating a thin finger.
            angle = 0 if name.startswith('hand') else 3 * round(degrees/3)
            if angle not in cache:
                cache[angle] = pitch(points, pivot, angle)
            delta = matrix[:3, :3] @ pivot + matrix[:3, 3] - pivot
            placed = cache[angle] + np.rint(delta).astype('i')
            if name.startswith('foot'):
                phase = (f+(12 if name.endswith('R') else 0)) % FRAMES
                z = placed[:, 2].min()
                if phase <= 14 or z < 0:
                    placed[:, 2] -= z
            frame[ids] = placed
        yield frame


def components(count, a, b):
    """Join adjacent runs and compress the parent links after each pass."""
    parent = np.arange(count, dtype='i')
    while True:
        x, y = parent[a], parent[b]
        mask = x != y
        if not mask.any():
            return parent
        x, y = x[mask], y[mask]
        np.minimum.at(parent, np.maximum(x, y), np.minimum(x, y))
        while not np.array_equal(parent, parent[parent]):
            parent = parent[parent]


def connect(flat, owner, shape, nparts):
    """Collapse same-owner vertical spans into runs, then connect touching runs.

    Flat cell indices are strictly increasing, with a one-cell empty border.
    A contact along any axis means a shared face. Edge/corner contacts do
    not enter the graph.
    """
    start = np.r_[True, (np.diff(flat) != 1) | (owner[1:] != owner[:-1])]
    run = np.cumsum(start, dtype='i')
    part = np.r_[-1, owner[start]]
    lookup = np.zeros(np.prod(shape), 'i')
    lookup[flat] = run
    edges = []
    for step in (1, shape[2], shape[1]*shape[2]):
        other = lookup[flat+step]
        new = start | np.r_[True, other[1:] != other[:-1]]
        take = new & (other > 0) & (other != run)
        edges.append((run[take], other[take]))
    a, b = (np.concatenate(v) for v in zip(*edges))
    same = part[a] == part[b]
    group = components(len(part), a[same], b[same])
    size = np.bincount(group[run], minlength=len(part))
    # Keep the largest connected component of each moving part. Small
    # fragments left by collisions inherit a touching part, or are discarded
    # when isolated from the entire model. Retain the original material.
    keep = np.array([np.argmax(np.where(part == i, size, 0)) for i in range(nparts)])
    assert (size[keep] > 0).all(), 'Missing part'
    owners = np.full(len(part), -1, 'i')
    owners[keep] = np.arange(nparts)
    a, b = group[a[~same]], group[b[~same]]
    pending = np.flatnonzero((size > 0) & (owners < 0))
    while len(pending):
        progress = False
        for key in pending:
            votes = owners[np.r_[b[a == key], a[b == key]]]
            if (votes >= 0).any():
                owners[key] = np.bincount(votes[votes >= 0]).argmax()
                progress = True
        if not progress:
            break
        pending = pending[owners[pending] < 0]
    # Each reassignment extended one contiguous part by a face contact.
    # Check that the final part-to-part contact graph also spans the body.
    i, j = owners[a], owners[b]
    valid = (i >= 0) & (j >= 0)
    body = components(nparts, i[valid], j[valid])
    assert (body == body[0]).all(), ('Disconnected body', body)
    result = owners[group[run]]
    assert np.count_nonzero(result != owner) < 1000, 'Large detached fragment'
    return result


def resolve(points, data, order):
    origin = points.min(axis=0) - 1
    shape = points.max(axis=0) - origin + 2
    # Give real surfaces precedence over joint liners. Use source indices
    # instead of packing a material and a part into one small integer.
    index = np.ravel_multi_index((points-origin).T, shape)
    grid = np.full(np.prod(shape), -1, 'i')
    np.maximum.at(grid, index[order], np.arange(len(order), dtype='i'))
    flat = np.flatnonzero(grid >= 0)
    ids = order[grid[flat]]
    old = data['part'][ids].astype('i')
    owners = connect(flat, old, shape, len(data['parts']))
    take = owners >= 0
    xyz = points[ids[take]]
    part = owners[take]
    mat = data['material'][ids[take]]
    assert np.array_equal(np.ravel_multi_index((xyz-origin).T, shape), flat[take])
    assert 0 <= part.min() <= part.max() < len(data['parts'])
    assert 0 <= mat.min() <= mat.max() < len(data['materials'])
    feet = [data['parts'].tolist().index('foot'+s) for s in ('.L', '.R')]
    assert xyz[:, 2].min() == 0 and np.isin(part[xyz[:, 2] == 0], feet).all()
    assert np.abs(xyz).max() <= np.iinfo(np.int16).max
    print(f'{len(xyz)} cells, {(~take).sum()} dropped, {np.sum(part != old[take])} reassigned',
          flush=True)
    return xyz.astype('i2'), part.astype('u1'), mat


def bake(folder):
    with np.load(folder/'parts.npz') as archive:
        data = dict(archive)
    assert data['fps'] == FRAMES and len(data['matrices']) >= FRAMES
    assert data['xyz'].dtype.kind == 'i' and np.isin(data['cap'], (0, 1)).all()
    data['cap'] = data['cap'].astype(bool)
    assert len(data['parts']) == 18 and data['palette'].shape == (len(data['materials']), 4)
    assert np.isfinite(data['palette']).all() and data['cell_cm'] > 0
    for field, table in [('part', 'parts'), ('bone', 'bones'), ('material', 'materials')]:
        assert data[field].dtype.kind in 'ui' and data[field].shape == (len(data['xyz']),)
        assert 0 <= data[field].min() <= data[field].max() < len(data[table])
    ranks = np.array([PRIORITY[name.split('.')[0]] for name in data['parts']])
    priority = ranks[data['part']] - 20*data['cap'].astype('i')
    order = np.argsort(priority, kind='stable')
    frames = []
    for number, points in enumerate(poses(data), 1):
        print(f'Grid {number:02}: ', end='')
        frames.append(resolve(points, data, order))
    meta = {k: data[k] for k in ('parts', 'materials', 'palette', 'cell_cm', 'fps')}
    offsets = np.cumsum([0]+[len(row[0]) for row in frames])
    np.savez_compressed(folder/'walk.npz', **meta, offsets=offsets,
                        **{k: np.concatenate(v) for k, v in
                           zip(('xyz', 'part', 'material'), zip(*frames))})
