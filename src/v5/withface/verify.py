"""Check the actual saved quads against the solid volumes, including contact faces."""
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import check, transforms
from model import ROOT


def array(items,key,width=1,dtype='f'):
    result = np.empty(len(items)*width,dtype)
    items.foreach_get(key,result)
    return result.reshape(-1,width) if width>1 else result


def surface(obj,p,material,names):
    mesh = obj.data
    faces = mesh.polygons
    assert (array(faces,'loop_total',dtype='i')==4).all()
    assert not array(faces,'use_smooth',dtype='?').any()
    centers = array(faces,'center',3)
    normals = array(faces,'normal',3)
    assert np.array_equal(normals, np.rint(normals)) and (abs(normals).sum(1)==1).all()
    assert np.allclose(array(faces,'area'),1)
    cells = centers-.5*normals
    assert np.array_equal(cells,np.rint(cells))
    offset = p.min(0)-1
    grid = np.full(p.max(0)-offset+2,-1,'i')
    grid[tuple((p-offset).T)] = material
    assert np.count_nonzero(grid>=0)==len(p)
    local = cells.astype('i')-offset
    slots = np.array([names.index(m.name) for m in mesh.materials])
    index = array(faces,'material_index',dtype='i')
    assert index.min()>=0 and index.max()<len(slots)
    assert np.array_equal(grid[tuple(local.T)],slots[index])
    assert (grid[tuple((local+normals.astype('i')).T)]==-1).all()
    flat = np.ravel_multi_index(local.T,grid.shape)
    code = flat*7+normals.astype('i') @ [1,2,3]
    assert len(np.unique(code))==len(faces)
    expected = sum(np.count_nonzero(np.diff(grid>=0,axis=axis)) for axis in range(3))
    assert expected==len(faces)
    return expected


def verify(title,folder,kind):
    sc_path = folder/(title+'-'+kind+'.blend')
    bpy.ops.wm.open_mainfile(filepath=str(sc_path))
    sc = bpy.context.scene
    with np.load(folder/(kind+'.npz')) as archive:
        d = dict(archive)
    if kind=='parts':
        m,j = transforms(sc,d)
        assert np.allclose(m,d['matrices'],atol=2e-4)
        assert np.allclose(j,d['joints'],atol=2e-4)
        eye = bpy.data.materials['Eye.0.k']
        opened = eye.diffuse_color[:]
        sc.frame_set(33)
        assert eye.diffuse_color[:]!=opened
        sc.frame_set(35)
        assert eye.diffuse_color[:]==opened
    faces = 0
    counts = []
    first = {}
    offsets = d.get('offsets',[0,len(d['xyz'])])
    for f in range(1,len(offsets)):
        sl = slice(*offsets[f-1:f+1])
        part = {k:d[k][sl] for k in ('part','material','xyz')}
        counts.append(len(part['xyz']))
        if kind!='parts':
            check(dict(part,parts=d['parts'],materials=d['materials']))
        if kind=='walk':
            sc.frame_set(f)
            low = part['xyz'][:,2]
            assert low.min()==0
            assert all(n.startswith('foot') for n in d['parts'][part['part'][low==0]])
        for i,name in enumerate(d['parts'].tolist()):
            obj = sc.objects[f'{f:02} | '+name if kind=='walk' else name]
            take = part['part']==i
            p,m = part['xyz'][take],part['material'][take]
            if kind=='walk':
                assert not obj.hide_render and not obj.hide_viewport
                if name in {'head','pack'}:
                    state = np.column_stack((p-p.min(0),m))
                    assert np.array_equal(first.setdefault(name,state),state)
            faces += surface(obj,p,m,d['materials'].tolist())
    print('PASS',title,kind,'cells min/average/max',min(counts),np.mean(counts),max(counts),
          'checked quads',faces,flush=True)


if __name__=='__main__':
    source = ROOT/('assets/v5' if '--assets' in sys.argv else 'build/v5')
    titles = ['V5.1-withface','V5.1-withface-anime']
    for title in titles:
        if '--title' in sys.argv and title!=sys.argv[sys.argv.index('--title')+1]:
            continue
        for kind in ('rest','parts','walk'):
            verify(title,source/title,kind)
