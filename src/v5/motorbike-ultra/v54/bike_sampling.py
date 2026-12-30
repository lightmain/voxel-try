"""Direct 3 x 3 x 3 volume sampling of the closed motorcycle solids."""
from collections import defaultdict, deque

import bpy
import numpy as np
from mathutils import Vector

from build import ROOT, NAME, BONE, JOINTS
import grid
from bike_finishes import finish

SOURCE = ROOT / f'assets/v5/motorbike-ultra/{NAME}-source.blend'


def sample_volume(cell_cm):
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    objects = [o for o in bpy.data.collections[NAME].all_objects if o.type == 'MESH']
    for obj in objects:
        assert not obj.parent
        obj.location = obj.location * (3/cell_cm) - Vector((0, 0, .5))
        obj.scale *= 3/cell_cm
    bpy.context.view_layer.update()
    # The fine samples for cell (i,j,k) are 3*(i,j,k) + (-1..1,-1..1,0..2).
    corners = np.array([(o.matrix_world @ Vector(p))[:] for o in objects for p in o.bound_box])
    offset = np.array([1, 1, 0])
    lo = np.floor((corners.min(0)+offset)/3).astype(int)-1
    hi = np.ceil((corners.max(0)+offset)/3).astype(int)+1
    shape = hi-lo
    volume = np.zeros(shape*3, np.int16)
    origin = 3*lo-offset
    labels = [None]
    weights = [0]
    minimum = [28]

    def priority(obj):
        return (obj.get('priority', 0), grid.LAYERS.index(int(obj['part'][:2])),
                -float(np.prod(obj.dimensions[:])), obj.name)

    graph = bpy.context.evaluated_depsgraph_get()
    for obj in sorted(objects, key=priority):
        points = np.asarray(list(grid.v2.inside(obj, graph)), dtype=np.int32)
        if not len(points):
            continue
        part = obj['part']
        color = obj.active_material.name
        role = finish(int(part[:2]), obj.name, color)
        # Keep thin controls, lenses and cables even when the centre ray misses.
        name = obj.name.split('.')[0]
        limit = 12
        if role in ('glass', 'mirror', 'headlight', 'signal', 'taillight', 'grip'):
            limit = 7
        if name in ('Mirror stem', 'Brake lever', 'Hydraulic line', 'Control cable',
                    'Riser', 'Bar end', 'Plug', 'Rear | Mudguard', 'Screen bead', 'Splash flap'):
            limit = 5
        weight = {'headlight': 4., 'taillight': 5., 'signal': 5., 'screen': 3.,
                  'mirror': 3., 'decal': 2.8, 'indicator': 4., 'rotor': 1.5,
                  'strap': 1.3}.get(role, 1.)
        if name in ('Vertical divider', 'Cross divider'):
            # The grille only occupies one out of three samples at 16.
            weight = 20. if cell_cm > 2. else 4.5
        volume[tuple((points-origin).T)] = len(labels)
        labels.append((part, 'Bike / '+role+' / '+color))
        minimum.append(limit)
        weights.append(weight)

    # Count exposed neighbours on the fine lattice, so paint on the outside
    # gets a stronger vote than the underlying solid.
    air = volume == 0
    surface = np.zeros(volume.shape, dtype=np.uint8)
    for axis in range(3):
        for direction in (1, -1):
            surface += np.roll(air, direction, axis=axis)

    def blocks(array):
        return array.reshape(shape[0],3,shape[1],3,shape[2],3).transpose(0,2,4,1,3,5)

    counts = np.count_nonzero(blocks(volume), axis=(3,4,5))
    positions = np.nonzero(counts)
    samples = blocks(volume)[positions].reshape(-1,27)
    exposure = blocks(surface)[positions].reshape(-1,27)
    del volume, surface, air
    # Merge votes for many repeated objects sharing a material and part.
    table = list(dict.fromkeys(labels))
    ids = np.array([table.index(item) for item in labels])
    weights = np.asarray(weights)
    minimum = np.asarray(minimum, dtype=np.uint8)
    winners = np.empty(len(samples), dtype=np.int32)
    keep = np.empty(len(samples), dtype=bool)
    # Bound the working set at 64 voxels per tile. A full vote matrix
    # would allocate a column per finish for every occupied voxel.
    covered = counts[positions]
    batch = 32768
    for start in range(0, len(samples), batch):
        chunk = slice(start, start+batch)
        rows = np.arange(len(samples[chunk]))
        totals = np.zeros((len(rows), len(table)), dtype=np.float32)
        for column in range(27):
            s = samples[chunk, column]
            totals[rows, ids[s]] += (1 + 2*exposure[chunk, column])*weights[s]
        winners[chunk] = np.argmax(totals, axis=1)
        keep[chunk] = covered[chunk] >= np.min(minimum[samples[chunk]], axis=1)
    points = np.column_stack(positions)+lo
    candidates = {tuple(p): table[i] for p,i in zip(points.tolist(),winners.tolist())}
    return candidates, set(map(tuple, points[keep].tolist()))


def join_gaps(candidates, occupied):
    """Prefer short paths through samples actually hit by the source geometry."""
    groups = grid.islands(occupied)
    main = set(groups[0])
    # Search only outwards from small detached groups.
    for group in groups[1:]:
        pending = deque(group)
        prev = dict.fromkeys(group)
        while pending:
            p = pending.popleft()
            if p in main:
                while p is not None:
                    main.add(p)
                    p = prev[p]
                main.update(group)
                break
            for q in grid.v2.neighbors(p):
                if q in candidates and q not in prev:
                    prev[q] = p
                    pending.append(q)
        else:
            assert len(group) < 10, ('Detached component', len(group), group[0])
    return main


def sample(cell_cm):
    candidates, occupied = sample_volume(cell_cm)
    points = join_gaps(candidates, occupied)
    by_bone = defaultdict(list)
    for p in points:
        by_bone[BONE[int(candidates[p][0][:2])]].append(p)
    assert by_bone.keys() == JOINTS.keys()
    # A moving axle may cut through a stationary solid. Transfer the small
    # disconnected fragments to a touching neighbour, retaining the finish.
    fixed, loose = {}, []
    for name in JOINTS:
        main, *pieces = grid.islands(by_bone[name])
        fixed.update((p, candidates[p][0]) for p in main)
        loose.extend(pieces)
    print('Bike samples / joined / transferred:', len(occupied), len(points),
          sum(map(len, loose)), flush=True)
    grid.attach(fixed, loose)
    parts = defaultdict(list)
    for p, part in fixed.items():
        parts[part].append(p)
    output = {name:{} for name in JOINTS}
    for part, group in sorted(parts.items()):
        segment = output[BONE[int(part[:2])]]
        for i, section in enumerate(grid.islands(group)):
            label = part if i == 0 else f'{part} / {i+1}'
            for p in section:
                segment[p] = label, candidates[p][1], False
    return output
