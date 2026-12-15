"""Refit surface colour with common visibility on the final hard voxel grids."""
import json
import argparse
import numpy as np
from scipy.spatial import cKDTree
from scipy import ndimage as nd
from experiment import (INPUT,OFFSET,SHAPE,foreground,camera,target,voxel_rays,
                        evaluate, W,H,project)


def fit(points,prior,mats,targets):
    grid=np.zeros(SHAPE,bool)
    grid[tuple((points+OFFSET).T)]=True
    shell=(grid&~nd.binary_erosion(grid))[tuple((points+OFFSET).T)]
    # Orthographic z buffer. No colour is projected through another cell.
    total=np.zeros_like(prior,dtype=float)
    weights=np.zeros(len(points))
    for i,(m,ref) in enumerate(zip(mats,targets)):
        pix,ids,depth=voxel_rays(points,m)
        order=np.lexsort((-depth,pix))
        pixels,first=np.unique(pix[order],return_index=True)
        ids=ids[order[first]]
        sample=ref[pixels]
        w=np.clip((sample[:,3]-.32)/.55,0,1)*(.35 if i==3 else 1.)
        np.add.at(weights,ids,w)
        np.add.at(total,ids,w[:,None]*sample[:,:3]/np.maximum(.01,sample[:,3:]))
    seen=weights>.12
    rgb=total[seen]/weights[seen,None]
    # Nearest visible samples on the same side, with a weaker mirror prior for
    # the unphotographed side. No hand-painted V2 colour is used.
    tree=cKDTree(points[seen])
    q=points[~seen]
    d,a=tree.query(q,k=6)
    dm,b=tree.query(q*[-1,1,1],k=6)
    w=1/(.45+d**2)
    wm=.55/(1.25+dm**2)
    fill=(np.sum(rgb[a]*w[:,:,None],1)+np.sum(rgb[b]*wm[:,:,None],1))/(w+wm).sum(1)[:,None]
    out=prior.copy()
    out[seen]=rgb*.9+prior[seen]*.1
    out[~seen]=.78*fill+.22*prior[~seen]
    # Remove isolated colour spikes with a small surface median.
    near=cKDTree(points[shell]).query(points[shell],k=6)[1]
    med=np.median(out[shell][near],axis=1)
    strength=np.where(seen[shell],.12,.48)[:,None]
    out[shell]+=strength*(med-out[shell])
    return out.clip(0,1)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--holdout',action='store_true')
    args=parser.parse_args()
    dest=INPUT/('holdout' if args.holdout else 'fit')
    config=json.loads((dest/'cameras.json').read_text())
    mats=[camera(c['az'],c['el']) for c in config]
    refs=[target(*foreground(c['view']),c['scale'],np.array(c['shift'])).reshape(-1,4)
          for c in config]
    n=3 if args.holdout else 4
    prior=set(map(tuple,np.load(INPUT/'seed.npz')['xyz']))
    scores={}
    for name in ('seed','splat','voxels'):
        data=np.load(dest/f'{name}_cells.npz')
        p=data['xyz']
        rgb=fit(p,data['rgb'],mats[:n],refs[:n])
        np.savez_compressed(dest/f'{name}_final.npz',xyz=p,rgb=rgb)
        scores[name]=evaluate(name,p,rgb,mats,refs,prior)
    (dest/'scores.json').write_text(json.dumps(scores,indent=2))


if __name__=='__main__':
    main()
