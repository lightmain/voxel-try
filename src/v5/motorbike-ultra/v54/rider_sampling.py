"""Sample V2-ultra mesh solids, then apply V5.1 joint cuts in physical units."""
from collections import defaultdict
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from grid import attach, islands, v2

ROOT = Path(__file__).resolve().parents[4]
SOURCE = ROOT / 'assets/v2/ultra/V2-ultra.blend'
REFERENCE = ROOT / 'assets/v5/V5.1-parts.npz'
# Same order as v2/ultra/voxelize.py. At a shared sample, smaller fittings win
# over their supporting solid and outer layers win over the garment.
LAYERS = (0, 1, 4, 3, 4, 1, 4, 5, 5, 3, 4, 2, 3, 2, 3, 0, 4, 4, 3, 3)
DETAILS = ('Air intake', 'Amber visor', 'Guard | reflective trim', 'Guard | yellow ID',
           'Guard | compression band', 'Suspension | thigh webbing', 'Knee | upper strap',
           'Knee | lower strap', 'Boot | toe stripe', 'Topstitch', 'Clasp catch')


def restore_details(cells, objects, graph):
    """Transfer thin markings and glass to the exposed cells of the same part."""
    skin = [p for p in cells if any(q not in cells for q in v2.neighbors(p))]
    xyz = np.asarray(skin)
    best = {}
    for obj in objects:
        color = obj.active_material.name
        if color != 'lamp' and 'reflective tape' not in obj.name and not obj.name.startswith(DETAILS):
            continue
        owner = obj.users_collection[0].name
        # Select from the same shell. Thin lights can sit in front of a
        # recessed housing, one sample further in than the lens.
        radius = .99 if color == 'lamp' else .74
        bm = bmesh.new()
        bm.from_object(obj, graph)
        bm.transform(obj.matrix_world)
        tree = BVHTree.FromBMesh(bm)
        vertices = np.array([v.co[:] for v in bm.verts])
        bm.free()
        near = ((xyz >= vertices.min(0)-radius) & (xyz <= vertices.max(0)+radius)).all(1)
        for index in np.flatnonzero(near):
            p = skin[index]
            part, _ = cells[p]
            if not part.startswith(owner):
                continue
            distance = tree.find_nearest(p, radius)[3]
            if distance is not None and distance < best.get(p, radius):
                best[p] = distance
                cells[p] = part, color


def connected_labels(labels):
    """Transfer fragments to a touching owner without changing occupancy."""
    groups = defaultdict(list)
    for p, label in labels.items():
        groups[label].append(p)
    result, fragments = {}, []
    for label, ps in groups.items():
        main, *loose = islands(ps)
        result.update(dict.fromkeys(main, label))
        fragments.extend(loose)
    attach(result, fragments)
    return result


def solids(cell_cm):
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    model = bpy.data.objects['V2-ultra']
    model.location = model.location / cell_cm - Vector((0, 0, .5))
    model.scale = (1 / cell_cm,) * 3
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    objects = [o for o in bpy.data.collections['V2-ultra'].all_objects if o.type == 'MESH']

    def priority(o):
        layer = LAYERS[int(o.users_collection[0].name[:2])]
        return layer, -np.prod(o.dimensions[:]), o.name

    cells = {}
    for obj in sorted(objects, key=priority):
        part = obj.users_collection[0].name
        if part.startswith(('16 ', '17 ')):
            part += ' L' if obj.matrix_world.translation.x > 0 else ' R'
        cells.update(dict.fromkeys(v2.inside(obj, graph), (part, obj.active_material.name)))
    # Discard specks that missed the body entirely, as in V2-ultra.
    for loose in islands(cells)[1:]:
        for p in loose:
            del cells[p]
    restore_details(cells, objects, graph)
    return cells


def segment(p, part, cell_cm):
    """Joint planes in v5/parts.py are cell boundaries of the 152-high figure."""
    x, _, z = p
    height = (z + .5) * cell_cm / (180 / 152)
    if part <= 4:
        return 'head'
    if part <= 7:
        return 'chest'
    if part == 8:
        return 'pelvis'
    if part <= 10:
        return 'pack'
    if part <= 14:
        side = '.L' if part <= 12 else '.R'
        if part in (12, 14):
            return 'hand' + side
        return ('upper_arm' if height >= 96 else 'forearm') + side
    if part == 15:
        if height >= 78:
            return 'pelvis'
        return ('thigh' if height >= 46 else 'shin') + ('.L' if x > 0 else '.R')
    if part <= 17:
        return ('thigh' if part == 16 else 'kneepad') + ('.L' if x > 0 else '.R')
    return ('shin' if height >= 16 else 'foot') + ('.L' if part == 19 else '.R')


def add_liners(groups, parts, cell_cm):
    """Resample the original ellipsoidal joint interiors, leaving visible cells intact."""
    scale = (180 / 152) / cell_cm
    for i, side in enumerate(('.L', '.R')):
        s = 1 - 2*i
        for bone, index, color, center, radius in [
            ('pelvis', 15, 'cloth', (s*7, 0, 78), (7.3, 8.2, 6)),
            ('thigh'+side, 15, 'cloth', (s*10, 0, 46), (6.5, 6.1, 6.7)),
            ('kneepad'+side, 18+i, 'coal', (s*10, -4.8, 46), (4.7, 4.1, 6.4)),
            ('shin'+side, 21-i, 'coal', (s*10.5, 3, 15), (5, 5.6, 6)),
            ('upper_arm'+side, 11+2*i, 'canvas', (s*19, 2, 96), (4.7, 4.3, 4.6)),
            ('forearm'+side, 11+2*i, 'coal', (s*23, -1, 79), (3.1, 3, 3)),
            ('chest', 5, 'cloth', (s*12, 0, 114), (4.5, 4.8, 6)),
        ]:
            c = np.array(center)*scale + (0, 0, .5*(scale-1))
            r = np.array(radius)*scale
            extent = np.ceil(r).astype(int)
            pts = np.indices(2*extent+1).reshape(3, -1).T - extent + np.rint(c).astype(int)
            pts = pts[np.sum(((pts-c)/r)**2, axis=1) <= 1]
            for p in pts.tolist():
                groups[bone].setdefault(tuple(p), (parts[index], color, True))


def sample(cell_cm: float):
    """Return V5.1 bone -> cell -> (part, original material, is joint lining)."""
    with np.load(REFERENCE) as data:
        parts = data['parts'].tolist()
        materials = set(data['materials'].tolist())
        groups = {n: {} for n in data['bones'].tolist()}
    cells = solids(cell_cm)
    labels = connected_labels({p: part for p, (part, _) in cells.items()})
    owners = connected_labels({p: segment(p, int(label[:2]), cell_cm) for p, label in labels.items()})
    for p, bone in owners.items():
        groups[bone][p] = labels[p], cells[p][1], False
    add_liners(groups, parts, cell_cm)
    assert labels.keys() == owners.keys() == cells.keys()
    assert set(labels.values()) == set(parts) and len(islands(cells)) == 1
    assert sum(not cap for group in groups.values() for _, _, cap in group.values()) == len(cells)
    assert all(color in materials for _, color in cells.values())
    assert all(len(islands(group)) == 1 for group in groups.values())
    return groups
