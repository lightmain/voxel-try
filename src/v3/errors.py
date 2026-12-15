"""Render silhouette discrepancies, rows: fit and held-out, columns: seed, splat, voxels."""
import json
import numpy as np
from PIL import Image
from experiment import INPUT,foreground,camera,target,hard_render,H,W


def main():
    rows=[]
    for folder in ('fit','holdout'):
        dest=INPUT/folder
        cfg=json.loads((dest/'cameras.json').read_text())[-1]
        m=camera(cfg['az'],cfg['el'])
        ref=target(*foreground('high'),cfg['scale'],np.array(cfg['shift']))[:,:,3]>.5
        cells=[]
        for name in ('seed','splat','voxels'):
            with np.load(dest/f'{name}_final.npz') as model:
                mask=hard_render(model['xyz'],model['rgb'],m)[:,3].reshape(H,W)>.5
            result=np.full((H,W,3),[243,241,236],dtype=np.uint8)
            result[mask&ref]=[56,69,82]
            result[mask&~ref]=[236,86,44]
            result[~mask&ref]=[20,173,185]
            cells.append(result)
        rows.append(np.hstack(cells))
    panel=np.vstack([rows[0],np.full((1,W*3,3),190,dtype=np.uint8),rows[1]])
    Image.fromarray(panel.repeat(4,axis=0).repeat(4,axis=1)).save(INPUT/'errors.png')


if __name__=='__main__':
    main()
