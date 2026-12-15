"""V4.4: stabilize the sampled V4.2 walk in moving integer coordinate frames."""
from pathlib import Path

import numpy as np
from scipy import ndimage


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'assets/v4/walk.npz'
OUTPUT = ROOT / 'build/v4/stable/walk.npz'

# Each group shares one integer translation. The cost of a label transition is
# measured in frames of disagreement with V4.3. Fast articulations need less.
GROUPS = [
    ((0, 1, 2, 3, 4), 3.6),    # Head including the thin projected LED
    ((5, 6, 7), 1.6),           # Jacket, straps, chest unit
    ((8,), 1.6),                # Belt
    ((9, 10), 2.1),             # Backpack
    *(((i,), 0.9) for i in range(11, 15)),  # Sleeves and gloves
    ((15,), 0.7),               # Trousers
    *(((i,), 0.8) for i in range(16, 22)),  # Leg equipment and boots
]


def offsets(points):
    centers = np.array([p.mean(axis=0) for p in points])
    centers -= centers.mean(axis=0)
    # Pick the grid phase once, over the complete loop. This keeps small
    # oscillations around a rounding threshold from introducing extra steps.
    phases = np.arange(-10, 10)[:, None, None] / 20
    shifts = np.rint(centers + phases)
    residual = centers - shifts
    cost = residual.var(axis=1) + 0.1 * np.abs(shifts - np.roll(shifts, 1, axis=1)).mean(axis=1)
    return shifts[cost.argmin(axis=0), :, np.arange(3)].T.astype('i')


def cycle(raw, candidates, neighbors, cost):
    """Exact cyclic Potts model: keep the current label or pay to switch.

    Optimize the first label too, including the transition from frame 24 to 1.
    A replacement (empty included) must occur within one face step this frame.
    """
    n, count = raw.shape
    k = len(candidates)
    labels = candidates.T
    allowed = (neighbors[:, :, :, None] == labels).any(axis=1)
    # Do not let changing colours on a thin surface favour erasing it.
    penalty = np.where(raw[:, :, None] == labels, 0, np.where(labels == 0, 1.45, 1))
    penalty = np.where(allowed, penalty, 1000).astype('f')
    transition = (1 - np.eye(k, dtype='f')) * cost
    best = np.full(count, np.inf)
    chosen = np.empty_like(raw)
    index = np.arange(count)
    for first in range(k):
        # Fix frame 1, accumulate the cheapest path to every subsequent label.
        score = penalty[0, :, first, None] + transition[first]
        back = []
        for f in range(1, n):
            if f > 1:
                paths = score[:, :, None] + transition
                back.append(paths.argmin(axis=1))
                score = paths.min(axis=1)
            score += penalty[f]
        score += transition[first]
        state = score.argmin(axis=1)
        total = score[index, state]
        take = total < best
        best[take] = total[take]
        for f in range(n-1, 0, -1):
            chosen[f, take] = labels[index[take], state[take]]
            if f > 1:
                state = back[f-2][index, state]
        chosen[0, take] = labels[take, first]
    assert (best < 1000).all()
    return chosen


def stabilize(points, colors, cost, lamp=None):
    translations = offsets(points)
    local = [p - t for p, t in zip(points, translations)]
    origin = np.array([p.min(0) for p in local]).min(0) - 1
    shape = np.array([p.max(0) for p in local]).max(0) - origin + 2
    dense = np.zeros((len(points), *shape), dtype='int16')
    for row, p, c in zip(dense, local, colors):
        row[tuple((p-origin).T)] = c
    flat = dense.reshape(len(points), -1)
    active = np.flatnonzero(flat.min(axis=0) != flat.max(axis=0))
    # Process columns with the same number of observed labels together.
    ordered = np.sort(flat[:, active], axis=0)
    unique = np.vstack((np.ones(len(active), bool), np.diff(ordered, axis=0) != 0))
    sizes = unique.sum(axis=0)
    steps = np.array([0, 1, shape[2], shape[2]*shape[1]])
    steps = np.r_[steps, -steps[1:]]
    result = flat.copy()
    for k in np.unique(sizes):
        mask = sizes == k
        cells = active[mask]
        candidates = ordered[:, mask].T[unique[:, mask].T].reshape(-1, k).T
        neighbors = flat[:, steps[:, None] + cells]
        result[:, cells] = cycle(flat[:, cells], candidates, neighbors, cost)
    if lamp is not None:
        # Keep the projected LED from V4.3 on the front of the housing, using
        # its majority-vote footprint in the aligned head's XZ plane.
        lo, hi, light, casing = lamp
        lit = (dense == light).any(axis=2).mean(axis=0) > .5
    for row, t in zip(result.reshape(dense.shape), translations):
        if lamp is not None:
            housing = (row >= lo) & (row < hi)
            x, z = np.nonzero(lit & housing.any(axis=1))
            row[row == light] = casing
            row[x, housing.argmax(axis=1)[x, z], z] = light
            assert len(x) == lit.sum()
        coords = np.nonzero(row)
        yield np.stack(coords, axis=1) + origin + t, row[coords]


