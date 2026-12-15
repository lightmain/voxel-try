"""V5.2 with larger cubes. Reduce local volumes once, then animate on the new grid."""
from pathlib import Path
import argparse

import numpy as np

import grid
from measure import measure


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'build/v5/resolution'
HEIGHTS = (96, 64, 40)


def reduce_volume(xyz, labels, ratio, weights, threshold=.425):
    """Integrate fine unit cubes into coarse cells by exact intersection volume.

    With the origin at the centre of a ground cell, Z starts at -0.5. In
    coarse cell-boundary coordinates a fine cube spans [lo, lo+ratio].
    At most two destination cells on each axis can receive its volume.
    """
    lo = xyz * ratio + [(1-ratio)/2, (1-ratio)/2, 0.]
    first = np.floor(lo).astype('i')
    origin = first.min(0)
    shape = first.max(0)-origin+2
    lengths = np.minimum(1-(lo-first),ratio)
    lengths = np.stack((lengths,ratio-lengths))
    linear = np.ravel_multi_index((first-origin).T,shape)
    # For the colour vote give exposed surfaces more weight than the filling
    # inside a solid. Occupancy always uses the unweighted intersection volume.
    coords = xyz-xyz.min(0)+1
    solid = np.zeros(coords.max(0)+2, dtype=bool)
    solid[tuple(coords.T)] = True
    inside = np.ravel_multi_index(coords.T,solid.shape)
    exposed = sum(~solid.ravel()[inside+s] for step in solid.strides for s in (step,-step))
    emphasis = weights[labels]*(1.+2.*exposed)
    ids, group = np.unique(labels,return_inverse=True)
    volume = np.zeros(int(np.prod(shape)))
    votes = np.zeros((volume.size,len(ids)),dtype='f')
    for dx,dy,dz in np.ndindex(2,2,2):
        amount = lengths[dx,:,0]*lengths[dy,:,1]*lengths[dz,:,2]
        take = amount > 1e-10
        pos = linear[take]+(dx*shape[1]+dy)*shape[2]+dz
        np.add.at(volume,pos,amount[take])
        np.add.at(votes,(pos,group[take]),(amount*emphasis)[take])
    keep = np.flatnonzero(volume >= threshold)
    p = np.stack(np.unravel_index(keep,shape),axis=1).astype('i')+origin
    return p, ids[votes[keep].argmax(1)]


def palette_weights(d, ratio):
    """Keep the existing palette, including the thin visor, lights and markings."""
    accents = {'lamp':4., 'Amber / coated polycarbonate':3., 'gold':1.6,
               'red':1.8, 'ivory':1.15, 'Vent / acoustic felt':1.7}
    w = np.array([accents.get(m,1.) for m in d['materials']])
    weights = np.tile(w,(2,len(d['parts']),1))
    # Prefer the thin outer conduit over the backpack wall in shared cells.
    # Otherwise the two side modules lose their connection to the centre.
    weights[:,10,:] *= 2.5
    # A narrow reflective band may cover less than half a coarse sleeve cell.
    weights[:,[11,13],d['materials'].tolist().index('ivory')] *= max(1.,.56/ratio)
    return weights.ravel()


def reduce_parts(d, ratio, weights):
    out = {k:d[k] for k in ('parts','materials','palette','fps','bones')}
    out['cell_cm'] = d['cell_cm']/ratio
    nmat = len(d['materials'])
    npart = len(d['parts'])
    labels = (d['part']+npart*d['cap'])*nmat + d['material']
    xyz, bone = d['xyz'].copy(),d['bone'].copy()
    names = d['bones'].tolist()
    # All four segments share a translation. Resolve the seams once before
    # reducing them so the helmet and backpack stay constant for the whole loop.
    for name in grid.TORSO:
        use = bone == names.index(name)
        p = xyz[use]
        grid.lean(p,name)
        xyz[use] = p
    bone[np.isin(d['bones'][bone],grid.TORSO)] = names.index('pelvis')
    order = grid.priority_order(d)
    blocks = []
    for i in np.unique(bone):
        idx = order[bone[order]==i]
        # An interior cap may share a coordinate with the original garment.
        _, unique = np.unique(xyz[idx],axis=0,return_index=True)
        idx = idx[unique]
        threshold = .30 if names[i].startswith('hand') else .425
        p,val = reduce_volume(xyz[idx],labels[idx],ratio,weights,threshold)
        blocks.append((p, val//nmat%npart, val%nmat, val>=npart*nmat, np.full(len(p),i,'i')))
    for k,a in zip(('xyz','part','material','cap','bone'),zip(*blocks)):
        out[k] = np.concatenate(a)
    # Change units around the ground plane, including the half-cell offset.
    # A transformed point q = ratio*p + delta must follow S M S^-1.
    delta = np.array([0,0,(ratio-1)/2])
    out['joints'] = d['joints']*ratio+delta
    m = d['matrices'].copy()
    m[:,:,:3,3] = m[:,:,:3,3]*ratio + delta - m[:,:,:3,:3] @ delta
    out['matrices'] = m
    return out


def reduce_samples(source, ratio, weights):
    """Rebin the cached deformed mesh volumes for the moving joint masks."""
    out = {k:source[k] for k in ('parts','materials','palette','fps')}
    out['cell_cm'] = source['cell_cm']/ratio
    nmat = len(source['materials'])
    labels = source['part']*nmat+source['material']
    offsets = source['offsets']
    frames = []
    for a,b in zip(offsets,offsets[1:]):
        p,val = reduce_volume(source['xyz'][a:b],labels[a:b],ratio,weights)
        frames.append((p,val//nmat,val%nmat))
    out['offsets'] = np.cumsum([0]+[len(pts) for pts,_,_ in frames])
    for k,a in zip(('xyz','part','material'),zip(*frames)):
        out[k] = np.concatenate(a)
    return out


def build(height, parts, samples, clearance):
    ratio = height/152
    print('Resolution',height,flush=True)
    weights = palette_weights(parts,ratio)
    d = reduce_parts(parts,ratio,weights)
    d['sole_z'] = {name:np.rint(z*ratio).astype('i') for name,z in clearance.items()}
    source = reduce_samples(samples,ratio,weights)
    _, hybrid = grid.bake(d,source,preposed=True)
    folder = OUT/str(height)
    grid.save(folder,hybrid,d)
    result = measure(folder/'walk.npz')
    assert all(max(row['components_by_part'])==1 for row in result['frames'])
    print('Mean cells',round(np.mean([len(p) for p,_,_ in hybrid]),1),flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--heights', type=int, nargs='+', choices=HEIGHTS, default=HEIGHTS)
    args = parser.parse_args()
    with np.load(ROOT/'assets/v5/V5.1-parts.npz') as data:
        parts = dict(data)
    with np.load(ROOT/'assets/v4/walk.npz') as data:
        samples = dict(data)
    with np.load(ROOT/'assets/v5/V5.2-walk.npz') as data:
        z, ids = data['xyz'][:,2],data['part']
        clearance = {name:np.minimum.reduceat(np.where(ids==owner,z,152),data['offsets'][:-1])
                     for name,owner in [('foot.L',21),('foot.R',20)]}
    for height in args.heights:
        build(height,parts,samples,clearance)


if __name__ == '__main__':
    main()
