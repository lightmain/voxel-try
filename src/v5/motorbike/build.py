"""Stage 1: Build the editable continuous source mesh for V5.1-motorbike.

Follows the V2-ultra pipeline: procedural closed manifold meshes in centimetres,
organized into 20 numbered collections under master empty `V5.1-motorbike` with
local-pivot sub-empties, saved to `build/v5/motorbike/V5.1-motorbike-source.blend`.
"""
import argparse
import json
import os
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / 'build/v5/motorbike'
BLEND = OUT / 'V5.1-motorbike-source.blend'
sys.path.insert(0, str(HERE))

import body
import chassis
import luggage
import steering
import studio
import wheels
from specs import (
    AXLE_Z, FRONT_Y, HEIGHT_CM, KICK_PIVOT, PANNIER_CENTER_YZ, PANNIER_X,
    REAR_Y, STEER_HEAD, SWING_PIVOT, TOP_CASE_CENTER,
)


def organize(scene):
    """Give assemblies local-pivot empties, separate from the studio."""
    def empty(title, parent, pos, col, size=4.0):
        obj = bpy.data.objects.new(title, None)
        col.objects.link(obj)
        obj.parent = parent
        obj.location = pos
        obj.empty_display_size = size
        obj.empty_display_type = 'PLAIN_AXES'
        return obj

    model = bpy.data.collections.new('V5.1-motorbike')
    scene.collection.children.link(model)
    master = empty('V5.1-motorbike', None, (0.0, 0.0, 0.0), model, size=12.0)

    groups = [
        ('Front wheel', [1], (0.0, FRONT_Y, AXLE_Z)),
        ('Rear wheel',  [2], (0.0, REAR_Y, AXLE_Z)),
        ('Chassis',     [3, 4, 5, 7, 9, 10, 11, 12], (0.0, 0.0, 56.0)),
        ('Swingarm',    [6], SWING_PIVOT),
        ('Kickstand',   [8], KICK_PIVOT),
        ('Steering',    [13, 14, 15, 16, 17], STEER_HEAD),
        ('Top case',    [18], TOP_CASE_CENTER),
        ('Pannier L',   [19], (PANNIER_X, *PANNIER_CENTER_YZ)),
        ('Pannier R',   [20], (-PANNIER_X, *PANNIER_CENTER_YZ)),
    ]
    original = sorted(scene.collection.children, key=lambda c: c.name)
    for title, ids, pos in groups:
        pivot = empty(title, master, pos, model)
        for col in original:
            if col == model or col.name.startswith('Studio |'):
                continue
            if int(col.name[:2]) not in ids:
                continue
            model.children.link(col)
            scene.collection.children.unlink(col)
            for obj in col.objects:
                obj.parent = pivot
                obj.location -= Vector(pos)
    bpy.context.view_layer.update()


def check():
    """Inspect evaluated source meshes for manifoldness, volume, and connectivity."""
    objects = [o for o in bpy.data.collections['V5.1-motorbike'].all_objects if o.type == 'MESH']
    deps = bpy.context.evaluated_depsgraph_get()
    bvhs, bounds, errors, materials = [], [], {}, set()
    raw = evaluated = vertices = 0
    for obj in objects:
        raw += len(obj.data.polygons)
        if not obj.active_material:
            raise ValueError(f'Missing material on {obj.name}')
        materials.add(obj.active_material.name)
        bm = bmesh.new()
        bm.from_object(obj, deps)
        bm.transform(obj.matrix_world)
        bm.faces.ensure_lookup_table()
        evaluated += len(bm.faces)
        vertices += len(bm.verts)
        coords = np.array([v.co[:] for v in bm.verts])
        bounds.append((coords.min(axis=0), coords.max(axis=0)))
        tree = BVHTree.FromBMesh(bm)
        bvhs.append(tree)
        problems = []
        if not np.isfinite(coords).all() or bm.calc_volume(signed=True) <= 0:
            problems.append('invalid volume or coordinates')
        if any(not e.is_manifold or not e.is_contiguous for e in bm.edges):
            problems.append('open or inconsistent surface')
        if any(f.calc_area() < 1e-8 for f in bm.faces):
            problems.append('degenerate faces')
        if any(
            i < j and set(bm.faces[i].verts).isdisjoint(bm.faces[j].verts)
            for i, j in tree.overlap(tree)
        ):
            problems.append('self-intersection')
        if problems:
            errors[obj.name] = problems
        bm.free()

    low, high = np.array(bounds).transpose((1, 0, 2))
    # Slight 0.05 cm tolerance for flush-touching panels
    pad = 0.05
    links = [set() for _ in objects]
    for i, tree in enumerate(bvhs):
        candidates = ((low[:i] <= high[i] + pad) & (high[:i] >= low[i] - pad)).all(axis=1)
        for j in np.flatnonzero(candidates):
            if tree.overlap(bvhs[j]):
                links[i].add(j)
                links[j].add(i)
    remaining = set(range(len(objects)))
    components = []
    while remaining:
        stack = [remaining.pop()]
        names = []
        while stack:
            idx = stack.pop()
            names.append(objects[idx].name)
            for j in links[idx] & remaining:
                remaining.remove(j)
                stack.append(j)
        components.append(names)
    components.sort(key=len, reverse=True)
    gmin = low.min(axis=0)
    gmax = high.max(axis=0)
    dims = gmax - gmin
    report = dict(
        meshes=len(objects),
        materials=len(materials),
        min_cm=[round(float(v), 3) for v in gmin],
        max_cm=[round(float(v), 3) for v in gmax],
        dimensions_cm=[round(float(v), 3) for v in dims],
        original_polygons=raw,
        evaluated_vertices=vertices,
        evaluated_polygons=evaluated,
        contact_groups=[len(c) for c in components],
        floating=[c for c in components[1:]],
        errors=errors,
    )
    print('V5.1-motorbike source:', json.dumps({k: v for k, v in report.items() if k != 'floating'}, indent=2), flush=True)
    if components[1:]:
        print('FLOATING GROUPS:', components[1:][:10], flush=True)
    (OUT / 'check.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    if errors:
        raise ValueError(f'Mesh errors: {errors}')
    if len(components) != 1:
        raise ValueError(f'{len(components)} contact groups; detached: {components[1:]}')
    if abs(gmin[2]) > 0.2:
        raise ValueError(f'Expected z_min ~ 0, got {gmin[2]:.3f}')
    if abs(dims[2] - HEIGHT_CM) > 2.0:
        raise ValueError(f'Expected height ~ {HEIGHT_CM}, got {dims[2]:.3f}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    OUT.mkdir(parents=True, exist_ok=True)
    os.chdir(OUT)
    scene = studio.reset()
    wheels.build()
    chassis.build()
    body.build()
    steering.build()
    luggage.build()
    organize(scene)
    studio.finishes()
    studio.setup()
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    check()
    if args.preview:
        studio.accelerate()
        prev = OUT / 'preview'
        prev.mkdir(parents=True, exist_ok=True)
        for name, w, h in [
            ('Front', 640, 960), ('Side', 1200, 900),
            ('Back', 640, 960), ('Overhead', 1000, 960),
        ]:
            studio.render(prev / f'source_{name.lower()}.png', name, w, h, samples=16)
        print('Saved source preview renders to', prev, flush=True)


if __name__ == '__main__':
    main()
