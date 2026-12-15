"""Convert the saved V2-ultra scene with the original V2 solid sampler."""
import os
import sys
from collections import Counter
from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

here = Path(__file__).resolve().parent
root = here.parents[2]
out = root / 'build/v2/ultra/voxels'
out.mkdir(parents=True, exist_ok=True)
os.chdir(out)
spec = spec_from_file_location('v2', here.parent / 'build.py')
v2 = module_from_spec(spec)
spec.loader.exec_module(v2)
v2.out = out
sys.path.insert(0, str(here))
import studio


def islands(points):
    pending = set(points)
    groups = []
    while pending:
        stack = [pending.pop()]
        group = set(stack)
        while stack:
            for q in v2.neighbors(stack.pop()):
                if q in pending:
                    pending.remove(q)
                    stack.append(q)
                    group.add(q)
        groups.append(group)
    return sorted(groups, key=lambda g: (-len(g), min(g)))


def connected(cells):
    # Discard isolated specks. Reassign cut-off details to touching parts,
    # preserving their exact coordinates and material.
    loose = islands(cells)[1:]
    print('Isolated voxels', sum(map(len, loose)))
    assert sum(map(len, loose)) < 100
    for group in loose:
        for p in group:
            del cells[p]
    fragments = []
    for part in sorted({v[0] for v in cells.values()}):
        fragments.extend(islands(p for p,v in cells.items() if v[0]==part)[1:])
    pending = set().union(*fragments)
    print('Reassigned voxels',len(pending))
    while fragments:
        count = len(pending)
        for group in fragments[:]:
            votes = Counter(cells[q][0] for p in group for q in v2.neighbors(p)
                            if q in cells and q not in pending)
            if votes:
                part = min(votes,key=lambda k:(-votes[k],k))
                for p in group:
                    cells[p] = part,cells[p][1]
                pending.difference_update(group)
                fragments.remove(group)
        assert len(pending)<count


def thin_details(cells, objects, graph):
    """Transfer thin outer markings without changing the V2 solid occupancy."""
    skin = [p for p in cells if any(q not in cells for q in v2.neighbors(p))]
    xyz = np.array(skin)
    best = {}
    for o in objects:
        if not ('reflective tape' in o.name or o.name.startswith((
                'Air intake','Guard | reflective trim','Guard | yellow ID',
                'Guard | compression band','Suspension | thigh webbing',
                'Knee | upper strap','Knee | lower strap','Boot | toe stripe',
                'Status lamp','Position light','Topstitch','Clasp catch'))):
            continue
        bm = bmesh.new()
        bm.from_object(o,graph)
        bm.transform(o.matrix_world)
        tree = BVHTree.FromBMesh(bm)
        coords = np.array([v.co[:] for v in bm.verts])
        bm.free()
        radius = .84 if 'lamp' in o.name or 'light' in o.name else .74
        near = ((xyz >= coords.min(0)-radius) & (xyz <= coords.max(0)+radius)).all(axis=1)
        for i in np.flatnonzero(near):
            p = skin[i]
            d = tree.find_nearest(p,radius)[3]
            if d is not None and d < best.get(p, radius):
                best[p] = d
                cells[p] = cells[p][0],o.active_material.name


def sample(*, frame_path=None):
    graph = bpy.context.evaluated_depsgraph_get()
    cells = {}
    # Outer accessories win over their supports. Within a layer, small fittings win.
    layers = [0,1,4,3,4,1,4,5,5,3,4,2,3,2,3,0,4,4,3,3]
    def order(o):
        i = int(o.users_collection[0].name[:2])
        return layers[i], -np.prod(o.dimensions[:]), o.name
    objects = bpy.data.collections['V2-ultra'].all_objects
    for obj in sorted((o for o in objects if o.type=='MESH'),key=order):
        name = obj.users_collection[0].name
        if name.startswith(('16 ','17 ')):
            name += ' L' if obj.matrix_world.translation.x > 0 else ' R'
        mat = obj.active_material.name
        for p in v2.inside(obj,graph):
            cells[p] = name,mat
    connected(cells)
    thin_details(cells,objects,graph)
    parts = sorted({v[0] for v in cells.values()})
    mats = sorted({v[1] for v in cells.values()})
    cells = {p:(parts.index(k),mats.index(m)) for p,(k,m) in sorted(cells.items())}
    xyz = np.array(list(cells),dtype='i')
    labels = np.array(list(cells.values()),dtype='i')
    print('Grid', len(cells),xyz.min(0),xyz.max(0),len(parts),len(mats))
    assert xyz[:,2].min()==0
    if frame_path is None:
        assert xyz[:,2].max()==151
    assert len(v2.components(cells))==1
    for i in range(len(parts)):
        assert len(v2.components(p for p,v in cells.items() if v[0]==i))==1
    np.savez_compressed(frame_path or out/'worker.npz',xyz=xyz,part=labels[:,0],material=labels[:,1],
                        parts=parts,materials=mats,
                        palette=[bpy.data.materials[m].diffuse_color[:] for m in mats])
    return cells,parts,mats


def main():
    bpy.ops.wm.open_mainfile(filepath=str(root/'assets/v2/ultra/V2-ultra.blend'))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = 'V2-ultra | Voxels'
    scale = 152/180
    scene.unit_settings.scale_length = .01/scale
    for o in scene.objects:
        if not o.parent:
            o.location = o.location*scale - Vector((0,0,.5))
        if o.type=='LIGHT':
            o.data.energy *= scale**2
            o.data.size *= scale
            o.data.size_y *= scale
        if o.type=='CAMERA':
            o.data.ortho_scale *= scale
    bpy.data.objects['V2-ultra'].scale = (scale,)*3
    bpy.context.view_layer.update()
    data = sample()
    for obj in list(scene.objects):
        if obj.type=='EMPTY':
            bpy.data.objects.remove(obj,do_unlink=True)
    v2.surface(scene,*data)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            rv = area.spaces.active.region_3d
            rv.view_location = (0,0,75.5)
            rv.view_distance = 250
    path = str(out/'worker.blend')
    bpy.ops.wm.save_as_mainfile(filepath=path,compress=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    v2.verify()
    print('Verified',flush=True)
    if '--preview' in sys.argv:
        studio.accelerate()
        v2.preview('worker',samples=16)


if __name__=='__main__':
    main()
