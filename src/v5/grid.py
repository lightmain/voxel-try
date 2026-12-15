"""Bake rigid voxel segments (V5.1) and combine with local V4.3 samples (V5.2).

Run with conda's utils environment after the Blender export in parts.py.
"""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'build/v5'
sys.path.insert(0, str(ROOT/'src/v4'))
from stabilize import validate


def integer_pitch(p, pivot, angle):
    """Rotate around X as three reversible, integral shears in the YZ plane.

    At each step one coordinate changes by a function of the other. No two
    input voxels of a segment can land in the same output cell.
    """
    p = p.copy()
    a = np.deg2rad(angle)
    y, z = p[:,1], p[:,2]
    y -= np.rint(np.tan(a/2)*(z-pivot[2])).astype('i')
    z += np.rint(np.sin(a)*(y-pivot[1])).astype('i')
    y -= np.rint(np.tan(a/2)*(z-pivot[2])).astype('i')
    return p


TORSO = ('head', 'chest', 'pack', 'pelvis')


def lean(points, name):
    """The fixed upper-body pose of the original 152-cell templates."""
    points[:,1] -= 2 if name == 'pack' else np.clip((points[:,2]-85)//10,0,4)


def motion(d, *, preposed=False):
    """Reuse a single upper body and a small set of pitches for each limb."""
    all_points = np.empty((len(d['matrices']), *d['xyz'].shape), dtype='i')
    bones = d['bones'].tolist()
    core = d['joints'][:,bones.index('pelvis')] - [0,0,95/d['cell_cm']-.5]
    for i, name in enumerate(bones):
        sel = d['bone'] == i
        p = d['xyz'][sel]
        if name in TORSO:
            # Bake the forward lean once. Keep the goggles, lamp, pack and
            # chest firmly attached, ignoring the subtle upper-body twist.
            if not preposed:
                lean(p,name)
            all_points[:,sel] = p + np.rint(core).astype('i')[:,None,:]
            continue
        pivot = np.rint(p[~d['cap'][sel]].mean(0))
        cache = {}
        for f,m in enumerate(d['matrices'][:,i]):
            pitch = np.rad2deg(np.arctan2(m[2,1],m[2,2]))
            # A one-cell-wide finger can disconnect even under a reversible
            # shear. Translate each glove as one template at its posed center.
            angle = 0 if name.startswith('hand') else 3*round(pitch/3)
            if angle not in cache:
                cache[angle] = integer_pitch(p,pivot,angle)
            offset = np.rint(m[:3,:3] @ pivot + m[:3,3] - pivot).astype('i')
            points = cache[angle] + offset
            if name.startswith('foot'):
                phase = (f + (12 if name.endswith('R') else 0))%24
                z = points[:,2].min()
                # Reduced templates can move the lowest corner by a whole
                # cell as the toe rotates. Match the reference sole trajectory.
                target = (d['sole_z'][name][f] if 'sole_z' in d
                          else (0 if phase <= 14 else max(z,0)))
                points[:,2] += target-z
            all_points[f,sel] = points
    return all_points


def joint_regions(grid, sample, joints, nmat, scale=1.):
    """Use the cached mesh rasterization only inside moving joint regions.

    Each mask applies to the garment at that joint. A neighboring glove,
    knee pad, pouch, pack or tool keeps its V5.1 geometry and palette.
    """
    result = grid.copy()
    total = 0
    for i,side in enumerate(('.L','.R')):
        for bone, radii, owner in [
            ('upper_arm', (8,9,8), 11+2*i),
            ('forearm', (8,8,7), 11+2*i),
            ('hand', (5,6,5), 11+2*i),
            ('thigh', (12,13,10), 15),
            ('shin', (10,11,10), 15),
            ('foot', (9,9,8), 21-i),
        ]:
            center = joints[bone+side]
            radii = np.asarray(radii) * scale
            lo = np.maximum(0,np.floor(center-radii).astype(int))
            hi = np.minimum(grid.shape,np.ceil(center+radii).astype(int)+1)
            region = tuple(map(slice,lo,hi))
            coords = np.indices(hi-lo).reshape(3,-1).T + lo
            inside = (np.sum(((coords-center)/radii)**2,axis=1) <= 1).reshape(hi-lo)
            old, new = result[region], sample[region]
            take = inside & (((new-1)//nmat == owner) | (new == 0))
            take &= ((old-1)//nmat == owner) | (old == 0)
            total += np.count_nonzero(take & (old != new))
            old[take] = new[take]
    return result, total


def save(folder, frames, d):
    folder.mkdir(exist_ok=True,parents=True)
    metadata = {k:d[k] for k in ('parts','materials','palette','cell_cm','fps')}
    np.savez_compressed(folder/'walk.npz',**metadata,
                        offsets=np.cumsum([0]+[len(x[0]) for x in frames]),
                        **{k:np.concatenate(v) for k,v in zip(('xyz','part','material'),zip(*frames))})


def priority_order(d):
    # Sort once. At collisions, clothing beats joint caps and hardware wins
    # over clothing. Use a stable secondary ordering for equal priorities.
    priority = np.array([4,9,9,8,8,2,5,7,5,8,8,3,7,3,7,1,6,6,6,6,4,4])[d['part']]
    priority[d['cap']] = 0
    # The lining moves with the knee plate, behind all visible hardware.
    priority[d['cap'] & np.isin(d['part'],(18,19))] = 2
    return np.argsort(-priority,kind='stable')


def bake(d, source, *, preposed=False):
    for k in ('parts','materials','palette','cell_cm','fps'):
        assert np.array_equal(source[k],d[k]), k
    nmat = len(d['materials'])
    xyz = motion(d, preposed=preposed)
    assert xyz[:,:,2].min() == 0
    origin = np.minimum(source['xyz'].min(0),xyz.min((0,1))) - 2
    shape = np.maximum(source['xyz'].max(0),xyz.max((0,1))) - origin + 3
    order = priority_order(d)
    scale = (180/152)/float(d['cell_cm'])
    labels = d['part']*nmat+d['material']+1
    raw = source['part']*nmat+source['material']+1
    rigid, hybrid = [], []
    for f,p in enumerate(xyz):
        grid = np.zeros(shape,dtype='int16')
        flat, keep = np.unique(np.ravel_multi_index((p[order]-origin).T,shape),return_index=True)
        grid.ravel()[flat] = labels[order[keep]]
        sample = np.zeros_like(grid)
        sl = slice(*source['offsets'][f:f+2])
        sample[tuple((source['xyz'][sl]-origin).T)] = raw[sl]
        joints = dict(zip(d['bones'],d['joints'][f]-origin))
        updated, edits = joint_regions(grid,sample,joints,nmat,scale)
        print(f'{f+1:2} joint edits {edits}',end=' ')
        for volume, dest in ((grid,rigid),(updated,hybrid)):
            removed, reassigned = validate(volume,nmat,len(d['parts']))
            coords = np.nonzero(volume)
            value = volume[coords].astype('i')-1
            dest.append((np.stack(coords,axis=1).astype('i')+origin,value//nmat,value%nmat))
            print(f'  cells {len(value)} dropped {removed} reassigned {reassigned}',end='')
        print()
    return rigid, hybrid


def main():
    with np.load(OUT/'parts.npz') as data:
        d = dict(data)
    with np.load(ROOT/'assets/v4/walk.npz') as data:
        source = dict(data)
    rigid, hybrid = bake(d,source)
    save(OUT/'rigid',rigid,d)
    save(OUT/'hybrid',hybrid,d)


if __name__ == '__main__':
    main()