def disconnects(mask):
    labels, count = ndimage.label(mask)
    assert count
    if count == 1:
        return np.zeros(0, int), np.empty((0, 3), int)
    biggest = np.bincount(labels.ravel())[1:].argmax() + 1
    points = np.nonzero(mask & (labels != biggest))
    return labels[points], np.stack(points, axis=1)


def validate(grid, nmat, nparts):
    # As in V4.3, remove isolated specks and attach detached fragments to
    # touching parts without changing the material at any surviving coordinate.
    _, lost = disconnects(grid != 0)
    assert len(lost) < 100, len(lost)
    grid[tuple(lost.T)] = 0
    owners = (grid - 1) // nmat
    pending = []
    for i in range(nparts):
        xyz = np.argwhere(owners == i)
        lo, hi = xyz.min(0), xyz.max(0) + 1
        region = tuple(map(slice, lo, hi))
        ids, detached = disconnects(owners[region] == i)
        for key in np.unique(ids):
            fragment = detached[ids == key] + lo
            pending.append(fragment)
            owners[tuple(fragment.T)] = -1
    neighbors = np.vstack((np.eye(3, dtype=int), -np.eye(3, dtype=int)))
    reassigned = sum(map(len, pending))
    assert reassigned < 100, reassigned
    while pending:
        remaining = []
        for fragment in pending:
            adj = (fragment[:, None, :] + neighbors).reshape(-1, 3)
            votes = owners[tuple(adj.T)]
            if not (votes >= 0).any():
                remaining.append(fragment)
                continue
            part = np.bincount(votes[votes >= 0]).argmax()
            coords = tuple(fragment.T)
            owners[coords] = part
            grid[coords] = part*nmat + (grid[coords]-1) % nmat + 1
        assert len(remaining) < len(pending)
        pending = remaining
    assert ndimage.label(grid != 0)[1] == 1
    return len(lost), reassigned


def main():
    with np.load(SOURCE) as data:
        xyz, part, material = (data[k] for k in ('xyz', 'part', 'material'))
        slices = [slice(a, b) for a, b in zip(data['offsets'], data['offsets'][1:])]
        metadata = {k: data[k] for k in ('parts', 'materials', 'palette', 'fps', 'cell_cm')}
    nmat = len(metadata['materials'])
    nparts = len(metadata['parts'])
    assert len(slices) == metadata['fps'] == 24
    assert sorted(i for group, _ in GROUPS for i in group) == list(range(nparts))
    assert xyz.dtype.kind == 'i' and xyz[:, 2].min() == 0
    assert 0 <= part.min() <= part.max() < nparts
    assert 0 <= material.min() <= material.max() < nmat
    # Zero represents empty. Every other integer packs an owner/material pair.
    labels = part * nmat + material + 1
    origin = xyz.min(0) - 2
    shape = xyz.max(0) - origin + 3
    source = np.zeros((len(slices), *shape), dtype='int16')
    for grid, sl in zip(source, slices):
        grid[tuple((xyz[sl] - origin).T)] = labels[sl]
        assert np.count_nonzero(grid) == sl.stop - sl.start
    output = np.zeros_like(source)
    lamp_base = metadata['parts'].tolist().index('02 Helmet / headlamp') * nmat + 1
    lamp = (lamp_base, lamp_base+nmat, lamp_base+metadata['materials'].tolist().index('lamp'),
            lamp_base+metadata['materials'].tolist().index('black'))
    for group, cost in GROUPS:
        indices = [np.flatnonzero(np.isin(part[sl], group)) + sl.start for sl in slices]
        frames = stabilize([xyz[i] for i in indices], [labels[i] for i in indices],
                           cost, lamp if 2 in group else None)
        for grid, original, (p, c) in zip(output, source, frames):
            coords = tuple((p-origin).T)
            # Prefer the current frame's owner where two candidates overlap.
            take = (grid[coords] == 0) | np.isin((original[coords]-1)//nmat, group)
            grid[tuple((p[take]-origin).T)] = c[take]

    result = []
    for i, (grid, original) in enumerate(zip(output, source), 1):
        interior = ndimage.binary_erosion(original != 0)
        restore = interior & (grid == 0)
        grid[restore] = original[restore]
        ground = -origin[2] + 1
        grid[:, :, :ground] = original[:, :, :ground]
        lost, reassigned = validate(grid, nmat, nparts)
        assert np.array_equal(grid[:, :, :ground], original[:, :, :ground])
        assert ndimage.binary_dilation(original != 0)[grid != 0].all()
        coords = np.nonzero(grid)
        values = grid[coords].astype('i') - 1
        result.append((np.stack(coords, axis=1).astype('i') + origin, values//nmat, values%nmat))
        print(f'Frame {i:2d}  cells {len(values)}  removed {lost}  reassigned {reassigned}')

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUTPUT, **metadata, offsets=np.cumsum([0]+[len(r[0]) for r in result]),
                        **{k: np.concatenate(v) for k, v in zip(('xyz', 'part', 'material'), zip(*result))})
    print('Saved', OUTPUT)


if __name__ == '__main__':
    main()
