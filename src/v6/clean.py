"""V6.1. Edit the rest volumes once, before the rigid transforms of V5.1."""
import json
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'build/v6'
CROSS = ndi.generate_binary_structure(3, 1).astype('i')
CROSS[1,1,1] = 0


def neighbors(mask):
    return ndi.convolve(mask.astype('i'), CROSS, mode='constant')


class Rest:
    """Keep the same labels on every surviving cell. Caps are stored separately."""
    def __init__(self, data):
        self.data = data
        self.origin = data['xyz'].min(0) - 5
        self.shape = data['xyz'].max(0) - self.origin + 6
        self.x,self.y,self.z = np.indices(self.shape) + self.origin[:,None,None,None]
        self.index = np.full(self.shape,-1,'i')
        outer = np.flatnonzero(~data['cap'])
        self.index[tuple((data['xyz'][outer]-self.origin).T)] = outer
        assert (self.index>=0).sum() == len(outer)
        self.original = self.index.copy()
        self.log = []

    def field(self, name):
        return np.where(self.index>=0,self.data[name][self.index],-1)

    def edit(self, name, remove, add, source):
        # source holds a donor row from the old surface for each new coordinate.
        assert not np.any(remove & (self.index<0)) and not np.any(add & (self.index>=0))
        assert np.all(source[add]>=0)
        self.index[remove] = -1
        self.index[add] = source[add]
        stats = dict(region=name, removed=int(remove.sum()), added=int(add.sum()))
        self.log.append(stats)
        print(stats)

    def garment(self, name, mask, region, materials, sigma, level, cuts):
        """Fit a smooth occupancy field, then accept only one-cell surface edits."""
        # Use both sides of the elbow/knee cut when estimating the fold. The
        # two pieces still move separately, with the original bone on each side.
        occupancy = self.index>=0
        outside = ~occupancy
        free = region & (neighbors(occupancy & ~mask)==0)
        fabric = mask & np.isin(self.field('material'), materials)
        support = neighbors(mask)
        smooth = ndi.gaussian_filter(mask.astype('f'), sigma, mode='constant')
        remove = free & fabric & (support<5) & (smooth<level)
        add = free & outside & (support>=2) & (smooth>=level)
        # Do not erode narrow straps and reflective tape down to a different
        # colour. Spare fasteners even if they are just one voxel wide.
        mat = self.field('material')
        same = np.zeros(self.shape,'i')
        for k in materials:
            same += neighbors(mat==k)*(mat==k)
        remove &= (same>=2) | np.isin(mat,[5,6])
        # Remove any remaining tips and fill narrow cracks. All proposals are
        # relative to the original surface, never an iterative shrink operation.
        fitted = (mask & ~remove) | add
        count = neighbors(fitted)
        remove |= free & fabric & (count<=2) & (support<=3) & (smooth<level+.07)
        add |= free & outside & (count>=5) & (support>=2)
        # Pick an adjacent fabric voxel on the same horizontal slice first.
        source = np.full(self.shape,-1,'i')
        score = np.zeros(self.shape)
        segment = np.digitize(self.z, cuts)
        for axis in range(3):
            for step in (-1,1):
                weight = (1 + .2*(axis!=2) + .03*same)*fabric
                w = np.roll(weight,step,axis)
                take = add & (w>score) & (np.roll(segment,step,axis)==segment)
                score[take] = w[take]
                source[take] = np.roll(self.index,step,axis)[take]
        add &= source>=0
        # Do not leave a single projecting cell when two neighbours were
        # removed in the same pass. Keep the hardware and narrow trim intact.
        supported = neighbors((mask & ~remove) | add)
        remove |= free & fabric & np.isin(mat,[5,6]) & (supported<=1)
        add &= supported>=2
        self.edit(name,remove,add,source)

    def knee_plates(self):
        # Paired shallow raised panels. Replace the wandering single-pixel
        # diagonal on the front with a clipped, symmetric stepped outline.
        u = np.abs(np.abs(self.x)-10)
        front = (self.y==-11) & (u<=3) & (self.z>=43) & (self.z<=53)
        panel = ((u<=2)&(self.z>=46)&(self.z<=49)) | ((u<=1)&np.isin(self.z,[45,50]))
        pads = np.isin(self.field('part'),[18,19])
        add = front & panel & (self.index<0)
        remove = front & ~panel & pads
        assert np.all(np.roll(pads,-1,axis=1)[add])
        self.edit('kneepads',remove,add,np.roll(self.index,-1,axis=1))

    def shoulders(self):
        # Keep the relief one voxel proud of the surrounding strap on both arms.
        u = np.abs(self.x)
        plate = (u==23) & (self.y>=-2) & (self.y<=3) & (self.z>=111) & (self.z<=114)
        plate &= ~((self.z==114)&(self.y==-2))
        source = np.where(self.x>0,np.roll(self.index,1,axis=0),np.roll(self.index,-1,axis=0))
        add = plate & (self.index<0) & (source>=0)
        self.edit('shoulder plates',np.zeros(self.shape,bool),add,source)

    def helmet(self):
        # Front and rear of the crown by height, measured outwards from the
        # centre stripe. Preserve the original vents, stripe, visor and lamp.
        rows = {
            150: ([7,7,6,5,4], [4,4,3,2,1]),
            149: ([9,9,8,8,7,5], [6,6,5,5,4,2]),
            148: ([10,10,10,9,9,7,5], [7,7,7,6,6,4,2]),
            147: ([10,10,10,10,9,8,6], [8,8,8,8,7,6,4]),
            146: ([11,11,11,11,10,9,7,5], [9,9,9,9,8,7,5,3]),
            145: ([11,11,11,11,10,9,8,6], [10,10,10,10,9,8,7,5]),
            144: ([11,11,11,11,10,9,8,6], [10,10,10,10,10,9,8,6]),
        }
        ivory = (self.field('part')==1)&(self.field('material')==10)
        near_air = neighbors(self.index<0)>0
        outer = np.zeros(self.shape,bool)
        fill = np.zeros(self.shape,bool)
        for z,(front,back) in rows.items():
            for x,(a,b) in enumerate(zip(front,back),2):
                row = (np.abs(self.x)==x)&(self.z==z)
                outer |= row & ((self.y < -a)|(self.y > b))
                fill |= row & (self.y>=-a)&(self.y<=b)
        remove = ivory & outer & near_air
        # Do not cover a recess deliberately left for hardware.
        nearby = (self.index>=0)&~ivory
        add = fill & (self.index<0) & (neighbors(ivory)>=3) & (neighbors(nearby)==0)
        source = np.full(self.shape,np.flatnonzero(~self.data['cap'] &
                         (self.data['part']==1)&(self.data['material']==10))[0],'i')
        self.edit('helmet',remove,add,source)

    def save(self):
        d = self.data
        xyz = np.argwhere(self.index>=0) + self.origin
        selected = self.index[self.index>=0]
        keep = np.flatnonzero(d['cap'])
        order = np.r_[keep,selected]
        out = dict(d)
        out['xyz'] = np.vstack((d['xyz'][keep],xyz)).astype('i')
        for key in ('bone','part','material','cap'):
            out[key] = d[key][order]
        # Verification uses the original 22 rest parts as well as the 18
        # independently moving segments (the latter checked again in Blender).
        assert ndi.label(self.index>=0)[1]==1
        assert len(np.unique(xyz,axis=0))==len(xyz)
        assert xyz[:,2].min()==0 and xyz[:,2].max()==151
        part = self.field('part')
        for i,name in enumerate(d['parts']):
            labels,n = ndi.label(part==i)
            assert n==1,(name,np.bincount(labels.ravel())[1:])
        assert np.all(self.index[(self.index>=0)&(self.original>=0)] ==
                      self.original[(self.index>=0)&(self.original>=0)])
        summary = dict(edits=self.log)
        for name,rows in [('before',self.original),('after',self.index)]:
            mask = rows>=0
            n = neighbors(mask)
            garments = mask & np.isin(d['part'][rows],[11,13,15])
            summary[name] = dict(cells=int(mask.sum()),surface_faces=int((6-n[mask]).sum()),
                tips=int(np.sum(mask & (n<=2))),pits=int(np.sum(~mask & (n>=5))),
                garment_tips=int(np.sum(garments & (n<=2))))
            print(name,summary[name])
        OUT.mkdir(exist_ok=True,parents=True)
        (OUT/'edits.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
        np.savez_compressed(OUT/'V6.1-parts.npz',**out)


def main():
    with np.load(ROOT/'assets/v5/V5.1-parts.npz') as archive:
        model = Rest(dict(archive))
    part = model.field('part')
    z,x = model.z,model.x
    for side,sleeve in [(1,11),(-1,13)]:
        model.garment(f'sleeve {side}',part==sleeve,(z>=84)&(z<=121),[5,10],
                      (1.22,1.22,1.45),.455,[96])
        model.garment(f'trousers {side}',(part==15)&(side*x>0),
                      (side*x>=2)&(z>=25)&(z<=77),[6,12,22],(1.55,1.55,1.7),.454,[46,78])
    model.helmet()
    model.knee_plates()
    model.shoulders()
    model.save()


if __name__ == '__main__':
    main()
