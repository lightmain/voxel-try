"""Mesh QA in Blender. -- path/to/scene.blend [--frames 1,7,12] [--all-self]

Build world-space BVHs after modifiers. Check connectedness, unexpected glove /
lower-body overlaps, opposed boot overlap, and self-intersections of deformed
garments. Static single-frame testing also checks all objects for self-clashes.
"""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import sys
import time

import bpy
import bmesh
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector


def inspect(obj, evaluate, self_test):
    current = obj.evaluated_get(evaluate)
    data = current.data
    bm = bmesh.new()
    bm.from_mesh(data)
    bm.transform(current.matrix_world)
    tree = BVHTree.FromBMesh(bm)
    errors = []
    if self_test:
        bm.faces.ensure_lookup_table()
        clashes = [(i,j) for i,j in tree.overlap(tree) if i < j
                   and set(bm.faces[i].verts).isdisjoint(bm.faces[j].verts)]
        if clashes:
            center = bm.faces[clashes[0][0]].calc_center_median()
            errors.append(('self',len(clashes),tuple(round(c,1) for c in center)))
        if bm.calc_volume(signed=True) <= 0:
            errors.append(('inverted',1,None))
        if any(not e.is_manifold or not e.is_contiguous for e in bm.edges):
            errors.append(('open',1,None))
        if any(f.calc_area()<1e-8 for f in bm.faces):
            errors.append(('zero area',1,None))
    point = next(iter(bm.verts)).co.copy()
    bm.free()
    box = np.array([tuple(current.matrix_world @ Vector(v)) for v in current.bound_box])
    return tree, point, box.min(axis=0), box.max(axis=0), errors


def inside(pt,tree):
    q,n,i,d = tree.find_nearest(pt)
    return i is not None and (pt-q).dot(n)<0


def get_id(obj):
    return int(next(c.name[:2] for c in obj.users_collection if c.name[:2].isdigit()))


def test(frames, all_self):
    sc = bpy.context.scene
    meshes = sorted((o for o in bpy.data.collections['V2-ultra'].all_objects if o.type=='MESH'),
                    key=lambda o:o.name)
    ids = [get_id(o) for o in meshes]
    soft = [all_self or any(m.type in ('ARMATURE','LATTICE','MESH_DEFORM','SURFACE_DEFORM')
                            for m in o.modifiers) or o.data.shape_keys is not None
            for o in meshes]
    print('meshes:',len(meshes),'self tests/frame:',sum(soft),flush=True)
    events = defaultdict(list)
    samples = {}
    counter = Counter()
    then = time.monotonic()
    for f in frames:
        sc.frame_set(f)
        deps = bpy.context.evaluated_depsgraph_get()
        trees, pts, lo, hi, errors = zip(*(inspect(o,deps,s) for o,s in zip(meshes,soft)))
        lo,hi = np.array(lo),np.array(hi)
        parent = list(range(len(meshes)))
        def root(i):
            while parent[i]!=i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        def report(kind, key, note=''):
            counter[kind] += 1
            events[kind,key].append(f)
            samples.setdefault((kind,key),note)
        for i, errs in enumerate(errors):
            for kind, n, pt in errs:
                report(kind, meshes[i].name,(n,pt))
            for j in np.flatnonzero(((lo[:i]<=hi[i]) & (hi[:i]>=lo[i])).all(axis=1)).tolist():
                a,b = sorted((ids[i],ids[j]))
                watch = (a in (12,14) and 15<=b<=19) or (a,b)==(18,19)
                if not watch and root(i)==root(j):
                    continue
                if trees[i].overlap(trees[j]) or inside(pts[i],trees[j]) or inside(pts[j],trees[i]):
                    parent[root(i)] = root(j)
                    if watch:
                        report('overlap',meshes[i].name+' / '+meshes[j].name)
        groups = defaultdict(list)
        for i,o in enumerate(meshes):
            groups[root(i)].append(o.name)
        for group in sorted(groups.values(),key=len,reverse=True)[1:]:
            report('loose',', '.join(group[:3]),len(group))
        if f==frames[0] or f%6==0:
            print(f'Frame {f} | {len(groups)} group(s) | {dict(counter)} | {time.monotonic()-then:.1f}s',flush=True)
        del trees
    for (kind, name), flagged in sorted(events.items()):
        print(kind,name,flagged,samples[kind,name])
    print('Frames',len(frames),'counts by frame and object',dict(counter),flush=True)
    if counter:
        raise ValueError(dict(counter))


parser = argparse.ArgumentParser()
parser.add_argument('path',type=Path)
parser.add_argument('--frames', default=','.join(map(str,range(1,25))))
parser.add_argument('--all-self',action='store_true')
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(args.path.resolve()))
frames = list(map(int,args.frames.split(',')))
test(frames,args.all_self or len(frames)==1)
